from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ============================================================================
# Auth & User Schemas
# ============================================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str = Field(min_length=8, max_length=25)
    role: Literal["student", "rider"]
    location_consent: bool = False
    # Optional student fields
    college_name: Optional[str] = None
    student_id_number: Optional[str] = None
    department: Optional[str] = None
    # Optional rider fields
    license_number: Optional[str] = None
    id_document_type: Optional[str] = None
    id_document_number: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    phone: str
    role: str
    is_active: bool
    is_suspended: bool
    is_verified: bool
    location_consent: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AccountDeactivateRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    reason: Optional[str] = Field(default=None, max_length=300)


# ============================================================================
# Student & Rider Profile Schemas
# ============================================================================

class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location_consent: Optional[bool] = None
    college_name: Optional[str] = None
    student_id_number: Optional[str] = None
    department: Optional[str] = None
    home_address: Optional[str] = None
    home_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    home_lng: Optional[float] = Field(default=None, ge=-180, le=180)
    destination_address: Optional[str] = None
    destination_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    destination_lng: Optional[float] = Field(default=None, ge=-180, le=180)


class StudentProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    college_name: Optional[str] = None
    student_id_number: Optional[str] = None
    department: Optional[str] = None
    home_address: Optional[str] = None
    home_lat: Optional[float] = None
    home_lng: Optional[float] = None
    destination_address: Optional[str] = None
    destination_lat: Optional[float] = None
    destination_lng: Optional[float] = None
    average_rating: float
    total_ratings: int
    user: Optional[UserOut] = None


class RiderProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location_consent: Optional[bool] = None
    license_number: Optional[str] = None
    id_document_type: Optional[str] = None
    id_document_number: Optional[str] = None


class RiderAvailabilityUpdate(BaseModel):
    is_available: bool
    current_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    current_lng: Optional[float] = Field(default=None, ge=-180, le=180)


class VehicleDocumentCreate(BaseModel):
    document_type: Literal["rc", "insurance", "license", "puc", "id_proof"]
    document_reference: str = Field(min_length=3, max_length=200)
    notes: Optional[str] = Field(default=None, max_length=500)


class VehicleDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: int
    document_type: str
    document_reference: str
    file_path: Optional[str] = None
    verification_status: str
    notes: Optional[str] = None
    created_at: datetime


class VehicleCreate(BaseModel):
    vehicle_type: Literal["bike", "car", "scooter", "auto"]
    make_model: str = Field(min_length=2, max_length=120)
    registration_number: str = Field(min_length=4, max_length=40)
    color: Optional[str] = Field(default=None, max_length=40)
    seating_capacity: int = Field(ge=1, le=8)


class VehicleUpdate(BaseModel):
    make_model: Optional[str] = None
    color: Optional[str] = None
    seating_capacity: Optional[int] = Field(default=None, ge=1, le=8)
    is_active: Optional[bool] = None


class VehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rider_id: int
    vehicle_type: str
    make_model: str
    registration_number: str
    color: Optional[str] = None
    seating_capacity: int
    is_verified: bool
    is_active: bool
    created_at: datetime
    documents: list[VehicleDocumentOut] = []


class RiderProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    license_number: Optional[str] = None
    id_document_type: Optional[str] = None
    id_document_number: Optional[str] = None
    verification_status: str
    is_available: bool
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None
    average_rating: float
    total_ratings: int
    total_completed_rides: int
    simulated_earnings: float
    user: Optional[UserOut] = None
    vehicles: list[VehicleOut] = []


# ============================================================================
# Public Transport Schemas
# ============================================================================

class BusStopCreate(BaseModel):
    route_id: int
    stop_name: str = Field(min_length=2, max_length=150)
    stop_code: str = Field(min_length=2, max_length=40)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    stop_order: int = Field(ge=1)
    scheduled_offset_minutes: int = Field(ge=0)


class BusStopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    route_id: int
    stop_name: str
    stop_code: str
    latitude: float
    longitude: float
    stop_order: int
    scheduled_offset_minutes: int


class BusRouteCreate(BaseModel):
    route_number: str = Field(min_length=1, max_length=30)
    route_name: str = Field(min_length=3, max_length=200)
    origin_name: str = Field(min_length=2, max_length=150)
    destination_name: str = Field(min_length=2, max_length=150)
    operator_name: str = "APSRTC (Demo Corridor)"
    schedule_summary: str = Field(min_length=3, max_length=255)
    frequency_minutes: int = Field(default=20, ge=5, le=180)
    estimated_duration_minutes: int = Field(default=45, ge=5, le=300)


class BusRouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    route_number: str
    route_name: str
    origin_name: str
    destination_name: str
    operator_name: str
    schedule_summary: str
    frequency_minutes: int
    estimated_duration_minutes: int
    polyline_json: Optional[str] = None
    is_active: bool
    stops: list[BusStopOut] = []


class PublicBusOut(BaseModel):
    id: int
    bus_number: str
    route_id: int
    route_number: str
    route_name: str
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None
    speed_kmh: float
    heading: float
    occupancy_level: str
    status: str
    delay_minutes: int
    data_source: str
    is_simulated: bool
    is_stale: bool
    staleness_seconds: Optional[int] = None
    last_updated: Optional[datetime] = None
    next_stop_name: Optional[str] = None
    current_stop_order: Optional[int] = None
    eta_next_stop_minutes: Optional[int] = None


# ============================================================================
# Community Routes & Ride-Sharing Schemas
# ============================================================================

class CheckpointIn(BaseModel):
    checkpoint_name: str = Field(min_length=2, max_length=150)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    checkpoint_order: int = Field(ge=1)
    estimated_offset_minutes: int = Field(default=0, ge=0)


class CheckpointOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    checkpoint_name: str
    latitude: float
    longitude: float
    checkpoint_order: int
    estimated_offset_minutes: int


class CommunityRouteCreate(BaseModel):
    vehicle_id: int
    title: str = Field(min_length=3, max_length=150)
    start_address: str = Field(min_length=2, max_length=255)
    start_lat: float = Field(ge=-90, le=90)
    start_lng: float = Field(ge=-180, le=180)
    end_address: str = Field(min_length=2, max_length=255)
    end_lat: float = Field(ge=-90, le=90)
    end_lng: float = Field(ge=-180, le=180)
    regular_days: str = Field(default="Mon,Tue,Wed,Thu,Fri", max_length=100)
    departure_time: str = Field(min_length=3, max_length=20)
    available_seats: int = Field(ge=1, le=6)
    is_paid: bool = False
    estimated_cost: float = Field(default=0.0, ge=0.0, le=1000.0)
    legal_notice_accepted: bool = True
    checkpoints: list[CheckpointIn] = []


class CommunityRouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rider_id: int
    vehicle_id: int
    title: str
    start_address: str
    start_lat: float
    start_lng: float
    end_address: str
    end_lat: float
    end_lng: float
    regular_days: str
    departure_time: str
    available_seats: int
    is_paid: bool
    estimated_cost: float
    legal_notice_accepted: bool
    is_active: bool
    checkpoints: list[CheckpointOut] = []


class RideMatchQuery(BaseModel):
    pickup_address: str = "Pickup Location"
    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)
    drop_address: str = "Destination"
    drop_lat: float = Field(ge=-90, le=90)
    drop_lng: float = Field(ge=-180, le=180)
    preferred_time: str = "08:30"
    vehicle_preference: Literal["any", "bike", "car", "scooter", "auto"] = "any"
    disruption_mode: bool = False


class MatchScoreBreakdown(BaseModel):
    route_similarity: float
    pickup_proximity: float
    time_compatibility: float
    destination_proximity: float
    rider_rating_score: float
    scoring_method: str = "Configured Weighted Geospatial Rule Engine (Non-ML)"


class RideMatchResult(BaseModel):
    community_route_id: int
    rider_id: int
    rider_name: str
    rider_verified: bool
    rider_rating: float
    vehicle_id: int
    vehicle_type: str
    vehicle_model: str
    registration_number: str
    available_seats: int
    departure_time: str
    route_title: str
    matched_checkpoint_name: str
    drop_checkpoint_name: Optional[str] = None
    route_overlap_pct: Optional[float] = None
    detour_km: Optional[float] = None
    pickup_distance_km: float
    drop_distance_km: float
    trip_distance_km: float
    estimated_eta_minutes: int
    is_paid: bool
    estimated_cost: float
    matching_score: float
    breakdown: MatchScoreBreakdown
    route_geometry: list[list[float]] = []
    checkpoints_list: list[str] = []


class CommunityRideRequestCreate(BaseModel):
    community_route_id: int
    pickup_address: str = Field(min_length=2, max_length=255)
    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)
    drop_address: str = Field(min_length=2, max_length=255)
    drop_lat: float = Field(ge=-90, le=90)
    drop_lng: float = Field(ge=-180, le=180)
    preferred_time: str = "08:30"
    vehicle_preference: str = "any"
    is_disruption_mode: bool = False


class RideActionNote(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=300)


class CommunityRideOut(BaseModel):
    id: int
    community_route_id: Optional[int] = None
    rider_id: int
    student_id: int
    vehicle_id: int
    rider_name: Optional[str] = None
    rider_phone: Optional[str] = None
    rider_verified: bool = False
    rider_rating: Optional[float] = None
    student_name: Optional[str] = None
    vehicle_type: Optional[str] = None
    vehicle_model: Optional[str] = None
    vehicle_registration: Optional[str] = None
    pickup_address: str
    pickup_lat: float
    pickup_lng: float
    drop_address: str
    drop_lat: float
    drop_lng: float
    matched_checkpoint_name: Optional[str] = None
    matching_score: float
    estimated_distance_km: float
    estimated_eta_minutes: int
    estimated_cost: float
    is_paid: bool
    status: str
    rider_current_lat: Optional[float] = None
    rider_current_lng: Optional[float] = None
    location_last_updated: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    student_otp: Optional[str] = None  # Exposed ONLY to the owning student
    otp_verified: bool = False
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ride_id: int
    payer_user_id: int
    payee_user_id: int
    amount: float
    platform_commission: float
    payment_mode: str
    payment_status: str
    is_demo_transaction: bool
    transaction_ref: str
    legal_note: Optional[str] = None
    created_at: datetime


# ============================================================================
# Location, Safety, Notifications, Disruptions, AI/ML, Admin Schemas
# ============================================================================

class LocationUpdateIn(BaseModel):
    ride_id: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_kmh: Optional[float] = Field(default=25.0, ge=0, le=180)


class OTPVerifyIn(BaseModel):
    ride_id: int
    otp_code: str = Field(min_length=4, max_length=10)


class EmergencyContactCreate(BaseModel):
    contact_name: str = Field(min_length=2, max_length=120)
    relationship: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=8, max_length=25)
    email: Optional[EmailStr] = None


class EmergencyContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    contact_name: str
    relationship: str
    phone: str
    email: Optional[str] = None
    created_at: datetime


class SOSTriggerIn(BaseModel):
    ride_id: Optional[int] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    message: str = Field(default="Emergency SOS triggered by user", min_length=3, max_length=500)


class SOSIncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    ride_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    message: str
    notified_contacts_count: int
    escalation_status: str
    disclaimer: str
    created_at: datetime


class ReportCreateIn(BaseModel):
    reported_user_id: Optional[int] = None
    ride_id: Optional[int] = None
    category: Literal["safety", "behavior", "pricing", "vehicle_mismatch", "suspicious_activity", "other"]
    description: str = Field(min_length=5, max_length=1000)


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reporter_user_id: int
    reported_user_id: Optional[int] = None
    ride_id: Optional[int] = None
    category: str
    description: str
    status: str
    admin_notes: Optional[str] = None
    created_at: datetime


class RatingCreateIn(BaseModel):
    ride_id: int
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=500)


class RatingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ride_id: int
    reviewer_user_id: int
    reviewee_user_id: int
    rating: int
    comment: Optional[str] = None
    created_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    category: str
    is_read: bool
    related_entity_id: Optional[int] = None
    created_at: datetime


class DisruptionCreateIn(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    affected_area: str = Field(min_length=2, max_length=200)
    affected_route_id: Optional[int] = None
    disruption_type: Literal["bus_delay", "overcrowding", "shortage", "route_diversion", "strike_suspected"]
    severity: Literal["low", "moderate", "high", "critical"] = "moderate"
    description: str = Field(min_length=5, max_length=600)


class DisruptionVerifyIn(BaseModel):
    verification_status: Literal["verified", "rejected", "resolved"]
    is_active: bool = True
    source_label: str = "ADMIN_VERIFIED"


class DisruptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    affected_area: str
    affected_route_id: Optional[int] = None
    disruption_type: str
    severity: str
    source_label: str
    verification_status: str
    reported_by_user_id: int
    verified_by_admin_id: Optional[int] = None
    description: str
    is_active: bool
    created_at: datetime


class VerificationDecisionIn(BaseModel):
    status: Literal["approved", "rejected"]
    reviewer_notes: Optional[str] = Field(default=None, max_length=500)


class AdminUserStatusIn(BaseModel):
    is_suspended: bool
    reason: Optional[str] = None


class AdminActivityLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    admin_user_id: int
    action: str
    target_entity: str
    target_id: Optional[int] = None
    details: Optional[str] = None
    created_at: datetime


class DemandPredictionRequest(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    hour_of_day: int = Field(ge=0, le=23)
    is_college_day: bool = True
    bus_disruption_active: bool = False
    bus_frequency_minutes: int = Field(default=20, ge=5, le=120)


class DemandPredictionOut(BaseModel):
    predicted_ride_requests: float
    demand_level: str
    model_type: str
    evaluation_metrics: dict[str, Any]
    feature_importance: dict[str, float]


class RouteRecommendationQuery(BaseModel):
    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)
    drop_lat: float = Field(ge=-90, le=90)
    drop_lng: float = Field(ge=-180, le=180)
    preferred_time: str = "08:30"
