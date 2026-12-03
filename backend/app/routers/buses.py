from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import PublicBus, PublicBusRoute, PublicBusStop
from app.schemas.schemas import BusRouteOut, BusStopOut, PublicBusOut
from app.services.bus_feed import haversine_km, sync_bus_feed
from app.services.matching_engine import compute_eta_minutes

router = APIRouter(prefix="/api/buses", tags=["Public Transport"])


def _serialize_bus(bus: PublicBus, db: Session) -> PublicBusOut:
    settings = get_settings()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    staleness: Optional[int] = None
    is_stale = True
    if bus.last_updated:
        staleness = max(0, int((now - bus.last_updated).total_seconds()))
        is_stale = staleness > settings.BUS_STALE_THRESHOLD_SECONDS

    route = bus.route or db.query(PublicBusRoute).filter(PublicBusRoute.id == bus.route_id).first()
    next_stop_name = None
    current_stop_order = None
    eta_mins = None
    if route and route.stops and bus.current_lat is not None and bus.current_lng is not None:
        closest_stop = min(
            route.stops,
            key=lambda s: haversine_km(bus.current_lat, bus.current_lng, s.latitude, s.longitude),
        )
        next_stop_name = closest_stop.stop_name
        current_stop_order = closest_stop.stop_order
        dist = haversine_km(bus.current_lat, bus.current_lng, closest_stop.latitude, closest_stop.longitude)
        eta_mins = compute_eta_minutes(dist, "bus", bus.speed_kmh)

    return PublicBusOut(
        id=bus.id,
        bus_number=bus.bus_number,
        route_id=bus.route_id,
        route_number=route.route_number if route else "N/A",
        route_name=route.route_name if route else "Unknown Route",
        current_lat=bus.current_lat,
        current_lng=bus.current_lng,
        speed_kmh=bus.speed_kmh,
        heading=bus.heading,
        occupancy_level=bus.occupancy_level,
        status=bus.status,
        delay_minutes=bus.delay_minutes,
        data_source=bus.data_source,
        is_simulated=bus.data_source == "SIMULATED_DEMO",
        is_stale=is_stale,
        staleness_seconds=staleness,
        last_updated=bus.last_updated,
        next_stop_name=next_stop_name,
        current_stop_order=current_stop_order,
        eta_next_stop_minutes=eta_mins,
    )


@router.get("", response_model=list[PublicBusOut])
def list_buses(db: Session = Depends(get_db)):
    """List all registered public buses with current location source and staleness info."""
    buses = db.query(PublicBus).options(joinedload(PublicBus.route).joinedload(PublicBusRoute.stops)).all()
    return [_serialize_bus(b, db) for b in buses]


@router.get("/routes", response_model=list[BusRouteOut])
def list_bus_routes(
    search: Optional[str] = Query(default=None, description="Search by source, destination, or route number"),
    db: Session = Depends(get_db),
):
    """Search public bus routes and their ordered stops."""
    routes = (
        db.query(PublicBusRoute)
        .options(joinedload(PublicBusRoute.stops))
        .filter(PublicBusRoute.is_active == True)  # noqa: E712
        .all()
    )
    if search:
        q = search.strip().lower()
        filtered = []
        for r in routes:
            stop_match = any(q in s.stop_name.lower() for s in r.stops)
            if (
                q in r.route_number.lower()
                or q in r.route_name.lower()
                or q in r.origin_name.lower()
                or q in r.destination_name.lower()
                or stop_match
            ):
                filtered.append(r)
        return filtered
    return routes


@router.get("/stops", response_model=list[BusStopOut])
def list_bus_stops(
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lng: Optional[float] = Query(default=None, ge=-180, le=180),
    radius_km: float = Query(default=15.0, ge=0.5, le=100.0),
    db: Session = Depends(get_db),
):
    """List all bus stops, or nearby bus stops sorted by distance if lat/lng provided."""
    stops = db.query(PublicBusStop).all()
    if lat is not None and lng is not None:
        with_dist = [
            (haversine_km(lat, lng, s.latitude, s.longitude), s)
            for s in stops
        ]
        with_dist = [pair for pair in with_dist if pair[0] <= radius_km]
        with_dist.sort(key=lambda x: x[0])
        return [pair[1] for pair in with_dist]
    return stops


@router.get("/live")
def get_live_buses(advance_demo: bool = True, db: Session = Depends(get_db)):
    """
    Fetch live bus coordinates from the configured adapter (Authorized Feed or SIMULATED_DEMO).
    When advance_demo=true and simulated mode is active, advances demo buses smoothly along routes.
    """
    sync_result = sync_bus_feed(db, force_simulate=False) if advance_demo else {
        "updated_buses": 0,
        "data_source": "CACHED",
        "is_simulated": True,
        "fallback_reason": None,
    }
    buses = db.query(PublicBus).options(joinedload(PublicBus.route).joinedload(PublicBusRoute.stops)).all()
    serialized = [_serialize_bus(b, db) for b in buses]
    return {
        "feed_status": sync_result,
        "buses": serialized,
    }


@router.get("/{bus_id}/location", response_model=PublicBusOut)
def get_single_bus_location(bus_id: int, db: Session = Depends(get_db)):
    """Get latest telemetry, source label, and staleness status for a single bus."""
    bus = (
        db.query(PublicBus)
        .options(joinedload(PublicBus.route).joinedload(PublicBusRoute.stops))
        .filter(PublicBus.id == bus_id)
        .first()
    )
    if not bus:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Public bus not found.")
    return _serialize_bus(bus, db)
