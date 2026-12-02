"""FastAPI route definitions for RoadShield."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.core.database import get_db, is_postgres
from app.core.security import create_access_token, get_current_admin, verify_password
from app.engines.routing import road_graph
from app.engines.simulation import (
    evaluate_speed_advisory,
    run_lane_closure_experiment,
    run_signal_timing_experiment,
    run_speed_experiment,
    run_traffic_volume_experiment,
)
from app.models.tables import (
    AccidentAnnualStat,
    ExperimentRun,
    HazardReport,
    PredefinedRoute,
    RoadSegment,
    UserAccount,
)
from app.schemas.dto import (
    ExperimentRequest,
    HazardCreateRequest,
    HazardReviewRequest,
    LoginRequest,
    RouteCompareRequest,
    SpeedAdvisoryRequest,
    TokenResponse,
)

router = APIRouter(prefix="/api")

ZOOM_HIGHWAY_TIERS = {
    "major": ["motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link"],
    "arterial": ["motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"],
    "collector": [
        "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
        "secondary", "secondary_link", "tertiary", "tertiary_link",
    ],
}


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    seg_count = db.query(func.count(RoadSegment.id)).scalar() or 0
    return {
        "status": "ok",
        "database_dialect": "postgresql+postgis" if is_postgres() else "sqlite",
        "road_segments_loaded": seg_count,
    }


@router.get("/overview")
def get_overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    total_segments = db.query(func.count(RoadSegment.id)).scalar() or 0
    urban_segments = db.query(func.count(RoadSegment.id)).filter(RoadSegment.is_urban_pilot == True).scalar() or 0  # noqa: E712
    mean_risk = db.query(func.avg(RoadSegment.risk_score)).scalar() or 0.0
    mean_comp = db.query(func.avg(RoadSegment.data_completeness)).scalar() or 0.0

    tier_rows = (
        db.query(RoadSegment.risk_category, func.count(RoadSegment.id))
        .group_by(RoadSegment.risk_category)
        .all()
    )
    tier_counts = {row[0]: int(row[1]) for row in tier_rows}

    accidents = (
        db.query(AccidentAnnualStat)
        .order_by(AccidentAnnualStat.year.asc())
        .all()
    )
    accident_list = [
        {
            "state": a.state,
            "city": a.city,
            "year": a.year,
            "total_accidents": a.total_accidents,
            "persons_killed": a.persons_killed,
            "persons_injured": a.persons_injured,
            "two_wheelers_involved": a.two_wheelers_involved,
            "pedestrians_killed": a.pedestrians_killed,
            "fatality_rate": a.fatality_rate,
            "injury_rate": a.injury_rate,
            "source_note": a.source_note,
        }
        for a in accidents
    ]

    hazard_counts = dict(
        db.query(HazardReport.status, func.count(HazardReport.id))
        .group_by(HazardReport.status)
        .all()
    )

    return {
        "study_area": "Agra, Uttar Pradesh, India",
        "total_segments": int(total_segments),
        "urban_pilot_segments": int(urban_segments),
        "mean_risk_score": round(float(mean_risk), 2),
        "mean_data_completeness": round(float(mean_comp), 2),
        "risk_tier_counts": tier_counts,
        "hazard_status_counts": {k: int(v) for k, v in hazard_counts.items()},
        "accident_records": accident_list,
        "guardrails": [
            "Road infrastructure risk scores are transparent rule-based baseline estimates, not ML crash predictions.",
            "Annual NCRB accident statistics (2017–2021) are city-wide aggregates and are never arbitrarily assigned to individual road segments.",
            "Missing OpenStreetMap attributes (e.g., surface or road width) are surfaced via data_completeness rather than treated as proof of danger.",
            "Simulated vehicle speed, BPR traffic variation, and Webster signal outputs do not represent live telemetry or physical vehicle control.",
        ],
    }


@router.get("/segments")
def query_segments(
    min_lng: float = Query(77.94),
    min_lat: float = Query(27.14),
    max_lng: float = Query(78.08),
    max_lat: float = Query(27.22),
    zoom: int = Query(13, ge=8, le=20),
    risk_category: str | None = Query(default=None),
    limit: int = Query(default=2500, ge=50, le=4000),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Viewport + zoom-aware spatial query keeping map rendering snappy across 124,569 segments."""
    query = db.query(
        RoadSegment.id,
        RoadSegment.name,
        RoadSegment.ref,
        RoadSegment.highway,
        RoadSegment.lanes,
        RoadSegment.maxspeed,
        RoadSegment.oneway,
        RoadSegment.length_m,
        RoadSegment.junction_degree,
        RoadSegment.data_completeness,
        RoadSegment.risk_score,
        RoadSegment.risk_category,
        RoadSegment.advisory_message,
        RoadSegment.coords_json,
    )

    if is_postgres():
        query = query.filter(
            text(
                "ST_Intersects(geom, ST_MakeEnvelope(:min_lng, :min_lat, :max_lng, :max_lat, 4326))"
            ).bindparams(min_lng=min_lng, min_lat=min_lat, max_lng=max_lng, max_lat=max_lat)
        )
    else:
        query = query.filter(
            RoadSegment.max_x >= min_lng,
            RoadSegment.min_x <= max_lng,
            RoadSegment.max_y >= min_lat,
            RoadSegment.min_y <= max_lat,
        )

    if zoom <= 11:
        allowed = ZOOM_HIGHWAY_TIERS["major"]
        query = query.filter(RoadSegment.highway.in_(allowed))
        layer_label = "Major highways & primary corridors (zoom <= 11)"
    elif zoom <= 13:
        allowed = ZOOM_HIGHWAY_TIERS["arterial"]
        query = query.filter(RoadSegment.highway.in_(allowed))
        layer_label = "Primary & secondary arterial network (zoom 12–13)"
    elif zoom == 14:
        allowed = ZOOM_HIGHWAY_TIERS["collector"]
        query = query.filter(RoadSegment.highway.in_(allowed))
        layer_label = "Arterial & tertiary collector network (zoom 14)"
    else:
        layer_label = "All road classes including residential streets (zoom >= 15)"

    if risk_category:
        query = query.filter(RoadSegment.risk_category == risk_category)

    rows = query.order_by(RoadSegment.risk_score.desc()).limit(limit).all()

    features = [
        {
            "id": r[0],
            "name": r[1] or f"Unnamed {r[3]} road",
            "ref": r[2],
            "highway": r[3],
            "lanes": r[4],
            "maxspeed": r[5],
            "oneway": bool(r[6]),
            "length_m": r[7],
            "junction_degree": r[8],
            "data_completeness": r[9],
            "risk_score": r[10],
            "risk_category": r[11],
            "advisory_message": r[12],
            "coords": json.loads(r[13]),
        }
        for r in rows
    ]

    return {
        "count": len(features),
        "zoom": zoom,
        "layer_description": layer_label,
        "data_source_type": "historical_infrastructure_baseline",
        "segments": features,
    }


