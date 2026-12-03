# Database Entity-Relationship Diagram (Microsoft SQL Server)

The database `SmartStudentTransportDB` consists of 25 normalized tables with foreign keys configured with `ON DELETE NO ACTION` to prevent SQL Server multiple-cascade-path errors.

```mermaid
erDiagram
    Users ||--o| StudentProfiles : "has student profile"
    Users ||--o| RiderProfiles : "has rider profile"
    Users ||--o{ EmergencyContacts : "owns"
    Users ||--o{ Notifications : "receives"
    Users ||--o{ SOSIncidents : "triggers"
    Users ||--o{ Reports : "submits"
    Users ||--o{ AdminActivityLogs : "audits"

    RiderProfiles ||--o{ Vehicles : "owns"
    RiderProfiles ||--o{ CommunityRoutes : "publishes"
    Vehicles ||--o{ VehicleDocuments : "has documents"
    Vehicles ||--o{ CommunityRoutes : "used on"

    PublicBusRoutes ||--o{ PublicBusStops : "contains ordered"
    PublicBusRoutes ||--o{ PublicBuses : "operates"
    PublicBuses ||--o{ BusLocationHistory : "logs telemetry"
    PublicBusRoutes ||--o{ TransportDisruptions : "affected by"

    CommunityRoutes ||--o{ CommunityRouteCheckpoints : "contains"
    StudentProfiles ||--o{ RideRequests : "creates"
    CommunityRoutes ||--o{ CommunityRides : "fulfills"
    RiderProfiles ||--o{ CommunityRides : "drives"
    StudentProfiles ||--o{ CommunityRides : "boards"

    CommunityRides ||--o{ RidePassengers : "tracks seats"
    CommunityRides ||--o{ RideLocationHistory : "logs GPS"
    CommunityRides ||--|| RideOTP : "verifies pickup"
    CommunityRides ||--o{ Payments : "logs demo txn"
    CommunityRides ||--o{ Ratings : "reviewed via"
```
