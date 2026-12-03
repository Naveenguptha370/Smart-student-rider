import os
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

os.environ.setdefault("MSSQL_DATABASE", "SmartStudentTransportTestDB")
os.environ.setdefault("JWT_SECRET_KEY", "test-suite-secret-key-for-pytest-only-32chars")

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.database import Base, SessionLocal, engine
from app.core.rate_limit import auth_rate_limiter, otp_rate_limiter, sos_rate_limiter
from app.main import app
from app.services.seed import seed_initial_data


@pytest.fixture(scope="module", autouse=True)
def setup_ws_db():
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
def reset_ws_limiters():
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


def test_websocket_ride_tracking_auth_and_broadcast(client: TestClient):
    student_token = _login(client, "ananya.student@klu.edu.in", "Student@1234")
    outsider_token = _login(client, "rahul.student@vitap.ac.in", "Student@1234")
    rider_token = _login(client, "karthik.rider@community.in", "Rider@1234")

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
    assert matches_res.status_code == 200, matches_res.text
    matches = matches_res.json()
    assert len(matches) >= 1

    ride = client.post(
        "/api/rides/request",
        headers={"Authorization": f"Bearer {student_token}"},
        json={
            "community_route_id": matches[0]["community_route_id"],
            "pickup_address": "Tadepalli Bypass Junction",
            "pickup_lat": 16.4694,
            "pickup_lng": 80.6083,
            "drop_address": "KL University Gate",
            "drop_lat": 16.4419,
            "drop_lng": 80.6226,
            "seats_requested": 1,
            "preferred_time": "08:30",
        },
    ).json()
    ride_id = ride["id"]

    # Rider accepts so live location updates become active
    acc = client.post(
        f"/api/rides/{ride_id}/accept",
        headers={"Authorization": f"Bearer {rider_token}"},
    )
    assert acc.status_code == 200

    # Invalid JWT closes with 4401
    with pytest.raises(WebSocketDisconnect) as bad_tok_exc:
        with client.websocket_connect(f"/ws/rides/{ride_id}?token=not-a-valid-jwt"):
            pass
    assert bad_tok_exc.value.code == 4401

    # Unrelated student closes with 4403
    with pytest.raises(WebSocketDisconnect) as unauth_exc:
        with client.websocket_connect(f"/ws/rides/{ride_id}?token={outsider_token}"):
            pass
    assert unauth_exc.value.code == 4403

    # Participating student receives real-time GPS broadcast
    with client.websocket_connect(f"/ws/rides/{ride_id}?token={student_token}") as ws:
        loc_res = client.post(
            "/api/location/update",
            headers={"Authorization": f"Bearer {rider_token}"},
            json={
                "ride_id": ride_id,
                "latitude": 16.4810,
                "longitude": 80.6420,
                "speed_kmh": 32.0,
            },
        )
        assert loc_res.status_code == 200
        event = ws.receive_json()
        assert event["ride_id"] == ride_id
        assert event["latitude"] == pytest.approx(16.4810)
        assert event["longitude"] == pytest.approx(80.6420)
        assert event["eta_minutes"] >= 2
