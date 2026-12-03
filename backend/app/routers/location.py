from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import SessionLocal, get_db
from app.core.security import decode_access_token, get_current_user, require_roles
from app.models.entities import CommunityRide, RideLocationHistory, RiderProfile, StudentProfile, User
from app.schemas.schemas import LocationUpdateIn
from app.services.matching_engine import compute_eta_minutes
from app.services.bus_feed import haversine_km
from app.services.ws_manager import ws_manager

router = APIRouter(tags=["Live GPS Tracking"])


def _authorize_ride_viewer(ride: CommunityRide, user: User) -> bool:
    if user.role == "admin":
        return True
    if ride.student and ride.student.user_id == user.id:
        return True
    if ride.rider and ride.rider.user_id == user.id:
        return True
    return False


@router.post("/api/location/update")
async def update_ride_location(
    payload: LocationUpdateIn,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """
    Rider publishes periodic GPS coordinates during an active ride.
    Respects user location_consent and stops accepting updates once ride finishes.
    """
    if not current_user.location_consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Location sharing requires user location consent in profile settings.",
        )

    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = db.query(CommunityRide).filter(CommunityRide.id == payload.ride_id).first()
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found for this rider.")

    if ride.status not in ("accepted", "otp_verified", "in_progress"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Location sharing is disabled when ride status is '{ride.status}'.",
        )

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    ride.rider_current_lat = payload.latitude
    ride.rider_current_lng = payload.longitude
    ride.location_last_updated = now
    rider.current_lat = payload.latitude
    rider.current_lng = payload.longitude

    db.add(
        RideLocationHistory(
            ride_id=ride.id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            speed_kmh=payload.speed_kmh,
            recorded_at=now,
        )
    )
    db.commit()

    target_lat = ride.pickup_lat if ride.status in ("accepted", "otp_verified") else ride.drop_lat
    target_lng = ride.pickup_lng if ride.status in ("accepted", "otp_verified") else ride.drop_lng
    rem_km = haversine_km(payload.latitude, payload.longitude, target_lat, target_lng)
    eta_mins = compute_eta_minutes(rem_km, ride.vehicle.vehicle_type if ride.vehicle else "car", payload.speed_kmh)

    event = {
        "ride_id": ride.id,
        "status": ride.status,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "speed_kmh": payload.speed_kmh,
        "remaining_km": round(rem_km, 2),
        "eta_minutes": eta_mins,
        "last_updated": now.isoformat(),
    }
    await ws_manager.broadcast_ride_update(ride.id, event)
    return event


@router.get("/api/location/{ride_id}")
def get_ride_location(
    ride_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve latest GPS location & breadcrumb history for an authorized ride participant."""
    ride = (
        db.query(CommunityRide)
        .options(
            joinedload(CommunityRide.rider),
            joinedload(CommunityRide.student),
            joinedload(CommunityRide.vehicle),
        )
        .filter(CommunityRide.id == ride_id)
        .first()
    )
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")
    if not _authorize_ride_viewer(ride, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized access to ride location data.",
        )

    history = (
        db.query(RideLocationHistory)
        .filter(RideLocationHistory.ride_id == ride.id)
        .order_by(RideLocationHistory.recorded_at.desc())
        .limit(30)
        .all()
    )

    eta_mins = ride.estimated_eta_minutes
    rem_km = ride.estimated_distance_km
    if ride.rider_current_lat is not None and ride.rider_current_lng is not None:
        target_lat = ride.pickup_lat if ride.status in ("accepted", "otp_verified") else ride.drop_lat
        target_lng = ride.pickup_lng if ride.status in ("accepted", "otp_verified") else ride.drop_lng
        rem_km = round(haversine_km(ride.rider_current_lat, ride.rider_current_lng, target_lat, target_lng), 2)
        eta_mins = compute_eta_minutes(rem_km, ride.vehicle.vehicle_type if ride.vehicle else "car")

    return {
        "ride_id": ride.id,
        "status": ride.status,
        "sharing_active": ride.status in ("accepted", "otp_verified", "in_progress"),
        "rider_current_lat": ride.rider_current_lat,
        "rider_current_lng": ride.rider_current_lng,
        "last_updated": ride.location_last_updated,
        "remaining_km": rem_km,
        "eta_minutes": eta_mins,
        "breadcrumbs": [
            {"lat": h.latitude, "lng": h.longitude, "recorded_at": h.recorded_at}
            for h in reversed(history)
        ],
    }


@router.websocket("/ws/rides/{ride_id}")
async def ride_tracking_ws(
    websocket: WebSocket,
    ride_id: int,
    token: str = Query(...),
):
    """Authenticated WebSocket channel for real-time community ride GPS updates."""
    db = SessionLocal()
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        user = db.query(User).filter(User.id == user_id).first()
        ride = (
            db.query(CommunityRide)
            .options(joinedload(CommunityRide.rider), joinedload(CommunityRide.student))
            .filter(CommunityRide.id == ride_id)
            .first()
        )
        if not user or not ride or not _authorize_ride_viewer(ride, user):
            await websocket.close(code=4403)
            return
    except Exception:
        await websocket.close(code=4401)
        return
    finally:
        db.close()

    await ws_manager.connect_ride(ride_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_ride(ride_id, websocket)


@router.websocket("/ws/buses")
async def bus_tracking_ws(websocket: WebSocket):
    """WebSocket channel for live public bus telemetry broadcasts."""
    await ws_manager.connect_buses(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect_buses(websocket)
