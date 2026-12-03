from __future__ import annotations

from collections import OrderedDict
import logging
import time
from typing import Literal
import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Bounded LRU + TTL cache keyed by (profile, rounded coordinates) to respect OSRM rate limits
_MAX_CACHE_ENTRIES = 512
_CACHE_TTL_SECONDS = 1800
_ROUTE_GEOMETRY_CACHE: OrderedDict[str, tuple[float, dict]] = OrderedDict()


def clear_route_cache() -> None:
    """Clear the in-memory OSRM route geometry cache."""
    _ROUTE_GEOMETRY_CACHE.clear()


def _get_cached_route(key: str) -> dict | None:
    entry = _ROUTE_GEOMETRY_CACHE.get(key)
    if entry is None:
        return None
    stored_at, value = entry
    if (time.monotonic() - stored_at) > _CACHE_TTL_SECONDS:
        del _ROUTE_GEOMETRY_CACHE[key]
        return None
    _ROUTE_GEOMETRY_CACHE.move_to_end(key)
    return value


def _set_cached_route(key: str, value: dict) -> None:
    _ROUTE_GEOMETRY_CACHE[key] = (time.monotonic(), value)
    _ROUTE_GEOMETRY_CACHE.move_to_end(key)
    while len(_ROUTE_GEOMETRY_CACHE) > _MAX_CACHE_ENTRIES:
        _ROUTE_GEOMETRY_CACHE.popitem(last=False)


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
    cached = _get_cached_route(key)
    if cached is not None:
        return cached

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
                    _set_cached_route(key, result)
                    return result
    except Exception as exc:
        logger.debug("OSRM routing unavailable (%s); using waypoint fallback.", exc)

    fallback = {
        "coordinates": [[round(lat, 6), round(lng, 6)] for lat, lng in waypoints],
        "distance_km": None,
        "duration_minutes": None,
        "geometry_source": "WAYPOINT_FALLBACK",
    }
    _set_cached_route(key, fallback)
    return fallback
