# Final-Year Engineering Project Documentation, Presentation Outline & Demo Script

## 1. Project Report Chapters Outline
1. **Abstract & Problem Statement**: Bridging the gap between overcrowded/delayed public student transit and under-utilized seats on daily commuter bikes and cars.
2. **Literature & Existing Systems Survey**: Public bus tracking (GTFS-RT / APSRTC concepts), commercial ride-hailing vs. verified campus community carpooling/bikepooling.
3. **System Architecture & Technology Stack**: React 18 + Leaflet/OSM, FastAPI + WebSockets, Microsoft SQL Server (26 normalized tables), Argon2 + JWT RBAC, Scikit-learn RandomForestRegressor.
4. **Database Design**: 3NF schema (`database/schema.sql`) and ER diagram (`database/erd.md`).
5. **Core Modules Implementation**:
   - Public Transport Module & Modular Feed Adapter (`SimulatedAPSRTCFeedAdapter` + `AuthorizedGTFSRealtimeAdapter`).
   - Checkpoint-Based Geospatial Matching Engine (segment distance + directional overlap + configurable weights).
   - Smart Community Ride Mode (admin-verified transport disruptions expanding matching & alerting students).
   - Safety & Security: Argon2 hashing, JWT RBAC, 6-digit Ride OTP with 5-attempt lockout, SOS workflow, and location consent enforcement.
   - AI/ML Services: `RandomForestRegressor` demand prediction with MAE & R² evaluation, ETA estimation, and multi-modal route recommendation.
6. **Testing & Validation**: Automated pytest suites (`backend/tests/test_platform.py`, `test_security_and_validation.py`, `test_auth_and_admin_endpoints.py`, `test_services.py`, `test_realtime_ws.py`) verifying auth lifecycle, RBAC, rate-limiter/cache bounds, bus stale detection, feed fallback, end-to-end ride lifecycle, OTP lockout, WebSocket broadcasts, SOS, disruption verification, matching engine, and ML predictions.

## 2. Live Demonstration Workflow (5-Minute Viva / Jury Demo)
1. **Public Transport & Disruption Mode**: Open `/buses`, show live moving `SIMULATED_DEMO` buses along Vijayawada–KL University–VIT-AP corridors, stale detection, and route search.
2. **Student Ride Search & Smart Matching**: Sign in as `ananya.student@klu.edu.in`, go to `/rides/search`, search Benz Circle → KL University, inspect the 0–100 score breakdown bars, and click **Request This Ride**.
3. **Rider Acceptance & OTP Security**: Sign in as `karthik.rider@community.in`, accept the request on `/rider/dashboard`, note that the rider cannot see the student's OTP, switch back to Student to read the 6-digit OTP, then verify OTP as Rider and start the ride.
4. **Live GPS Tracking & SOS**: Push live GPS steps on `/rides/{id}`, observe the marker & ETA update on the Leaflet map, demonstrate SOS logging on `/sos`, then complete the ride to verify GPS sharing stops and a `DEMO` payment receipt is logged.
5. **Admin Governance & AI Forecast**: Sign in as `admin@smarttransport.edu.in`, approve pending rider `suresh.rider@community.in` in `/admin/verifications`, and run the Scikit-learn Demand Predictor on `/admin/dashboard`.
