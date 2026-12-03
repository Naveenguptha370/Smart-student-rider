import json
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.services.routing_service import get_road_route
from app.models.entities import (
    CommunityRoute,
    CommunityRouteCheckpoint,
    EmergencyContact,
    Notification,
    PublicBus,
    PublicBusRoute,
    PublicBusStop,
    RiderProfile,
    StudentProfile,
    TransportDisruption,
    User,
    Vehicle,
    VehicleDocument,
    VerificationRequest,
)


def seed_initial_data(db: Session) -> None:
    """
    Idempotently seeds realistic Vijayawada - Mangalagiri - Guntur - Amaravati
    demo data so the platform is immediately demonstrable without external keys.
    All bus telemetry is explicitly marked as SIMULATED_DEMO.
    """
    if db.query(User).count() > 0:
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # 1. Admin User
    admin = User(
        email="admin@smarttransport.edu.in",
        password_hash=hash_password("Admin@1234"),
        full_name="Dr. Srinivas Rao (Transport Admin)",
        phone="+91-9848000001",
        role="admin",
        is_verified=True,
        location_consent=True,
    )
    db.add(admin)

    # 2. Student Users
    student1_user = User(
        email="ananya.student@klu.edu.in",
        password_hash=hash_password("Student@1234"),
        full_name="Ananya Sharma",
        phone="+91-9848011111",
        role="student",
        is_verified=True,
        location_consent=True,
    )
    student2_user = User(
        email="rahul.student@vitap.ac.in",
        password_hash=hash_password("Student@1234"),
        full_name="Rahul Verma",
        phone="+91-9848022222",
        role="student",
        is_verified=True,
        location_consent=True,
    )
    db.add_all([student1_user, student2_user])
    db.flush()

    db.add(
        StudentProfile(
            user_id=student1_user.id,
            college_name="KL University, Vaddeswaram",
            student_id_number="2200030145",
            department="Computer Science & Engineering",
            home_address="Benz Circle, Vijayawada",
            home_lat=16.5008,
            home_lng=80.6540,
            destination_address="KL University Main Gate, Vaddeswaram",
            destination_lat=16.4419,
            destination_lng=80.6226,
            average_rating=4.9,
            total_ratings=4,
        )
    )
    db.add(
        StudentProfile(
            user_id=student2_user.id,
            college_name="VIT-AP University, Amaravati",
            student_id_number="22BCE7102",
            department="Artificial Intelligence & ML",
            home_address="PNBS Bus Stand, Vijayawada",
            home_lat=16.5082,
            home_lng=80.6186,
            destination_address="VIT-AP University, Inavolu",
            destination_lat=16.4945,
            destination_lng=80.4992,
            average_rating=4.8,
            total_ratings=2,
        )
    )

    db.add(
        EmergencyContact(
            user_id=student1_user.id,
            contact_name="Lakshmi Sharma (Parent)",
            relationship="Mother",
            phone="+91-9848099901",
            email="lakshmi.sharma@example.com",
        )
    )
    db.add(
        EmergencyContact(
            user_id=student2_user.id,
            contact_name="Campus Security Desk",
            relationship="University Security",
            phone="+91-8632370444",
            email="security@vitap.example.com",
        )
    )

    # 3. Community Riders (2 verified, 1 pending for admin verification demo)
    rider1_user = User(
        email="karthik.rider@community.in",
        password_hash=hash_password("Rider@1234"),
        full_name="Karthikeya Reddy",
        phone="+91-9848033333",
        role="rider",
        is_verified=True,
        location_consent=True,
    )
    rider2_user = User(
        email="priya.rider@community.in",
        password_hash=hash_password("Rider@1234"),
        full_name="Priya Nair",
        phone="+91-9848044444",
        role="rider",
        is_verified=True,
        location_consent=True,
    )
    rider3_user = User(
        email="suresh.rider@community.in",
        password_hash=hash_password("Rider@1234"),
        full_name="Suresh Babu",
        phone="+91-9848055555",
        role="rider",
        is_verified=False,
        location_consent=True,
    )
    db.add_all([rider1_user, rider2_user, rider3_user])
    db.flush()

    rp1 = RiderProfile(
        user_id=rider1_user.id,
        license_number="AP16-2021-0049182",
        id_document_type="Aadhaar / College Staff ID",
        id_document_number="XXXX-XXXX-4912",
        verification_status="approved",
        is_available=True,
        current_lat=16.5008,
        current_lng=80.6540,
        average_rating=4.9,
        total_ratings=18,
        total_completed_rides=24,
        simulated_earnings=Decimal("0.00"),
    )
    rp2 = RiderProfile(
        user_id=rider2_user.id,
        license_number="AP16-2019-0092114",
        id_document_type="Driving License + Faculty ID",
        id_document_number="XXXX-XXXX-8821",
        verification_status="approved",
        is_available=True,
        current_lat=16.5082,
        current_lng=80.6186,
        average_rating=4.85,
        total_ratings=12,
        total_completed_rides=15,
        simulated_earnings=Decimal("420.00"),
    )
    rp3 = RiderProfile(
        user_id=rider3_user.id,
        license_number="AP07-2022-0017845",
        id_document_type="Driving License",
        id_document_number="XXXX-XXXX-3109",
        verification_status="pending",
        is_available=False,
        average_rating=5.0,
        total_ratings=0,
    )
    db.add_all([rp1, rp2, rp3])
    db.flush()

    v1 = Vehicle(
        rider_id=rp1.id,
        vehicle_type="bike",
        make_model="Honda Activa 6G",
        registration_number="AP16DM4521",
        color="Matte Blue",
        seating_capacity=2,
        is_verified=True,
        is_active=True,
    )
    v2 = Vehicle(
        rider_id=rp2.id,
        vehicle_type="car",
        make_model="Maruti Suzuki Swift VXi",
        registration_number="AP16CQ8890",
        color="Pearl White",
        seating_capacity=4,
        is_verified=True,
        is_active=True,
    )
    v3 = Vehicle(
        rider_id=rp3.id,
        vehicle_type="bike",
        make_model="Royal Enfield Classic 350",
        registration_number="AP07BH3312",
        color="Stealth Black",
        seating_capacity=2,
        is_verified=False,
        is_active=True,
    )
    db.add_all([v1, v2, v3])
    db.flush()

    db.add_all(
        [
            VehicleDocument(
                vehicle_id=v1.id,
                document_type="rc",
                document_reference="RC-AP16DM4521-VERIFIED",
                verification_status="approved",
            ),
            VehicleDocument(
                vehicle_id=v2.id,
                document_type="insurance",
                document_reference="INS-SWIFT-2026-8890",
                verification_status="approved",
            ),
            VehicleDocument(
                vehicle_id=v3.id,
                document_type="rc",
                document_reference="RC-AP07BH3312-SUBMITTED",
                verification_status="pending",
            ),
            VerificationRequest(
                user_id=rider3_user.id,
                rider_profile_id=rp3.id,
                vehicle_id=v3.id,
                request_type="rider_and_vehicle",
                status="pending",
            ),
        ]
    )

    # 4. Community Routes with Checkpoints
    cr1 = CommunityRoute(
        rider_id=rp1.id,
        vehicle_id=v1.id,
        title="Benz Circle -> Tadepalli -> KL University",
        start_address="Benz Circle, Vijayawada",
        start_lat=16.5008,
        start_lng=80.6540,
        end_address="KL University Main Gate, Vaddeswaram",
        end_lat=16.4419,
        end_lng=80.6226,
        regular_days="Mon,Tue,Wed,Thu,Fri",
        departure_time="08:25",
        available_seats=1,
        is_paid=False,
        estimated_cost=Decimal("0.00"),
        legal_notice_accepted=True,
        is_active=True,
    )
    cr2 = CommunityRoute(
        rider_id=rp2.id,
        vehicle_id=v2.id,
        title="PNBS Bus Stand -> Mangalagiri -> VIT-AP",
        start_address="PNBS Bus Stand, Vijayawada",
        start_lat=16.5082,
        start_lng=80.6186,
        end_address="VIT-AP University, Inavolu",
        end_lat=16.4945,
        end_lng=80.4992,
        regular_days="Mon,Tue,Wed,Thu,Fri,Sat",
        departure_time="08:30",
        available_seats=3,
        is_paid=True,
        estimated_cost=Decimal("35.00"),
        legal_notice_accepted=True,
        is_active=True,
    )
    cr3 = CommunityRoute(
        rider_id=rp2.id,
        vehicle_id=v2.id,
        title="Guntur Bus Stand -> Mangalagiri -> Vijayawada Benz Circle",
        start_address="NTR Bus Station, Guntur",
        start_lat=16.3067,
        start_lng=80.4365,
        end_address="Benz Circle, Vijayawada",
        end_lat=16.5008,
        end_lng=80.6540,
        regular_days="Mon,Tue,Wed,Thu,Fri",
        departure_time="08:00",
        available_seats=2,
        is_paid=False,
        estimated_cost=Decimal("0.00"),
        legal_notice_accepted=True,
        is_active=True,
    )
    db.add_all([cr1, cr2, cr3])
    db.flush()

    db.add_all(
        [
            CommunityRouteCheckpoint(
                community_route_id=cr1.id,
                checkpoint_name="Prakasam Barrage East",
                latitude=16.5059,
                longitude=80.6115,
                checkpoint_order=1,
                estimated_offset_minutes=8,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr1.id,
                checkpoint_name="Tadepalli Bypass Junction",
                latitude=16.4694,
                longitude=80.6083,
                checkpoint_order=2,
                estimated_offset_minutes=15,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr2.id,
                checkpoint_name="Tadepalli Canal Bridge",
                latitude=16.4730,
                longitude=80.6075,
                checkpoint_order=1,
                estimated_offset_minutes=10,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr2.id,
                checkpoint_name="Mangalagiri Town Bus Stop",
                latitude=16.4307,
                longitude=80.5681,
                checkpoint_order=2,
                estimated_offset_minutes=20,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr2.id,
                checkpoint_name="Mandadam Cross",
                latitude=16.4970,
                longitude=80.5310,
                checkpoint_order=3,
                estimated_offset_minutes=32,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr3.id,
                checkpoint_name="Kaza Toll Plaza",
                latitude=16.3824,
                longitude=80.5256,
                checkpoint_order=1,
                estimated_offset_minutes=18,
            ),
            CommunityRouteCheckpoint(
                community_route_id=cr3.id,
                checkpoint_name="Mangalagiri Bypass",
                latitude=16.4342,
                longitude=80.5730,
                checkpoint_order=2,
                estimated_offset_minutes=28,
            ),
        ]
    )

    # 5. Public Bus Routes, Stops & Simulated Buses (Explicitly labeled DEMO)
    r222_coords = [
        [16.5082, 80.6186],
        [16.5008, 80.6540],
        [16.4694, 80.6083],
        [16.4419, 80.6226],
        [16.4307, 80.5681],
    ]
    br1 = PublicBusRoute(
        route_number="222-DEMO",
        route_name="Vijayawada PNBS - KL University - Mangalagiri",
        origin_name="PNBS Vijayawada",
        destination_name="Mangalagiri",
        operator_name="APSRTC (Simulated Demo Corridor)",
        schedule_summary="06:00 - 21:30 every 15 mins",
        frequency_minutes=15,
        estimated_duration_minutes=40,
        polyline_json=json.dumps(r222_coords),
        is_active=True,
    )

    r108_coords = [
        [16.5082, 80.6186],
        [16.4730, 80.6075],
        [16.4307, 80.5681],
        [16.4970, 80.5310],
        [16.4945, 80.4992],
    ]
    br2 = PublicBusRoute(
        route_number="108-DEMO",
        route_name="Vijayawada PNBS - Secretariat - VIT-AP Amaravati",
        origin_name="PNBS Vijayawada",
        destination_name="VIT-AP University",
        operator_name="APSRTC (Simulated Demo Corridor)",
        schedule_summary="06:30 - 20:30 every 25 mins",
        frequency_minutes=25,
        estimated_duration_minutes=50,
        polyline_json=json.dumps(r108_coords),
        is_active=True,
    )

    r333_coords = [
        [16.3067, 80.4365],
        [16.3824, 80.5256],
        [16.4307, 80.5681],
        [16.4694, 80.6083],
        [16.5008, 80.6540],
    ]
    br3 = PublicBusRoute(
        route_number="333-DEMO",
        route_name="Guntur NTR Bus Station - Mangalagiri - Benz Circle",
        origin_name="Guntur NTR Bus Station",
        destination_name="Benz Circle Vijayawada",
        operator_name="APSRTC (Simulated Demo Corridor)",
        schedule_summary="05:45 - 22:00 every 20 mins",
        frequency_minutes=20,
        estimated_duration_minutes=55,
        polyline_json=json.dumps(r333_coords),
        is_active=True,
    )
    db.add_all([br1, br2, br3])
    db.flush()

    stops_data = [
        # Route 222
        (br1.id, "PNBS Bus Stand", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
        (br1.id, "Benz Circle", "VJA-BENZ", 16.5008, 80.6540, 2, 10),
        (br1.id, "Tadepalli Junction", "TDP-JNC", 16.4694, 80.6083, 3, 20),
        (br1.id, "KL University Gate", "KLU-MAIN", 16.4419, 80.6226, 4, 30),
        (br1.id, "Mangalagiri Stand", "MGL-MAIN", 16.4307, 80.5681, 5, 40),
        # Route 108
        (br2.id, "PNBS Bus Stand", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
        (br2.id, "Tadepalli Canal", "TDP-CNL", 16.4730, 80.6075, 2, 12),
        (br2.id, "Mangalagiri Stand", "MGL-MAIN", 16.4307, 80.5681, 3, 24),
        (br2.id, "Mandadam Cross", "AMR-MDD", 16.4970, 80.5310, 4, 38),
        (br2.id, "VIT-AP University Gate", "VIT-AP", 16.4945, 80.4992, 5, 50),
        # Route 333
        (br3.id, "Guntur NTR Station", "GNT-NTR", 16.3067, 80.4365, 1, 0),
        (br3.id, "Kaza Toll Plaza", "KAZA-TL", 16.3824, 80.5256, 2, 18),
        (br3.id, "Mangalagiri Stand", "MGL-MAIN", 16.4307, 80.5681, 3, 32),
        (br3.id, "Tadepalli Junction", "TDP-JNC", 16.4694, 80.6083, 4, 42),
        (br3.id, "Benz Circle", "VJA-BENZ", 16.5008, 80.6540, 5, 55),
    ]
    for s in stops_data:
        db.add(
            PublicBusStop(
                route_id=s[0],
                stop_name=s[1],
                stop_code=s[2],
                latitude=s[3],
                longitude=s[4],
                stop_order=s[5],
                scheduled_offset_minutes=s[6],
            )
        )

    db.add_all(
        [
            PublicBus(
                bus_number="AP16Z-2221-DEMO",
                route_id=br1.id,
                current_lat=16.5008,
                current_lng=80.6540,
                speed_kmh=30.0,
                heading=210.0,
                occupancy_level="high",
                status="delayed",
                delay_minutes=12,
                data_source="SIMULATED_DEMO",
                last_updated=now,
            ),
            PublicBus(
                bus_number="AP16Z-2222-DEMO",
                route_id=br1.id,
                current_lat=16.4694,
                current_lng=80.6083,
                speed_kmh=34.0,
                heading=160.0,
                occupancy_level="moderate",
                status="on_time",
                delay_minutes=0,
                data_source="SIMULATED_DEMO",
                last_updated=now,
            ),
            PublicBus(
                bus_number="AP16Z-1081-DEMO",
                route_id=br2.id,
                current_lat=16.4307,
                current_lng=80.5681,
                speed_kmh=32.0,
                heading=310.0,
                occupancy_level="moderate",
                status="on_time",
                delay_minutes=0,
                data_source="SIMULATED_DEMO",
                last_updated=now,
            ),
            PublicBus(
                bus_number="AP07Z-3331-DEMO",
                route_id=br3.id,
                current_lat=16.3824,
                current_lng=80.5256,
                speed_kmh=36.0,
                heading=42.0,
                occupancy_level="low",
                status="on_time",
                delay_minutes=0,
                data_source="SIMULATED_DEMO",
                last_updated=now,
            ),
        ]
    )

    # 6. One Admin-Verified Disruption & Welcome Notification
    db.add(
        TransportDisruption(
            title="Peak-Hour Overcrowding & Delay on Route 222-DEMO (Benz Circle - KL University)",
            affected_area="Benz Circle -> Tadepalli -> Vaddeswaram",
            affected_route_id=br1.id,
            disruption_type="overcrowding",
            severity="high",
            source_label="ADMIN_VERIFIED (DEMO)",
            verification_status="verified",
            reported_by_user_id=admin.id,
            verified_by_admin_id=admin.id,
            description="Heavy morning student rush near Benz Circle; Smart Community Ride Mode is enabled to connect students with verified bike/car commuters.",
            is_active=True,
        )
    )
    db.add(
        Notification(
            user_id=student1_user.id,
            title="Smart Community Ride Mode Active",
            message="Route 222-DEMO is experiencing peak-hour delays near Benz Circle. Verified community rides are available along your corridor.",
            category="disruption",
            is_read=False,
        )
    )
    db.add(
        Notification(
            user_id=rider3_user.id,
            title="Verification Pending",
            message="Your rider profile and vehicle AP07BH3312 are queued for administrator verification.",
            category="verification",
            is_read=False,
        )
    )

    db.commit()


def upgrade_demo_bus_routes_and_geometries(db: Session) -> None:
    """
    Idempotently upgrades demo bus routes with complete verified corridor stops
    and OpenStreetMap OSRM road-snapped polylines (replaces 5-point straight lines).
    """
    enriched_corridors = {
        "222-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 2, 9),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 3, 15),
            ("Tadepalli Town", "TDP-TWN", 16.4803, 80.6186, 4, 20),
            ("Tadepalli Bypass Junction", "TDP-JNC", 16.4694, 80.6083, 5, 24),
            ("Kunchanapalli Cross", "KNC-CRS", 16.4620, 80.6174, 6, 28),
            ("Vaddeswaram Gate", "VDS-GT", 16.4470, 80.6115, 7, 32),
            ("KL University Main Gate", "KLU-MAIN", 16.4419, 80.6226, 8, 35),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 9, 44),
        ],
        "108-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 2, 6),
            ("Tadepalli Canal Bridge", "TDP-CNL", 16.4730, 80.6075, 3, 12),
            ("Atmakur Cross", "ATM-CRS", 16.4092, 80.5828, 4, 20),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 5, 25),
            ("SRM University AP Cross (Neerukonda)", "SRM-AP", 16.4632, 80.5064, 6, 36),
            ("Mandadam Cross, Amaravati", "AMR-MDD", 16.4970, 80.5310, 7, 43),
            ("VIT-AP University Gate, Inavolu", "VIT-AP", 16.4945, 80.4992, 8, 50),
        ],
        "333-DEMO": [
            ("NTR Bus Station, Guntur", "GNT-NTR", 16.3067, 80.4365, 1, 0),
            ("Kaza Toll Plaza", "KAZA-TL", 16.3824, 80.5256, 2, 18),
            ("Atmakur Bypass", "ATM-BYP", 16.4092, 80.5828, 3, 25),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 4, 32),
            ("Vaddeswaram Cross", "VDS-CRS", 16.4470, 80.6115, 5, 39),
            ("Tadepalli Town", "TDP-TWN", 16.4803, 80.6186, 6, 45),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 7, 50),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 8, 58),
        ],
        "155-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Potti Sriramulu College (PSCMRCET), Kothapeta", "VJA-PSCMR", 16.5235, 80.6137, 2, 6),
            ("PB Siddhartha College, Moghalrajpuram", "VJA-PBS", 16.5054, 80.6481, 3, 12),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 4, 16),
            ("Maris Stella College", "VJA-MSC", 16.5017, 80.6601, 5, 19),
            ("Andhra Loyola College", "VJA-ALC", 16.5098, 80.6600, 6, 23),
            ("Ramavarappadu Ring", "VJA-RMV", 16.5256, 80.6772, 7, 28),
            ("SRK Institute, Enikepadu", "VJA-SRK", 16.5161, 80.7014, 8, 33),
            ("VR Siddhartha & PVPSIT, Kanuru", "VJA-VRS", 16.4854, 80.6927, 9, 40),
            ("Dhanekula Institute, Ganguru", "VJA-DIET", 16.4686, 80.7390, 10, 48),
        ],
    }

    for route_no, stop_rows in enriched_corridors.items():
        route = db.query(PublicBusRoute).filter(PublicBusRoute.route_number == route_no).first()
        if not route:
            continue
        existing_stops = db.query(PublicBusStop).filter(PublicBusStop.route_id == route.id).all()
        if len(existing_stops) < len(stop_rows):
            db.query(PublicBusStop).filter(PublicBusStop.route_id == route.id).delete()
            for s in stop_rows:
                db.add(
                    PublicBusStop(
                        route_id=route.id,
                        stop_name=s[0],
                        stop_code=s[1],
                        latitude=s[2],
                        longitude=s[3],
                        stop_order=s[4],
                        scheduled_offset_minutes=s[5],
                    )
                )
            waypoints = [(s[2], s[3]) for s in stop_rows]
            road = get_road_route(waypoints, profile="driving")
            route.polyline_json = json.dumps(road["coordinates"])
        else:
            # Upgrade polyline to OSRM road geometry if currently <= 12 straight points
            try:
                pts = json.loads(route.polyline_json or "[]")
            except Exception:
                pts = []
            if len(pts) <= 12:
                waypoints = [(s[2], s[3]) for s in stop_rows]
                road = get_road_route(waypoints, profile="driving")
                if len(road["coordinates"]) > len(pts):
                    route.polyline_json = json.dumps(road["coordinates"])

    db.commit()
    seed_vijayawada_college_corridors(db)


