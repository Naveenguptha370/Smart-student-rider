-- ============================================================================
-- AI-Powered Smart Student Transportation and Community Ride-Sharing System
-- Microsoft SQL Server (T-SQL) Normalized Database Schema
-- 25 Core Entities with PKs, FKs, Unique Constraints, Indexes, and Check Constraints
-- ============================================================================

IF DB_ID('SmartStudentTransportDB') IS NULL
BEGIN
    CREATE DATABASE SmartStudentTransportDB;
END
GO

USE SmartStudentTransportDB;
GO

-- 1. Users
IF OBJECT_ID('dbo.Users', 'U') IS NULL
CREATE TABLE dbo.Users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    email NVARCHAR(255) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    full_name NVARCHAR(150) NOT NULL,
    phone NVARCHAR(25) NOT NULL,
    role NVARCHAR(20) NOT NULL CHECK (role IN ('student', 'rider', 'admin')),
    is_active BIT NOT NULL DEFAULT 1,
    is_suspended BIT NOT NULL DEFAULT 0,
    is_verified BIT NOT NULL DEFAULT 0,
    location_consent BIT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_Users_Role ON dbo.Users(role);
GO

-- 2. StudentProfiles
IF OBJECT_ID('dbo.StudentProfiles', 'U') IS NULL
CREATE TABLE dbo.StudentProfiles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL UNIQUE REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    college_name NVARCHAR(200) NULL,
    student_id_number NVARCHAR(80) NULL,
    department NVARCHAR(120) NULL,
    home_address NVARCHAR(300) NULL,
    home_lat FLOAT NULL,
    home_lng FLOAT NULL,
    destination_address NVARCHAR(300) NULL,
    destination_lat FLOAT NULL,
    destination_lng FLOAT NULL,
    average_rating FLOAT NOT NULL DEFAULT 5.0,
    total_ratings INT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 3. RiderProfiles
IF OBJECT_ID('dbo.RiderProfiles', 'U') IS NULL
CREATE TABLE dbo.RiderProfiles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL UNIQUE REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    license_number NVARCHAR(80) NULL,
    id_document_type NVARCHAR(50) NULL,
    id_document_number NVARCHAR(80) NULL,
    verification_status NVARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'approved', 'rejected')),
    is_available BIT NOT NULL DEFAULT 0,
    current_lat FLOAT NULL,
    current_lng FLOAT NULL,
    average_rating FLOAT NOT NULL DEFAULT 5.0,
    total_ratings INT NOT NULL DEFAULT 0,
    total_completed_rides INT NOT NULL DEFAULT 0,
    simulated_earnings DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_RiderProfiles_Verification ON dbo.RiderProfiles(verification_status, is_available);
GO

-- 4. Vehicles
IF OBJECT_ID('dbo.Vehicles', 'U') IS NULL
CREATE TABLE dbo.Vehicles (
    id INT IDENTITY(1,1) PRIMARY KEY,
    rider_id INT NOT NULL REFERENCES dbo.RiderProfiles(id) ON DELETE NO ACTION,
    vehicle_type NVARCHAR(20) NOT NULL CHECK (vehicle_type IN ('bike', 'car', 'scooter', 'auto')),
    make_model NVARCHAR(120) NOT NULL,
    registration_number NVARCHAR(40) NOT NULL UNIQUE,
    color NVARCHAR(40) NULL,
    seating_capacity INT NOT NULL CHECK (seating_capacity BETWEEN 1 AND 8),
    is_verified BIT NOT NULL DEFAULT 0,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_Vehicles_RiderId ON dbo.Vehicles(rider_id);
GO

-- 5. VehicleDocuments
IF OBJECT_ID('dbo.VehicleDocuments', 'U') IS NULL
CREATE TABLE dbo.VehicleDocuments (
    id INT IDENTITY(1,1) PRIMARY KEY,
    vehicle_id INT NOT NULL REFERENCES dbo.Vehicles(id) ON DELETE NO ACTION,
    document_type NVARCHAR(50) NOT NULL CHECK (document_type IN ('rc', 'insurance', 'license', 'puc', 'id_proof')),
    document_reference NVARCHAR(200) NOT NULL,
    file_path NVARCHAR(300) NULL,
    verification_status NVARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'approved', 'rejected')),
    notes NVARCHAR(500) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 6. VerificationRequests
