from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import BusLocationHistory, PublicBus, PublicBusRoute


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def compute_bearing(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute compass bearing in degrees from point 1 to point 2."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlambda = math.radians(lng2 - lng1)
    y = math.sin(dlambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


@dataclass
class NormalizedBusLocation:
    bus_number: str
    route_number: str
    latitude: float
    longitude: float
    speed_kmh: float
    heading: float
    occupancy_level: str
    status: str
    delay_minutes: int
    data_source: str
    is_simulated: bool
    timestamp: datetime


class PublicTransportFeedAdapter(ABC):
    """Modular adapter contract for public bus tracking feeds."""

    @abstractmethod
    def fetch_updates(self, db: Session) -> list[NormalizedBusLocation]:
        raise NotImplementedError


class AuthorizedGTFSRealtimeAdapter(PublicTransportFeedAdapter):
    """
    Adapter for an authorized public transport GPS / GTFS-Realtime JSON/feed endpoint.
    Does NOT invent endpoints or scrape unauthorized pages. Requires explicit
    OFFICIAL_BUS_FEED_URL and OFFICIAL_BUS_FEED_API_KEY configuration.
    """

    def __init__(self, feed_url: str, api_key: str, provider_name: str):
        self.feed_url = feed_url
        self.api_key = api_key
        self.provider_name = provider_name

    def fetch_updates(self, db: Session) -> list[NormalizedBusLocation]:
        if not self.feed_url or not self.api_key:
            raise RuntimeError(
                "Authorized public transport feed URL/API key is not configured."
            )

        headers = {"Authorization": f"Bearer {self.api_key}"}
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(self.feed_url, headers=headers)
            resp.raise_for_status()
            payload = resp.json()

        results: list[NormalizedBusLocation] = []
        for item in payload.get("vehicles", []):
            results.append(
                NormalizedBusLocation(
                    bus_number=str(item["bus_number"]),
                    route_number=str(item["route_number"]),
                    latitude=float(item["latitude"]),
                    longitude=float(item["longitude"]),
                    speed_kmh=float(item.get("speed_kmh", 0.0)),
                    heading=float(item.get("heading", 0.0)),
                    occupancy_level=str(item.get("occupancy_level", "moderate")),
                    status=str(item.get("status", "on_time")),
                    delay_minutes=int(item.get("delay_minutes", 0)),
                    data_source=self.provider_name,
                    is_simulated=False,
                    timestamp=datetime.fromisoformat(item["timestamp"]).replace(tzinfo=None)
                    if item.get("timestamp")
                    else datetime.now(timezone.utc).replace(tzinfo=None),
                )
            )
        return results


class SimulatedAPSRTCFeedAdapter(PublicTransportFeedAdapter):
    """
    Clearly labelled SIMULATED_DEMO GPS feed adapter for demonstration when an
    authorized APSRTC live feed is not provisioned. Moves buses smoothly along
    their predefined route polylines.
    """

    def __init__(self):
        self._progress: dict[int, float] = {}

    def fetch_updates(self, db: Session) -> list[NormalizedBusLocation]:
        buses = db.query(PublicBus).all()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        updates: list[NormalizedBusLocation] = []

        for idx, bus in enumerate(buses):
            route = db.query(PublicBusRoute).filter(PublicBusRoute.id == bus.route_id).first()
            if not route:
                continue

            points: list[list[float]] = []
            if route.polyline_json:
                try:
                    points = json.loads(route.polyline_json)
                except Exception:
                    points = []
            if len(points) < 2 and route.stops:
                points = [[s.latitude, s.longitude] for s in route.stops]
            if len(points) < 2:
                continue

            # Advance bus smoothly along its route segments
            if bus.id not in self._progress:
                self._progress[bus.id] = (idx * 0.27) % 1.0
            else:
                self._progress[bus.id] = (self._progress[bus.id] + 0.045) % 1.0

            t_total = self._progress[bus.id] * (len(points) - 1)
            seg_idx = min(int(t_total), len(points) - 2)
            frac = t_total - seg_idx

            p1 = points[seg_idx]
            p2 = points[seg_idx + 1]
            lat = p1[0] + (p2[0] - p1[0]) * frac
            lng = p1[1] + (p2[1] - p1[1]) * frac
            heading = compute_bearing(p1[0], p1[1], p2[0], p2[1])
            speed = 28.0 + ((bus.id * 5) % 12)

            updates.append(
                NormalizedBusLocation(
                    bus_number=bus.bus_number,
                    route_number=route.route_number,
                    latitude=round(lat, 6),
                    longitude=round(lng, 6),
                    speed_kmh=speed,
                    heading=round(heading, 1),
                    occupancy_level=bus.occupancy_level,
                    status=bus.status,
                    delay_minutes=bus.delay_minutes,
                    data_source="SIMULATED_DEMO",
                    is_simulated=True,
                    timestamp=now,
                )
            )
        return updates


_simulated_adapter = SimulatedAPSRTCFeedAdapter()


def sync_bus_feed(db: Session, force_simulate: bool = False) -> dict:
    """
    Sync bus locations from either the authorized official feed (when enabled & configured)
    or the clearly labelled SIMULATED_DEMO adapter. Fails gracefully on official feed errors.
    """
    settings = get_settings()
    used_source = "SIMULATED_DEMO"
    fallback_reason: Optional[str] = None
    updates: list[NormalizedBusLocation] = []

    if settings.ENABLE_OFFICIAL_BUS_FEED and not force_simulate:
        adapter = AuthorizedGTFSRealtimeAdapter(
            feed_url=settings.OFFICIAL_BUS_FEED_URL,
            api_key=settings.OFFICIAL_BUS_FEED_API_KEY,
            provider_name=settings.OFFICIAL_BUS_FEED_PROVIDER,
        )
        try:
            updates = adapter.fetch_updates(db)
            used_source = settings.OFFICIAL_BUS_FEED_PROVIDER
        except Exception as exc:
            fallback_reason = f"Official feed unavailable ({exc}); falling back to SIMULATED_DEMO."
            updates = _simulated_adapter.fetch_updates(db)
            used_source = "SIMULATED_DEMO"
    else:
        updates = _simulated_adapter.fetch_updates(db)

    updated_count = 0
    for item in updates:
        bus = db.query(PublicBus).filter(PublicBus.bus_number == item.bus_number).first()
        if not bus:
            continue
        bus.current_lat = item.latitude
        bus.current_lng = item.longitude
        bus.speed_kmh = item.speed_kmh
        bus.heading = item.heading
        bus.data_source = item.data_source
        bus.last_updated = item.timestamp

        db.add(
            BusLocationHistory(
                bus_id=bus.id,
                latitude=item.latitude,
                longitude=item.longitude,
                speed_kmh=item.speed_kmh,
                data_source=item.data_source,
                recorded_at=item.timestamp,
            )
        )
        updated_count += 1

    db.commit()
    return {
        "updated_buses": updated_count,
        "data_source": used_source,
        "is_simulated": used_source == "SIMULATED_DEMO",
        "fallback_reason": fallback_reason,
    }
