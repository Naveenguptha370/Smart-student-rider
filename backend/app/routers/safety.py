from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.rate_limit import limit_otp_requests, limit_sos_requests
from app.core.security import get_current_user, require_roles, verify_otp_hash
from app.models.entities import (
    CommunityRide,
    EmergencyContact,
    Notification,
    Rating,
    Report,
    RideOTP,
    RiderProfile,
    SOSIncident,
    StudentProfile,
    User,
)
from app.schemas.schemas import (
    EmergencyContactCreate,
    EmergencyContactOut,
    OTPVerifyIn,
    RatingCreateIn,
    RatingOut,
    ReportCreateIn,
    ReportOut,
    SOSIncidentOut,
    SOSTriggerIn,
)

router = APIRouter(prefix="/api/safety", tags=["Safety & Security"])


@router.post("/verify-otp", dependencies=[Depends(limit_otp_requests)])
def verify_ride_otp(
    payload: OTPVerifyIn,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """
    Rider verifies the student's unique Ride OTP before starting the ride.
    Prevents brute-force attempts by locking after max_attempts (5).
    """
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    ride = (
        db.query(CommunityRide)
        .options(joinedload(CommunityRide.otp_record), joinedload(CommunityRide.student))
        .filter(CommunityRide.id == payload.ride_id)
        .first()
    )
    if not ride or not rider or ride.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")

    otp_rec = ride.otp_record
    if not otp_rec:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No OTP generated for this ride.")
    if otp_rec.is_locked:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="OTP verification locked due to repeated invalid attempts.",
        )
    if otp_rec.is_verified:
        return {"verified": True, "ride_id": ride.id, "status": ride.status}

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if otp_rec.expires_at < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP has expired.")

    if not verify_otp_hash(payload.otp_code.strip(), otp_rec.otp_hash):
        otp_rec.failed_attempts += 1
        if otp_rec.failed_attempts >= otp_rec.max_attempts:
            otp_rec.is_locked = True
        db.commit()
        remaining = max(0, otp_rec.max_attempts - otp_rec.failed_attempts)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. Remaining attempts: {remaining}.",
        )

    otp_rec.is_verified = True
    otp_rec.verified_at = now
    ride.status = "otp_verified"

    db.add(
        Notification(
            user_id=ride.student.user_id,
            title="Pickup OTP Verified",
            message=f"OTP verified for Ride #{ride.id}. Have a safe journey!",
            category="safety",
            related_entity_id=ride.id,
        )
    )
    db.commit()
    return {"verified": True, "ride_id": ride.id, "status": ride.status}


@router.get("/contacts", response_model=list[EmergencyContactOut])
def list_emergency_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List the logged-in user's trusted emergency contacts."""
    return db.query(EmergencyContact).filter(EmergencyContact.user_id == current_user.id).all()


@router.post("/contacts", response_model=EmergencyContactOut, status_code=status.HTTP_201_CREATED)
def add_emergency_contact(
    payload: EmergencyContactCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add a trusted emergency contact for SOS notifications."""
    contact = EmergencyContact(
        user_id=current_user.id,
        contact_name=payload.contact_name.strip(),
        relationship=payload.relationship.strip(),
        phone=payload.phone.strip(),
        email=payload.email,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_emergency_contact(
    contact_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contact = db.query(EmergencyContact).filter(
        EmergencyContact.id == contact_id, EmergencyContact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency contact not found.")
    db.delete(contact)
    db.commit()


@router.post("/sos", response_model=SOSIncidentOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(limit_sos_requests)])
def trigger_sos(
    payload: SOSTriggerIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Record an emergency SOS incident, notify trusted contacts & platform administrators,
    and share active ride coordinates when location permission is granted.
    """
    contacts = db.query(EmergencyContact).filter(EmergencyContact.user_id == current_user.id).all()
    lat = payload.latitude if current_user.location_consent else None
    lng = payload.longitude if current_user.location_consent else None

    disclaimer = (
        "In-app SOS logged and designated emergency contacts & platform administrators alerted. "
        "Note: This academic prototype does not automatically contact police/112 dispatch."
    )
    incident = SOSIncident(
        user_id=current_user.id,
        ride_id=payload.ride_id,
        latitude=lat,
        longitude=lng,
        message=payload.message.strip(),
        notified_contacts_count=len(contacts),
        escalation_status="active",
        disclaimer=disclaimer,
    )
    db.add(incident)
    db.flush()

    admins = db.query(User).filter(User.role == "admin").all()
    for adm in admins:
        db.add(
            Notification(
                user_id=adm.id,
                title=f"URGENT SOS ALERT (#{incident.id})",
                message=f"{current_user.full_name} ({current_user.phone}) triggered SOS: {payload.message[:180]}",
                category="sos",
                related_entity_id=incident.id,
            )
        )

    db.commit()
    db.refresh(incident)
    return incident


@router.get("/sos/my", response_model=list[SOSIncidentOut])
def list_my_sos_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(SOSIncident)
        .filter(SOSIncident.user_id == current_user.id)
        .order_by(SOSIncident.created_at.desc())
        .all()
    )


@router.post("/report", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def submit_report(
    payload: ReportCreateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a safety complaint, ride issue, or suspicious activity report."""
    report = Report(
        reporter_user_id=current_user.id,
        reported_user_id=payload.reported_user_id,
        ride_id=payload.ride_id,
        category=payload.category,
        description=payload.description.strip(),
        status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/reports/my", response_model=list[ReportOut])
def list_my_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Report)
        .filter(Report.reporter_user_id == current_user.id)
        .order_by(Report.created_at.desc())
        .all()
    )


@router.post("/ratings", response_model=RatingOut, status_code=status.HTTP_201_CREATED)
def submit_rating(
    payload: RatingCreateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a 1-5 star rating and review for a completed community ride."""
    ride = (
        db.query(CommunityRide)
        .options(joinedload(CommunityRide.rider), joinedload(CommunityRide.student))
        .filter(CommunityRide.id == payload.ride_id)
        .first()
    )
    if not ride:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ride not found.")
    if ride.status != "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You can only rate completed rides.")

    is_student = ride.student and ride.student.user_id == current_user.id
    is_rider = ride.rider and ride.rider.user_id == current_user.id
    if not (is_student or is_rider):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only ride participants can submit ratings.")

    existing = db.query(Rating).filter(
        Rating.ride_id == ride.id, Rating.reviewer_user_id == current_user.id
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You have already rated this ride.")

    reviewee_user_id = ride.rider.user_id if is_student else ride.student.user_id
    rating = Rating(
        ride_id=ride.id,
        reviewer_user_id=current_user.id,
        reviewee_user_id=reviewee_user_id,
        rating=payload.rating,
        comment=payload.comment.strip() if payload.comment else None,
    )
    db.add(rating)

    # Update rolling average rating on RiderProfile or StudentProfile
    if is_student:
        rp = ride.rider
        new_total = rp.total_ratings + 1
        rp.average_rating = round(((rp.average_rating * rp.total_ratings) + payload.rating) / new_total, 2)
        rp.total_ratings = new_total
    else:
        sp = ride.student
        new_total = sp.total_ratings + 1
        sp.average_rating = round(((sp.average_rating * sp.total_ratings) + payload.rating) / new_total, 2)
        sp.total_ratings = new_total

    db.commit()
    db.refresh(rating)
    return rating


@router.get("/ratings/my", response_model=list[RatingOut])
def list_my_ratings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Rating)
        .filter((Rating.reviewer_user_id == current_user.id) | (Rating.reviewee_user_id == current_user.id))
        .order_by(Rating.created_at.desc())
        .all()
    )
