from datetime import datetime
import math
from typing import Optional

from app.core.config import get_settings
from app.models.entities import CommunityRoute, RiderProfile, Vehicle
from app.services.bus_feed import haversine_km
from app.services.routing_service import get_road_route


def _parse_time_to_minutes(time_str: str) -> Optional[int]:
    try:
        parts = time_str.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return None


def _point_to_segment_distance_km(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    """Approximate minimum distance in km from point P to line segment AB using local equirectangular projection."""
    lat_scale = 111.32
    lng_scale = 111.32 * math.cos(math.radians((ax + bx + px) / 3.0))

    px_km, py_km = px * lat_scale, py * lng_scale
    ax_km, ay_km = ax * lat_scale, ay * lng_scale
    bx_km, by_km = bx * lat_scale, by * lng_scale

    vx, vy = bx_km - ax_km, by_km - ay_km
    wx, wy = px_km - ax_km, py_km - ay_km
    seg_len_sq = vx * vx + vy * vy
    if seg_len_sq <= 1e-9:
        return math.hypot(px_km - ax_km, py_km - ay_km)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / seg_len_sq))
    proj_x = ax_km + t * vx
    proj_y = ay_km + t * vy
    return math.hypot(px_km - proj_x, py_km - proj_y)


def _route_polyline(route: CommunityRoute) -> list[tuple[float, float, str]]:
    pts: list[tuple[float, float, str]] = [
        (route.start_lat, route.start_lng, route.start_address)
    ]
    for cp in sorted(route.checkpoints, key=lambda c: c.checkpoint_order):
        pts.append((cp.latitude, cp.longitude, cp.checkpoint_name))
    pts.append((route.end_lat, route.end_lng, route.end_address))
    return pts


def _closest_segment_index_and_dist(
    lat: float, lng: float, pts: list[tuple[float, float, str]]
) -> tuple[int, float, str]:
    best_idx = 0
    best_dist = float("inf")
    best_name = pts[0][2]

    for i in range(len(pts) - 1):
        d = _point_to_segment_distance_km(
            lat, lng, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]
        )
        if d < best_dist:
            best_dist = d
            best_idx = i
            # Name whichever endpoint of segment is closer
            d_start = haversine_km(lat, lng, pts[i][0], pts[i][1])
            d_end = haversine_km(lat, lng, pts[i + 1][0], pts[i + 1][1])
            best_name = pts[i][2] if d_start <= d_end else pts[i + 1][2]

    return best_idx, best_dist, best_name


def compute_eta_minutes(distance_km: float, vehicle_type: str, speed_kmh: Optional[float] = None) -> int:
    """
    Mathematical ETA estimator adjusted for road winding factor (1.28x Haversine)
    and typical urban/semi-urban speeds by vehicle type.
    """
    road_km = max(0.3, distance_km * 1.28)
    default_speeds = {
        "bike": 32.0,
        "scooter": 28.0,
        "car": 26.0,
        "auto": 24.0,
        "bus": 22.0,
    }
    avg_speed = speed_kmh if (speed_kmh and speed_kmh > 5.0) else default_speeds.get(vehicle_type, 26.0)
    return max(2, int(round((road_km / avg_speed) * 60)))


