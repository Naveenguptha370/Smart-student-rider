from datetime import datetime, timedelta, timezone
from decimal import Decimal
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import generate_otp_code, get_current_user, hash_otp, require_roles
from app.models.entities import (
    CommunityRide,
    CommunityRoute,
    CommunityRouteCheckpoint,
    Notification,
    Payment,
    RideOTP,
    RidePassenger,
    RideRequest,
    RiderProfile,
    StudentProfile,
    User,
    Vehicle,
)
from app.schemas.schemas import (
    CommunityRideOut,
    CommunityRideRequestCreate,
    CommunityRouteCreate,
    CommunityRouteOut,
    PaymentOut,
    RideActionNote,
    RideMatchQuery,
    RideMatchResult,
)
from app.services.bus_feed import haversine_km
from app.services.matching_engine import compute_eta_minutes, score_community_route

router = APIRouter(prefix="/api/rides", tags=["Community Rides"])


def _serialize_ride(ride: CommunityRide, current_user: User, db: Session) -> CommunityRideOut:
    rider = ride.rider or db.query(RiderProfile).filter(RiderProfile.id == ride.rider_id).first()
    student = ride.student or db.query(StudentProfile).filter(StudentProfile.id == ride.student_id).first()
    vehicle = ride.vehicle or db.query(Vehicle).filter(Vehicle.id == ride.vehicle_id).first()

    rider_user = rider.user if rider else None
    student_user = student.user if student else None

    # Security: Reveal OTP ONLY to the owning student when ride is accepted and not yet verified
    student_otp: str | None = None
    otp_verified = False
    if ride.otp_record:
        otp_verified = ride.otp_record.is_verified
        if (
            student_user
            and current_user.id == student_user.id
            and ride.status in ("accepted", "otp_verified")
            and not ride.otp_record.is_verified
        ):
            student_otp = ride.otp_record.otp_code_encrypted

    return CommunityRideOut(
        id=ride.id,
        community_route_id=ride.community_route_id,
        rider_id=ride.rider_id,
        student_id=ride.student_id,
        vehicle_id=ride.vehicle_id,
        rider_name=rider_user.full_name if rider_user else None,
        rider_phone=rider_user.phone if rider_user and ride.status in ("accepted", "otp_verified", "in_progress") else None,
        rider_verified=(rider.verification_status == "approved") if rider else False,
        rider_rating=rider.average_rating if rider else None,
        student_name=student_user.full_name if student_user else None,
        vehicle_type=vehicle.vehicle_type if vehicle else None,
        vehicle_model=vehicle.make_model if vehicle else None,
        vehicle_registration=vehicle.registration_number if vehicle else None,
        pickup_address=ride.pickup_address,
        pickup_lat=ride.pickup_lat,
        pickup_lng=ride.pickup_lng,
        drop_address=ride.drop_address,
        drop_lat=ride.drop_lat,
        drop_lng=ride.drop_lng,
        matched_checkpoint_name=ride.matched_checkpoint_name,
        matching_score=ride.matching_score,
        estimated_distance_km=ride.estimated_distance_km,
        estimated_eta_minutes=ride.estimated_eta_minutes,
        estimated_cost=float(ride.estimated_cost),
        is_paid=ride.is_paid,
        status=ride.status,
        rider_current_lat=ride.rider_current_lat,
        rider_current_lng=ride.rider_current_lng,
        location_last_updated=ride.location_last_updated,
        cancellation_reason=ride.cancellation_reason,
        student_otp=student_otp,
        otp_verified=otp_verified,
        started_at=ride.started_at,
        completed_at=ride.completed_at,
        created_at=ride.created_at,
    )


# ---------------------------------------------------------------------------
# Rider Route Publishing & Management
# ---------------------------------------------------------------------------

