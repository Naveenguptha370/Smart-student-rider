from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.entities import (
    AdminActivityLog,
    CommunityRoute,
    Notification,
    PublicBusRoute,
    RiderProfile,
    TransportDisruption,
    User,
    Vehicle,
)
from app.schemas.schemas import DisruptionCreateIn, DisruptionOut, DisruptionVerifyIn
from app.services.matching_engine import score_community_route

router = APIRouter(prefix="/api/disruptions", tags=["Transport Disruption Mode"])


@router.get("", response_model=list[DisruptionOut])
def list_disruptions(
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    """List transport disruptions with verification status and source labels."""
    query = db.query(TransportDisruption)
    if active_only:
        query = query.filter(
            TransportDisruption.is_active == True,  # noqa: E712
            TransportDisruption.verification_status == "verified",
        )
    return query.order_by(TransportDisruption.created_at.desc()).all()


@router.post("/report", response_model=DisruptionOut, status_code=status.HTTP_201_CREATED)
def report_disruption(
    payload: DisruptionCreateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Submit a transport shortage/delay report.
    Important: Unverified user reports remain 'pending' and inactive until reviewed
    by an administrator so false strikes/disruptions are never auto-declared.
    """
    is_admin = current_user.role == "admin"
    disruption = TransportDisruption(
        title=payload.title.strip(),
        affected_area=payload.affected_area.strip(),
        affected_route_id=payload.affected_route_id,
        disruption_type=payload.disruption_type,
        severity=payload.severity,
        source_label="ADMIN_VERIFIED" if is_admin else "USER_REPORTED_UNVERIFIED",
        verification_status="verified" if is_admin else "pending",
        reported_by_user_id=current_user.id,
        verified_by_admin_id=current_user.id if is_admin else None,
        description=payload.description.strip(),
        is_active=is_admin,
    )
    db.add(disruption)
    db.flush()

    if is_admin:
        students = db.query(User).filter(User.role == "student").all()
        for stu in students:
            db.add(
                Notification(
                    user_id=stu.id,
                    title=f"Smart Community Ride Mode: {disruption.affected_area}",
                    message=disruption.title,
                    category="disruption",
                    related_entity_id=disruption.id,
                )
            )
    else:
        admins = db.query(User).filter(User.role == "admin").all()
        for adm in admins:
            db.add(
                Notification(
                    user_id=adm.id,
                    title="Unverified Disruption Report Submitted",
                    message=f"{current_user.full_name} reported: {disruption.title}. Verification required.",
                    category="disruption_review",
                    related_entity_id=disruption.id,
                )
            )

    db.commit()
    db.refresh(disruption)
    return disruption


@router.put("/{disruption_id}/verify", response_model=DisruptionOut)
def verify_disruption(
    disruption_id: int,
    payload: DisruptionVerifyIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Admin verifies, activates, or resolves a reported transport disruption."""
    disruption = db.query(TransportDisruption).filter(TransportDisruption.id == disruption_id).first()
    if not disruption:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Disruption record not found.")

    disruption.verification_status = payload.verification_status
    disruption.is_active = payload.is_active if payload.verification_status == "verified" else False
    disruption.source_label = payload.source_label
    disruption.verified_by_admin_id = current_user.id

    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action=f"disruption_{payload.verification_status}",
            target_entity="TransportDisruption",
            target_id=disruption.id,
            details=f"Set active={disruption.is_active}, source={disruption.source_label}",
        )
    )

    if disruption.is_active:
        students = db.query(User).filter(User.role == "student").all()
        for stu in students:
            db.add(
                Notification(
                    user_id=stu.id,
                    title=f"Smart Community Ride Mode Active: {disruption.affected_area}",
                    message=f"{disruption.title}. Community rides have expanded matching priority.",
                    category="disruption",
                    related_entity_id=disruption.id,
                )
            )

    db.commit()
    db.refresh(disruption)
    return disruption


@router.get("/smart-mode-options")
def get_smart_community_ride_options(db: Session = Depends(get_db)):
    """
    Smart Community Ride Mode summary: lists verified active disruptions
    along with available community rider alternatives for affected corridors.
    """
    active_disruptions = (
        db.query(TransportDisruption)
        .filter(
            TransportDisruption.verification_status == "verified",
            TransportDisruption.is_active == True,  # noqa: E712
        )
        .all()
    )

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
        )
        .all()
    )

    alternatives = []
    for d in active_disruptions:
        route_matches = []
        if d.affected_route_id:
            bus_route = db.query(PublicBusRoute).filter(PublicBusRoute.id == d.affected_route_id).first()
            if bus_route and len(bus_route.stops) >= 2:
                first_stop = bus_route.stops[0]
                last_stop = bus_route.stops[-1]
                for cr in community_routes:
                    scored = score_community_route(
                        route=cr,
                        rider=cr.rider,
                        vehicle=cr.vehicle,
                        pickup_lat=first_stop.latitude,
                        pickup_lng=first_stop.longitude,
                        drop_lat=last_stop.latitude,
                        drop_lng=last_stop.longitude,
                        preferred_time=cr.departure_time,
                        disruption_mode=True,
                    )
                    if scored:
                        route_matches.append(scored)
        alternatives.append(
            {
                "disruption": DisruptionOut.model_validate(d),
                "alternative_rides": sorted(route_matches, key=lambda x: x["matching_score"], reverse=True),
            }
        )

    return {
        "smart_mode_active": len(active_disruptions) > 0,
        "active_disruptions_count": len(active_disruptions),
        "corridor_alternatives": alternatives,
    }
