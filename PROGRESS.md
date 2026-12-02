# RoadShield — Master Progress Tracker

Maintained across Semester 1 (Phases 1–10) and Semester 2 (Phases 11–18).

## Semester 1 — Completed & Verified
- [x] **Phase 1–2:** Problem validation, 4-module architecture, Agra pilot scope, OSM network (`124,569` segments) & NCRB macro accident baseline (`2017–2021`).
- [x] **Phase 3–4:** Reproducible enrichment pipeline (`data-pipeline/build_roadshield_dataset.py`), completeness flags, graph node-degree junction density, urban pilot tagging (`98,319` urban edges), and calibrated 3-tier (`Low` / `Medium` / `High`) explainable risk engine (`docs/RISK_ENGINE_METHODOLOGY.md`).
- [x] **Phase 5:** Interactive React + Leaflet Agra Road Risk Map with viewport/zoom filtering, risk legend, browser geolocation, hazard markers, and full Segment Inspector.
- [x] **Phase 6:** NetworkX routing generating 3 real Agra OSM demonstration routes (`route_a`, `route_b`, `route_c`) plus custom click-to-route comparison.
- [x] **Phase 7:** Moving simulated vehicle along real route geometry with interactive speed slider (`20–100 km/h`) and live segment-aware safety advisories.
- [x] **Phase 8:** Experiment Lab with deterministic Baseline-vs-Modified scenarios (Speed Management, Route Comparison, BPR Traffic Variation, Lane Closure, Webster Signal Timing) + charts & saved run history.
- [x] **Phase 9:** FastAPI backend + SQLAlchemy spatial storage (`docker-compose.yml` for PostgreSQL 16 + PostGIS 3.4, plus zero-config SQLite bbox fallback for local runs).
- [x] **Phase 10 (Local Verification):** Automated `pytest` integration suite (5/5 passing) and TypeScript/Vite production frontend build passing.

## Remaining Optional / Production Polish for Semester 1
- [ ] Start Docker Desktop (`docker compose up -d`) and run `seed_db.py` against `postgresql+psycopg://...` if demonstrating with live PostGIS locally, or deploy frontend (Vercel) + backend (Render/Railway) + managed PostGIS.
- [ ] Record the 10-step screen-recorded end-to-end Semester 1 demonstration video.

## Semester 2 — Planned Roadmap (Phases 11–18)
- [ ] **Phase 11:** Geolocated accident records acquisition & spatial matching (only if valid coordinates exist)
- [ ] **Phase 12–13:** Supervised ML risk modeling (Random Forest / XGBoost) + SHAP explanations (strictly gated on sufficient labeled data)
- [ ] **Phase 14:** Real browser geolocation + public hazard submission & proximity alerts
- [ ] **Phase 15:** Live traffic API integration (if licensed provider available)
- [ ] **Phase 16:** SUMO traffic simulation integration & saved/exportable experiment reports
- [ ] **Phase 17–18:** Role-based authority audit logs, security hardening, cloud deployment, final thesis & viva prep
