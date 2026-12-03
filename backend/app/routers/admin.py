from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import (
    AdminActivityLog,
    CommunityRide,
    Notification,
    PublicBusRoute,
    PublicBusStop,
    Report,
    RiderProfile,
    SOSIncident,
    TransportDisruption,
    User,
    Vehicle,
    VehicleDocument,
    VerificationRequest,
)
from app.schemas.schemas import (
    AdminActivityLogOut,
    AdminUserStatusIn,
    BusRouteCreate,
    BusRouteOut,
    BusStopCreate,
    BusStopOut,
    ReportOut,
    SOSIncidentOut,
    UserOut,
    VerificationDecisionIn,
)

router = APIRouter(prefix="/api/admin", tags=["Administrator"])


@router.get("/dashboard")
def get_admin_dashboard(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Aggregate platform analytics and operational metrics for the Admin Dashboard."""
    total_users = db.query(User).count()
    total_students = db.query(User).filter(User.role == "student").count()
    total_riders = db.query(User).filter(User.role == "rider").count()
    verified_riders = db.query(RiderProfile).filter(RiderProfile.verification_status == "approved").count()
    pending_verifications = db.query(VerificationRequest).filter(VerificationRequest.status == "pending").count()
    total_rides = db.query(CommunityRide).count()
    active_rides = db.query(CommunityRide).filter(
        CommunityRide.status.in_(["requested", "accepted", "otp_verified", "in_progress"])
    ).count()
    completed_rides = db.query(CommunityRide).filter(CommunityRide.status == "completed").count()
    open_reports = db.query(Report).filter(Report.status.in_(["open", "investigating"])).count()
    active_sos = db.query(SOSIncident).filter(SOSIncident.escalation_status == "active").count()
    active_disruptions = db.query(TransportDisruption).filter(
        TransportDisruption.is_active == True,  # noqa: E712
        TransportDisruption.verification_status == "verified",
    ).count()
    bus_routes_count = db.query(PublicBusRoute).count()

    return {
        "total_users": total_users,
        "total_students": total_students,
        "total_riders": total_riders,
        "verified_riders": verified_riders,
        "pending_verifications": pending_verifications,
        "total_rides": total_rides,
        "active_rides": active_rides,
        "completed_rides": completed_rides,
        "open_reports": open_reports,
        "active_sos": active_sos,
        "active_disruptions": active_disruptions,
        "bus_routes_count": bus_routes_count,
    }


@router.get("/users", response_model=list[UserOut])
def list_all_users(
    role: str | None = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.order_by(User.created_at.desc()).all()


@router.put("/users/{user_id}/status", response_model=UserOut)
def update_user_suspension(
    user_id: int,
    payload: AdminUserStatusIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot suspend your own admin account.")

    user.is_suspended = payload.is_suspended
    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action="suspend_user" if payload.is_suspended else "unsuspend_user",
            target_entity="User",
            target_id=user.id,
            details=payload.reason or f"is_suspended={payload.is_suspended}",
        )
    )
    db.commit()
    db.refresh(user)
    return user


@router.get("/verifications")
def list_verification_requests(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    reqs = db.query(VerificationRequest).order_by(VerificationRequest.created_at.desc()).all()
    results = []
    for r in reqs:
        u = db.query(User).filter(User.id == r.user_id).first()
        rp = db.query(RiderProfile).filter(RiderProfile.id == r.rider_profile_id).first() if r.rider_profile_id else None
        veh = (
            db.query(Vehicle).options(joinedload(Vehicle.documents)).filter(Vehicle.id == r.vehicle_id).first()
            if r.vehicle_id
            else None
        )
        results.append(
            {
                "id": r.id,
                "request_type": r.request_type,
                "status": r.status,
                "reviewer_notes": r.reviewer_notes,
                "created_at": r.created_at,
                "user": {
                    "id": u.id,
                    "full_name": u.full_name,
                    "email": u.email,
                    "phone": u.phone,
                } if u else None,
                "rider_profile": {
                    "id": rp.id,
                    "license_number": rp.license_number,
                    "id_document_type": rp.id_document_type,
                    "id_document_number": rp.id_document_number,
                    "verification_status": rp.verification_status,
                } if rp else None,
                "vehicle": {
                    "id": veh.id,
                    "vehicle_type": veh.vehicle_type,
                    "make_model": veh.make_model,
                    "registration_number": veh.registration_number,
                    "seating_capacity": veh.seating_capacity,
                    "is_verified": veh.is_verified,
                    "documents": [
                        {
                            "id": d.id,
                            "document_type": d.document_type,
                            "document_reference": d.document_reference,
                            "verification_status": d.verification_status,
                        }
                        for d in veh.documents
                    ],
                } if veh else None,
            }
        )
    return results


@router.put("/verifications/{verification_id}")
def decide_verification(
    verification_id: int,
    payload: VerificationDecisionIn,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """Approve or reject a rider identity & vehicle verification request."""
    req = db.query(VerificationRequest).filter(VerificationRequest.id == verification_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verification request not found.")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    req.status = payload.status
    req.reviewed_by = current_user.id
    req.reviewer_notes = payload.reviewer_notes
    req.reviewed_at = now

    approved = payload.status == "approved"
    user = db.query(User).filter(User.id == req.user_id).first()
    if user and approved:
        user.is_verified = True

    if req.rider_profile_id:
        rp = db.query(RiderProfile).filter(RiderProfile.id == req.rider_profile_id).first()
        if rp:
            rp.verification_status = payload.status
            if approved:
                rp.is_available = True

    if req.vehicle_id:
        veh = db.query(Vehicle).filter(Vehicle.id == req.vehicle_id).first()
        if veh:
            veh.is_verified = approved
            db.query(VehicleDocument).filter(VehicleDocument.vehicle_id == veh.id).update(
                {"verification_status": payload.status}
            )

    db.add(
        Notification(
            user_id=req.user_id,
            title=f"Verification {payload.status.title()}",
            message=payload.reviewer_notes or f"Your verification request has been {payload.status}.",
            category="verification",
            related_entity_id=req.id,
        )
    )
    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action=f"verification_{payload.status}",
            target_entity="VerificationRequest",
            target_id=req.id,
            details=payload.reviewer_notes or f"User #{req.user_id} verification {payload.status}",
        )
    )
    db.commit()
    return {"id": req.id, "status": req.status, "reviewed_at": req.reviewed_at}


@router.get("/rides")
def list_all_rides(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rides = (
        db.query(CommunityRide)
        .options(
            joinedload(CommunityRide.rider).joinedload(RiderProfile.user),
            joinedload(CommunityRide.student).joinedload(User) if False else joinedload(CommunityRide.student),
            joinedload(CommunityRide.vehicle),
        )
        .order_by(CommunityRide.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "status": r.status,
            "pickup_address": r.pickup_address,
            "drop_address": r.drop_address,
            "rider_name": r.rider.user.full_name if r.rider and r.rider.user else None,
            "student_name": r.student.user.full_name if r.student and r.student.user else None,
            "vehicle_registration": r.vehicle.registration_number if r.vehicle else None,
            "matching_score": r.matching_score,
            "estimated_cost": float(r.estimated_cost),
            "created_at": r.created_at,
        }
        for r in rides
    ]


@router.post("/buses/routes", response_model=BusRouteOut, status_code=status.HTTP_201_CREATED)
def admin_create_bus_route(
    payload: BusRouteCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    existing = db.query(PublicBusRoute).filter(PublicBusRoute.route_number == payload.route_number).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bus route number already exists.")
    route = PublicBusRoute(**payload.model_dump())
    db.add(route)
    db.flush()
    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action="create_bus_route",
            target_entity="PublicBusRoute",
            target_id=route.id,
            details=f"Added route {route.route_number}",
        )
    )
    db.commit()
    db.refresh(route)
    return route


@router.post("/buses/stops", response_model=BusStopOut, status_code=status.HTTP_201_CREATED)
def admin_create_bus_stop(
    payload: BusStopCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    route = db.query(PublicBusRoute).filter(PublicBusRoute.id == payload.route_id).first()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bus route not found.")
    stop = PublicBusStop(**payload.model_dump())
    db.add(stop)
    db.commit()
    db.refresh(stop)
    return stop


@router.get("/reports", response_model=list[ReportOut])
def admin_list_reports(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return db.query(Report).order_by(Report.created_at.desc()).all()


@router.put("/reports/{report_id}", response_model=ReportOut)
def admin_update_report(
    report_id: int,
    status_val: str,
    admin_notes: str | None = None,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    rep.status = status_val
    if admin_notes is not None:
        rep.admin_notes = admin_notes
    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action="update_report",
            target_entity="Report",
            target_id=rep.id,
            details=f"Status -> {status_val}",
        )
    )
    db.commit()
    db.refresh(rep)
    return rep


@router.get("/sos", response_model=list[SOSIncidentOut])
def admin_list_sos(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return db.query(SOSIncident).order_by(SOSIncident.created_at.desc()).all()


@router.put("/sos/{sos_id}", response_model=SOSIncidentOut)
def admin_resolve_sos(
    sos_id: int,
    escalation_status: str = "resolved",
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    inc = db.query(SOSIncident).filter(SOSIncident.id == sos_id).first()
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOS incident not found.")
    inc.escalation_status = escalation_status
    if escalation_status == "resolved":
        inc.resolved_by = current_user.id
        inc.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(
        AdminActivityLog(
            admin_user_id=current_user.id,
            action=f"sos_{escalation_status}",
            target_entity="SOSIncident",
            target_id=inc.id,
            details=f"Escalation status updated to {escalation_status}",
        )
    )
    db.commit()
    db.refresh(inc)
    return inc


@router.get("/logs", response_model=list[AdminActivityLogOut])
def admin_activity_logs(
    action: str | None = Query(default=None, description="Optional exact action filter"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    """List recent admin governance audit log entries with optional action filtering."""
    query = db.query(AdminActivityLog)
    if action:
        query = query.filter(AdminActivityLog.action == action.strip())
    return query.order_by(AdminActivityLog.created_at.desc()).limit(limit).all()
