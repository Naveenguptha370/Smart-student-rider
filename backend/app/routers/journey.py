from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.journey_planner import plan_multimodal_journeys

router = APIRouter(prefix="/api/journey", tags=["Multi-Modal Journey Planner"])


class JourneyPlanRequest(BaseModel):
    origin_name: str = "Origin"
    origin_lat: float = Field(ge=-90, le=90)
    origin_lng: float = Field(ge=-180, le=180)
    dest_name: str = "Destination"
    dest_lat: float = Field(ge=-90, le=90)
    dest_lng: float = Field(ge=-180, le=180)
    travel_date: str = "2026-12-03"
    departure_time: str = "08:30"
    preferred_mode: str = "any"


@router.post("/plan")
def plan_journey(payload: JourneyPlanRequest, db: Session = Depends(get_db)):
    """
    Compare multi-modal journey options (Direct Public Bus, Transfer Bus,
    Verified Community Bike/Car Rides) with road-snapped segment geometries.
    """
    return plan_multimodal_journeys(
        db=db,
        origin_name=payload.origin_name,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        dest_name=payload.dest_name,
        dest_lat=payload.dest_lat,
        dest_lng=payload.dest_lng,
        departure_time=payload.departure_time,
        preferred_mode=payload.preferred_mode,
    )
