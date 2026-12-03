import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("MSSQL_DATABASE", "SmartStudentTransportTestDB")
os.environ.setdefault("JWT_SECRET_KEY", "test-suite-secret-key-for-pytest-only-32chars")

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import auth_rate_limiter, otp_rate_limiter, sos_rate_limiter
from app.main import app
from app.services.seed import seed_initial_data


@pytest.fixture(scope="module", autouse=True)
def setup_module_db():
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
def reset_limiters():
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


def test_password_change_and_account_deactivation(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "lifecycle.student@klu.edu.in",
            "password": "InitialPassword!1",
            "full_name": "Lifecycle Student",
            "phone": "+91-9000011111",
            "role": "student",
            "location_consent": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Reject wrong current password
    bad_pw = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "WrongPassword!1", "new_password": "NewPassword!2"},
    )
    assert bad_pw.status_code == 401

    # Reject identical password
    same_pw = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "InitialPassword!1", "new_password": "InitialPassword!1"},
    )
    assert same_pw.status_code == 400

    # Successful password rotation
    ok_pw = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "InitialPassword!1", "new_password": "RotatedPassword!2"},
    )
    assert ok_pw.status_code == 200

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "lifecycle.student@klu.edu.in", "password": "InitialPassword!1"},
        ).status_code
        == 401
    )
    new_token = _login(client, "lifecycle.student@klu.edu.in", "RotatedPassword!2")

    # Deactivate account rejects bad password
    bad_deact = client.post(
        "/api/auth/deactivate",
        headers={"Authorization": f"Bearer {new_token}"},
        json={"password": "WrongPassword!"},
    )
    assert bad_deact.status_code == 401

    # Deactivate account succeeds and blocks subsequent login
    deact = client.post(
        "/api/auth/deactivate",
        headers={"Authorization": f"Bearer {new_token}"},
        json={"password": "RotatedPassword!2", "reason": "Graduated"},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    blocked = client.post(
        "/api/auth/login",
        json={"email": "lifecycle.student@klu.edu.in", "password": "RotatedPassword!2"},
    )
    assert blocked.status_code == 403


def test_admin_audit_logs_and_vehicle_update_validation(client: TestClient):
    admin_token = _login(client, "admin@smarttransport.edu.in", "Admin@1234")
    rider_token = _login(client, "karthik.rider@community.in", "Rider@1234")

    # Non-admin cannot view audit logs
    assert (
        client.get("/api/admin/logs", headers={"Authorization": f"Bearer {rider_token}"}).status_code
        == 403
    )

    # Rider updates bike capacity > 2 should be rejected (422)
    vehicles = client.get("/api/vehicles", headers={"Authorization": f"Bearer {rider_token}"}).json()
    bike = next((v for v in vehicles if v["vehicle_type"] in ("bike", "scooter")), None)
    assert bike is not None
    bad_cap = client.put(
        f"/api/vehicles/{bike['id']}",
        headers={"Authorization": f"Bearer {rider_token}"},
        json={"seating_capacity": 4},
    )
    assert bad_cap.status_code == 422

    # Admin triggers an auditable action (approve pending verification) then filters /logs
    vers = client.get("/api/admin/verifications", headers={"Authorization": f"Bearer {admin_token}"}).json()
    pending = [v for v in vers if v["status"] == "pending"]
    if pending:
        client.put(
            f"/api/admin/verifications/{pending[0]['id']}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"status": "approved", "reviewer_notes": "Verified in audit test."},
        )

    logs_res = client.get(
        "/api/admin/logs?limit=10",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert logs_res.status_code == 200
    logs = logs_res.json()
    assert isinstance(logs, list)
    assert len(logs) >= 1
    first_action = logs[0]["action"]
    filtered = client.get(
        f"/api/admin/logs?action={first_action}&limit=5",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert filtered.status_code == 200
    assert all(entry["action"] == first_action for entry in filtered.json())
