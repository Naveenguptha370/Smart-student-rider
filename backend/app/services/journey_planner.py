from __future__ import annotations

import json
from typing import Any, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    CommunityRoute,
    PublicBus,
    PublicBusRoute,
    RiderProfile,
    TransportDisruption,
    Vehicle,
)
from app.services.bus_feed import haversine_km
from app.services.matching_engine import compute_eta_minutes, score_community_route
from app.services.routing_service import get_road_route


def _walk_segment(
    from_name: str,
    from_lat: float,
    from_lng: float,
    to_name: str,
    to_lat: float,
    to_lng: float,
) -> Optional[dict[str, Any]]:
    dist_km = round(haversine_km(from_lat, from_lng, to_lat, to_lng) * 1.18, 2)
    if dist_km < 0.08:
        return None
    walk_mins = max(1, int(round((dist_km / 4.8) * 60)))
    geom = get_road_route([(from_lat, from_lng), (to_lat, to_lng)], profile="foot")
    return {
        "mode": "walk",
        "label": f"Walk to {to_name}",
        "from_name": from_name,
        "to_name": to_name,
        "distance_km": geom["distance_km"] or dist_km,
        "duration_minutes": geom["duration_minutes"] or walk_mins,
        "stops_count": 0,
        "data_quality": "Estimated walking path",
        "geometry": geom["coordinates"],
    }


def _bus_segment_geometry(route: PublicBusRoute, board_stop, alight_stop) -> list[list[float]]:
    """
    Slice the pre-computed OSRM road-snapped polyline from route.polyline_json
    between board_stop and alight_stop for zero-latency multi-modal rendering.
    """
    if route.polyline_json:
        try:
            pts = json.loads(route.polyline_json)
            if len(pts) >= 2:
                b_idx = min(
                    range(len(pts)),
                    key=lambda i: haversine_km(board_stop.latitude, board_stop.longitude, pts[i][0], pts[i][1]),
                )
                a_idx = min(
                    range(len(pts)),
                    key=lambda i: haversine_km(alight_stop.latitude, alight_stop.longitude, pts[i][0], pts[i][1]),
                )
                if b_idx < a_idx:
                    return pts[b_idx : a_idx + 1]
        except Exception:
            pass

    sub_stops = [
        s
        for s in sorted(route.stops, key=lambda x: x.stop_order)
        if board_stop.stop_order <= s.stop_order <= alight_stop.stop_order
    ]
    return [[s.latitude, s.longitude] for s in sub_stops] or [
        [board_stop.latitude, board_stop.longitude],
        [alight_stop.latitude, alight_stop.longitude],
    ]