@router.post("/routes", response_model=CommunityRouteOut, status_code=status.HTTP_201_CREATED)
def create_community_route(
    payload: CommunityRouteCreate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Publish a regular community route with intermediate checkpoints."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    if not rider:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rider profile not found.")
    if rider.verification_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your rider account must be verified by an admin before publishing routes.",
        )

    vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id, Vehicle.rider_id == rider.id).first()
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found for this rider.")
    if not vehicle.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Vehicle is inactive.")

    max_passenger_seats = max(1, vehicle.seating_capacity - 1)
    if payload.available_seats > max_passenger_seats:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Available passenger seats cannot exceed {max_passenger_seats} for this vehicle.",
        )

    if payload.is_paid and not payload.legal_notice_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must acknowledge transport permit & legal compliance terms before enabling demo fares.",
        )

    route = CommunityRoute(
        rider_id=rider.id,
        vehicle_id=vehicle.id,
        title=payload.title.strip(),
        start_address=payload.start_address.strip(),
        start_lat=payload.start_lat,
        start_lng=payload.start_lng,
        end_address=payload.end_address.strip(),
        end_lat=payload.end_lat,
        end_lng=payload.end_lng,
        regular_days=payload.regular_days,
        departure_time=payload.departure_time,
        available_seats=payload.available_seats,
        is_paid=payload.is_paid,
        estimated_cost=Decimal(str(payload.estimated_cost if payload.is_paid else 0.0)),
        legal_notice_accepted=payload.legal_notice_accepted,
        is_active=True,
    )
    db.add(route)
    db.flush()

    for cp in payload.checkpoints:
        db.add(
            CommunityRouteCheckpoint(
                community_route_id=route.id,
                checkpoint_name=cp.checkpoint_name.strip(),
                latitude=cp.latitude,
                longitude=cp.longitude,
                checkpoint_order=cp.checkpoint_order,
                estimated_offset_minutes=cp.estimated_offset_minutes,
            )
        )

    rider.is_available = True
    db.commit()
    db.refresh(route)
    return route


