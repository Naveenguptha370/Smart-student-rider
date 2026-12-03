import os
from types import SimpleNamespace
import httpx
import pytest

os.environ.setdefault("MSSQL_DATABASE", "SmartStudentTransportTestDB")
os.environ.setdefault("JWT_SECRET_KEY", "test-suite-secret-key-for-pytest-only-32chars")

from app.services import bus_feed, matching_engine, ml_service, routing_service


def _make_sample_route():
    checkpoints = [
        SimpleNamespace(checkpoint_order=1, latitude=16.4750, longitude=80.6400, checkpoint_name="Tadepalli"),
        SimpleNamespace(checkpoint_order=2, latitude=16.4580, longitude=80.6300, checkpoint_name="Vaddeswaram"),
    ]
    route = SimpleNamespace(
        id=10,
        title="Benz Circle -> KL University",
        start_address="Benz Circle",
        start_lat=16.5008,
        start_lng=80.6540,
        end_address="KL University",
        end_lat=16.4419,
        end_lng=80.6226,
        departure_time="08:30",
        available_seats=2,
        is_paid=True,
        estimated_cost=25.0,
        checkpoints=checkpoints,
    )
    rider = SimpleNamespace(
        id=4,
        verification_status="approved",
        average_rating=4.8,
        user=SimpleNamespace(full_name="Karthik Rider"),
    )
    vehicle = SimpleNamespace(
        id=7,
        vehicle_type="bike",
        make_model="Honda Shine",
        registration_number="AP16AB1234",
    )
    return route, rider, vehicle


def test_haversine_and_bearing_calculations():
    assert bus_feed.haversine_km(16.5, 80.6, 16.5, 80.6) == pytest.approx(0.0, abs=1e-6)
    dist = bus_feed.haversine_km(16.5008, 80.6540, 16.4419, 80.6226)
    assert 6.5 < dist < 8.5

    north_bearing = bus_feed.compute_bearing(16.0, 80.0, 17.0, 80.0)
    assert north_bearing == pytest.approx(0.0, abs=0.5)
    east_bearing = bus_feed.compute_bearing(16.0, 80.0, 16.0, 81.0)
    assert east_bearing == pytest.approx(90.0, abs=1.0)


def test_eta_estimation_respects_vehicle_type_and_speed():
    bike_eta = matching_engine.compute_eta_minutes(10.0, "bike")
    bus_eta = matching_engine.compute_eta_minutes(10.0, "bus")
    assert bike_eta < bus_eta
    assert matching_engine.compute_eta_minutes(0.1, "car") >= 2
    fast_eta = matching_engine.compute_eta_minutes(20.0, "car", speed_kmh=60.0)
    slow_eta = matching_engine.compute_eta_minutes(20.0, "car", speed_kmh=15.0)
    assert fast_eta < slow_eta


def test_matching_engine_scores_forward_and_rejects_reverse(monkeypatch):
    monkeypatch.setattr(
        matching_engine,
        "get_road_route",
        lambda pts, profile="driving": {"coordinates": [[p[0], p[1]] for p in pts]},
    )
    route, rider, vehicle = _make_sample_route()

    forward = matching_engine.score_community_route(
        route=route,
        rider=rider,
        vehicle=vehicle,
        pickup_lat=16.4980,
        pickup_lng=80.6520,
        drop_lat=16.4430,
        drop_lng=80.6230,
        preferred_time="08:30",
        disruption_mode=False,
    )
    assert forward is not None
    assert 60.0 <= forward["matching_score"] <= 100.0
    assert forward["rider_verified"] is True

    # Reverse trip (KL University -> Benz Circle) must be rejected
    reverse = matching_engine.score_community_route(
        route=route,
        rider=rider,
        vehicle=vehicle,
        pickup_lat=16.4430,
        pickup_lng=80.6230,
        drop_lat=16.4980,
        drop_lng=80.6520,
        preferred_time="08:30",
        disruption_mode=False,
    )
    assert reverse is None


