"""Pydantic schemas for RoadShield API."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str
    full_name: str


class SpeedAdvisoryRequest(BaseModel):
    segment_id: int
    simulated_speed_kmh: float = Field(..., ge=0, le=160)


class RouteCompareRequest(BaseModel):
    origin_lat: float
    origin_lng: float
    dest_lat: float
    dest_lng: float


class ExperimentRequest(BaseModel):
    experiment_type: Literal[
        "speed_management",
        "traffic_variation",
        "lane_closure",
        "signal_timing",
    ]
    route_id: str = "route_b"
    # Experiment A
    modified_speed_kmh: float | None = Field(default=60.0, ge=10, le=140)
    # Experiment C
    volume_multiplier: float | None = Field(default=1.35, ge=0.4, le=2.2)
    # Experiment D
    closed_lanes: int | None = Field(default=1, ge=0, le=4)
    # Experiment E
    baseline_cycle_s: float | None = Field(default=90.0, ge=40, le=180)
    baseline_green_ratio: float | None = Field(default=0.45, ge=0.2, le=0.75)
    modified_cycle_s: float | None = Field(default=110.0, ge=40, le=180)
    modified_green_ratio: float | None = Field(default=0.58, ge=0.2, le=0.75)
    arrival_flow_vph: float | None = Field(default=780.0, ge=150, le=1600)


class HazardCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    hazard_type: Literal["pothole", "waterlogging", "roadblock", "accident", "closure"]
    severity: Literal["low", "medium", "high"] = "medium"
    lat: float
    lng: float
    road_name: str | None = None
    segment_id: int | None = None
    description: str = Field(..., min_length=5, max_length=1000)
    reported_by: str = "commuter_demo"
    source_type: Literal["commuter_report", "simulated_demo"] = "commuter_report"


class HazardReviewRequest(BaseModel):
    action: Literal["verify", "reject", "resolve"]
    note: str | None = Field(default=None, max_length=500)


class APIOverviewResponse(BaseModel):
    study_area: str
    total_segments: int
    urban_pilot_segments: int
    mean_risk_score: float
    mean_data_completeness: float
    risk_tier_counts: dict[str, int]
    accident_records: list[dict[str, Any]]
    guardrails: list[str]