@router.get("/routes/my", response_model=list[CommunityRouteOut])
def get_my_community_routes(
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """List community routes published by the logged-in rider."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    if not rider:
        return []
    return (
        db.query(CommunityRoute)
        .options(joinedload(CommunityRoute.checkpoints))
        .filter(CommunityRoute.rider_id == rider.id)
        .all()
    )


@router.patch("/routes/{route_id}/toggle", response_model=CommunityRouteOut)
def toggle_community_route(
    route_id: int,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Enable or disable a rider's published community route."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    route = db.query(CommunityRoute).filter(CommunityRoute.id == route_id).first()
    if not route or not rider or route.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Community route not found.")
    route.is_active = not route.is_active
    db.commit()
    db.refresh(route)
    return route


@router.get("/available", response_model=list[CommunityRouteOut])
def list_available_community_routes(
    vehicle_type: str = "any",
    db: Session = Depends(get_db),
):
    """List active community routes offered by verified riders."""
    query = (
        db.query(CommunityRoute)
        .options(joinedload(CommunityRoute.checkpoints))
        .join(RiderProfile, CommunityRoute.rider_id == RiderProfile.id)
        .join(Vehicle, CommunityRoute.vehicle_id == Vehicle.id)
        .filter(
            CommunityRoute.is_active == True,  # noqa: E712
            CommunityRoute.available_seats > 0,
            RiderProfile.verification_status == "approved",
            RiderProfile.is_available == True,  # noqa: E712
            Vehicle.is_active == True,  # noqa: E712
        )
    )
    if vehicle_type != "any":
        query = query.filter(Vehicle.vehicle_type == vehicle_type)
    return query.all()


# ---------------------------------------------------------------------------
# Smart Checkpoint-Based Matching & Ride Requests
# ---------------------------------------------------------------------------

@router.post("/matches", response_model=list[RideMatchResult])
@router.get("/matches", response_model=list[RideMatchResult])
def find_matching_rides(
    pickup_lat: float,
    pickup_lng: float,
    drop_lat: float,
    drop_lng: float,
    preferred_time: str = "08:30",
    vehicle_preference: str = "any",
    disruption_mode: bool = False,
    db: Session = Depends(get_db),
):
    """
    Match a student's pickup and drop-off points against verified riders'
    routes and intermediate checkpoints using configurable geospatial scoring.
    """
    routes = (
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

    matches: list[RideMatchResult] = []
    for route in routes:
        if vehicle_preference != "any" and route.vehicle.vehicle_type != vehicle_preference:
            continue
        scored = score_community_route(
            route=route,
            rider=route.rider,
            vehicle=route.vehicle,
            pickup_lat=pickup_lat,
            pickup_lng=pickup_lng,
            drop_lat=drop_lat,
            drop_lng=drop_lng,
            preferred_time=preferred_time,
            disruption_mode=disruption_mode,
        )
        if scored:
            matches.append(RideMatchResult(**scored))

    matches.sort(key=lambda m: m.matching_score, reverse=True)
    return matches


@router.post("/request", response_model=CommunityRideOut, status_code=status.HTTP_201_CREATED)
def request_community_ride(
    payload: CommunityRideRequestCreate,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    """Student requests a ride along a matched verified rider's route."""
    student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")

    route = (
        db.query(CommunityRoute)
        .options(
            joinedload(CommunityRoute.checkpoints),
            joinedload(CommunityRoute.rider).joinedload(RiderProfile.user),
            joinedload(CommunityRoute.vehicle),
        )
        .filter(CommunityRoute.id == payload.community_route_id)
        .first()
    )
    if not route or not route.is_active or route.available_seats < 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Selected route is no longer available.")
    if route.rider.verification_status != "approved":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Rider is not verified.")

    scored = score_community_route(
        route=route,
        rider=route.rider,
        vehicle=route.vehicle,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        preferred_time=payload.preferred_time,
        disruption_mode=payload.is_disruption_mode,
    )

    dist_km = haversine_km(payload.pickup_lat, payload.pickup_lng, payload.drop_lat, payload.drop_lng) * 1.28
    eta_mins = compute_eta_minutes(dist_km / 1.28, route.vehicle.vehicle_type)

    ride_req = RideRequest(
        student_id=student.id,
        pickup_address=payload.pickup_address.strip(),
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_address=payload.drop_address.strip(),
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        preferred_time=payload.preferred_time,
        vehicle_preference=payload.vehicle_preference,
        status="requested",
        is_disruption_mode=payload.is_disruption_mode,
    )
    db.add(ride_req)
    db.flush()

    ride = CommunityRide(
        ride_request_id=ride_req.id,
        community_route_id=route.id,
        rider_id=route.rider.id,
        student_id=student.id,
        vehicle_id=route.vehicle.id,
        pickup_address=payload.pickup_address.strip(),
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_address=payload.drop_address.strip(),
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        matched_checkpoint_name=scored["matched_checkpoint_name"] if scored else route.start_address,
        matching_score=scored["matching_score"] if scored else 60.0,
        estimated_distance_km=round(dist_km, 2),
        estimated_eta_minutes=eta_mins,
        estimated_cost=route.estimated_cost if route.is_paid else Decimal("0.00"),
        is_paid=route.is_paid,
        status="requested",
    )
    db.add(ride)
    db.flush()

    db.add(RidePassenger(ride_id=ride.id, student_id=student.id, seats_booked=1, status="requested"))
    db.add(
        Notification(
            user_id=route.rider.user_id,
            title="New Ride Request",
            message=f"{current_user.full_name} requested pickup at {payload.pickup_address} -> {payload.drop_address}.",
            category="ride_request",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)


@router.get("/my", response_model=list[CommunityRideOut])
def list_my_rides(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List rides associated with the logged-in student or rider (or all for admin)."""
    query = db.query(CommunityRide).options(
        joinedload(CommunityRide.rider).joinedload(RiderProfile.user),
        joinedload(CommunityRide.student).joinedload(StudentProfile.user),
        joinedload(CommunityRide.vehicle),
        joinedload(CommunityRide.otp_record),
    )
    if current_user.role == "student":
        student = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
        if not student:
            return []
        query = query.filter(CommunityRide.student_id == student.id)
    elif current_user.role == "rider":
        rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
        if not rider:
            return []
        query = query.filter(CommunityRide.rider_id == rider.id)

    rides = query.order_by(CommunityRide.created_at.desc()).all()
    return [_serialize_ride(r, current_user, db) for r in rides]


@router.get("/payments/my", response_model=list[PaymentOut])
def list_my_demo_payments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List demonstration payment records for the current user."""
    query = db.query(Payment)
    if current_user.role != "admin":
        query = query.filter(
            (Payment.payer_user_id == current_user.id) | (Payment.payee_user_id == current_user.id)
        )
    return query.order_by(Payment.created_at.desc()).all()


@router.get("/{ride_id}", response_model=CommunityRideOut)
def get_ride_details(
    ride_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get full details for a ride (authorized to student, rider, or admin)."""
    ride = (
        db.query(CommunityRide)
        .options(
            joinedload(CommunityRide.rider).joinedload(RiderProfile.user),
            joinedload(CommunityRide.student).joinedload(StudentProfile.user),
            joinedload(CommunityRide.vehicle),
            joinedload(CommunityRide.otp_record),
        )
        .filter(CommunityRide.id == ride_id)
        .first()
    )
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")

    if current_user.role != "admin":
        is_owner = (
            (ride.student and ride.student.user_id == current_user.id)
            or (ride.rider and ride.rider.user_id == current_user.id)
        )
        if not is_owner:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this ride.")

    return _serialize_ride(ride, current_user, db)


# ---------------------------------------------------------------------------
# Ride Lifecycle: Accept, Reject, Start, Complete, Cancel
# ---------------------------------------------------------------------------

@router.post("/{ride_id}/accept", response_model=CommunityRideOut)
def accept_ride(
    ride_id: int,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Rider accepts a pending ride request and generates a unique 6-digit Ride OTP."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = (
        db.query(CommunityRide)
        .options(joinedload(CommunityRide.student), joinedload(CommunityRide.otp_record))
        .filter(CommunityRide.id == ride_id)
        .first()
    )
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride request not found.")
    if ride.status != "requested":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot accept ride in status '{ride.status}'.")

    if ride.community_route_id:
        route = db.query(CommunityRoute).filter(CommunityRoute.id == ride.community_route_id).first()
        if route and route.available_seats > 0:
            route.available_seats -= 1

    ride.status = "accepted"
    if rider.current_lat is not None and rider.current_lng is not None:
        ride.rider_current_lat = rider.current_lat
        ride.rider_current_lng = rider.current_lng
        ride.location_last_updated = datetime.now(timezone.utc).replace(tzinfo=None)

    otp_code = generate_otp_code()
    expires = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=3)
    if ride.otp_record:
        ride.otp_record.otp_hash = hash_otp(otp_code)
        ride.otp_record.otp_code_encrypted = otp_code
        ride.otp_record.failed_attempts = 0
        ride.otp_record.is_locked = False
        ride.otp_record.is_verified = False
        ride.otp_record.expires_at = expires
    else:
        db.add(
            RideOTP(
                ride_id=ride.id,
                otp_hash=hash_otp(otp_code),
                otp_code_encrypted=otp_code,
                expires_at=expires,
            )
        )

    db.add(
        Notification(
            user_id=ride.student.user_id,
            title="Ride Accepted!",
            message=f"{current_user.full_name} accepted your ride. Share your Ride OTP with the rider at pickup.",
            category="ride_accepted",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)


@router.post("/{ride_id}/reject", response_model=CommunityRideOut)
def reject_ride(
    ride_id: int,
    payload: RideActionNote | None = None,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Rider declines a requested ride."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = db.query(CommunityRide).options(joinedload(CommunityRide.student)).filter(CommunityRide.id == ride_id).first()
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")
    if ride.status != "requested":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only pending requests can be rejected.")

    ride.status = "rejected"
    ride.cancellation_reason = payload.reason if payload and payload.reason else "Declined by rider"
    db.add(
        Notification(
            user_id=ride.student.user_id,
            title="Ride Request Declined",
            message="The rider declined your request. Please check other matching community rides.",
            category="ride_rejected",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)


@router.post("/{ride_id}/start", response_model=CommunityRideOut)
def start_ride(
    ride_id: int,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Start an OTP-verified ride."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = (
        db.query(CommunityRide)
        .options(joinedload(CommunityRide.student), joinedload(CommunityRide.otp_record))
        .filter(CommunityRide.id == ride_id)
        .first()
    )
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")
    if ride.status != "otp_verified" or not ride.otp_record or not ride.otp_record.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ride OTP must be verified before starting the ride.",
        )

    ride.status = "in_progress"
    ride.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(
        Notification(
            user_id=ride.student.user_id,
            title="Ride Started",
            message="Your community ride is now in progress. Live tracking is active.",
            category="ride_started",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)


@router.post("/{ride_id}/complete", response_model=CommunityRideOut)
def complete_ride(
    ride_id: int,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Complete an in-progress ride, restore seat capacity, stop live tracking, and log demo payment."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = db.query(CommunityRide).options(joinedload(CommunityRide.student)).filter(CommunityRide.id == ride_id).first()
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")
    if ride.status not in ("in_progress", "otp_verified"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only an active ride can be completed.")

    ride.status = "completed"
    ride.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

    if ride.community_route_id:
        route = db.query(CommunityRoute).filter(CommunityRoute.id == ride.community_route_id).first()
        if route:
            route.available_seats += 1

    rider.total_completed_rides += 1
    amount = Decimal(str(ride.estimated_cost if ride.is_paid else "0.00"))
    commission = (amount * Decimal("0.05")).quantize(Decimal("0.01")) if ride.is_paid else Decimal("0.00")
    if ride.is_paid:
        rider.simulated_earnings = Decimal(str(rider.simulated_earnings)) + (amount - commission)

    db.add(
        Payment(
            ride_id=ride.id,
            payer_user_id=ride.student.user_id,
            payee_user_id=current_user.id,
            amount=amount,
            platform_commission=commission,
            payment_mode="simulated_demo" if ride.is_paid else "free",
            payment_status="completed_demo",
            is_demo_transaction=True,
            transaction_ref=f"DEMO-TXN-{ride.id}-{secrets.token_hex(4).upper()}",
            legal_note="DEMO SIMULATION ONLY - Academic prototype transaction; no real money processed. Paid private rides require applicable state transport permits.",
        )
    )
    db.add(
        Notification(
            user_id=ride.student.user_id,
            title="Ride Completed",
            message="Your ride has ended. Live GPS sharing stopped. Please rate your rider!",
            category="ride_completed",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)


@router.post("/{ride_id}/cancel", response_model=CommunityRideOut)
def cancel_ride(
    ride_id: int,
    payload: RideActionNote | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancel a ride by the participating student or rider and restore seat availability."""
    ride = (
        db.query(CommunityRide)
        .options(joinedload(CommunityRide.rider), joinedload(CommunityRide.student))
        .filter(CommunityRide.id == ride_id)
        .first()
    )
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")

    is_student = ride.student and ride.student.user_id == current_user.id
    is_rider = ride.rider and ride.rider.user_id == current_user.id
    if not (is_student or is_rider or current_user.role == "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to cancel this ride.")

    if ride.status in ("completed", "cancelled", "rejected"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Ride is already {ride.status}.")

    was_accepted = ride.status in ("accepted", "otp_verified", "in_progress")
    ride.status = "cancelled"
    ride.cancellation_reason = (payload.reason if payload and payload.reason else f"Cancelled by {current_user.role}")

    if was_accepted and ride.community_route_id:
        route = db.query(CommunityRoute).filter(CommunityRoute.id == ride.community_route_id).first()
        if route:
            route.available_seats += 1

    other_user_id = ride.rider.user_id if is_student else ride.student.user_id
    db.add(
        Notification(
            user_id=other_user_id,
            title="Ride Cancelled",
            message=f"Ride #{ride.id} was cancelled ({ride.cancellation_reason}).",
            category="ride_cancelled",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, current_user, db)