def test_matching_engine_disruption_mode_expands_corridor_radius(monkeypatch):
    monkeypatch.setattr(
        matching_engine,
        "get_road_route",
        lambda pts, profile="driving": {"coordinates": [[p[0], p[1]] for p in pts]},
    )
    route, rider, vehicle = _make_sample_route()
    # Pickup ~5.2 km off-corridor: rejected normally (max 4.5 km), accepted during disruption (max 6.5 km)
    off_lat, off_lng = 16.5008, 80.7030
    normal = matching_engine.score_community_route(
        route=route,
        rider=rider,
        vehicle=vehicle,
        pickup_lat=off_lat,
        pickup_lng=off_lng,
        drop_lat=16.4419,
        drop_lng=80.6226,
        preferred_time="08:30",
        disruption_mode=False,
    )
    disrupted = matching_engine.score_community_route(
        route=route,
        rider=rider,
        vehicle=vehicle,
        pickup_lat=off_lat,
        pickup_lng=off_lng,
        drop_lat=16.4419,
        drop_lng=80.6226,
        preferred_time="08:30",
        disruption_mode=True,
    )
    assert normal is None
    assert disrupted is not None


def test_demand_forecaster_patterns_and_metrics():
    metrics = ml_service.demand_forecaster.metrics
    assert metrics["r2_score"] > 0.75
    assert metrics["train_samples"] == 480
    assert metrics["test_samples"] == 120

    peak = ml_service.demand_forecaster.predict(
        day_of_week=1,
        hour_of_day=8,
        is_college_day=True,
        bus_disruption_active=True,
        bus_frequency_minutes=30,
    )
    off_peak = ml_service.demand_forecaster.predict(
        day_of_week=6,
        hour_of_day=13,
        is_college_day=False,
        bus_disruption_active=False,
        bus_frequency_minutes=15,
    )
    assert peak["predicted_ride_requests"] > off_peak["predicted_ride_requests"]
    assert peak["demand_level"] in ("high", "critical_surge")


def test_routing_service_osrm_success_and_fallback(monkeypatch):
    routing_service.clear_route_cache()
    single = routing_service.get_road_route([(16.5, 80.6)])
    assert single["geometry_source"] == "waypoints_only"

    class _FakeSuccessClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, headers=None):
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "routes": [
                        {
                            "distance": 5400.0,
                            "duration": 720.0,
                            "geometry": {"coordinates": [[80.654, 16.5008], [80.6226, 16.4419]]},
                        }
                    ]
                },
            )

    monkeypatch.setattr(httpx, "Client", _FakeSuccessClient)
    ok = routing_service.get_road_route([(16.5008, 80.6540), (16.4419, 80.6226)], profile="driving")
    assert ok["geometry_source"] == "OSRM_OSM_DRIVING"
    assert ok["distance_km"] == 5.4
    assert ok["duration_minutes"] == 12

    routing_service.clear_route_cache()

    class _FakeErrorClient(_FakeSuccessClient):
        def get(self, url, headers=None):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "Client", _FakeErrorClient)
    fb = routing_service.get_road_route([(16.5008, 80.6540), (16.4419, 80.6226)], profile="foot")
    assert fb["geometry_source"] == "WAYPOINT_FALLBACK"
    assert fb["distance_km"] is None
    routing_service.clear_route_cache()


def test_authorized_gtfs_adapter_validation_and_parsing(monkeypatch):
    bad = bus_feed.AuthorizedGTFSRealtimeAdapter("", "", "APSRTC")
    with pytest.raises(RuntimeError, match="not configured"):
        bad.fetch_updates(db=None)

    class _FakeFeedClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, headers=None):
            assert headers["Authorization"] == "Bearer demo-key"
            return SimpleNamespace(
                raise_for_status=lambda: None,
                json=lambda: {
                    "vehicles": [
                        {
                            "bus_number": "AP16Z-101",
                            "route_number": "101",
                            "latitude": 16.501,
                            "longitude": 80.653,
                            "speed_kmh": 34.0,
                            "heading": 195.0,
                            "occupancy_level": "low",
                            "status": "on_time",
                            "delay_minutes": 0,
                        }
                    ]
                },
            )

    monkeypatch.setattr(httpx, "Client", _FakeFeedClient)
    adapter = bus_feed.AuthorizedGTFSRealtimeAdapter("https://example.invalid/feed", "demo-key", "APSRTC_RT")
    updates = adapter.fetch_updates(db=None)
    assert len(updates) == 1
    assert updates[0].is_simulated is False
    assert updates[0].data_source == "APSRTC_RT"
