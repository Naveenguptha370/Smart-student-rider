from __future__ import annotations

import logging
from typing import Literal
import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# In-memory cache keyed by (profile, rounded coordinates) to respect OSRM rate limits
_ROUTE_GEOMETRY_CACHE: dict[str, dict] = {}


def _cache_key(waypoints: list[tuple[float, float]], profile: str) -> str:
    pts = ";".join(f"{round(lat, 5)},{round(lng, 5)}" for lat, lng in waypoints)
    return f"{profile}:{pts}"


def get_road_route(
    waypoints: list[tuple[float, float]],
    profile: Literal["driving", "foot"] = "driving",
) -> dict:
    """
    Fetch OpenStreetMap road-snapped geometry & road distance/duration from OSRM.
    Respects rate limits via caching and falls back cleanly when offline or unreachable.
    Note: Distinguishes 'driving' (road network) vs 'foot' (walking paths).
    """
    if len(waypoints) < 2:
        return {
            "coordinates": [[lat, lng] for lat, lng in waypoints],
            "distance_km": 0.0,
            "duration_minutes": 0,
            "geometry_source": "waypoints_only",
        }

    key = _cache_key(waypoints, profile)
    if key in _ROUTE_GEOMETRY_CACHE:
        return _ROUTE_GEOMETRY_CACHE[key]

    settings = get_settings()
    base_url = (settings.OSRM_BASE_URL or "https://router.project-osrm.org").rstrip("/")
    osrm_profile = "foot" if profile == "foot" else "driving"
    coord_str = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
    url = f"{base_url}/route/v1/{osrm_profile}/{coord_str}?overview=full&geometries=geojson"

    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(url, headers={"User-Agent": "CampusMoveAI-AcademicProject/1.0"})
            if resp.status_code == 200:
                data = resp.json()
                routes = data.get("routes") or []
                if routes:
                    coords_lon_lat = routes[0]["geometry"]["coordinates"]
                    lat_lng_pts = [[round(pt[1], 6), round(pt[0], 6)] for pt in coords_lon_lat]
                    dist_km = round(float(routes[0].get("distance", 0.0)) / 1000.0, 2)
                    dur_min = max(1, int(round(float(routes[0].get("duration", 0.0)) / 60.0)))
                    result = {
                        "coordinates": lat_lng_pts,
                        "distance_km": dist_km,
                        "duration_minutes": dur_min,
                        "geometry_source": f"OSRM_OSM_{osrm_profile.upper()}",
                    }
                    _ROUTE_GEOMETRY_CACHE[key] = result
                    return result
    except Exception as exc:
        logger.debug("OSRM routing unavailable (%s); using waypoint fallback.", exc)

    fallback = {
        "coordinates": [[round(lat, 6), round(lng, 6)] for lat, lng in waypoints],
        "distance_km": None,
        "duration_minutes": None,
        "geometry_source": "WAYPOINT_FALLBACK",
    }
    _ROUTE_GEOMETRY_CACHE[key] = fallback
    return fallback