def plan_multimodal_journeys(
    db: Session,
    origin_name: str,
    origin_lat: float,
    origin_lng: float,
    dest_name: str,
    dest_lat: float,
    dest_lng: float,
    departure_time: str = "08:30",
    preferred_mode: str = "any",
) -> dict[str, Any]:
    """
    Plan multiple categorized journey alternatives between origin and destination:
    - Direct Public Bus options
    - 1-Transfer Public Bus options (Public Bus -> Walk -> Public Bus)
    - Verified Community Bike/Car Ride options (checkpoint-matched)
    - Multi-modal hybrid combos (Public Bus + Community Ride)
    """
    active_disruptions = (
        db.query(TransportDisruption)
        .filter(
            TransportDisruption.verification_status == "verified",
            TransportDisruption.is_active == True,  # noqa: E712
        )
        .all()
    )
    disrupted_route_ids = {d.affected_route_id for d in active_disruptions if d.affected_route_id}

    bus_routes = (
        db.query(PublicBusRoute)
        .options(joinedload(PublicBusRoute.stops), joinedload(PublicBusRoute.buses))
        .filter(PublicBusRoute.is_active == True)  # noqa: E712
        .all()
    )

    options: list[dict[str, Any]] = []

    # 1. Direct Public Bus Options
    if preferred_mode in ("any", "bus"):
        for route in bus_routes:
            stops = sorted(route.stops or [], key=lambda s: s.stop_order)
            if len(stops) < 2:
                continue
            board = min(stops, key=lambda s: haversine_km(origin_lat, origin_lng, s.latitude, s.longitude))
            alight = min(stops, key=lambda s: haversine_km(dest_lat, dest_lng, s.latitude, s.longitude))
            walk_in_km = haversine_km(origin_lat, origin_lng, board.latitude, board.longitude)
            walk_out_km = haversine_km(dest_lat, dest_lng, alight.latitude, alight.longitude)

            if board.stop_order < alight.stop_order and walk_in_km <= 4.5 and walk_out_km <= 4.5:
                sub_stops = [s for s in stops if board.stop_order <= s.stop_order <= alight.stop_order]
                bus_trip_km = round(
                    sum(
                        haversine_km(sub_stops[i].latitude, sub_stops[i].longitude, sub_stops[i + 1].latitude, sub_stops[i + 1].longitude)
                        for i in range(len(sub_stops) - 1)
                    ),
                    2,
                )
                bus_duration = max(
                    4,
                    (alight.scheduled_offset_minutes - board.scheduled_offset_minutes)
                    or compute_eta_minutes(bus_trip_km, "bus"),
                )
                wait_est = int(route.frequency_minutes / 2)
                is_disrupted = route.id in disrupted_route_ids
                delay_penalty = 12 if is_disrupted else 0

                segments = []
                w1 = _walk_segment(origin_name, origin_lat, origin_lng, board.stop_name, board.latitude, board.longitude)
                if w1:
                    segments.append(w1)
                segments.append(
                    {
                        "mode": "public_bus",
                        "label": f"Bus {route.route_number}: {board.stop_name} → {alight.stop_name}",
                        "route_id": route.id,
                        "route_number": route.route_number,
                        "from_name": board.stop_name,
                        "to_name": alight.stop_name,
                        "distance_km": round(bus_trip_km * 1.2, 2),
                        "duration_minutes": bus_duration + wait_est + delay_penalty,
                        "stops_count": len(sub_stops),
                        "stops": [
                            {"id": s.id, "stop_name": s.stop_name, "stop_order": s.stop_order, "lat": s.latitude, "lng": s.longitude}
                            for s in sub_stops
                        ],
                        "data_quality": "SIMULATED_DEMO schedule/GPS" if any(b.data_source == "SIMULATED_DEMO" for b in route.buses) else "Authorized Feed",
                        "geometry": _bus_segment_geometry(route, board, alight),
                    }
                )
                w2 = _walk_segment(alight.stop_name, alight.latitude, alight.longitude, dest_name, dest_lat, dest_lng)
                if w2:
                    segments.append(w2)

                total_walk_km = round((w1["distance_km"] if w1 else 0.0) + (w2["distance_km"] if w2 else 0.0), 2)
                total_mins = sum(seg["duration_minutes"] for seg in segments)
                est_fare = round(max(10.0, min(40.0, bus_trip_km * 1.5)), 0)

                options.append(
                    {
                        "id": f"bus-{route.id}",
                        "primary_mode": "public_bus",
                        "title": f"Bus {route.route_number} ({board.stop_name} → {alight.stop_name})",
                        "subtitle": route.route_name,
                        "total_duration_minutes": total_mins,
                        "total_distance_km": round(sum(seg["distance_km"] for seg in segments), 2),
                        "walking_distance_km": total_walk_km,
                        "stops_count": len(sub_stops),
                        "transfers": 0,
                        "estimated_fare": est_fare,
                        "fare_label": f"₹{est_fare:.0f} est. bus fare (Reference)",
                        "disruption_warning": is_disrupted,
                        "is_simulated": True,
                        "route_id": route.id,
                        "segments": segments,
                    }
                )

    # 2. 1-Transfer Public Bus Options (Bus A -> Walk -> Bus B)
    if preferred_mode in ("any", "bus"):
        for r1 in bus_routes:
            s1_list = sorted(r1.stops or [], key=lambda s: s.stop_order)
            if len(s1_list) < 2:
                continue
            b1 = min(s1_list, key=lambda s: haversine_km(origin_lat, origin_lng, s.latitude, s.longitude))
            if haversine_km(origin_lat, origin_lng, b1.latitude, b1.longitude) > 3.5:
                continue
            for r2 in bus_routes:
                if r2.id == r1.id:
                    continue
                s2_list = sorted(r2.stops or [], key=lambda s: s.stop_order)
                if len(s2_list) < 2:
                    continue
                a2 = min(s2_list, key=lambda s: haversine_km(dest_lat, dest_lng, s.latitude, s.longitude))
                if haversine_km(dest_lat, dest_lng, a2.latitude, a2.longitude) > 3.5:
                    continue

                # Find best interchange stop pair where r1 stops after b1 and r2 stops before a2
                best_pair = None
                best_xfer_dist = 0.9
                for st1 in s1_list:
                    if st1.stop_order <= b1.stop_order:
                        continue
                    for st2 in s2_list:
                        if st2.stop_order >= a2.stop_order:
                            continue
                        d = haversine_km(st1.latitude, st1.longitude, st2.latitude, st2.longitude)
                        if d < best_xfer_dist:
                            best_xfer_dist = d
                            best_pair = (st1, st2)

                if best_pair:
                    st1, st2 = best_pair
                    # Skip 1-transfer if a direct bus already covers both stops on same route
                    if any(opt.get("route_id") == r1.id or opt.get("route_id") == r2.id for opt in options):
                        continue
                    segs = []
                    w1 = _walk_segment(origin_name, origin_lat, origin_lng, b1.stop_name, b1.latitude, b1.longitude)
                    if w1:
                        segs.append(w1)
                    d1 = max(2.0, round(haversine_km(b1.latitude, b1.longitude, st1.latitude, st1.longitude) * 1.2, 2))
                    dur1 = max(5, (st1.scheduled_offset_minutes - b1.scheduled_offset_minutes) or compute_eta_minutes(d1, "bus"))
                    segs.append(
                        {
                            "mode": "public_bus",
                            "label": f"Bus {r1.route_number}: {b1.stop_name} → {st1.stop_name}",
                            "route_id": r1.id,
                            "route_number": r1.route_number,
                            "from_name": b1.stop_name,
                            "to_name": st1.stop_name,
                            "distance_km": d1,
                            "duration_minutes": dur1 + int(r1.frequency_minutes / 2),
                            "stops_count": st1.stop_order - b1.stop_order + 1,
                            "data_quality": "SIMULATED_DEMO schedule",
                            "geometry": _bus_segment_geometry(r1, b1, st1),
                        }
                    )
                    wx = _walk_segment(st1.stop_name, st1.latitude, st1.longitude, st2.stop_name, st2.latitude, st2.longitude)
                    if wx:
                        segs.append(wx)
                    d2 = max(2.0, round(haversine_km(st2.latitude, st2.longitude, a2.latitude, a2.longitude) * 1.2, 2))
                    dur2 = max(5, (a2.scheduled_offset_minutes - st2.scheduled_offset_minutes) or compute_eta_minutes(d2, "bus"))
                    segs.append(
                        {
                            "mode": "public_bus",
                            "label": f"Bus {r2.route_number}: {st2.stop_name} → {a2.stop_name}",
                            "route_id": r2.id,
                            "route_number": r2.route_number,
                            "from_name": st2.stop_name,
                            "to_name": a2.stop_name,
                            "distance_km": d2,
                            "duration_minutes": dur2 + int(r2.frequency_minutes / 2),
                            "stops_count": a2.stop_order - st2.stop_order + 1,
                            "data_quality": "SIMULATED_DEMO schedule",
                            "geometry": _bus_segment_geometry(r2, st2, a2),
                        }
                    )
                    w2 = _walk_segment(a2.stop_name, a2.latitude, a2.longitude, dest_name, dest_lat, dest_lng)
                    if w2:
                        segs.append(w2)

                    total_walk = round(sum(s["distance_km"] for s in segs if s["mode"] == "walk"), 2)
                    options.append(
                        {
                            "id": f"xfer-{r1.id}-{r2.id}",
                            "primary_mode": "multimodal_bus",
                            "title": f"Bus {r1.route_number} + Bus {r2.route_number} (Transfer at {st1.stop_name})",
                            "subtitle": "2-leg Public Bus Connection",
                            "total_duration_minutes": sum(s["duration_minutes"] for s in segs),
                            "total_distance_km": round(sum(s["distance_km"] for s in segs), 2),
                            "walking_distance_km": total_walk,
                            "stops_count": sum(s["stops_count"] for s in segs),
                            "transfers": 1,
                            "estimated_fare": 25.0,
                            "fare_label": "₹25 est. combined fare (Reference)",
                            "disruption_warning": (r1.id in disrupted_route_ids) or (r2.id in disrupted_route_ids),
                            "is_simulated": True,
                            "segments": segs,
                        }
                    )
                    break

    # 3. Verified Community Rides (Bike / Car)
    community_routes = (
        db.query(CommunityRoute)
        .options(
            joinedload(CommunityRoute.checkpoints),
            joinedload(CommunityRoute.rider).joinedload(RiderProfile.user),
            joinedload(CommunityRoute.vehicle),
        )
        .join(RiderProfile, CommunityRoute.rider_id == RiderProfile.id)
        .join(Vehicle, CommunityRoute.vehicle_id == Vehicle.id)
        .filter(
            CommunityRoute.is_active == True,  # noqa: E712
            CommunityRoute.available_seats > 0,
            RiderProfile.verification_status == "approved",
            RiderProfile.is_available == True,  # noqa: E712
            Vehicle.is_active == True,  # noqa: E712
        )
        .all()
    )

    if preferred_mode in ("any", "bike", "car", "community"):
        for cr in community_routes:
            if preferred_mode in ("bike", "car") and cr.vehicle.vehicle_type != preferred_mode:
                continue
            scored = score_community_route(
                route=cr,
                rider=cr.rider,
                vehicle=cr.vehicle,
                pickup_lat=origin_lat,
                pickup_lng=origin_lng,
                drop_lat=dest_lat,
                drop_lng=dest_lng,
                preferred_time=departure_time,
                disruption_mode=bool(active_disruptions),
            )
            if not scored:
                continue

            road = get_road_route([(origin_lat, origin_lng), (dest_lat, dest_lng)], profile="driving")
            ride_dist = road["distance_km"] or scored["trip_distance_km"]
            ride_dur = road["duration_minutes"] or scored["estimated_eta_minutes"]
            cost_val = float(scored["estimated_cost"]) if scored["is_paid"] else 0.0

            options.append(
                {
                    "id": f"ride-{cr.id}",
                    "primary_mode": f"community_{cr.vehicle.vehicle_type}",
                    "title": f"{cr.vehicle.vehicle_type.title()} with {scored['rider_name']}",
                    "subtitle": f"Checkpoint pickup: {scored['matched_checkpoint_name']} • Match {scored['matching_score']}%",
                    "total_duration_minutes": ride_dur,
                    "total_distance_km": ride_dist,
                    "walking_distance_km": round(scored["pickup_distance_km"] + scored["drop_distance_km"], 2),
                    "stops_count": len(cr.checkpoints) + 2,
                    "transfers": 0,
                    "estimated_fare": cost_val,
                    "fare_label": "FREE Community Ride" if not scored["is_paid"] else f"₹{cost_val:.0f} (Demo Share)",
                    "disruption_warning": False,
                    "is_simulated": False,
                    "community_route_id": cr.id,
                    "match_data": scored,
                    "segments": [
                        {
                            "mode": f"community_{cr.vehicle.vehicle_type}",
                            "label": f"{cr.vehicle.make_model} ({cr.vehicle.registration_number})",
                            "from_name": scored["matched_checkpoint_name"],
                            "to_name": dest_name,
                            "distance_km": ride_dist,
                            "duration_minutes": ride_dur,
                            "stops_count": len(cr.checkpoints) + 2,
                            "data_quality": "Verified Rider Route",
                            "geometry": road["coordinates"],
                        }
                    ],
                }
            )

    # Categorize top alternatives cleanly (FASTEST, LOWEST FARE, FEWEST TRANSFERS)
    if options:
        fastest = min(options, key=lambda o: o["total_duration_minutes"])
        fastest.setdefault("badges", []).append("OPTION A — FASTEST")

        cheapest = min(options, key=lambda o: (o["estimated_fare"], o["total_duration_minutes"]))
        if "OPTION A — FASTEST" not in cheapest.get("badges", []):
            cheapest.setdefault("badges", []).append("OPTION B — LOWEST FARE")
        else:
            cheapest["badges"].append("LOWEST FARE")

        fewest_xfer = min(options, key=lambda o: (o["transfers"], o["walking_distance_km"], o["total_duration_minutes"]))
        if not fewest_xfer.get("badges"):
            fewest_xfer.setdefault("badges", []).append("OPTION C — FEWEST TRANSFERS")

    options.sort(key=lambda o: (o["disruption_warning"], o["total_duration_minutes"]))

    return {
        "origin": {"name": origin_name, "lat": origin_lat, "lng": origin_lng},
        "destination": {"name": dest_name, "lat": dest_lat, "lng": dest_lng},
        "departure_time": departure_time,
        "disruption_mode_active": bool(active_disruptions),
        "active_disruptions": [
            {
                "id": d.id,
                "title": d.title,
                "affected_area": d.affected_area,
                "source_label": d.source_label,
                "updated_at": d.updated_at.isoformat() if d.updated_at else None,
            }
            for d in active_disruptions
        ],
        "options_count": len(options),
        "options": options,
        "dataset_note": "Public bus stops and schedules represent clearly labelled SIMULATED_DEMO corridors. Road geometries use OpenStreetMap/OSRM when reachable.",
    }
