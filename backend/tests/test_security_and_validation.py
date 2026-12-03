import os
import time
import pytest
from fastapi import HTTPException

os.environ.setdefault("MSSQL_DATABASE", "SmartStudentTransportTestDB")
os.environ.setdefault("JWT_SECRET_KEY", "test-suite-secret-key-for-pytest-only-32chars")

from app.core.config import Settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.routers.vehicles import _validate_vehicle_capacity
from app.services import routing_service


def test_runtime_security_allows_dev_and_test_defaults():
    for env in ("development", "dev", "test"):
        s = Settings(APP_ENV=env, JWT_SECRET_KEY="dev-only-replace-in-env")
        s.validate_runtime_security()


def test_runtime_security_rejects_weak_production_jwt_secret():
    for bad_secret in (
        "dev-only-replace-in-env",
        "CHANGE_ME_GENERATE_WITH_OPENSSL_OR_PYTHON_SECRETS",
        "short-secret",
    ):
        s = Settings(APP_ENV="production", JWT_SECRET_KEY=bad_secret)
        with pytest.raises(ValueError, match="Insecure JWT_SECRET_KEY"):
            s.validate_runtime_security()

    strong = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="a" * 48,
    )
    strong.validate_runtime_security()


def test_rate_limiter_enforces_window_and_prunes_stale_keys(monkeypatch):
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=10, max_tracked_keys=2)
    now = 100.0
    monkeypatch.setattr(time, "monotonic", lambda: now)

    limiter.check("ip-1")
    limiter.check("ip-1")
    with pytest.raises(HTTPException) as exc_info:
        limiter.check("ip-1")
    assert exc_info.value.status_code == 429

    limiter.check("ip-2")
    # Advance past window so ip-1 and ip-2 become stale and get pruned on new key
    now = 125.0
    limiter.check("ip-3")
    assert "ip-1" not in limiter._hits
    assert "ip-2" not in limiter._hits
    assert "ip-3" in limiter._hits


def test_route_cache_evicts_lru_and_respects_ttl(monkeypatch):
    routing_service.clear_route_cache()
    monkeypatch.setattr(routing_service, "_MAX_CACHE_ENTRIES", 2)
    monkeypatch.setattr(routing_service, "_CACHE_TTL_SECONDS", 60)

    now = 1000.0
    monkeypatch.setattr(time, "monotonic", lambda: now)

    routing_service._set_cached_route("k1", {"id": 1})
    routing_service._set_cached_route("k2", {"id": 2})
    # Touch k1 so k2 becomes least-recently-used
    assert routing_service._get_cached_route("k1") == {"id": 1}

    routing_service._set_cached_route("k3", {"id": 3})
    assert routing_service._get_cached_route("k2") is None
    assert routing_service._get_cached_route("k1") == {"id": 1}
    assert routing_service._get_cached_route("k3") == {"id": 3}

    # Expire entries via TTL
    now = 1070.0
    assert routing_service._get_cached_route("k1") is None
    routing_service.clear_route_cache()


def test_vehicle_capacity_validation_for_two_wheelers():
    _validate_vehicle_capacity("bike", 2)
    _validate_vehicle_capacity("scooter", 1)
    _validate_vehicle_capacity("car", 5)

    for vtype in ("bike", "scooter"):
        with pytest.raises(HTTPException) as exc_info:
            _validate_vehicle_capacity(vtype, 3)
        assert exc_info.value.status_code == 422
