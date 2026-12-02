# RoadShield — Smart Integrated Road Safety Intelligence & Decision Support System

**Pilot Study Area:** Agra, Uttar Pradesh, India  
**Scope:** Two-Semester B.Tech Major Project (Data Engineering → Geospatial Analysis → Explainable Risk Intelligence → Decision Support → Simulation → Authority Dashboard)

---

## Architecture Overview

1. **Data Pipeline (`data-pipeline/`):** Reproducible extraction/enrichment of the Agra OSM road network (`data/processed/agra_road_segments.gpkg`, 124,569 edges) and macro accident baseline (`data/processed/cleaned_agra_accidents.csv`), preserving data completeness flags, graph node-degree junction metrics, and a calibrated 3-tier explainable infrastructure risk engine.
2. **Database (`docker-compose.yml`):** PostgreSQL 16 + PostGIS 3.4 spatial storage (`DATABASE_URL` configurable, with zero-config local SQLite/bbox fallback for rapid development).
3. **Backend (`backend/`):** FastAPI + SQLAlchemy + NetworkX routing + deterministic Experiment Lab simulation engine (Speed Management, Route Comparison, Traffic Volume, Lane Closure, Signal Timing) + Authority Hazard Workflow APIs.
4. **Frontend (`frontend/`):** React + Vite + TypeScript + Tailwind CSS + React-Leaflet + Recharts featuring:
   - **Overview & Methodology**
   - **Live Road Risk Map** (viewport/zoom-filtered Agra segments, segment inspector, 3 real OSM-backed routes, animated vehicle & live speed slider)
   - **Experiment Lab** (baseline vs. modified interactive scenarios with charts & assumptions)
   - **Authority Dashboard** (admin login, pending → verified → resolved hazard lifecycle, maintenance prioritization)

---

## Quick Start (Local Development)

### 1. Optional: Start PostGIS via Docker
```bash
docker compose up -d
```

### 2. Backend Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
python data-pipeline/build_roadshield_dataset.py
python backend/seed_db.py
uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## Data Attribution & Guardrails
- **Road Network:** © OpenStreetMap contributors ([ODbL](https://opendatacommons.org/licenses/odbl/)).
- **Historical Accidents:** National Crime Records Bureau (NCRB) / MoRTH macro city-level records (2017–2021). City-level aggregates are never assigned to individual road segments.
- **Simulated vs. Live Data:** Vehicle speed, traffic volume scenarios, and initial hazard demonstrations are explicitly labeled as **Simulated / Demonstration** — never presented as live telemetry or real-world crash reductions.
