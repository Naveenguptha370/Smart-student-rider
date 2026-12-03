from datetime import datetime, timedelta, timezone
import os
import pytest
from fastapi.testclient import TestClient

# Point tests to isolated SQL Server test database
os.environ["MSSQL_DATABASE"] = "SmartStudentTransportTestDB"
os.environ["JWT_SECRET_KEY"] = "test-suite-secret-key-for-pytest-only-32chars"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import auth_rate_limiter, otp_rate_limiter, sos_rate_limiter
from app.main import app
from app.models.entities import PublicBus
from app.services.seed import seed_initial_data


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def reset_rate_limits():
    auth_rate_limiter.reset()
    otp_rate_limiter.reset()
    sos_rate_limiter.reset()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


# ============================================================================
# 1. Authentication & Authorization Tests
# ============================================================================

def test_student_registration_login_and_duplicate_rejection(client: TestClient):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "new.student@klu.edu.in",
            "password": "StrongPassword!1",
            "full_name": "Kiran Kumar",
            "phone": "+91-9876543210",
            "role": "student",
            "location_consent": True,
            "college_name": "KL University",
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["user"]["role"] == "student"
    assert "access_token" in data

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "email": "new.student@klu.edu.in",
            "password": "StrongPassword!1",
            "full_name": "Kiran Duplicate",
            "phone": "+91-9876543210",
            "role": "student",
        },
    )
    assert dup.status_code == 409

    # Invalid password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "new.student@klu.edu.in", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401


def test_rider_registration_and_rbac_enforcement(client: TestClient):
    res = client.post(
        "/api/auth/register",
        json={
            "email": "new.rider@community.in",
            "password": "RiderPass!123",
            "full_name": "Venkat Rao",
            "phone": "+91-9123456789",
            "role": "rider",
            "license_number": "AP16-2024-998877",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]

    # Unauthorized access without token
    assert client.get("/api/auth/me").status_code == 401
    # Rider cannot access admin dashboard
    assert client.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {token}"}).status_code == 403
    # Rider cannot access student profile endpoint
    assert client.get("/api/students/profile", headers={"Authorization": f"Bearer {token}"}).status_code == 403


# ============================================================================
# 2. Public Transport & Feed Adapter Tests
# ============================================================================

def test_public_bus_routes_stops_live_and_stale_detection(client: TestClient):
    routes = client.get("/api/buses/routes")
    assert routes.status_code == 200
    assert len(routes.json()) >= 3

    stops = client.get("/api/buses/stops", params={"lat": 16.5008, "lng": 80.6540, "radius_km": 10})
    assert stops.status_code == 200
    assert len(stops.json()) >= 1

    live = client.get("/api/buses/live")
    assert live.status_code == 200
    body = live.json()
    assert body["feed_status"]["is_simulated"] is True
    assert body["feed_status"]["data_source"] == "SIMULATED_DEMO"
    assert len(body["buses"]) >= 4
    assert body["buses"][0]["is_stale"] is False

    # Simulate stale bus timestamp detection
    db = SessionLocal()
    try:
        bus = db.query(PublicBus).first()
        bus.last_updated = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10)
        db.commit()
        bus_id = bus.id
    finally:
        db.close()

    stale_res = client.get(f"/api/buses/{bus_id}/location")
    assert stale_res.status_code == 200
    assert stale_res.json()["is_stale"] is True


def test_official_feed_failure_graceful_fallback(client: TestClient, monkeypatch):
    from app.services import bus_feed

    settings = get_settings()
    monkeypatch.setattr(settings, "ENABLE_OFFICIAL_BUS_FEED", True)
    monkeypatch.setattr(settings, "OFFICIAL_BUS_FEED_URL", "")
    monkeypatch.setattr(settings, "OFFICIAL_BUS_FEED_API_KEY", "")

    db = SessionLocal()
    try:
        res = bus_feed.sync_bus_feed(db, force_simulate=False)
        assert res["is_simulated"] is True
        assert res["fallback_reason"] is not None
        assert "not configured" in res["fallback_reason"]
    finally:
        db.close()


# ============================================================================
# 3. Community Ride-Sharing, Checkpoint Matching, OTP, Location, SOS, Ratings
# ============================================================================

