from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.schemas import (
    DemandPredictionOut,
    DemandPredictionRequest,
    RouteRecommendationQuery,
)
from app.services.ml_service import demand_forecaster, recommend_transport_options

router = APIRouter(prefix="/api/ai", tags=["AI & ML Services"])


@router.get("/model-status")
def get_ai_model_status():
    """Transparency endpoint detailing which components are trained ML vs rule-based heuristics."""
    return {
        "demand_prediction_model": {
            "type": "Scikit-learn RandomForestRegressor",
            "is_trained_ml": True,
            "evaluation_metrics": demand_forecaster.metrics,
            "feature_importance": demand_forecaster.feature_importance,
        },
        "smart_ride_matching_engine": {
            "type": "Configurable Weighted Geospatial Checkpoint Scorer",
            "is_trained_ml": False,
            "note": "Deterministic rule-based geospatial & directional checkpoint scoring normalized 0-100.",
        },
        "eta_estimator": {
            "type": "Road-Factor Haversine Velocity Model",
            "is_trained_ml": False,
            "note": "Mathematical travel-time model (1.28x road winding factor by vehicle type).",
        },
    }


@router.post("/predict-demand", response_model=DemandPredictionOut)
def predict_demand(payload: DemandPredictionRequest):
    """Predict hourly student ride demand using the trained RandomForestRegressor."""
    return demand_forecaster.predict(
        day_of_week=payload.day_of_week,
        hour_of_day=payload.hour_of_day,
        is_college_day=payload.is_college_day,
        bus_disruption_active=payload.bus_disruption_active,
        bus_frequency_minutes=payload.bus_frequency_minutes,
    )


@router.post("/recommend-routes")
def recommend_routes(payload: RouteRecommendationQuery, db: Session = Depends(get_db)):
    """Recommend & rank multi-modal options (Public Bus vs Verified Community Ride)."""
    return recommend_transport_options(
        db=db,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        drop_lat=payload.drop_lat,
        drop_lng=payload.drop_lng,
        preferred_time=payload.preferred_time,
    )
