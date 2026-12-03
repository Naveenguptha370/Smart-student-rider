from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import require_roles
from app.models.entities import (
    RiderProfile,
    User,
    Vehicle,
    VehicleDocument,
    VerificationRequest,
)
from app.schemas.schemas import (
    VehicleCreate,
    VehicleDocumentCreate,
    VehicleDocumentOut,
    VehicleOut,
    VehicleUpdate,
)

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])


def _validate_vehicle_capacity(vehicle_type: str, seating_capacity: int) -> None:
    """Enforce realistic passenger capacity limits by vehicle category."""
    if vehicle_type in ("bike", "scooter") and seating_capacity > 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Two-wheelers can have at most 2 seats (1 pillion passenger).",
        )


@router.post("", response_model=VehicleOut, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Register a vehicle (bike, car, scooter, or auto) for the logged-in rider."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    if not rider:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rider profile not found.")

    reg_norm = payload.registration_number.strip().upper()
    existing = db.query(Vehicle).filter(Vehicle.registration_number == reg_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A vehicle with this registration number is already registered.",
        )

    _validate_vehicle_capacity(payload.vehicle_type, payload.seating_capacity)

    vehicle = Vehicle(
        rider_id=rider.id,
        vehicle_type=payload.vehicle_type,
        make_model=payload.make_model.strip(),
        registration_number=reg_norm,
        color=payload.color.strip() if payload.color else None,
        seating_capacity=payload.seating_capacity,
        is_verified=False,
        is_active=True,
    )
    db.add(vehicle)
    db.flush()

    db.add(
        VerificationRequest(
            user_id=current_user.id,
            rider_profile_id=rider.id,
            vehicle_id=vehicle.id,
            request_type="vehicle_registration",
            status="pending",
        )
    )
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.get("", response_model=list[VehicleOut])
def list_my_vehicles(
    current_user: User = Depends(require_roles("rider", "admin")),
    db: Session = Depends(get_db),
):
    """List vehicles belonging to the logged-in rider (or all vehicles for admin)."""
    query = db.query(Vehicle).options(joinedload(Vehicle.documents))
    if current_user.role == "rider":
        rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
        if not rider:
            return []
        query = query.filter(Vehicle.rider_id == rider.id)
    return query.all()


@router.put("/{vehicle_id}", response_model=VehicleOut)
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Update details of a rider's own vehicle."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle or not rider or vehicle.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    if payload.make_model is not None:
        vehicle.make_model = payload.make_model.strip()
    if payload.color is not None:
        vehicle.color = payload.color.strip()
    if payload.seating_capacity is not None:
        _validate_vehicle_capacity(vehicle.vehicle_type, payload.seating_capacity)
        vehicle.seating_capacity = payload.seating_capacity
    if payload.is_active is not None:
        vehicle.is_active = payload.is_active

    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.post("/{vehicle_id}/documents", response_model=VehicleDocumentOut, status_code=status.HTTP_201_CREATED)
def submit_vehicle_document(
    vehicle_id: int,
    payload: VehicleDocumentCreate,
    current_user: User = Depends(require_roles("rider")),
    db: Session = Depends(get_db),
):
    """Submit vehicle document metadata (RC, Insurance, License, PUC) for admin verification."""
    rider = db.query(RiderProfile).filter(RiderProfile.user_id == current_user.id).first()
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle or not rider or vehicle.rider_id != rider.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found.")

    doc = VehicleDocument(
        vehicle_id=vehicle.id,
        document_type=payload.document_type,
        document_reference=payload.document_reference.strip(),
        verification_status="pending",
        notes=payload.notes,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc
