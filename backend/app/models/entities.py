from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "Users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    phone = Column(String(25), nullable=False)
    role = Column(String(20), nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    is_suspended = Column(Boolean, nullable=False, default=False)
    is_verified = Column(Boolean, nullable=False, default=False)
    location_consent = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    student_profile = relationship("StudentProfile", back_populates="user", uselist=False)
    rider_profile = relationship("RiderProfile", back_populates="user", uselist=False)


class StudentProfile(Base):
    __tablename__ = "StudentProfiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False, unique=True)
    college_name = Column(String(200), nullable=True)
    student_id_number = Column(String(80), nullable=True)
    department = Column(String(120), nullable=True)
    home_address = Column(String(300), nullable=True)
    home_lat = Column(Float, nullable=True)
    home_lng = Column(Float, nullable=True)
    destination_address = Column(String(300), nullable=True)
    destination_lat = Column(Float, nullable=True)
    destination_lng = Column(Float, nullable=True)
    average_rating = Column(Float, nullable=False, default=5.0)
    total_ratings = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="student_profile")


class RiderProfile(Base):
    __tablename__ = "RiderProfiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False, unique=True)
    license_number = Column(String(80), nullable=True)
    id_document_type = Column(String(50), nullable=True)
    id_document_number = Column(String(80), nullable=True)
    verification_status = Column(String(30), nullable=False, default="pending")
    is_available = Column(Boolean, nullable=False, default=False)
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    average_rating = Column(Float, nullable=False, default=5.0)
    total_ratings = Column(Integer, nullable=False, default=0)
    total_completed_rides = Column(Integer, nullable=False, default=0)
    simulated_earnings = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="rider_profile")
    vehicles = relationship("Vehicle", back_populates="rider")
    community_routes = relationship("CommunityRoute", back_populates="rider")


class Vehicle(Base):
    __tablename__ = "Vehicles"

    id = Column(Integer, primary_key=True, index=True)
    rider_id = Column(Integer, ForeignKey("RiderProfiles.id", ondelete="NO ACTION"), nullable=False, index=True)
    vehicle_type = Column(String(20), nullable=False)
    make_model = Column(String(120), nullable=False)
    registration_number = Column(String(40), nullable=False, unique=True)
    color = Column(String(40), nullable=True)
    seating_capacity = Column(Integer, nullable=False)
    is_verified = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    rider = relationship("RiderProfile", back_populates="vehicles")
    documents = relationship("VehicleDocument", back_populates="vehicle")


class VehicleDocument(Base):
    __tablename__ = "VehicleDocuments"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("Vehicles.id", ondelete="NO ACTION"), nullable=False)
    document_type = Column(String(50), nullable=False)
    document_reference = Column(String(200), nullable=False)
    file_path = Column(String(300), nullable=True)
    verification_status = Column(String(30), nullable=False, default="pending")
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    vehicle = relationship("Vehicle", back_populates="documents")


class VerificationRequest(Base):
    __tablename__ = "VerificationRequests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    rider_profile_id = Column(Integer, ForeignKey("RiderProfiles.id", ondelete="NO ACTION"), nullable=True)
    vehicle_id = Column(Integer, ForeignKey("Vehicles.id", ondelete="NO ACTION"), nullable=True)
    request_type = Column(String(40), nullable=False)
    status = Column(String(30), nullable=False, default="pending")
    reviewed_by = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=True)
    reviewer_notes = Column(String(500), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class PublicBusRoute(Base):
    __tablename__ = "PublicBusRoutes"

    id = Column(Integer, primary_key=True, index=True)
    route_number = Column(String(30), nullable=False, unique=True)
    route_name = Column(String(200), nullable=False)
    origin_name = Column(String(150), nullable=False)
    destination_name = Column(String(150), nullable=False)
    operator_name = Column(String(100), nullable=False, default="APSRTC (Demo Corridor)")
    schedule_summary = Column(String(255), nullable=False)
    frequency_minutes = Column(Integer, nullable=False, default=20)
    estimated_duration_minutes = Column(Integer, nullable=False, default=45)
    polyline_json = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    stops = relationship("PublicBusStop", back_populates="route", order_by="PublicBusStop.stop_order")
    buses = relationship("PublicBus", back_populates="route")


class PublicBusStop(Base):
    __tablename__ = "PublicBusStops"

    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("PublicBusRoutes.id", ondelete="NO ACTION"), nullable=False)
    stop_name = Column(String(150), nullable=False)
    stop_code = Column(String(40), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    stop_order = Column(Integer, nullable=False)
    scheduled_offset_minutes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    route = relationship("PublicBusRoute", back_populates="stops")


class PublicBus(Base):
    __tablename__ = "PublicBuses"

    id = Column(Integer, primary_key=True, index=True)
    bus_number = Column(String(40), nullable=False, unique=True)
    route_id = Column(Integer, ForeignKey("PublicBusRoutes.id", ondelete="NO ACTION"), nullable=False)
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    speed_kmh = Column(Float, nullable=False, default=0.0)
    heading = Column(Float, nullable=False, default=0.0)
    occupancy_level = Column(String(30), nullable=False, default="moderate")
    status = Column(String(30), nullable=False, default="on_time")
    delay_minutes = Column(Integer, nullable=False, default=0)
    data_source = Column(String(50), nullable=False, default="SIMULATED_DEMO")
    last_updated = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    route = relationship("PublicBusRoute", back_populates="buses")


class BusLocationHistory(Base):
    __tablename__ = "BusLocationHistory"

    id = Column(Integer, primary_key=True, index=True)
    bus_id = Column(Integer, ForeignKey("PublicBuses.id", ondelete="NO ACTION"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float, nullable=True)
    data_source = Column(String(50), nullable=False, default="SIMULATED_DEMO")
    recorded_at = Column(DateTime, nullable=False, default=utcnow)


class CommunityRoute(Base):
    __tablename__ = "CommunityRoutes"

    id = Column(Integer, primary_key=True, index=True)
    rider_id = Column(Integer, ForeignKey("RiderProfiles.id", ondelete="NO ACTION"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("Vehicles.id", ondelete="NO ACTION"), nullable=False)
    title = Column(String(150), nullable=False)
    start_address = Column(String(255), nullable=False)
    start_lat = Column(Float, nullable=False)
    start_lng = Column(Float, nullable=False)
    end_address = Column(String(255), nullable=False)
    end_lat = Column(Float, nullable=False)
    end_lng = Column(Float, nullable=False)
    regular_days = Column(String(100), nullable=False)
    departure_time = Column(String(20), nullable=False)
    available_seats = Column(Integer, nullable=False)
    is_paid = Column(Boolean, nullable=False, default=False)
    estimated_cost = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    legal_notice_accepted = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    rider = relationship("RiderProfile", back_populates="community_routes")
    vehicle = relationship("Vehicle")
    checkpoints = relationship(
        "CommunityRouteCheckpoint",
        back_populates="community_route",
        order_by="CommunityRouteCheckpoint.checkpoint_order",
    )


class CommunityRouteCheckpoint(Base):
    __tablename__ = "CommunityRouteCheckpoints"

    id = Column(Integer, primary_key=True, index=True)
    community_route_id = Column(Integer, ForeignKey("CommunityRoutes.id", ondelete="NO ACTION"), nullable=False)
    checkpoint_name = Column(String(150), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    checkpoint_order = Column(Integer, nullable=False)
    estimated_offset_minutes = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    community_route = relationship("CommunityRoute", back_populates="checkpoints")


class RideRequest(Base):
    __tablename__ = "RideRequests"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("StudentProfiles.id", ondelete="NO ACTION"), nullable=False)
    pickup_address = Column(String(255), nullable=False)
    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    drop_address = Column(String(255), nullable=False)
    drop_lat = Column(Float, nullable=False)
    drop_lng = Column(Float, nullable=False)
    preferred_time = Column(String(30), nullable=False)
    vehicle_preference = Column(String(30), nullable=False, default="any")
    status = Column(String(30), nullable=False, default="searching")
    is_disruption_mode = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class CommunityRide(Base):
    __tablename__ = "CommunityRides"

    id = Column(Integer, primary_key=True, index=True)
    ride_request_id = Column(Integer, ForeignKey("RideRequests.id", ondelete="NO ACTION"), nullable=True)
    community_route_id = Column(Integer, ForeignKey("CommunityRoutes.id", ondelete="NO ACTION"), nullable=True)
    rider_id = Column(Integer, ForeignKey("RiderProfiles.id", ondelete="NO ACTION"), nullable=False)
    student_id = Column(Integer, ForeignKey("StudentProfiles.id", ondelete="NO ACTION"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("Vehicles.id", ondelete="NO ACTION"), nullable=False)
    pickup_address = Column(String(255), nullable=False)
    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    drop_address = Column(String(255), nullable=False)
    drop_lat = Column(Float, nullable=False)
    drop_lng = Column(Float, nullable=False)
    matched_checkpoint_name = Column(String(150), nullable=True)
    matching_score = Column(Float, nullable=False, default=0.0)
    estimated_distance_km = Column(Float, nullable=False, default=0.0)
    estimated_eta_minutes = Column(Integer, nullable=False, default=0)
    estimated_cost = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    is_paid = Column(Boolean, nullable=False, default=False)
    status = Column(String(30), nullable=False, default="requested")
    rider_current_lat = Column(Float, nullable=True)
    rider_current_lng = Column(Float, nullable=True)
    location_last_updated = Column(DateTime, nullable=True)
    cancellation_reason = Column(String(300), nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    rider = relationship("RiderProfile")
    student = relationship("StudentProfile")
    vehicle = relationship("Vehicle")
    otp_record = relationship("RideOTP", back_populates="ride", uselist=False)


class RidePassenger(Base):
    __tablename__ = "RidePassengers"

    id = Column(Integer, primary_key=True, index=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=False)
    student_id = Column(Integer, ForeignKey("StudentProfiles.id", ondelete="NO ACTION"), nullable=False)
    seats_booked = Column(Integer, nullable=False, default=1)
    pickup_confirmed = Column(Boolean, nullable=False, default=False)
    status = Column(String(30), nullable=False, default="booked")
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class RideLocationHistory(Base):
    __tablename__ = "RideLocationHistory"

    id = Column(Integer, primary_key=True, index=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float, nullable=True)
    recorded_at = Column(DateTime, nullable=False, default=utcnow)


class RideOTP(Base):
    __tablename__ = "RideOTP"

    id = Column(Integer, primary_key=True, index=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=False, unique=True)
    otp_hash = Column(String(255), nullable=False)
    otp_code_encrypted = Column(String(120), nullable=True)
    failed_attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=5)
    is_verified = Column(Boolean, nullable=False, default=False)
    is_locked = Column(Boolean, nullable=False, default=False)
    expires_at = Column(DateTime, nullable=False)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    ride = relationship("CommunityRide", back_populates="otp_record")


class Payment(Base):
    __tablename__ = "Payments"

    id = Column(Integer, primary_key=True, index=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=False)
    payer_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    payee_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    platform_commission = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    payment_mode = Column(String(30), nullable=False, default="free")
    payment_status = Column(String(30), nullable=False, default="completed")
    is_demo_transaction = Column(Boolean, nullable=False, default=True)
    transaction_ref = Column(String(80), nullable=False, unique=True)
    legal_note = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Rating(Base):
    __tablename__ = "Ratings"
    __table_args__ = (UniqueConstraint("ride_id", "reviewer_user_id", name="UQ_Ratings_RideReviewer"),)

    id = Column(Integer, primary_key=True, index=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=False)
    reviewer_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    reviewee_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class Notification(Base):
    __tablename__ = "Notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    title = Column(String(150), nullable=False)
    message = Column(String(500), nullable=False)
    category = Column(String(40), nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    related_entity_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class EmergencyContact(Base):
    __tablename__ = "EmergencyContacts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    contact_name = Column(String(120), nullable=False)
    relationship = Column(String(60), nullable=False)
    phone = Column(String(25), nullable=False)
    email = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class SOSIncident(Base):
    __tablename__ = "SOSIncidents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    message = Column(String(500), nullable=False)
    notified_contacts_count = Column(Integer, nullable=False, default=0)
    escalation_status = Column(String(40), nullable=False, default="active")
    disclaimer = Column(String(300), nullable=False)
    resolved_by = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class Report(Base):
    __tablename__ = "Reports"

    id = Column(Integer, primary_key=True, index=True)
    reporter_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    reported_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=True)
    ride_id = Column(Integer, ForeignKey("CommunityRides.id", ondelete="NO ACTION"), nullable=True)
    category = Column(String(50), nullable=False)
    description = Column(String(1000), nullable=False)
    status = Column(String(30), nullable=False, default="open")
    admin_notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class TransportDisruption(Base):
    __tablename__ = "TransportDisruptions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    affected_area = Column(String(200), nullable=False)
    affected_route_id = Column(Integer, ForeignKey("PublicBusRoutes.id", ondelete="NO ACTION"), nullable=True)
    disruption_type = Column(String(50), nullable=False)
    severity = Column(String(30), nullable=False, default="moderate")
    source_label = Column(String(60), nullable=False, default="ADMIN_VERIFIED")
    verification_status = Column(String(30), nullable=False, default="pending")
    reported_by_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    verified_by_admin_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=True)
    description = Column(String(600), nullable=False)
    is_active = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class AdminActivityLog(Base):
    __tablename__ = "AdminActivityLogs"

    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False)
    action = Column(String(100), nullable=False)
    target_entity = Column(String(80), nullable=False)
    target_id = Column(Integer, nullable=True)
    details = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class SavedCorridor(Base):
    __tablename__ = "SavedCorridors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("Users.id", ondelete="NO ACTION"), nullable=False, index=True)
    label = Column(String(100), nullable=False)
    origin_address = Column(String(255), nullable=False)
    origin_lat = Column(Float, nullable=False)
    origin_lng = Column(Float, nullable=False)
    destination_address = Column(String(255), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    preferred_mode = Column(String(30), nullable=False, default="any")
    preferred_time = Column(String(20), nullable=False, default="08:30")
    created_at = Column(DateTime, nullable=False, default=utcnow)