def seed_vijayawada_college_corridors(db: Session) -> None:
    """
    Idempotently adds Vijayawada nearby colleges bus & community corridors
    (VR Siddhartha/PVPSIT Kanuru, Loyola, Maris Stella, PB Siddhartha, SRK Enikepadu, Dhanekula Ganguru).
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not db.query(PublicBusRoute).filter(PublicBusRoute.route_number == "155-DEMO").first():
        r155_coords = [
            [16.5082, 80.6186],  # PNBS
            [16.5008, 80.6540],  # Benz Circle
            [16.5098, 80.6600],  # Andhra Loyola College
            [16.4854, 80.6927],  # VR Siddhartha / PVPSIT Kanuru
            [16.4686, 80.7390],  # Dhanekula Ganguru
        ]
        br4 = PublicBusRoute(
            route_number="155-DEMO",
            route_name="PNBS - Benz Circle - Loyola - VR Siddhartha Kanuru - Dhanekula Ganguru",
            origin_name="PNBS Vijayawada",
            destination_name="Dhanekula Ganguru",
            operator_name="APSRTC (Simulated Demo Corridor)",
            schedule_summary="06:15 - 21:00 every 15 mins",
            frequency_minutes=15,
            estimated_duration_minutes=45,
            polyline_json=json.dumps(r155_coords),
            is_active=True,
        )
        db.add(br4)
        db.flush()

        for stop in [
            (br4.id, "PNBS Bus Stand", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            (br4.id, "Benz Circle", "VJA-BENZ", 16.5008, 80.6540, 2, 10),
            (br4.id, "Andhra Loyola College", "VJA-ALC", 16.5098, 80.6600, 3, 18),
            (br4.id, "VR Siddhartha & PVPSIT Kanuru", "VJA-VRS", 16.4854, 80.6927, 4, 30),
            (br4.id, "Dhanekula Institute Ganguru", "VJA-DIET", 16.4686, 80.7390, 5, 45),
        ]:
            db.add(
                PublicBusStop(
                    route_id=stop[0],
                    stop_name=stop[1],
                    stop_code=stop[2],
                    latitude=stop[3],
                    longitude=stop[4],
                    stop_order=stop[5],
                    scheduled_offset_minutes=stop[6],
                )
            )
        db.add(
            PublicBus(
                bus_number="AP16Z-1551-DEMO",
                route_id=br4.id,
                current_lat=16.5008,
                current_lng=80.6540,
                speed_kmh=29.0,
                heading=105.0,
                occupancy_level="moderate",
                status="on_time",
                delay_minutes=0,
                data_source="SIMULATED_DEMO",
                last_updated=now,
            )
        )

    # Community route serving Vijayawada inner colleges -> Kanuru -> Enikepadu -> Ganguru
    existing_cr = db.query(CommunityRoute).filter(
        CommunityRoute.title == "PNBS -> Loyola -> VR Siddhartha Kanuru -> SRK Enikepadu"
    ).first()
    if not existing_cr:
        rp = db.query(RiderProfile).filter(RiderProfile.verification_status == "approved").first()
        veh = db.query(Vehicle).filter(Vehicle.rider_id == rp.id).first() if rp else None
        if rp and veh:
            cr4 = CommunityRoute(
                rider_id=rp.id,
                vehicle_id=veh.id,
                title="PNBS -> Loyola -> VR Siddhartha Kanuru -> SRK Enikepadu",
                start_address="PNBS Bus Stand, Vijayawada",
                start_lat=16.5082,
                start_lng=80.6186,
                end_address="SRK Institute of Technology, Enikepadu",
                end_lat=16.5179,
                end_lng=80.7002,
                regular_days="Mon,Tue,Wed,Thu,Fri",
                departure_time="08:30",
                available_seats=1,
                is_paid=False,
                estimated_cost=Decimal("0.00"),
                legal_notice_accepted=True,
                is_active=True,
            )
            db.add(cr4)
            db.flush()
            for cp in [
                ("PB Siddhartha College, Moghalrajpuram", 16.5054, 80.6481, 1, 8),
                ("Andhra Loyola College, Vijayawada", 16.5098, 80.6600, 2, 12),
                ("VR Siddhartha & PVPSIT, Kanuru", 16.4854, 80.6927, 3, 20),
            ]:
                db.add(
                    CommunityRouteCheckpoint(
                        community_route_id=cr4.id,
                        checkpoint_name=cp[0],
                        latitude=cp[1],
                        longitude=cp[2],
                        checkpoint_order=cp[3],
                        estimated_offset_minutes=cp[4],
                    )
                )

    db.commit()


def upgrade_demo_bus_routes_and_geometries(db: Session) -> None:
    """
    Idempotently upgrades demo bus routes with complete verified corridor stops
    and OpenStreetMap OSRM road-snapped polylines (replaces 5-point straight lines).
    """
    enriched_corridors = {
        "222-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 2, 9),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 3, 15),
            ("Tadepalli Town", "TDP-TWN", 16.4803, 80.6186, 4, 20),
            ("Tadepalli Bypass Junction", "TDP-JNC", 16.4694, 80.6083, 5, 24),
            ("Kunchanapalli Cross", "KNC-CRS", 16.4620, 80.6174, 6, 28),
            ("Vaddeswaram Gate", "VDS-GT", 16.4470, 80.6115, 7, 32),
            ("KL University Main Gate", "KLU-MAIN", 16.4419, 80.6226, 8, 35),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 9, 44),
        ],
        "108-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 2, 6),
            ("Tadepalli Canal Bridge", "TDP-CNL", 16.4730, 80.6075, 3, 12),
            ("Atmakur Cross", "ATM-CRS", 16.4092, 80.5828, 4, 20),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 5, 25),
            ("SRM University AP Cross (Neerukonda)", "SRM-AP", 16.4632, 80.5064, 6, 36),
            ("Mandadam Cross, Amaravati", "AMR-MDD", 16.4970, 80.5310, 7, 43),
            ("VIT-AP University Gate, Inavolu", "VIT-AP", 16.4945, 80.4992, 8, 50),
        ],
        "333-DEMO": [
            ("NTR Bus Station, Guntur", "GNT-NTR", 16.3067, 80.4365, 1, 0),
            ("Kaza Toll Plaza", "KAZA-TL", 16.3824, 80.5256, 2, 18),
            ("Atmakur Bypass", "ATM-BYP", 16.4092, 80.5828, 3, 25),
            ("Mangalagiri Town Bus Stand", "MGL-MAIN", 16.4308, 80.5682, 4, 32),
            ("Vaddeswaram Cross", "VDS-CRS", 16.4470, 80.6115, 5, 39),
            ("Tadepalli Town", "TDP-TWN", 16.4803, 80.6186, 6, 45),
            ("Varadhi Junction", "VJA-VRD", 16.5000, 80.6050, 7, 50),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 8, 58),
        ],
        "155-DEMO": [
            ("PNBS Bus Stand, Vijayawada", "VJA-PNBS", 16.5082, 80.6186, 1, 0),
            ("Potti Sriramulu College (PSCMRCET), Kothapeta", "VJA-PSCMR", 16.5235, 80.6137, 2, 6),
            ("PB Siddhartha College, Moghalrajpuram", "VJA-PBS", 16.5054, 80.6481, 3, 12),
            ("Benz Circle, Vijayawada", "VJA-BENZ", 16.5008, 80.6540, 4, 16),
            ("Maris Stella College", "VJA-MSC", 16.5017, 80.6601, 5, 19),
            ("Andhra Loyola College", "VJA-ALC", 16.5098, 80.6600, 6, 23),
            ("Ramavarappadu Ring", "VJA-RMV", 16.5256, 80.6772, 7, 28),
            ("SRK Institute, Enikepadu", "VJA-SRK", 16.5161, 80.7014, 8, 33),
            ("VR Siddhartha & PVPSIT, Kanuru", "VJA-VRS", 16.4854, 80.6927, 9, 40),
            ("Dhanekula Institute, Ganguru", "VJA-DIET", 16.4686, 80.7390, 10, 48),
        ],
    }

    for route_no, stop_rows in enriched_corridors.items():
        route = db.query(PublicBusRoute).filter(PublicBusRoute.route_number == route_no).first()
        if not route:
            continue
        existing_stops = db.query(PublicBusStop).filter(PublicBusStop.route_id == route.id).all()
        if len(existing_stops) < len(stop_rows):
            db.query(PublicBusStop).filter(PublicBusStop.route_id == route.id).delete()
            for s in stop_rows:
                db.add(
                    PublicBusStop(
                        route_id=route.id,
                        stop_name=s[0],
                        stop_code=s[1],
                        latitude=s[2],
                        longitude=s[3],
                        stop_order=s[4],
                        scheduled_offset_minutes=s[5],
                    )
                )
            waypoints = [(s[2], s[3]) for s in stop_rows]
            road = get_road_route(waypoints, profile="driving")
            route.polyline_json = json.dumps(road["coordinates"])
        else:
            # Upgrade polyline to OSRM road geometry if currently <= 12 straight points
            try:
                pts = json.loads(route.polyline_json or "[]")
            except Exception:
                pts = []
            if len(pts) <= 12:
                waypoints = [(s[2], s[3]) for s in stop_rows]
                road = get_road_route(waypoints, profile="driving")
                if len(road["coordinates"]) > len(pts):
                    route.polyline_json = json.dumps(road["coordinates"])

    db.commit()