def score_community_route(
    route: CommunityRoute,
    rider: RiderProfile,
    vehicle: Vehicle,
    pickup_lat: float,
    pickup_lng: float,
    drop_lat: float,
    drop_lng: float,
    preferred_time: str,
    disruption_mode: bool = False,
) -> Optional[dict]:
    """
    Configurable Geospatial & Checkpoint-Based Matching Engine (Rule-Based Weighted Scoring).
    Explicitly separated from trained ML models.
    Checks directional route overlap: student's pickup checkpoint must appear on or before
    student's drop-off checkpoint along the rider's route.
    """
    settings = get_settings()
    pts = _route_polyline(route)
    if len(pts) < 2:
        return None

    p_idx, pickup_dist_km, matched_cp_name = _closest_segment_index_and_dist(pickup_lat, pickup_lng, pts)
    d_idx, drop_dist_km, drop_cp_name = _closest_segment_index_and_dist(drop_lat, drop_lng, pts)

    # Ensure directionality: rider must reach pickup segment before or at drop segment
    if p_idx > d_idx:
        return None
    if p_idx == d_idx:
        # Check along the same segment that pickup is closer to segment start than drop
        seg_start = pts[p_idx]
        if haversine_km(seg_start[0], seg_start[1], pickup_lat, pickup_lng) > haversine_km(
            seg_start[0], seg_start[1], drop_lat, drop_lng
        ) + 0.4:
            return None

    # Allow wider pickup tolerance during verified Transport Disruption Mode
    max_corridor_km = 6.5 if disruption_mode else 4.5
    if pickup_dist_km > max_corridor_km or drop_dist_km > max_corridor_km:
        return None

    # Individual normalized component scores (0..100)
    pickup_score = max(0.0, 100.0 * (1.0 - pickup_dist_km / max_corridor_km))
    drop_score = max(0.0, 100.0 * (1.0 - drop_dist_km / max_corridor_km))

    # Route similarity considers both corridor closeness & overlap length
    student_trip_km = max(0.5, haversine_km(pickup_lat, pickup_lng, drop_lat, drop_lng))
    rider_trip_km = max(0.5, haversine_km(route.start_lat, route.start_lng, route.end_lat, route.end_lng))
    overlap_ratio = min(1.0, student_trip_km / rider_trip_km)
    corridor_alignment = (pickup_score + drop_score) / 2.0
    route_similarity_score = round(0.70 * corridor_alignment + 0.30 * (overlap_ratio * 100.0), 2)

    # Time compatibility (max 90 min difference window)
    req_mins = _parse_time_to_minutes(preferred_time)
    dep_mins = _parse_time_to_minutes(route.departure_time)
    if req_mins is not None and dep_mins is not None:
        diff_mins = abs(req_mins - dep_mins)
        time_score = max(0.0, 100.0 * (1.0 - min(diff_mins, 120) / 120.0))
    else:
        time_score = 75.0

    rating_score = min(100.0, max(0.0, (rider.average_rating / 5.0) * 100.0))

    # Weighted normalized total (0..100)
    w_sum = (
        settings.MATCH_WEIGHT_ROUTE_SIMILARITY
        + settings.MATCH_WEIGHT_PICKUP_PROXIMITY
        + settings.MATCH_WEIGHT_TIME_COMPATIBILITY
        + settings.MATCH_WEIGHT_DESTINATION_PROXIMITY
        + settings.MATCH_WEIGHT_RIDER_RATING
    ) or 1.0

    total_score = (
        route_similarity_score * settings.MATCH_WEIGHT_ROUTE_SIMILARITY
        + pickup_score * settings.MATCH_WEIGHT_PICKUP_PROXIMITY
        + time_score * settings.MATCH_WEIGHT_TIME_COMPATIBILITY
        + drop_score * settings.MATCH_WEIGHT_DESTINATION_PROXIMITY
        + rating_score * settings.MATCH_WEIGHT_RIDER_RATING
    ) / w_sum

    eta_minutes = compute_eta_minutes(student_trip_km, vehicle.vehicle_type)
    road_geom = get_road_route([(p[0], p[1]) for p in pts], profile="driving")

    return {
        "community_route_id": route.id,
        "rider_id": rider.id,
        "rider_name": rider.user.full_name if rider.user else "Verified Rider",
        "rider_verified": rider.verification_status == "approved",
        "rider_rating": round(rider.average_rating, 2),
        "vehicle_id": vehicle.id,
        "vehicle_type": vehicle.vehicle_type,
        "vehicle_model": vehicle.make_model,
        "registration_number": vehicle.registration_number,
        "available_seats": route.available_seats,
        "departure_time": route.departure_time,
        "route_title": route.title,
        "matched_checkpoint_name": matched_cp_name,
        "drop_checkpoint_name": drop_cp_name,
        "route_overlap_pct": round(overlap_ratio * 100.0, 1),
        "detour_km": round(pickup_dist_km + drop_dist_km, 2),
        "pickup_distance_km": round(pickup_dist_km, 2),
        "drop_distance_km": round(drop_dist_km, 2),
        "trip_distance_km": round(student_trip_km * 1.28, 2),
        "estimated_eta_minutes": eta_minutes,
        "is_paid": route.is_paid,
        "estimated_cost": float(route.estimated_cost),
        "matching_score": round(total_score, 1),
        "breakdown": {
            "route_similarity": round(route_similarity_score, 1),
            "pickup_proximity": round(pickup_score, 1),
            "time_compatibility": round(time_score, 1),
            "destination_proximity": round(drop_score, 1),
            "rider_rating_score": round(rating_score, 1),
            "scoring_method": "Configured Weighted Geospatial Rule Engine (Non-ML)",
        },
        "route_geometry": road_geom["coordinates"],
        "checkpoints_list": [p[2] for p in pts],
    }
