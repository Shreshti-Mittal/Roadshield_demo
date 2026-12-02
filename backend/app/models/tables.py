"""ORM models for RoadShield spatial and decision-support entities."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class RoadSegment(Base):
    __tablename__ = "road_segments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    u: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    v: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    edge_key: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    osmid: Mapped[str | None] = mapped_column(String(256), nullable=True)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    highway: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    lanes: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    maxspeed: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    oneway: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    length_m: Mapped[float] = mapped_column(Float, nullable=False)

    bridge: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tunnel: Mapped[str | None] = mapped_column(String(64), nullable=True)
    junction: Mapped[str | None] = mapped_column(String(64), nullable=True)
    width_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    width_m: Mapped[float | None] = mapped_column(Float, nullable=True)

    u_degree: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    v_degree: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    junction_degree: Mapped[int] = mapped_column(Integer, nullable=False, default=2)

    data_completeness: Mapped[float] = mapped_column(Float, nullable=False)
    missing_attributes_note: Mapped[str] = mapped_column(Text, nullable=False)
    stage1_risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    contributing_factors_json: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    advisory_message: Mapped[str] = mapped_column(Text, nullable=False)

    is_urban_pilot: Mapped[bool] = mapped_column(Boolean, index=True, nullable=False, default=False)
    min_x: Mapped[float] = mapped_column(Float, nullable=False)
    min_y: Mapped[float] = mapped_column(Float, nullable=False)
    max_x: Mapped[float] = mapped_column(Float, nullable=False)
    max_y: Mapped[float] = mapped_column(Float, nullable=False)
    geom_wkt: Mapped[str] = mapped_column(Text, nullable=False)
    coords_json: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        Index("idx_segment_bbox", "min_x", "max_x", "min_y", "max_y"),
    )


class AccidentAnnualStat(Base):
    __tablename__ = "accident_annual_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    state: Mapped[str] = mapped_column(String(128), nullable=False)
    city: Mapped[str] = mapped_column(String(128), nullable=False)
    year: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    total_accidents: Mapped[int] = mapped_column(Integer, nullable=False)
    persons_killed: Mapped[int] = mapped_column(Integer, nullable=False)
    persons_injured: Mapped[int] = mapped_column(Integer, nullable=False)
    two_wheelers_involved: Mapped[int] = mapped_column(Integer, nullable=False)
    pedestrians_killed: Mapped[int] = mapped_column(Integer, nullable=False)
    fatality_rate: Mapped[float] = mapped_column(Float, nullable=False)
    injury_rate: Mapped[float] = mapped_column(Float, nullable=False)
    source_note: Mapped[str] = mapped_column(String(256), nullable=False)


class PredefinedRoute(Base):
    __tablename__ = "predefined_routes"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    corridor_label: Mapped[str] = mapped_column(String(128), nullable=False)
    origin_name: Mapped[str] = mapped_column(String(128), nullable=False)
    destination_name: Mapped[str] = mapped_column(String(128), nullable=False)
    profile_summary: Mapped[str] = mapped_column(Text, nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_travel_min: Mapped[float] = mapped_column(Float, nullable=False)
    avg_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    max_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    high_risk_share_pct: Mapped[float] = mapped_column(Float, nullable=False)
    junction_count: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_count: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_ids_json: Mapped[str] = mapped_column(Text, nullable=False)
    coords_json: Mapped[str] = mapped_column(Text, nullable=False)
    comparison_notes: Mapped[str] = mapped_column(Text, nullable=False)


class HazardReport(Base):
    __tablename__ = "hazard_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(24), index=True, nullable=False, default="pending")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="simulated_demo")
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    road_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    segment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reported_by: Mapped[str] = mapped_column(String(64), nullable=False, default="demo_system")
    verified_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    history_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class ExperimentRun(Base):
    __tablename__ = "experiment_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    experiment_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    params_json: Mapped[str] = mapped_column(Text, nullable=False)
    baseline_json: Mapped[str] = mapped_column(Text, nullable=False)
    modified_json: Mapped[str] = mapped_column(Text, nullable=False)
    interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class UserAccount(Base):
    __tablename__ = "user_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="authority_admin")
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
