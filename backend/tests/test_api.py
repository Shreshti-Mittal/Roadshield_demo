"""End-to-end API, risk-engine, routing, simulation, and authority workflow tests."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402


def test_overview_and_health():
    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["road_segments_loaded"] == 124569

        r_over = client.get("/api/overview")
        assert r_over.status_code == 200
        data = r_over.json()
        assert data["total_segments"] == 124569
        assert len(data["accident_records"]) == 5
        assert set(data["risk_tier_counts"].keys()) == {
            "Low estimated risk",
            "Medium estimated risk",
            "High estimated risk",
        }


def test_viewport_zoom_filtering_and_segment_detail():
    with TestClient(app) as client:
        r_major = client.get("/api/segments?min_lng=77.96&min_lat=27.15&max_lng=78.06&max_lat=27.22&zoom=11")
        assert r_major.status_code == 200
        major_segs = r_major.json()["segments"]
        assert len(major_segs) > 0
        assert all(s["highway"] in {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link"} for s in major_segs)

        seg_id = major_segs[0]["id"]
        r_det = client.get(f"/api/segments/{seg_id}")
        assert r_det.status_code == 200
        det = r_det.json()
        assert 0.0 <= det["data_completeness"] <= 1.0
        assert len(det["contributing_factors"]) >= 2
        assert "NCRB" in det["historical_accident_context"]


def test_predefined_routes_and_speed_advisory():
    with TestClient(app) as client:
        r_routes = client.get("/api/routes/predefined")
        assert r_routes.status_code == 200
        routes = r_routes.json()["routes"]
        assert len(routes) == 3
        first_seg_id = routes[0]["segments"][0]["id"]

        r_slow = client.post("/api/simulate/speed-advisory", json={"segment_id": first_seg_id, "simulated_speed_kmh": 25})
        r_fast = client.post("/api/simulate/speed-advisory", json={"segment_id": first_seg_id, "simulated_speed_kmh": 95})
        assert r_slow.status_code == 200 and r_fast.status_code == 200
        assert r_fast.json()["stopping_distance_m"] > r_slow.json()["stopping_distance_m"]
        assert r_fast.json()["level"] in ("warning", "critical")


def test_experiment_lab_runs():
    with TestClient(app) as client:
        for payload in [
            {"experiment_type": "speed_management", "route_id": "route_a", "modified_speed_kmh": 80},
            {"experiment_type": "traffic_variation", "route_id": "route_b", "volume_multiplier": 1.5},
            {"experiment_type": "lane_closure", "route_id": "route_b", "closed_lanes": 1},
            {"experiment_type": "signal_timing", "route_id": "route_c", "modified_cycle_s": 120, "modified_green_ratio": 0.6},
        ]:
            r = client.post("/api/experiments/run", json=payload)
            assert r.status_code == 200
            body = r.json()
            assert body["is_simulated"] is True
            assert body["baseline"] and body["modified"]


def test_hazard_submission_and_authority_workflow():
    with TestClient(app) as client:
        r_sub = client.post(
            "/api/hazards",
            json={
                "title": "Test pothole near Taj East Gate",
                "hazard_type": "pothole",
                "severity": "medium",
                "lat": 27.167,
                "lng": 78.051,
                "road_name": "Taj East Gate Road",
                "description": "Automated pytest verification report.",
                "reported_by": "pytest_runner",
                "source_type": "simulated_demo",
            },
        )
        assert r_sub.status_code == 201
        hid = r_sub.json()["id"]

        r_login = client.post(
            "/api/auth/login",
            json={"username": settings.DEFAULT_ADMIN_USERNAME, "password": settings.DEFAULT_ADMIN_PASSWORD},
        )
        assert r_login.status_code == 200
        token = r_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        r_verify = client.patch(f"/api/hazards/{hid}/review", json={"action": "verify", "note": "Verified in test"}, headers=headers)
        assert r_verify.status_code == 200
        assert r_verify.json()["status"] == "verified"

        r_sum = client.get("/api/authority/summary", headers=headers)
        assert r_sum.status_code == 200
        assert len(r_sum.json()["priority_segments"]) > 0
