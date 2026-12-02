"""Seed the RoadShield database (PostgreSQL+PostGIS or SQLite) from processed Agra files."""

from __future__ import annotations

import csv
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

# Allow running directly as `python backend/seed_db.py`
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine, is_postgres  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.engines.routing import ensure_predefined_routes  # noqa: E402
from app.models.tables import (  # noqa: E402
    AccidentAnnualStat,
    HazardReport,
    RoadSegment,
    UserAccount,
)


def setup_postgis_if_postgres() -> None:
    if not is_postgres():
        return
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'road_segments' AND column_name = 'geom'
                    ) THEN
                        ALTER TABLE road_segments ADD COLUMN geom geometry(LineString, 4326);
                    END IF;
                END$$;
                """
            )
        )


def seed_road_segments(db) -> None:
    existing = db.query(RoadSegment.id).first()
    if existing is not None:
        print("road_segments already populated; skipping segment import.")
        return

    src_path = Path(settings.ENRICHED_SQLITE_PATH)
    if not src_path.exists():
        raise FileNotFoundError(
            f"Enriched SQLite file not found at {src_path}. Run `python data-pipeline/build_roadshield_dataset.py` first."
        )

    src_conn = sqlite3.connect(str(src_path))
    cur = src_conn.cursor()
    rows = cur.execute("SELECT * FROM road_segments").fetchall()
    print(f"Loading {len(rows)} road segments into {engine.dialect.name}...")

    batch = []
    for r in rows:
        batch.append(
            {
                "id": r[0],
                "u": r[1],
                "v": r[2],
                "edge_key": r[3],
                "osmid": r[4],
                "name": r[5],
                "ref": r[6],
                "highway": r[7],
                "lanes": r[8],
                "maxspeed": r[9],
                "oneway": bool(r[10]),
                "length_m": r[11],
                "bridge": r[12],
                "tunnel": r[13],
                "junction": r[14],
                "width_raw": r[15],
                "width_m": r[16],
                "u_degree": r[17],
                "v_degree": r[18],
                "junction_degree": r[19],
                "data_completeness": r[20],
                "missing_attributes_note": r[21],
                "stage1_risk_score": r[22],
                "risk_score": r[23],
                "risk_category": r[24],
                "contributing_factors_json": r[25],
                "explanation": r[26],
                "advisory_message": r[27],
                "is_urban_pilot": bool(r[28]),
                "min_x": r[29],
                "min_y": r[30],
                "max_x": r[31],
                "max_y": r[32],
                "geom_wkt": r[33],
                "coords_json": r[34],
            }
        )
        if len(batch) >= 5000:
            db.bulk_insert_mappings(RoadSegment, batch)
            db.commit()
            batch.clear()

    if batch:
        db.bulk_insert_mappings(RoadSegment, batch)
        db.commit()
    src_conn.close()

    if is_postgres():
        with engine.begin() as conn:
            conn.execute(text("UPDATE road_segments SET geom = ST_GeomFromText(geom_wkt, 4326) WHERE geom IS NULL;"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_road_segments_geom ON road_segments USING GIST (geom);"))
    print("Road segments loaded successfully.")


def seed_accidents(db) -> None:
    if db.query(AccidentAnnualStat).count() > 0:
        return
    csv_path = Path(settings.ACCIDENTS_CSV_PATH)
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            db.add(
                AccidentAnnualStat(
                    state=row["State"],
                    city=row["City"],
                    year=int(row["Year"]),
                    total_accidents=int(row["Total_Accidents"]),
                    persons_killed=int(row["Persons_Killed"]),
                    persons_injured=int(row["Persons_Injured"]),
                    two_wheelers_involved=int(row["Two_Wheelers_Involved"]),
                    pedestrians_killed=int(row["Pedestrians_Killed"]),
                    fatality_rate=float(row["Fatality_Rate"]),
                    injury_rate=float(row["Injury_Rate"]),
                    source_note="NCRB / MoRTH Agra citywide macro aggregate (provisional Semester 1 baseline)",
                )
            )
    db.commit()


def seed_admin_user(db) -> None:
    if db.query(UserAccount).filter(UserAccount.username == settings.DEFAULT_ADMIN_USERNAME).first():
        return
    db.add(
        UserAccount(
            username=settings.DEFAULT_ADMIN_USERNAME,
            password_hash=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            role="authority_admin",
            full_name="Agra Road Safety Authority Admin",
        )
    )
    db.commit()


def seed_demo_hazards(db) -> None:
    if db.query(HazardReport).count() > 0:
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    samples = [
        {
            "title": "Surface pothole cluster near Bhagwan Talkies Crossing",
            "hazard_type": "pothole",
            "severity": "high",
            "status": "verified",
            "source_type": "simulated_demo",
            "lat": 27.2042,
            "lng": 78.0068,
            "road_name": "Mahatma Gandhi Road / NH-19 Junction",
            "description": "Demonstration hazard record: multi-lane approach pothole cluster affecting braking distance.",
            "reported_by": "demo_seed",
            "verified_by": settings.DEFAULT_ADMIN_USERNAME,
        },
        {
            "title": "Seasonal waterlogging stretch on Fatehabad Road",
            "hazard_type": "waterlogging",
            "severity": "medium",
            "status": "verified",
            "source_type": "simulated_demo",
            "lat": 27.1636,
            "lng": 78.0365,
            "road_name": "Fatehabad Road",
            "description": "Demonstration hazard record: drainage accumulation reducing surface friction during rain.",
            "reported_by": "demo_seed",
            "verified_by": settings.DEFAULT_ADMIN_USERNAME,
        },
        {
            "title": "Utility work partial roadblock near Sanjay Place",
            "hazard_type": "roadblock",
            "severity": "medium",
            "status": "pending",
            "source_type": "simulated_demo",
            "lat": 27.1984,
            "lng": 78.0052,
            "road_name": "Sanjay Place Commercial Spine",
            "description": "Demonstration pending report: single-lane barricade awaiting authority verification.",
            "reported_by": "commuter_demo",
            "verified_by": None,
        },
        {
            "title": "Minor junction collision clearance near Yamuna Kinara",
            "hazard_type": "accident",
            "severity": "high",
            "status": "pending",
            "source_type": "simulated_demo",
            "lat": 27.1774,
            "lng": 78.0246,
            "road_name": "Yamuna Kinara Road",
            "description": "Demonstration pending report: intersection merging conflict reported for review.",
            "reported_by": "commuter_demo",
            "verified_by": None,
        },
        {
            "title": "Repaired carriageway expansion joint at Sikandra",
            "hazard_type": "closure",
            "severity": "low",
            "status": "resolved",
            "source_type": "simulated_demo",
            "lat": 27.2165,
            "lng": 77.9632,
            "road_name": "Agra-Mathura Highway Corridor",
            "description": "Demonstration resolved record: maintenance intervention completed and verified clear.",
            "reported_by": "demo_seed",
            "verified_by": settings.DEFAULT_ADMIN_USERNAME,
            "resolution_note": "Resurfaced and reopened to normal traffic.",
        },
    ]

    for s in samples:
        history = [{"status": "pending", "actor": s["reported_by"], "timestamp": now_iso, "note": "Seeded demonstration report"}]
        if s["status"] in ("verified", "resolved"):
            history.append({"status": "verified", "actor": settings.DEFAULT_ADMIN_USERNAME, "timestamp": now_iso, "note": "Verified for pilot map display"})
        if s["status"] == "resolved":
            history.append({"status": "resolved", "actor": settings.DEFAULT_ADMIN_USERNAME, "timestamp": now_iso, "note": s.get("resolution_note", "Resolved")})

        db.add(
            HazardReport(
                title=s["title"],
                hazard_type=s["hazard_type"],
                severity=s["severity"],
                status=s["status"],
                source_type=s["source_type"],
                lat=s["lat"],
                lng=s["lng"],
                road_name=s["road_name"],
                description=s["description"],
                reported_by=s["reported_by"],
                verified_by=s.get("verified_by"),
                resolution_note=s.get("resolution_note"),
                history_json=json.dumps(history),
            )
        )
    db.commit()


def main() -> None:
    Base.metadata.create_all(bind=engine)
    setup_postgis_if_postgres()
    db = SessionLocal()
    try:
        seed_road_segments(db)
        seed_accidents(db)
        seed_admin_user(db)
        seed_demo_hazards(db)
        ensure_predefined_routes(db)
        print("RoadShield database seed complete!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