def test_end_to_end_ride_lifecycle_otp_tracking_and_safety(client: TestClient):
    student_token = _login(client, "ananya.student@klu.edu.in", "Student@1234")
    rider_token = _login(client, "karthik.rider@community.in", "Rider@1234")
    other_student_token = _login(client, "rahul.student@vitap.ac.in", "Student@1234")

    # Checkpoint-based matching from Prakasam Barrage / Tadepalli to KL University
    matches_res = client.get(
        "/api/rides/matches",
        params={
            "pickup_lat": 16.4694,
            "pickup_lng": 80.6083,
            "drop_lat": 16.4419,
            "drop_lng": 80.6226,
            "preferred_time": "08:30",
        },
    )
    assert matches_res.status_code == 200
    matches = matches_res.json()
    assert len(matches) >= 1
    best_match = matches[0]
    assert 0 <= best_match["matching_score"] <= 100

    # Student requests ride
    req_res = client.post(
        "/api/rides/request",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "community_route_id": best_match["community_route_id"],
            "pickup_address": "Tadepalli Bypass Junction",
            "pickup_lat": 16.4694,
            "pickup_lng": 80.6083,
            "drop_address": "KL University Gate",
            "drop_lat": 16.4419,
            "drop_lng": 80.6226,
            "preferred_time": "08:30",
        },
    )
    assert req_res.status_code == 201, req_res.text
    ride_id = req_res.json()["id"]
    assert req_res.json()["status"] == "requested"

    # Rider accepts ride -> OTP generated
    acc_res = client.post(
        f"/api/rides/{ride_id}/accept",
        headers={"Authorization": f"Bearer {rider_token}"},
    )
    assert acc_res.status_code == 200, acc_res.text
    assert acc_res.json()["status"] == "accepted"
    # Security: Rider must NOT see student_otp
    assert acc_res.json()["student_otp"] is None

    # Owning student sees OTP
    stu_ride = client.get(
        f"/api/rides/{ride_id}",
        headers={"Authorization": f"Bearer {student_token}"},
    ).json()
    otp_code = stu_ride["student_otp"]
    assert otp_code and len(otp_code) == 6

    # Unauthorized third party cannot view ride location
    unauth_loc = client.get(
        f"/api/location/{ride_id}",
        headers={"Authorization": f"Bearer {other_student_token}"},
    )
    assert unauth_loc.status_code == 403

    # Invalid OTP handling
    bad_otp = client.post(
        "/api/safety/verify-otp",
        headers={"Authorization": f"Bearer {rider_token}"},
        json={"ride_id": ride_id, "otp_code": "000000"},
    )
    assert bad_otp.status_code == 400

    # Valid OTP verification
    good_otp = client.post(
        "/api/safety/verify-otp",
        headers={"Authorization": f"Bearer {rider_token}"},
        json={"ride_id": ride_id, "otp_code": otp_code},
    )
    assert good_otp.status_code == 200
    assert good_otp.json()["verified"] is True

    # Start ride & send live GPS location update
    start_res = client.post(
        f"/api/rides/{ride_id}/start",
        headers={"Authorization": f"Bearer {rider_token}"},
    )
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "in_progress"

    loc_upd = client.post(
        "/api/location/update",
        headers={"Authorization": f"Bearer {rider_token}"},
        json={"ride_id": ride_id, "latitude": 16.4580, "longitude": 80.6140, "speed_kmh": 31.0},
    )
    assert loc_upd.status_code == 200
    assert loc_upd.json()["eta_minutes"] >= 2

    # Student views live location
    stu_loc = client.get(
        f"/api/location/{ride_id}",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert stu_loc.status_code == 200
    assert stu_loc.json()["sharing_active"] is True
    assert stu_loc.json()["rider_current_lat"] == 16.4580

    # Trigger SOS
    sos_res = client.post(
        "/api/safety/sos",
        headers={"Authorization": f"Bearer {student_token}"},
        json={"ride_id": ride_id, "latitude": 16.4580, "longitude": 80.6140, "message": "Test SOS alert"},
    )
    assert sos_res.status_code == 201
    assert "does not automatically contact police" in sos_res.json()["disclaimer"].lower()

    # Complete ride -> stops live tracking & logs demo payment
    comp_res = client.post(
        f"/api/rides/{ride_id}/complete",
        headers={"Authorization": f"Bearer {rider_token}"},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"

    # Location updates after completion must be rejected
    post_comp_loc = client.post(
        "/api/location/update",
        headers={"Authorization": f"Bearer {rider_token}"},
        json={"ride_id": ride_id, "latitude": 16.4419, "longitude": 80.6226},
    )
    assert post_comp_loc.status_code == 400

    # Student submits rating
    rate_res = client.post(
        "/api/safety/ratings",
        headers={"Authorization": f"Bearer {student_token}"},
        json={"ride_id": ride_id, "rating": 5, "comment": "Safe and punctual ride!"},
    )
    assert rate_res.status_code == 201


# ============================================================================
# 4. Disruption Verification, AI/ML & Admin Controls
# ============================================================================

def test_disruption_verification_ai_and_admin_controls(client: TestClient):
    student_token = _login(client, "ananya.student@klu.edu.in", "Student@1234")
    admin_token = _login(client, "admin@smarttransport.edu.in", "Admin@1234")

    # Student-reported disruption must remain pending & inactive until admin verifies
    rep_res = client.post(
        "/api/disruptions/report",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "title": "Bus delay near Mangalagiri",
            "affected_area": "Mangalagiri Corridor",
            "disruption_type": "bus_delay",
            "severity": "moderate",
            "description": "Waiting 25 mins at Mangalagiri bus stop.",
        },
    )
    assert rep_res.status_code == 201
    assert rep_res.json()["verification_status"] == "pending"
    assert rep_res.json()["is_active"] is False
    disruption_id = rep_res.json()["id"]

    # Admin verifies disruption
    ver_res = client.put(
        f"/api/disruptions/{disruption_id}/verify",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"verification_status": "verified", "is_active": True, "source_label": "ADMIN_VERIFIED"},
    )
    assert ver_res.status_code == 200
    assert ver_res.json()["is_active"] is True

    # AI Demand Prediction & Route Recommendation
    ai_res = client.post(
        "/api/ai/predict-demand",
        json={
            "day_of_week": 1,
            "hour_of_day": 8,
            "is_college_day": True,
            "bus_disruption_active": True,
            "bus_frequency_minutes": 25,
        },
    )
    assert ai_res.status_code == 200
    assert ai_res.json()["predicted_ride_requests"] > 10
    assert ai_res.json()["evaluation_metrics"]["r2_score"] > 0.7

    rec_res = client.post(
        "/api/ai/recommend-routes",
        json={
            "pickup_lat": 16.5008,
            "pickup_lng": 80.6540,
            "drop_lat": 16.4419,
            "drop_lng": 80.6226,
            "preferred_time": "08:30",
        },
    )
    assert rec_res.status_code == 200
    assert len(rec_res.json()["recommendations"]) >= 1

    # Admin verifies pending rider
    vers = client.get("/api/admin/verifications", headers={"Authorization": f"Bearer {admin_token}"}).json()
    pending = [v for v in vers if v["status"] == "pending"]
    assert len(pending) >= 1
    approve_res = client.put(
        f"/api/admin/verifications/{pending[0]['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "approved", "reviewer_notes": "All documents verified."},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "approved"


def test_multimodal_journey_planner_and_saved_corridors(client: TestClient):
    student_token = _login(client, "ananya.student@klu.edu.in", "Student@1234")

    # Save a commute corridor
    save_res = client.post(
        "/api/students/corridors",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "label": "Home to KL University",
            "origin_address": "Benz Circle, Vijayawada",
            "origin_lat": 16.5008,
            "origin_lng": 80.6540,
            "destination_address": "KL University Main Gate",
            "destination_lat": 16.4419,
            "destination_lng": 80.6226,
            "preferred_mode": "any",
            "preferred_time": "08:30",
        },
    )
    assert save_res.status_code == 201
    corridor_id = save_res.json()["id"]

    list_res = client.get("/api/students/corridors", headers={"Authorization": f"Bearer {student_token}"})
    assert list_res.status_code == 200
    assert any(c["id"] == corridor_id for c in list_res.json())

    # Multi-modal journey planner
    plan_res = client.post(
        "/api/journey/plan",
        json={
            "origin_name": "Benz Circle",
            "origin_lat": 16.5008,
            "origin_lng": 80.6540,
            "dest_name": "KL University",
            "dest_lat": 16.4419,
            "dest_lng": 80.6226,
            "departure_time": "08:30",
            "preferred_mode": "any",
        },
    )
    assert plan_res.status_code == 200
    body = plan_res.json()
    assert body["options_count"] >= 2
    modes = {opt["primary_mode"] for opt in body["options"]}
    assert "public_bus" in modes
