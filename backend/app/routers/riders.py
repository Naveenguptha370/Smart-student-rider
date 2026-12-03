from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.entities import RiderProfile, User, VerificationRequest, Vehicle
from app.schemas.schemas import (
    RiderAvailabilityUpdate,
    RiderProfileOut,
    RiderProfileUpdate,
)

router = APIRouter(prefix="/api/riders", tags=["Community Riders"])


@router.get("", response_model=list[RiderProfileOut])
def list_verified_riders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List verified community riders currently available or registered."""
    query = (
        db.query(RiderProfile)
        .options(joinedload(RiderProfile.user), joinedload(RiderProfile.vehicles).joinedload(Vehicle.documents))
    )
    if current_user.role != "admin":
        query = query.filter(RiderProfile.verification_status == "approved")
    return query.all()


@router.get("/profile", response_model=RiderProfileOut)
def get_rider_profile(
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Retrieve the logged-in rider's profile, verification status, and vehicles."""
    profile = (
        db.query(RiderProfile)
        .options(joinedload(RiderProfile.user), joinedload(RiderProfile.vehicles).joinedload(Vehicle.documents))
        .filter(RiderProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = RiderProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.put("/profile", response_model=RiderProfileOut)
def update_rider_profile(
    payload: RiderProfileUpdate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Update rider identity details and license info."""
    profile = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    if not profile:
        profile = RiderProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.location_consent is not None:
        current_user.location_consent = payload.location_consent

    identity_updated = False
    for field in ("license_number", "id_document_type", "id_document_number"):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)
            identity_updated = True

    if identity_updated and profile.verification_status == "rejected":
        profile.verification_status = "pending"
        db.add(
            VerificationRequest(
                user_id=current_user.id,
                rider_profile_id=profile.id,
                request_type="rider_identity_resubmit",
                status="pending",
            )
        )

    db.commit()
    return get_rider_profile(current_user=current_user, db=db)


@router.post("/availability", response_model=RiderProfileOut)
def update_rider_availability(
    payload: RiderAvailabilityUpdate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Toggle rider availability for community rides."""
    profile = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rider profile not found.")

    if payload.is_available and profile.verification_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Rider must be verified by an administrator before going online.",
        )

    profile.is_available = payload.is_available
    if payload.current_lat is not None and payload.current_lng is not None:
        profile.current_lat = payload.current_lat
        profile.current_lng = payload.current_lng

    db.commit()
    return get_rider_profile(current_user=current_user, db=db)
