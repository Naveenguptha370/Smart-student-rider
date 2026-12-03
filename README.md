# AI-Powered Smart Student Transportation & Community Ride-Sharing System

A production-oriented, full-stack student mobility platform built with **React + Vite + Tailwind CSS + Leaflet**, **FastAPI + SQLAlchemy + PyODBC**, **Scikit-learn**, and **Microsoft SQL Server**.

## 1. System Architecture

```mermaid
flowchart TB
    FE["React + Vite + Tailwind + Leaflet Frontend"] -->|REST + JWT + WebSockets| API["FastAPI Backend"]
    API --> AUTH["Argon2 + JWT + RBAC + Rate Limiter"]
    API --> BUS["Public Bus Service (Official Adapter / SIMULATED_DEMO)"]
    API --> MATCH["Checkpoint Geospatial Matching Engine (0-100)"]
    API --> ML["Scikit-learn RandomForest Demand Predictor & Recommender"]
    API --> LIVE["WebSocket Live GPS + Ride OTP + SOS Safety"]
    AUTH --> DB["Microsoft SQL Server (26 Normalized Tables)"]
    BUS --> DB
    MATCH --> DB
    LIVE --> DB
```

## 2. Quick Windows PowerShell Setup

### Prerequisites
- Python 3.12+
- Node.js 20+ & npm
- Microsoft SQL Server (Express or Standard) + ODBC Driver 18 for SQL Server

### Step 1: Create Database & Apply Schema
```powershell
sqlcmd -S ".\SQLEXPRESS" -E -C -i database\schema.sql
```

### Step 2: Configure & Start FastAPI Backend
```powershell
Copy-Item .env.example backend\.env
# Edit backend\.env to set a strong random JWT_SECRET_KEY
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Swagger API Documentation: `http://127.0.0.1:8000/docs`

### Step 3: Start React Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open: `http://localhost:5173`

## 3. Pre-Seeded Evaluation Accounts

| Role | Email | Password |
|---|---|---|
| **Student** (KL University) | `ananya.student@klu.edu.in` | `Student@1234` |
| **Student** (VIT-AP) | `rahul.student@vitap.ac.in` | `Student@1234` |
| **Verified Bike Rider** | `karthik.rider@community.in` | `Rider@1234` |
| **Verified Car Rider** | `priya.rider@community.in` | `Rider@1234` |
| **Pending Rider** (for Admin test) | `suresh.rider@community.in` | `Rider@1234` |
| **Administrator** | `admin@smarttransport.edu.in` | `Admin@1234` |

## 4. Automated Verification & CI

- **Backend Tests:** `.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v`
- **Frontend Production Build:** `npm --prefix frontend run build`
- **CI Pipeline:** [ci.yml](.github/workflows/ci.yml) runs backend bytecode/pytest checks and frontend production builds on pushes and pull requests to `main`.

## 5. Important Honesty & Compliance Notes
- **Public Bus Telemetry**: Without an authorized APSRTC / GTFS-Realtime feed credential, all bus locations run via `SimulatedAPSRTCFeedAdapter` and are explicitly tagged `SIMULATED_DEMO`.
- **AI vs Rule Engine**: Community ride matching uses a transparent configurable weighted geospatial scoring model (`0.35` route similarity, `0.20` pickup proximity, `0.20` time, `0.15` destination, `0.10` rating). Demand forecasting uses a trained `Scikit-learn RandomForestRegressor` evaluated on a held-out 20% test split.
- **Payments**: All transactions are marked `is_demo_transaction=True` (`DEMO SIMULATION ONLY`). Charging passengers in private vehicles requires compliance with local state transport permit laws.
- **SOS Alerts**: Records incidents in-app and notifies designated emergency contacts and platform administrators; it does not dispatch police/112 without an external gateway.
