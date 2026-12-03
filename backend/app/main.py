from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.routers import (
    admin,
    ai,
    auth,
    buses,
    disruptions,
    journey,
    location,
    notifications,
    riders,
    rides,
    safety,
    students,
    vehicles,
)
from app.services.seed import (
    seed_initial_data,
    seed_vijayawada_college_corridors,
    upgrade_demo_bus_routes_and_geometries,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_runtime_security()
    # Ensure ORM metadata tables exist and seed initial demo data idempotently
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
        seed_vijayawada_college_corridors(db)
        upgrade_demo_bus_routes_and_geometries(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Unified Smart Student Transportation Platform combining Public Bus Tracking "
        "(modular official feed adapter + clearly labelled SIMULATED_DEMO mode) and "
        "Verified Community Ride-Sharing with AI/ML Demand Forecasting, Checkpoint Matching, "
        "Live GPS Tracking, OTP Verification, and SOS Safety."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(riders.router)
app.include_router(vehicles.router)
app.include_router(buses.router)
app.include_router(rides.router)
app.include_router(location.router)
app.include_router(safety.router)
app.include_router(disruptions.router)
app.include_router(ai.router)
app.include_router(journey.router)
app.include_router(notifications.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "database": "Microsoft SQL Server",
        "official_bus_feed_enabled": settings.ENABLE_OFFICIAL_BUS_FEED,
        "bus_data_mode": settings.OFFICIAL_BUS_FEED_PROVIDER if settings.ENABLE_OFFICIAL_BUS_FEED else "SIMULATED_DEMO",
    }
