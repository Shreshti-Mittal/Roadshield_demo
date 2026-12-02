"""Deterministic Simulation & Speed Advisory Engine (Semester 1).

All models are transparent, documented engineering approximations:
  - Speed advisory & stopping distance: kinematic reaction + braking model
  - Traffic & lane closure: Bureau of Public Roads (BPR) volume-delay curve
  - Signal timing: Webster-inspired uniform + overflow delay approximation

Results represent hypothetical simulation outputs and must NEVER be presented
as live traffic telemetry or proven real-world accident reductions.
"""

from __future__ import annotations

from typing import Any


def compute_stopping_distance_m(speed_kmh: float, friction_mu: float = 0.65, reaction_s: float = 1.2) -> float:
    """Estimate total stopping distance (reaction + braking) on dry/urban asphalt."""
    v_ms = max(speed_kmh, 0.0) / 3.6
    reaction_dist = v_ms * reaction_s
    braking_dist = (v_ms ** 2) / (2.0 * friction_mu * 9.81)
    return round(reaction_dist + braking_dist, 1)


def evaluate_speed_advisory(
    *,
    simulated_speed_kmh: float,
    segment: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate a simulated vehicle speed against segment risk & speed threshold."""
    posted_or_default_speed = int(segment.get("maxspeed") or 30)
    risk_score = float(segment.get("risk_score") or 3.0)
    risk_category = str(segment.get("risk_category") or "Medium estimated risk")
    junction_degree = int(segment.get("junction_degree") or 2)
    highway = str(segment.get("highway") or "unclassified")
    road_name = segment.get("name") or f"Unnamed {highway} segment"

    # Conservative advisory ceiling tightens on high-risk or junction-dense segments
    if risk_category == "High estimated risk" or junction_degree >= 4:
        advisory_ceiling = min(posted_or_default_speed, 45)
    elif risk_category == "Medium estimated risk":
        advisory_ceiling = min(posted_or_default_speed, 55)
    else:
        advisory_ceiling = posted_or_default_speed

    speed_excess = simulated_speed_kmh - advisory_ceiling
    stopping_m = compute_stopping_distance_m(simulated_speed_kmh)
    baseline_stopping_m = compute_stopping_distance_m(advisory_ceiling)

    # Dynamic speed-adjusted risk indicator (demonstration formula, bounded 1..10)
    speed_factor = max(0.0, (simulated_speed_kmh - advisory_ceiling) / 15.0) * 1.4
    dynamic_risk = round(min(10.0, max(1.0, risk_score + speed_factor - (0.4 if simulated_speed_kmh <= 30 else 0.0))), 2)

    if speed_excess >= 20 or (risk_category == "High estimated risk" and speed_excess > 5):
        level = "critical"
        headline = "High Speed Advisory — Reduce Simulated Speed"
        message = (
            f"Simulated speed ({simulated_speed_kmh:.0f} km/h) exceeds the configured advisory ceiling "
            f"({advisory_ceiling} km/h) on {road_name} ({risk_category}, junction degree {junction_degree}). "
            f"Estimated stopping distance rises from {baseline_stopping_m:.1f} m to {stopping_m:.1f} m."
        )
    elif speed_excess > 0:
        level = "warning"
        headline = "Speed Advisory — Above Segment Threshold"
        message = (
            f"Simulated speed ({simulated_speed_kmh:.0f} km/h) is {speed_excess:.0f} km/h above the configured "
            f"threshold ({advisory_ceiling} km/h) for this {highway} segment. Consider reducing speed."
        )
    elif risk_category == "High estimated risk":
        level = "caution"
        headline = "Elevated Infrastructure Risk Zone"
        message = (
            f"Simulated speed ({simulated_speed_kmh:.0f} km/h) is within threshold ({advisory_ceiling} km/h), "
            f"but {road_name} carries {risk_category} ({risk_score:.1f}/10). Stay alert near intersections."
        )
    else:
        level = "safe"
        headline = "Within Configured Advisory Limits"
        message = (
            f"Simulated speed ({simulated_speed_kmh:.0f} km/h) aligns with segment advisory threshold "
            f"({advisory_ceiling} km/h) on {road_name}."
        )

    return {
        "level": level,
        "headline": headline,
        "message": message,
        "simulated_speed_kmh": round(simulated_speed_kmh, 1),
        "segment_speed_reference_kmh": posted_or_default_speed,
        "advisory_ceiling_kmh": advisory_ceiling,
        "stopping_distance_m": stopping_m,
        "baseline_stopping_distance_m": baseline_stopping_m,
        "baseline_risk_score": risk_score,
        "dynamic_risk_score": dynamic_risk,
        "risk_category": risk_category,
        "is_simulated": True,
    }


def run_speed_experiment(
    *,
    route_name: str,
    segments: list[dict[str, Any]],
    modified_speed_kmh: float,
) -> dict[str, Any]:
    """Experiment A: Baseline (segment reference speed) vs Modified speed along a route."""
    total_km = sum(float(s["length_m"]) for s in segments) / 1000.0
    baseline_speeds = [float(s["maxspeed"] or 30) for s in segments]
    baseline_avg_speed = sum(baseline_speeds) / max(len(baseline_speeds), 1)

    base_warnings = 0
    mod_warnings = 0
    base_dyn_scores: list[float] = []
    mod_dyn_scores: list[float] = []

    for s in segments:
        b_eval = evaluate_speed_advisory(simulated_speed_kmh=float(s["maxspeed"] or 30), segment=s)
        m_eval = evaluate_speed_advisory(simulated_speed_kmh=modified_speed_kmh, segment=s)
        if b_eval["level"] in ("warning", "critical"):
            base_warnings += 1
        if m_eval["level"] in ("warning", "critical"):
            mod_warnings += 1
        base_dyn_scores.append(b_eval["dynamic_risk_score"])
        mod_dyn_scores.append(m_eval["dynamic_risk_score"])

    base_time_min = round((total_km / max(baseline_avg_speed, 5.0)) * 60.0, 2)
    mod_time_min = round((total_km / max(modified_speed_kmh, 5.0)) * 60.0, 2)
    base_stop = compute_stopping_distance_m(baseline_avg_speed)
    mod_stop = compute_stopping_distance_m(modified_speed_kmh)

    return {
        "experiment_type": "speed_management",
        "route_name": route_name,
        "params": {"modified_speed_kmh": modified_speed_kmh, "segment_count": len(segments)},
        "baseline": {
            "avg_speed_kmh": round(baseline_avg_speed, 1),
            "travel_time_min": base_time_min,
            "stopping_distance_m": base_stop,
            "mean_dynamic_risk": round(sum(base_dyn_scores) / max(len(base_dyn_scores), 1), 2),
            "advisory_warning_segments": base_warnings,
        },
        "modified": {
            "avg_speed_kmh": round(modified_speed_kmh, 1),
            "travel_time_min": mod_time_min,
            "stopping_distance_m": mod_stop,
            "mean_dynamic_risk": round(sum(mod_dyn_scores) / max(len(mod_dyn_scores), 1), 2),
            "advisory_warning_segments": mod_warnings,
        },
        "interpretation": (
            f"Setting simulated speed to {modified_speed_kmh:.0f} km/h changes estimated stopping distance "
            f"from {base_stop} m to {mod_stop} m and triggers speed advisories on {mod_warnings} of "
            f"{len(segments)} segments (baseline reference: {base_warnings})."
        ),
        "assumptions": [
            "Simulated vehicle speed does not represent real vehicle telemetry.",
            "Stopping distance uses fixed 1.2s reaction time and mu=0.65 dry urban friction.",
            "Segment speed limits reflect OSM mapped values or functional-class defaults where unmapped.",
        ],
    }


def _bpr_travel_time(free_flow_min: float, vc_ratio: float, alpha: float = 0.15, beta: float = 4.0) -> float:
    return free_flow_min * (1.0 + alpha * (max(vc_ratio, 0.0) ** beta))


def run_traffic_volume_experiment(
    *,
    route_name: str,
    distance_km: float,
    free_flow_speed_kmh: float,
    avg_lanes: float,
    base_risk_score: float,
    volume_multiplier: float,
) -> dict[str, Any]:
    """Experiment C: BPR volume-delay simulation under simulated demand variation."""
    # Assume 900 veh/hr/lane urban arterial effective capacity and 0.65 baseline V/C
    capacity_vph = max(avg_lanes, 1.0) * 900.0
    base_vc = 0.65
    mod_vc = round(base_vc * volume_multiplier, 3)

    free_flow_min = (distance_km / max(free_flow_speed_kmh, 10.0)) * 60.0
    base_time = round(_bpr_travel_time(free_flow_min, base_vc), 2)
    mod_time = round(_bpr_travel_time(free_flow_min, mod_vc), 2)

    base_speed = round(distance_km / max(base_time / 60.0, 0.01), 1)
    mod_speed = round(distance_km / max(mod_time / 60.0, 0.01), 1)

    # Conflict exposure increases with queue/density friction near capacity
    base_conflict = round(min(10.0, base_risk_score + 0.8 * max(0.0, base_vc - 0.5)), 2)
    mod_conflict = round(min(10.0, base_risk_score + 0.8 * max(0.0, mod_vc - 0.5)), 2)

    return {
        "experiment_type": "traffic_variation",
        "route_name": route_name,
        "params": {"volume_multiplier": volume_multiplier, "assumed_capacity_vph": round(capacity_vph)},
        "baseline": {
            "simulated_volume_vph": round(capacity_vph * base_vc),
            "vc_ratio": base_vc,
            "avg_speed_kmh": base_speed,
            "travel_time_min": base_time,
            "conflict_exposure_index": base_conflict,
        },
        "modified": {
            "simulated_volume_vph": round(capacity_vph * mod_vc),
            "vc_ratio": mod_vc,
            "avg_speed_kmh": mod_speed,
            "travel_time_min": mod_time,
            "conflict_exposure_index": mod_conflict,
        },
        "interpretation": (
            f"Scaling simulated traffic volume by {volume_multiplier:.2f}x shifts V/C from {base_vc:.2f} to "
            f"{mod_vc:.2f}, changing BPR modeled travel time from {base_time} min to {mod_time} min "
            f"and average speed from {base_speed} to {mod_speed} km/h."
        ),
        "assumptions": [
            "Uses deterministic Bureau of Public Roads (BPR) curve (alpha=0.15, beta=4.0).",
            "Assumes synthetic baseline V/C=0.65 and 900 veh/hr/lane urban capacity; not live traffic data.",
        ],
    }


def run_lane_closure_experiment(
    *,
    route_name: str,
    distance_km: float,
    free_flow_speed_kmh: float,
    baseline_lanes: int,
    closed_lanes: int,
    alt_route_distance_km: float | None = None,
    alt_route_risk: float | None = None,
    base_risk_score: float = 5.0,
) -> dict[str, Any]:
    """Experiment D: Deterministic lane-closure capacity & detour impact simulation."""
    effective_lanes = max(baseline_lanes, 1)
    actual_closed = min(max(closed_lanes, 0), effective_lanes)
    remaining_lanes = effective_lanes - actual_closed
    capacity_retained_pct = round((remaining_lanes / effective_lanes) * 100.0, 1)

    free_flow_min = (distance_km / max(free_flow_speed_kmh, 10.0)) * 60.0
    base_vc = 0.65
    base_time = round(_bpr_travel_time(free_flow_min, base_vc), 2)

    if remaining_lanes == 0:
        # Full segment closure: must divert to alternative corridor
        detour_km = alt_route_distance_km or round(distance_km * 1.28, 2)
        detour_risk = alt_route_risk or round(min(10.0, base_risk_score + 0.6), 2)
        mod_time = round(_bpr_travel_time((detour_km / max(free_flow_speed_kmh * 0.85, 10.0)) * 60.0, 0.82), 2)
        mod_vc = 0.82
        diverted_pct = 100.0
        interp = (
            f"Full closure ({actual_closed}/{effective_lanes} lanes closed) forces 100% simulated detour "
            f"({detour_km:.2f} km), increasing estimated travel time from {base_time} to {mod_time} min."
        )
    else:
        mod_vc = round(min(2.2, base_vc * (effective_lanes / remaining_lanes)), 3)
        mod_time = round(_bpr_travel_time(free_flow_min, mod_vc), 2)
        diverted_pct = round(max(0.0, min(65.0, (mod_vc - 0.85) * 45.0)), 1)
        detour_risk = round(min(10.0, base_risk_score + 0.55 * actual_closed), 2)
        interp = (
            f"Closing {actual_closed} of {effective_lanes} lanes retains {capacity_retained_pct}% capacity, "
            f"raising V/C to {mod_vc:.2f} and modeled travel time from {base_time} to {mod_time} min "
            f"(~{diverted_pct}% simulated overflow diversion)."
        )

    return {
        "experiment_type": "lane_closure",
        "route_name": route_name,
        "params": {"baseline_lanes": effective_lanes, "closed_lanes": actual_closed},
        "baseline": {
            "open_lanes": effective_lanes,
            "capacity_retained_pct": 100.0,
            "vc_ratio": base_vc,
            "travel_time_min": base_time,
            "diverted_flow_pct": 0.0,
            "corridor_risk_index": round(base_risk_score, 2),
        },
        "modified": {
            "open_lanes": remaining_lanes,
            "capacity_retained_pct": capacity_retained_pct,
            "vc_ratio": mod_vc,
            "travel_time_min": mod_time,
            "diverted_flow_pct": diverted_pct,
            "corridor_risk_index": detour_risk,
        },
        "interpretation": interp,
        "assumptions": [
            "Assumes capacity scales linearly with open lane count and baseline V/C=0.65.",
            "Full-closure detour estimates use the alternate corridor distance when available.",
            "Represents a deterministic bottleneck model, not a calibrated microsimulation.",
        ],
    }


def _webster_delay_sec(cycle_s: float, green_ratio: float, arrival_vph: float, saturation_vph: float = 1800.0) -> dict[str, float]:
    """Simplified Webster uniform + overflow delay approximation for one approach."""
    g_c = min(max(green_ratio, 0.15), 0.80)
    cap_vph = saturation_vph * g_c
    x = min(0.96, arrival_vph / max(cap_vph, 1.0))  # Degree of saturation capped below 1.0 for steady-state formula

    uniform_delay = (cycle_s * ((1.0 - g_c) ** 2)) / (2.0 * max(1.0 - g_c * x, 0.05))
    q_vps = arrival_vph / 3600.0
    overflow_delay = (x ** 2) / (2.0 * max(q_vps, 0.01) * max(1.0 - x, 0.04))
    avg_delay = round(min(240.0, uniform_delay + min(overflow_delay, 120.0)), 1)

    red_time_s = cycle_s * (1.0 - g_c)
    queue_veh = round((arrival_vph / 3600.0) * red_time_s + max(0.0, (arrival_vph - cap_vph) / 60.0), 1)
    throughput_vph = round(min(arrival_vph, cap_vph))
    return {
        "avg_wait_sec": avg_delay,
        "queue_length_veh": queue_veh,
        "throughput_vph": throughput_vph,
        "degree_of_saturation": round(x, 2),
    }


def run_signal_timing_experiment(
    *,
    corridor_name: str,
    junction_count: int,
    base_travel_time_min: float,
    baseline_cycle_s: float = 90.0,
    baseline_green_ratio: float = 0.45,
    modified_cycle_s: float = 110.0,
    modified_green_ratio: float = 0.55,
    arrival_flow_vph: float = 750.0,
) -> dict[str, Any]:
    """Experiment E: Deterministic signal timing comparison using Webster-style delay."""
    signalized_nodes = max(1, min(junction_count, 8))
    b_sig = _webster_delay_sec(baseline_cycle_s, baseline_green_ratio, arrival_flow_vph)
    m_sig = _webster_delay_sec(modified_cycle_s, modified_green_ratio, arrival_flow_vph)

    b_corridor_min = round(base_travel_time_min + (b_sig["avg_wait_sec"] * signalized_nodes) / 60.0, 2)
    m_corridor_min = round(base_travel_time_min + (m_sig["avg_wait_sec"] * signalized_nodes) / 60.0, 2)

    return {
        "experiment_type": "signal_timing",
        "route_name": corridor_name,
        "params": {
            "baseline_cycle_s": baseline_cycle_s,
            "baseline_green_ratio": baseline_green_ratio,
            "modified_cycle_s": modified_cycle_s,
            "modified_green_ratio": modified_green_ratio,
            "arrival_flow_vph": arrival_flow_vph,
            "modeled_signalized_junctions": signalized_nodes,
        },
        "baseline": {**b_sig, "estimated_travel_time_min": b_corridor_min},
        "modified": {**m_sig, "estimated_travel_time_min": m_corridor_min},
        "interpretation": (
            f"Adjusting cycle from {baseline_cycle_s:.0f}s (g/C={baseline_green_ratio:.2f}) to "
            f"{modified_cycle_s:.0f}s (g/C={modified_green_ratio:.2f}) shifts modeled per-junction wait "
            f"from {b_sig['avg_wait_sec']}s to {m_sig['avg_wait_sec']}s and queue from "
            f"{b_sig['queue_length_veh']} to {m_sig['queue_length_veh']} vehicles."
        ),
        "assumptions": [
            "Uses steady-state Webster uniform+overflow delay approximation with 1800 veh/hr saturation flow.",
            "Simulated throughput and queue changes reflect single-approach assumptions; SUMO integration is planned for Semester 2.",
        ],
    }
