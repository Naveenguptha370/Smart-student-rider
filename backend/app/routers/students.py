from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.entities import SavedCorridor, StudentProfile, User
from app.schemas.schemas import StudentProfileOut, StudentProfileUpdate

router = APIRouter(prefix="/api/students", tags=["Students"])


class SavedCorridorCreate(BaseModel):
    label: str = Field(min_length=2, max_length=100)
    origin_address: str = Field(min_length=2, max_length=255)
    origin_lat: float = Field(ge=-90, le=90)
    origin_lng: float = Field(ge=-180, le=180)
    destination_address: str = Field(min_length=2, max_length=255)
    destination_lat: float = Field(ge=-90, le=90)
    destination_lng: float = Field(ge=-180, le=180)
    preferred_mode: str = "any"
    preferred_time: str = "08:30"


class SavedCorridorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
    origin_address: str
    origin_lat: float
    origin_lng: float
    destination_address: str
    destination_lat: float
    destination_lng: float
    preferred_mode: str
    preferred_time: str


@router.get("/profile", response_model=StudentProfileOut)
def get_student_profile(
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    """Retrieve the logged-in student's profile and saved home/college locations."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.put("/profile", response_model=StudentProfileOut)
def update_student_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    """Update student profile, college details, home/destination coordinates, and consent."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.location_consent is not None:
        current_user.location_consent = payload.location_consent

    for field in (
        "college_name",
        "student_id_number",
        "department",
        "home_address",
        "home_lat",
        "home_lng",
        "destination_address",
        "destination_lat",
        "destination_lng",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(profile)
    return profile


@router.get("/corridors", response_model=list[SavedCorridorOut])
def list_saved_corridors(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List saved regular commute corridors for the current user."""
    return (
        db.query(SavedCorridor)
        .filter(SavedCorridor.user_id == current_user.id)
        .order_by(SavedCorridor.created_at.desc())
        .all()
    )


@router.post("/corridors", response_model=SavedCorridorOut, status_code=status.HTTP_201_CREATED)
def create_saved_corridor(
    payload: SavedCorridorCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save a regular commute corridor (e.g. Home -> College, Home -> Benz Circle)."""
    corridor = SavedCorridor(user_id=current_user.id, **payload.model_dump())
    db.add(corridor)
    db.commit()
    db.refresh(corridor)
    return corridor


@router.delete("/corridors/{corridor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_corridor(
    corridor_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    corridor = (
        db.query(SavedCorridor)
        .filter(SavedCorridor.id == corridor_id, SavedCorridor.user_id == current_user.id)
        .first()
    )
    if not corridor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corridor not found.")
    db.delete(corridor)
    db.commit()