IF OBJECT_ID('dbo.VerificationRequests', 'U') IS NULL
CREATE TABLE dbo.VerificationRequests (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    rider_profile_id INT NULL REFERENCES dbo.RiderProfiles(id) ON DELETE NO ACTION,
    vehicle_id INT NULL REFERENCES dbo.Vehicles(id) ON DELETE NO ACTION,
    request_type NVARCHAR(40) NOT NULL,
    status NVARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewed_by INT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    reviewer_notes NVARCHAR(500) NULL,
    reviewed_at DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_VerificationRequests_Status ON dbo.VerificationRequests(status);
GO

-- 7. PublicBusRoutes
IF OBJECT_ID('dbo.PublicBusRoutes', 'U') IS NULL
CREATE TABLE dbo.PublicBusRoutes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    route_number NVARCHAR(30) NOT NULL UNIQUE,
    route_name NVARCHAR(200) NOT NULL,
    origin_name NVARCHAR(150) NOT NULL,
    destination_name NVARCHAR(150) NOT NULL,
    operator_name NVARCHAR(100) NOT NULL DEFAULT 'APSRTC (Demo Corridor)',
    schedule_summary NVARCHAR(255) NOT NULL,
    frequency_minutes INT NOT NULL DEFAULT 20,
    estimated_duration_minutes INT NOT NULL DEFAULT 45,
    polyline_json NVARCHAR(MAX) NULL,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 8. PublicBusStops
IF OBJECT_ID('dbo.PublicBusStops', 'U') IS NULL
CREATE TABLE dbo.PublicBusStops (
    id INT IDENTITY(1,1) PRIMARY KEY,
    route_id INT NOT NULL REFERENCES dbo.PublicBusRoutes(id) ON DELETE NO ACTION,
    stop_name NVARCHAR(150) NOT NULL,
    stop_code NVARCHAR(40) NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    stop_order INT NOT NULL,
    scheduled_offset_minutes INT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_PublicBusStops_RouteOrder ON dbo.PublicBusStops(route_id, stop_order);
GO

-- 9. PublicBuses
IF OBJECT_ID('dbo.PublicBuses', 'U') IS NULL
CREATE TABLE dbo.PublicBuses (
    id INT IDENTITY(1,1) PRIMARY KEY,
    bus_number NVARCHAR(40) NOT NULL UNIQUE,
    route_id INT NOT NULL REFERENCES dbo.PublicBusRoutes(id) ON DELETE NO ACTION,
    current_lat FLOAT NULL,
    current_lng FLOAT NULL,
    speed_kmh FLOAT NOT NULL DEFAULT 0,
    heading FLOAT NOT NULL DEFAULT 0,
    occupancy_level NVARCHAR(30) NOT NULL DEFAULT 'moderate',
    status NVARCHAR(30) NOT NULL DEFAULT 'on_time',
    delay_minutes INT NOT NULL DEFAULT 0,
    data_source NVARCHAR(50) NOT NULL DEFAULT 'SIMULATED_DEMO',
    last_updated DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 10. BusLocationHistory
IF OBJECT_ID('dbo.BusLocationHistory', 'U') IS NULL
CREATE TABLE dbo.BusLocationHistory (
    id INT IDENTITY(1,1) PRIMARY KEY,
    bus_id INT NOT NULL REFERENCES dbo.PublicBuses(id) ON DELETE NO ACTION,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    speed_kmh FLOAT NULL,
    data_source NVARCHAR(50) NOT NULL DEFAULT 'SIMULATED_DEMO',
    recorded_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_BusLocationHistory_BusTime ON dbo.BusLocationHistory(bus_id, recorded_at DESC);
GO

-- 11. CommunityRoutes
IF OBJECT_ID('dbo.CommunityRoutes', 'U') IS NULL
CREATE TABLE dbo.CommunityRoutes (
    id INT IDENTITY(1,1) PRIMARY KEY,
    rider_id INT NOT NULL REFERENCES dbo.RiderProfiles(id) ON DELETE NO ACTION,
    vehicle_id INT NOT NULL REFERENCES dbo.Vehicles(id) ON DELETE NO ACTION,
    title NVARCHAR(150) NOT NULL,
    start_address NVARCHAR(255) NOT NULL,
    start_lat FLOAT NOT NULL,
    start_lng FLOAT NOT NULL,
    end_address NVARCHAR(255) NOT NULL,
    end_lat FLOAT NOT NULL,
    end_lng FLOAT NOT NULL,
    regular_days NVARCHAR(100) NOT NULL,
    departure_time NVARCHAR(20) NOT NULL,
    available_seats INT NOT NULL CHECK (available_seats >= 0),
    is_paid BIT NOT NULL DEFAULT 0,
    estimated_cost DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    legal_notice_accepted BIT NOT NULL DEFAULT 1,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_CommunityRoutes_Active ON dbo.CommunityRoutes(is_active, rider_id);
GO

-- 12. CommunityRouteCheckpoints
IF OBJECT_ID('dbo.CommunityRouteCheckpoints', 'U') IS NULL
CREATE TABLE dbo.CommunityRouteCheckpoints (
    id INT IDENTITY(1,1) PRIMARY KEY,
    community_route_id INT NOT NULL REFERENCES dbo.CommunityRoutes(id) ON DELETE NO ACTION,
    checkpoint_name NVARCHAR(150) NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    checkpoint_order INT NOT NULL,
    estimated_offset_minutes INT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_Checkpoints_RouteOrder ON dbo.CommunityRouteCheckpoints(community_route_id, checkpoint_order);
GO

-- 13. RideRequests
IF OBJECT_ID('dbo.RideRequests', 'U') IS NULL
CREATE TABLE dbo.RideRequests (
    id INT IDENTITY(1,1) PRIMARY KEY,
    student_id INT NOT NULL REFERENCES dbo.StudentProfiles(id) ON DELETE NO ACTION,
    pickup_address NVARCHAR(255) NOT NULL,
    pickup_lat FLOAT NOT NULL,
    pickup_lng FLOAT NOT NULL,
    drop_address NVARCHAR(255) NOT NULL,
    drop_lat FLOAT NOT NULL,
    drop_lng FLOAT NOT NULL,
    preferred_time NVARCHAR(30) NOT NULL,
    vehicle_preference NVARCHAR(30) NOT NULL DEFAULT 'any',
    status NVARCHAR(30) NOT NULL DEFAULT 'searching',
    is_disruption_mode BIT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 14. CommunityRides
IF OBJECT_ID('dbo.CommunityRides', 'U') IS NULL
CREATE TABLE dbo.CommunityRides (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_request_id INT NULL REFERENCES dbo.RideRequests(id) ON DELETE NO ACTION,
    community_route_id INT NULL REFERENCES dbo.CommunityRoutes(id) ON DELETE NO ACTION,
    rider_id INT NOT NULL REFERENCES dbo.RiderProfiles(id) ON DELETE NO ACTION,
    student_id INT NOT NULL REFERENCES dbo.StudentProfiles(id) ON DELETE NO ACTION,
    vehicle_id INT NOT NULL REFERENCES dbo.Vehicles(id) ON DELETE NO ACTION,
    pickup_address NVARCHAR(255) NOT NULL,
    pickup_lat FLOAT NOT NULL,
    pickup_lng FLOAT NOT NULL,
    drop_address NVARCHAR(255) NOT NULL,
    drop_lat FLOAT NOT NULL,
    drop_lng FLOAT NOT NULL,
    matched_checkpoint_name NVARCHAR(150) NULL,
    matching_score FLOAT NOT NULL DEFAULT 0,
    estimated_distance_km FLOAT NOT NULL DEFAULT 0,
    estimated_eta_minutes INT NOT NULL DEFAULT 0,
    estimated_cost DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    is_paid BIT NOT NULL DEFAULT 0,
    status NVARCHAR(30) NOT NULL DEFAULT 'requested' CHECK (status IN ('requested', 'accepted', 'otp_verified', 'in_progress', 'completed', 'cancelled', 'rejected')),
    rider_current_lat FLOAT NULL,
    rider_current_lng FLOAT NULL,
    location_last_updated DATETIME2 NULL,
    cancellation_reason NVARCHAR(300) NULL,
    started_at DATETIME2 NULL,
    completed_at DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_CommunityRides_Status ON dbo.CommunityRides(status, rider_id, student_id);
GO

-- 15. RidePassengers
IF OBJECT_ID('dbo.RidePassengers', 'U') IS NULL
CREATE TABLE dbo.RidePassengers (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_id INT NOT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    student_id INT NOT NULL REFERENCES dbo.StudentProfiles(id) ON DELETE NO ACTION,
    seats_booked INT NOT NULL DEFAULT 1,
    pickup_confirmed BIT NOT NULL DEFAULT 0,
    status NVARCHAR(30) NOT NULL DEFAULT 'booked',
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 16. RideLocationHistory
IF OBJECT_ID('dbo.RideLocationHistory', 'U') IS NULL
CREATE TABLE dbo.RideLocationHistory (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_id INT NOT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    speed_kmh FLOAT NULL,
    recorded_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_RideLocationHistory_RideTime ON dbo.RideLocationHistory(ride_id, recorded_at DESC);
GO

-- 17. RideOTP
IF OBJECT_ID('dbo.RideOTP', 'U') IS NULL
CREATE TABLE dbo.RideOTP (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_id INT NOT NULL UNIQUE REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    otp_hash NVARCHAR(255) NOT NULL,
    otp_code_encrypted NVARCHAR(120) NULL,
    failed_attempts INT NOT NULL DEFAULT 0,
    max_attempts INT NOT NULL DEFAULT 5,
    is_verified BIT NOT NULL DEFAULT 0,
    is_locked BIT NOT NULL DEFAULT 0,
    expires_at DATETIME2 NOT NULL,
    verified_at DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 18. Payments
IF OBJECT_ID('dbo.Payments', 'U') IS NULL
CREATE TABLE dbo.Payments (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_id INT NOT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    payer_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    payee_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    platform_commission DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    payment_mode NVARCHAR(30) NOT NULL DEFAULT 'free',
    payment_status NVARCHAR(30) NOT NULL DEFAULT 'completed',
    is_demo_transaction BIT NOT NULL DEFAULT 1,
    transaction_ref NVARCHAR(80) NOT NULL UNIQUE,
    legal_note NVARCHAR(255) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 19. Ratings
IF OBJECT_ID('dbo.Ratings', 'U') IS NULL
CREATE TABLE dbo.Ratings (
    id INT IDENTITY(1,1) PRIMARY KEY,
    ride_id INT NOT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    reviewer_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    reviewee_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment NVARCHAR(500) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Ratings_RideReviewer UNIQUE (ride_id, reviewer_user_id)
);
GO

-- 20. Notifications
IF OBJECT_ID('dbo.Notifications', 'U') IS NULL
CREATE TABLE dbo.Notifications (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    title NVARCHAR(150) NOT NULL,
    message NVARCHAR(500) NOT NULL,
    category NVARCHAR(40) NOT NULL,
    is_read BIT NOT NULL DEFAULT 0,
    related_entity_id INT NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_Notifications_UserRead ON dbo.Notifications(user_id, is_read, created_at DESC);
GO

-- 21. EmergencyContacts
IF OBJECT_ID('dbo.EmergencyContacts', 'U') IS NULL
CREATE TABLE dbo.EmergencyContacts (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    contact_name NVARCHAR(120) NOT NULL,
    relationship NVARCHAR(60) NOT NULL,
    phone NVARCHAR(25) NOT NULL,
    email NVARCHAR(255) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 22. SOSIncidents
IF OBJECT_ID('dbo.SOSIncidents', 'U') IS NULL
CREATE TABLE dbo.SOSIncidents (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    ride_id INT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    latitude FLOAT NULL,
    longitude FLOAT NULL,
    message NVARCHAR(500) NOT NULL,
    notified_contacts_count INT NOT NULL DEFAULT 0,
    escalation_status NVARCHAR(40) NOT NULL DEFAULT 'active' CHECK (escalation_status IN ('active', 'acknowledged', 'resolved')),
    disclaimer NVARCHAR(300) NOT NULL,
    resolved_by INT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    resolved_at DATETIME2 NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 23. Reports
IF OBJECT_ID('dbo.Reports', 'U') IS NULL
CREATE TABLE dbo.Reports (
    id INT IDENTITY(1,1) PRIMARY KEY,
    reporter_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    reported_user_id INT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    ride_id INT NULL REFERENCES dbo.CommunityRides(id) ON DELETE NO ACTION,
    category NVARCHAR(50) NOT NULL,
    description NVARCHAR(1000) NOT NULL,
    status NVARCHAR(30) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'investigating', 'resolved', 'dismissed')),
    admin_notes NVARCHAR(500) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 24. TransportDisruptions
IF OBJECT_ID('dbo.TransportDisruptions', 'U') IS NULL
CREATE TABLE dbo.TransportDisruptions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    title NVARCHAR(200) NOT NULL,
    affected_area NVARCHAR(200) NOT NULL,
    affected_route_id INT NULL REFERENCES dbo.PublicBusRoutes(id) ON DELETE NO ACTION,
    disruption_type NVARCHAR(50) NOT NULL,
    severity NVARCHAR(30) NOT NULL DEFAULT 'moderate',
    source_label NVARCHAR(60) NOT NULL DEFAULT 'ADMIN_VERIFIED',
    verification_status NVARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'resolved', 'rejected')),
    reported_by_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    verified_by_admin_id INT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    description NVARCHAR(600) NOT NULL,
    is_active BIT NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 25. AdminActivityLogs
IF OBJECT_ID('dbo.AdminActivityLogs', 'U') IS NULL
CREATE TABLE dbo.AdminActivityLogs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    admin_user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    action NVARCHAR(100) NOT NULL,
    target_entity NVARCHAR(80) NOT NULL,
    target_id INT NULL,
    details NVARCHAR(500) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

-- 26. SavedCorridors (Multiple Regular Student Commute Corridors & Preferences)
IF OBJECT_ID('dbo.SavedCorridors', 'U') IS NULL
CREATE TABLE dbo.SavedCorridors (
    id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL REFERENCES dbo.Users(id) ON DELETE NO ACTION,
    label NVARCHAR(100) NOT NULL,
    origin_address NVARCHAR(255) NOT NULL,
    origin_lat FLOAT NOT NULL,
    origin_lng FLOAT NOT NULL,
    destination_address NVARCHAR(255) NOT NULL,
    destination_lat FLOAT NOT NULL,
    destination_lng FLOAT NOT NULL,
    preferred_mode NVARCHAR(30) NOT NULL DEFAULT 'any',
    preferred_time NVARCHAR(20) NOT NULL DEFAULT '08:30',
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_SavedCorridors_User ON dbo.SavedCorridors(user_id);
GO