@router.get("/segments/{segment_id}")
def get_segment_detail(segment_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    seg = db.query(RoadSegment).filter(RoadSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Road segment not found")

    return {
        "id": seg.id,
        "u": seg.u,
        "v": seg.v,
        "osmid": seg.osmid,
        "name": seg.name or f"Unnamed {seg.highway} road",
        "is_name_mapped": seg.name is not None,
        "ref": seg.ref,
        "highway": seg.highway,
        "lanes": seg.lanes,
        "maxspeed": seg.maxspeed,
        "oneway": seg.oneway,
        "length_m": seg.length_m,
        "bridge": seg.bridge,
        "tunnel": seg.tunnel,
        "junction": seg.junction,
        "width_m": seg.width_m,
        "u_degree": seg.u_degree,
        "v_degree": seg.v_degree,
        "junction_degree": seg.junction_degree,
        "data_completeness": seg.data_completeness,
        "missing_attributes_note": seg.missing_attributes_note,
        "risk_score": seg.risk_score,
        "risk_category": seg.risk_category,
        "contributing_factors": json.loads(seg.contributing_factors_json),
        "explanation": seg.explanation,
        "advisory_message": seg.advisory_message,
        "is_urban_pilot": seg.is_urban_pilot,
        "coords": json.loads(seg.coords_json),
        "historical_accident_context": (
            "Agra citywide NCRB macro baseline (2017–2021 mean fatality rate: 0.560). "
            "Segment-level crash counts are unavailable in Semester 1."
        ),
    }


def _hydrate_route_segments(db: Session, seg_ids: list[int]) -> list[dict[str, Any]]:
    if not seg_ids:
        return []
    rows = db.query(RoadSegment).filter(RoadSegment.id.in_(seg_ids)).all()
    by_id = {r.id: r for r in rows}
    ordered = []
    for sid in seg_ids:
        s = by_id.get(sid)
        if s:
            ordered.append({
                "id": s.id,
                "name": s.name or f"Unnamed {s.highway} road",
                "highway": s.highway,
                "lanes": s.lanes,
                "maxspeed": s.maxspeed,
                "oneway": s.oneway,
                "length_m": s.length_m,
                "junction_degree": s.junction_degree,
                "data_completeness": s.data_completeness,
                "risk_score": s.risk_score,
                "risk_category": s.risk_category,
                "explanation": s.explanation,
                "advisory_message": s.advisory_message,
                "coords": json.loads(s.coords_json),
            })
    return ordered


@router.get("/routes/predefined")
def get_predefined_routes(include_segments: bool = Query(default=True), db: Session = Depends(get_db)) -> dict[str, Any]:
    routes = db.query(PredefinedRoute).order_by(PredefinedRoute.id.asc()).all()
    payload = []
    for r in routes:
        seg_ids = json.loads(r.segment_ids_json)
        item: dict[str, Any] = {
            "id": r.id,
            "name": r.name,
            "corridor_label": r.corridor_label,
            "origin_name": r.origin_name,
            "destination_name": r.destination_name,
            "profile_summary": r.profile_summary,
            "distance_km": r.distance_km,
            "estimated_travel_min": r.estimated_travel_min,
            "avg_risk_score": r.avg_risk_score,
            "max_risk_score": r.max_risk_score,
            "high_risk_share_pct": r.high_risk_share_pct,
            "junction_count": r.junction_count,
            "segment_count": r.segment_count,
            "coords": json.loads(r.coords_json),
            "comparison_notes": r.comparison_notes,
        }
        if include_segments:
            item["segments"] = _hydrate_route_segments(db, seg_ids)
        payload.append(item)
    return {
        "routes": payload,
        "interpretation_note": (
            "Route comparison balances distance, estimated infrastructure risk, junction density, and data completeness. "
            "A lower average risk score does not automatically guarantee the safest overall trip if exposure distance is much longer."
        ),
    }


@router.post("/routes/compare")
def compare_custom_routes(req: RouteCompareRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    road_graph.build_from_db(db)
    try:
        routes = road_graph.compute_three_routes(req.origin_lat, req.origin_lng, req.dest_lat, req.dest_lng)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not find connected road path: {exc}") from exc

    if not routes:
        raise HTTPException(status_code=404, detail="Origin and destination mapped to identical or disconnected nodes")

    for r in routes:
        r["segments"] = _hydrate_route_segments(db, r["segment_ids"])
    return {"routes": routes}


@router.post("/simulate/speed-advisory")
def simulate_speed_advisory(req: SpeedAdvisoryRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    seg = db.query(RoadSegment).filter(RoadSegment.id == req.segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Road segment not found")

    return evaluate_speed_advisory(
        simulated_speed_kmh=req.simulated_speed_kmh,
        segment={
            "id": seg.id,
            "name": seg.name,
            "highway": seg.highway,
            "maxspeed": seg.maxspeed,
            "risk_score": seg.risk_score,
            "risk_category": seg.risk_category,
            "junction_degree": seg.junction_degree,
        },
    )


@router.post("/experiments/run")
def run_experiment(req: ExperimentRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    route = db.query(PredefinedRoute).filter(PredefinedRoute.id == req.route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Predefined route not found")

    seg_ids = json.loads(route.segment_ids_json)
    segments = _hydrate_route_segments(db, seg_ids)
    avg_lanes = sum(s["lanes"] for s in segments) / max(len(segments), 1)
    avg_speed = sum(s["maxspeed"] for s in segments) / max(len(segments), 1)

    if req.experiment_type == "speed_management":
        result = run_speed_experiment(
            route_name=route.name,
            segments=segments,
            modified_speed_kmh=req.modified_speed_kmh or 60.0,
        )
        title = f"Speed Management ({req.modified_speed_kmh} km/h) on {route.id.upper()}"
    elif req.experiment_type == "traffic_variation":
        result = run_traffic_volume_experiment(
            route_name=route.name,
            distance_km=route.distance_km,
            free_flow_speed_kmh=avg_speed,
            avg_lanes=avg_lanes,
            base_risk_score=route.avg_risk_score,
            volume_multiplier=req.volume_multiplier or 1.35,
        )
        title = f"Traffic Variation ({req.volume_multiplier}x) on {route.id.upper()}"
    elif req.experiment_type == "lane_closure":
        alt = db.query(PredefinedRoute).filter(PredefinedRoute.id != route.id).first()
        result = run_lane_closure_experiment(
            route_name=route.name,
            distance_km=route.distance_km,
            free_flow_speed_kmh=avg_speed,
            baseline_lanes=max(1, round(avg_lanes)),
            closed_lanes=req.closed_lanes if req.closed_lanes is not None else 1,
            alt_route_distance_km=alt.distance_km if alt else None,
            alt_route_risk=alt.avg_risk_score if alt else None,
            base_risk_score=route.avg_risk_score,
        )
        title = f"Lane Closure ({req.closed_lanes} lane) on {route.id.upper()}"
    else:
        result = run_signal_timing_experiment(
            corridor_name=route.name,
            junction_count=route.junction_count,
            base_travel_time_min=route.estimated_travel_min,
            baseline_cycle_s=req.baseline_cycle_s or 90.0,
            baseline_green_ratio=req.baseline_green_ratio or 0.45,
            modified_cycle_s=req.modified_cycle_s or 110.0,
            modified_green_ratio=req.modified_green_ratio or 0.58,
            arrival_flow_vph=req.arrival_flow_vph or 780.0,
        )
        title = f"Signal Timing ({req.modified_cycle_s}s cycle) on {route.id.upper()}"

    record = ExperimentRun(
        experiment_type=req.experiment_type,
        title=title,
        params_json=json.dumps(result["params"]),
        baseline_json=json.dumps(result["baseline"]),
        modified_json=json.dumps(result["modified"]),
        interpretation=result["interpretation"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {"id": record.id, "title": title, "is_simulated": True, **result}


@router.get("/experiments/history")
def get_experiment_history(limit: int = Query(default=15, ge=1, le=50), db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.query(ExperimentRun).order_by(ExperimentRun.id.desc()).limit(limit).all()
    return {
        "experiments": [
            {
                "id": r.id,
                "experiment_type": r.experiment_type,
                "title": r.title,
                "params": json.loads(r.params_json),
                "baseline": json.loads(r.baseline_json),
                "modified": json.loads(r.modified_json),
                "interpretation": r.interpretation,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.get("/hazards")
def list_hazards(
    status_filter: str | None = Query(default=None, alias="status"),
    hazard_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(HazardReport)
    if status_filter:
        q = q.filter(HazardReport.status == status_filter)
    if hazard_type:
        q = q.filter(HazardReport.hazard_type == hazard_type)
    rows = q.order_by(HazardReport.created_at.desc()).all()
    return {
        "hazards": [
            {
                "id": h.id,
                "title": h.title,
                "hazard_type": h.hazard_type,
                "severity": h.severity,
                "status": h.status,
                "source_type": h.source_type,
                "lat": h.lat,
                "lng": h.lng,
                "road_name": h.road_name,
                "segment_id": h.segment_id,
                "description": h.description,
                "reported_by": h.reported_by,
                "verified_by": h.verified_by,
                "resolution_note": h.resolution_note,
                "history": json.loads(h.history_json),
                "created_at": h.created_at.isoformat() if h.created_at else None,
                "updated_at": h.updated_at.isoformat() if h.updated_at else None,
            }
            for h in rows
        ]
    }


@router.post("/hazards", status_code=status.HTTP_201_CREATED)
def submit_hazard(req: HazardCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    history = [{"status": "pending", "actor": req.reported_by, "timestamp": now_iso, "note": "Submitted for authority review"}]
    hazard = HazardReport(
        title=req.title,
        hazard_type=req.hazard_type,
        severity=req.severity,
        status="pending",
        source_type=req.source_type,
        lat=req.lat,
        lng=req.lng,
        road_name=req.road_name,
        segment_id=req.segment_id,
        description=req.description,
        reported_by=req.reported_by,
        history_json=json.dumps(history),
    )
    db.add(hazard)
    db.commit()
    db.refresh(hazard)
    return {"id": hazard.id, "status": hazard.status, "message": "Hazard submitted and awaiting verification."}


@router.post("/auth/login", response_model=TokenResponse)
def login_admin(req: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(UserAccount).filter(UserAccount.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    token = create_access_token(subject=user.username, role=user.role)
    return TokenResponse(
        access_token=token,
        username=user.username,
        role=user.role,
        full_name=user.full_name,
    )


@router.patch("/hazards/{hazard_id}/review")
def review_hazard(
    hazard_id: int,
    req: HazardReviewRequest,
    admin: UserAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    hazard = db.query(HazardReport).filter(HazardReport.id == hazard_id).first()
    if not hazard:
        raise HTTPException(status_code=404, detail="Hazard report not found")

    action_to_status = {"verify": "verified", "reject": "rejected", "resolve": "resolved"}
    new_status = action_to_status[req.action]
    now_iso = datetime.now(timezone.utc).isoformat()

    history = json.loads(hazard.history_json)
    history.append({
        "status": new_status,
        "actor": admin.username,
        "timestamp": now_iso,
        "note": req.note or f"Marked as {new_status} by {admin.full_name}",
    })

    hazard.status = new_status
    hazard.verified_by = admin.username
    if req.note:
        hazard.resolution_note = req.note
    hazard.history_json = json.dumps(history)
    hazard.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(hazard)

    return {"id": hazard.id, "status": hazard.status, "verified_by": hazard.verified_by, "history": history}


@router.get("/authority/summary")
def authority_summary(
    admin: UserAccount = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Protected Authority & Maintenance Prioritization overview."""
    top_risky = (
        db.query(RoadSegment)
        .filter(RoadSegment.is_urban_pilot == True, RoadSegment.name.isnot(None))  # noqa: E712
        .order_by(RoadSegment.risk_score.desc(), RoadSegment.junction_degree.desc())
        .limit(15)
        .all()
    )

    highway_risk = (
        db.query(
            RoadSegment.highway,
            func.count(RoadSegment.id),
            func.avg(RoadSegment.risk_score),
            func.avg(RoadSegment.data_completeness),
        )
        .filter(RoadSegment.is_urban_pilot == True)  # noqa: E712
        .group_by(RoadSegment.highway)
        .order_by(func.avg(RoadSegment.risk_score).desc())
        .limit(10)
        .all()
    )

    return {
        "authenticated_as": {"username": admin.username, "full_name": admin.full_name, "role": admin.role},
        "priority_segments": [
            {
                "id": s.id,
                "name": s.name,
                "highway": s.highway,
                "risk_score": s.risk_score,
                "risk_category": s.risk_category,
                "junction_degree": s.junction_degree,
                "lanes": s.lanes,
                "maxspeed": s.maxspeed,
                "data_completeness": s.data_completeness,
                "length_m": s.length_m,
            }
            for s in top_risky
        ],
        "highway_class_breakdown": [
            {
                "highway": row[0],
                "segment_count": int(row[1]),
                "avg_risk_score": round(float(row[2]), 2),
                "avg_completeness": round(float(row[3]), 2),
            }
            for row in highway_risk
        ],
    }
