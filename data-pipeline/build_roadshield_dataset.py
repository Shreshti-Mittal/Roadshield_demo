"""Reproducible RoadShield Data Enrichment & 3-Tier Explainable Risk Pipeline.

Reads the processed Agra OSM road network (`data/processed/agra_road_segments.gpkg`)
and historical macro accident table (`data/processed/cleaned_agra_accidents.csv`),
preserves original provenance, computes topological junction degree, data
completeness indicators, urban pilot flags, and a calibrated 3-tier explainable
infrastructure risk score (`Low estimated risk`, `Medium estimated risk`,
`High estimated risk`).

Outputs:
  - `data/processed/agra_road_segments_enriched.sqlite` (fast indexed spatial/bbox store
    also used for PostGIS bulk loading and NetworkX routing)
  - `data/processed/pipeline_qa_report.json` (reproducibility & QA verification metrics)
"""

from __future__ import annotations

import json
import sqlite3
import struct
from collections import Counter
from pathlib import Path
from typing import Any

from shapely import wkb
from shapely.geometry import LineString

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_GPKG = ROOT_DIR / "data" / "processed" / "agra_road_segments.gpkg"
OUT_SQLITE = ROOT_DIR / "data" / "processed" / "agra_road_segments_enriched.sqlite"
QA_REPORT = ROOT_DIR / "data" / "processed" / "pipeline_qa_report.json"

# Agra Urban / Municipal Pilot Bounding Box (covers Tajganj, MG Road, Sanjay Place,
# Sikandra, Kamla Nagar, Yamuna Kinara, Fatehabad Rd, Shahganj, Agra Cantt, Ring Rd core)
URBAN_BBOX = {
    "min_x": 77.90,
    "max_x": 78.12,
    "min_y": 27.10,
    "max_y": 27.26,
}

# Functional classification baseline structural exposure (0.5 - 5.5 scale)
HIGHWAY_BASE_SCORE: dict[str, float] = {
    "motorway": 5.5,
    "motorway_link": 5.0,
    "trunk": 4.8,
    "trunk_link": 4.4,
    "primary": 4.2,
    "primary_link": 3.8,
    "secondary": 3.2,
    "secondary_link": 2.9,
    "tertiary": 2.4,
    "tertiary_link": 2.1,
    "residential": 1.4,
    "living_street": 1.1,
    "unclassified": 1.3,
}

# Context-aware Stage-1 imputation defaults (used to detect likely non-default OSM tags)
STAGE1_SPEED_DEFAULTS: dict[str, int] = {
    "motorway": 80,
    "motorway_link": 80,
    "trunk": 80,
    "trunk_link": 80,
    "primary": 50,
    "primary_link": 50,
    "secondary": 40,
    "secondary_link": 40,
    "tertiary": 30,
    "tertiary_link": 30,
    "residential": 30,
    "living_street": 30,
    "unclassified": 30,
}

# 3-Tier Blueprint Risk Thresholds (1.0 - 10.0 scale)
LOW_MAX = 3.49
MEDIUM_MAX = 6.49


def parse_gpkg_geom(blob: bytes) -> tuple[LineString, tuple[float, float, float, float]]:
    """Strip the OGC GeoPackage binary header and return Shapely LineString + bbox."""
    if blob[:2] != b"GP":
        raise ValueError("Invalid GeoPackage geometry magic header")
    flags = blob[3]
    envelope_type = (flags >> 1) & 0b111
    envelope_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    offset = 8 + envelope_sizes[envelope_type]
    geom = wkb.loads(blob[offset:])
    if not isinstance(geom, LineString):
        raise ValueError(f"Expected LineString, got {type(geom)}")
    return geom, geom.bounds


def clean_str(val: Any) -> str | None:
    """Normalize string values, converting literal 'nan'/'None'/empty strings to None."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"nan", "none", "null"}:
        return None
    return s


def normalize_highway(raw: str | None) -> str:
    """Handle list-encoded or rare OSM highway tags uniformly."""
    if not raw:
        return "unclassified"
    s = raw.strip()
    if s.startswith("["):
        # Pick primary token from serialized list e.g. "['residential', 'unclassified']"
        inner = s.strip("[]").replace("'", "").replace('"', "")
        s = inner.split(",")[0].strip()
    return s


def compute_segment_risk(
    *,
    highway: str,
    lanes: int,
    maxspeed: int,
    oneway: bool,
    length_m: float,
    junction_degree: int,
    junction_tag: str | None,
    bridge: str | None,
    tunnel: str | None,
    width: str | None,
    name: str | None,
    stage1_score: float | None,
) -> dict[str, Any]:
    """Calculate transparent 3-tier infrastructure risk score and explanations.

    Missing OSM attributes are surfaced through `data_completeness` and never
    treated as proof of physical danger.
    """
    hw_norm = normalize_highway(highway)
    base = HIGHWAY_BASE_SCORE.get(hw_norm, 1.8)
    factors: list[dict[str, Any]] = [
        {
            "factor": "road_classification",
            "label": f"Functional class '{hw_norm}'",
            "delta": round(base, 2),
            "detail": f"Baseline structural & traffic-hierarchy exposure for {hw_norm} roads.",
        }
    ]
    score = base

    # 1. Directional flow friction
    if oneway:
        delta_flow = -0.6
        factors.append({
            "factor": "oneway_flow",
            "label": "One-way separated flow",
            "delta": delta_flow,
            "detail": "Eliminates opposing head-on conflict streams.",
        })
    else:
        delta_flow = 0.7
        factors.append({
            "factor": "twoway_flow",
            "label": "Two-way opposing traffic",
            "delta": delta_flow,
            "detail": "Opposing traffic streams increase head-on and overtaking conflict exposure.",
        })
    score += delta_flow

    # 2. Speed environment (imputed defaults documented explicitly)
    if maxspeed >= 80:
        delta_speed = 1.6
        speed_note = f"High speed ceiling ({maxspeed} km/h)"
    elif maxspeed >= 50:
        delta_speed = 0.9
        speed_note = f"Moderate arterial speed ({maxspeed} km/h)"
    else:
        delta_speed = 0.2
        speed_note = f"Low urban speed ({maxspeed} km/h)"
    score += delta_speed
    factors.append({
        "factor": "speed_environment",
        "label": speed_note,
        "delta": delta_speed,
        "detail": "Higher operating speeds reduce reaction time and increase impact severity.",
    })

    # 3. Lane geometry
    if lanes <= 1:
        delta_lanes = 0.9
        lane_note = "Single-lane restricted clearance (<=1 lane)"
    elif lanes >= 3:
        delta_lanes = 0.5
        lane_note = f"Multi-lane weaving complexity ({lanes} lanes)"
    else:
        delta_lanes = 0.0
        lane_note = "Standard 2-lane cross-section"
    if delta_lanes != 0.0:
        score += delta_lanes
        factors.append({
            "factor": "lane_geometry",
            "label": lane_note,
            "delta": delta_lanes,
            "detail": "Cross-sectional lane count affects lateral clearance and lane-change conflicts.",
        })

    # 4. Graph junction / intersection exposure (from u/v node degrees + OSM junction tag)
    if junction_tag or junction_degree >= 5:
        delta_junc = 1.1
        junc_label = f"High intersection connectivity (node degree {junction_degree}" + (
            f", tag={junction_tag}" if junction_tag else ""
        ) + ")"
    elif junction_degree >= 4:
        delta_junc = 0.65
        junc_label = f"4-way+ junction connectivity (node degree {junction_degree})"
    elif junction_degree == 3:
        delta_junc = 0.25
        junc_label = "T-junction connectivity (node degree 3)"
    else:
        delta_junc = 0.0
        junc_label = "Mid-block / low junction connectivity"
    if delta_junc > 0.0:
        score += delta_junc
        factors.append({
            "factor": "junction_exposure",
            "label": junc_label,
            "delta": delta_junc,
            "detail": "Higher intersection degree introduces turning, crossing, and merging conflict points.",
        })

    # 5. Structural geometry (bridge / tunnel / narrow mapped width)
    if bridge and bridge.lower() != "no":
        score += 0.4
        factors.append({
            "factor": "bridge_structure",
            "label": f"Bridge structure ({bridge})",
            "delta": 0.4,
            "detail": "Constrained shoulder width and elevation transitions on bridge segments.",
        })
    if tunnel and tunnel.lower() != "no":
        score += 0.45
        factors.append({
            "factor": "tunnel_underpass",
            "label": f"Tunnel/underpass ({tunnel})",
            "delta": 0.45,
            "detail": "Visibility transition and constrained lateral escape zones.",
        })

    # Parse numeric width when genuinely mapped
    parsed_width_m: float | None = None
    if width:
        try:
            w_token = width.lower().replace("m", "").strip().split()[0]
            parsed_width_m = float(w_token)
            if parsed_width_m < 5.0:
                score += 0.4
                factors.append({
                    "factor": "narrow_mapped_width",
                    "label": f"Narrow mapped width ({parsed_width_m:.1f} m)",
                    "delta": 0.4,
                    "detail": "Limited physical roadway width reduces passing clearance.",
                })
        except ValueError:
            parsed_width_m = None

    final_score = round(max(1.0, min(10.0, score)), 2)

    if final_score <= LOW_MAX:
        category = "Low estimated risk"
        advisory = (
            "Low baseline infrastructure risk. Maintain posted urban speed limits and watch for pedestrians."
        )
    elif final_score <= MEDIUM_MAX:
        category = "Medium estimated risk"
        advisory = (
            "Moderate infrastructure exposure. Reduce speed near junctions and maintain safe following distance."
        )
    else:
        category = "High estimated risk"
        advisory = (
            "Elevated estimated infrastructure risk. Exercise caution, keep speed within safe limits, "
            "and stay alert at intersections and merging lanes."
        )

    # Data completeness indicator (honest accounting of genuinely mapped vs Stage-1 imputed tags)
    # Note: In Stage-1 gpkg, lanes and maxspeed were already imputed across all rows;
    # non-default values indicate likely explicit OSM tags.
    non_default_lanes = lanes != 2
    expected_default_speed = STAGE1_SPEED_DEFAULTS.get(hw_norm, 30)
    non_default_speed = maxspeed != expected_default_speed
    observed_signals = [
        True,  # highway classification is 100% mapped
        True,  # oneway topology is 100% mapped
        name is not None,
        non_default_lanes,
        non_default_speed,
        width is not None,
        bridge is not None or tunnel is not None or junction_tag is not None,
    ]
    completeness = round(sum(1 for x in observed_signals if x) / len(observed_signals), 2)

    missing_notes = []
    if not non_default_lanes:
        missing_notes.append("lane count uses class default (2)")
    if not non_default_speed:
        missing_notes.append(f"speed limit uses class default ({maxspeed} km/h)")
    if width is None:
        missing_notes.append("road width unmapped")
    missing_notes.append("surface unmapped in OSM")

    # Build human-readable explanation
    top_reasons = [f["label"] for f in sorted(factors, key=lambda x: abs(x["delta"]), reverse=True)[:3]]
    explanation = (
        f"{category} ({final_score:.2f}/10.0) driven by: "
        + "; ".join(top_reasons)
        + f". Data completeness: {int(completeness * 100)}% "
        + f"(note: {', '.join(missing_notes[:2])}; missing attributes are not treated as proof of hazard)."
    )

    return {
        "highway_norm": hw_norm,
        "risk_score": final_score,
        "risk_category": category,
        "data_completeness": completeness,
        "missing_attributes_note": "; ".join(missing_notes),
        "contributing_factors": factors,
        "explanation": explanation,
        "advisory_message": advisory,
        "parsed_width_m": parsed_width_m,
        "stage1_score": stage1_score,
    }


def main() -> None:
    if not SRC_GPKG.exists():
        raise FileNotFoundError(f"Missing source GeoPackage: {SRC_GPKG}")

    src_conn = sqlite3.connect(str(SRC_GPKG))
    src_cur = src_conn.cursor()

    rows = src_cur.execute(
        """
        SELECT fid, geom, u, v, key, osmid, highway, lanes, name, ref,
               oneway, length, tunnel, bridge, access, maxspeed, junction, width,
               Calculated_Risk_Score
        FROM agra_road_segments
        """
    ).fetchall()

    # Pass 1: compute undirected topological node degree across all 124,569 edges
    node_degree: Counter[int] = Counter()
    for r in rows:
        node_degree[int(r[2])] += 1
        node_degree[int(r[3])] += 1

    if OUT_SQLITE.exists():
        OUT_SQLITE.unlink()

    out_conn = sqlite3.connect(str(OUT_SQLITE))
    out_cur = out_conn.cursor()
    out_cur.execute("PRAGMA journal_mode=WAL;")
    out_cur.execute("PRAGMA synchronous=NORMAL;")

    out_cur.execute(
        """
        CREATE TABLE road_segments (
            id INTEGER PRIMARY KEY,
            u INTEGER NOT NULL,
            v INTEGER NOT NULL,
            edge_key INTEGER NOT NULL,
            osmid TEXT,
            name TEXT,
            ref TEXT,
            highway TEXT NOT NULL,
            lanes INTEGER NOT NULL,
            maxspeed INTEGER NOT NULL,
            oneway INTEGER NOT NULL,
            length_m REAL NOT NULL,
            bridge TEXT,
            tunnel TEXT,
            junction TEXT,
            width_raw TEXT,
            width_m REAL,
            u_degree INTEGER NOT NULL,
            v_degree INTEGER NOT NULL,
            junction_degree INTEGER NOT NULL,
            data_completeness REAL NOT NULL,
            missing_attributes_note TEXT NOT NULL,
            stage1_risk_score REAL,
            risk_score REAL NOT NULL,
            risk_category TEXT NOT NULL,
            contributing_factors_json TEXT NOT NULL,
            explanation TEXT NOT NULL,
            advisory_message TEXT NOT NULL,
            is_urban_pilot INTEGER NOT NULL,
            min_x REAL NOT NULL,
            min_y REAL NOT NULL,
            max_x REAL NOT NULL,
            max_y REAL NOT NULL,
            geom_wkt TEXT NOT NULL,
            coords_json TEXT NOT NULL
        );
        """
    )

    batch: list[tuple[Any, ...]] = []
    tier_counts: Counter[str] = Counter()
    urban_tier_counts: Counter[str] = Counter()
    urban_count = 0
    score_sum = 0.0
    completeness_sum = 0.0

    for r in rows:
        (
            fid, geom_blob, u, v, edge_key, osmid, highway, lanes, name, ref,
            oneway, length_m, tunnel, bridge, access, maxspeed, junction, width,
            stage1_score,
        ) = r
        geom, (min_x, min_y, max_x, max_y) = parse_gpkg_geom(geom_blob)
        coords_latlng = [[round(y, 6), round(x, 6)] for x, y in geom.coords]

        u_int, v_int = int(u), int(v)
        u_deg = node_degree[u_int]
        v_deg = node_degree[v_int]
        junc_deg = max(u_deg, v_deg)

        clean_name = clean_str(name)
        clean_ref = clean_str(ref)
        clean_bridge = clean_str(bridge)
        clean_tunnel = clean_str(tunnel)
        clean_junction = clean_str(junction)
        clean_width = clean_str(width)

        lanes_int = int(lanes) if lanes is not None else 2
        speed_int = int(maxspeed) if maxspeed is not None else 30
        oneway_bool = bool(oneway)
        length_val = float(length_m) if length_m is not None else 0.0

        risk = compute_segment_risk(
            highway=str(highway),
            lanes=lanes_int,
            maxspeed=speed_int,
            oneway=oneway_bool,
            length_m=length_val,
            junction_degree=junc_deg,
            junction_tag=clean_junction,
            bridge=clean_bridge,
            tunnel=clean_tunnel,
            width=clean_width,
            name=clean_name,
            stage1_score=float(stage1_score) if stage1_score is not None else None,
        )

        is_urban = (
            max_x >= URBAN_BBOX["min_x"]
            and min_x <= URBAN_BBOX["max_x"]
            and max_y >= URBAN_BBOX["min_y"]
            and min_y <= URBAN_BBOX["max_y"]
        )
        if is_urban:
            urban_count += 1
            urban_tier_counts[risk["risk_category"]] += 1

        tier_counts[risk["risk_category"]] += 1
        score_sum += risk["risk_score"]
        completeness_sum += risk["data_completeness"]

        batch.append((
            int(fid),
            u_int,
            v_int,
            int(edge_key),
            clean_str(osmid),
            clean_name,
            clean_ref,
            risk["highway_norm"],
            lanes_int,
            speed_int,
            1 if oneway_bool else 0,
            round(length_val, 3),
            clean_bridge,
            clean_tunnel,
            clean_junction,
            clean_width,
            risk["parsed_width_m"],
            u_deg,
            v_deg,
            junc_deg,
            risk["data_completeness"],
            risk["missing_attributes_note"],
            risk["stage1_score"],
            risk["risk_score"],
            risk["risk_category"],
            json.dumps(risk["contributing_factors"]),
            risk["explanation"],
            risk["advisory_message"],
            1 if is_urban else 0,
            min_x,
            min_y,
            max_x,
            max_y,
            geom.wkt,
            json.dumps(coords_latlng),
        ))

        if len(batch) >= 5000:
            out_cur.executemany(
                "INSERT INTO road_segments VALUES (" + ",".join(["?"] * 35) + ")",
                batch,
            )
            batch.clear()

    if batch:
        out_cur.executemany(
            "INSERT INTO road_segments VALUES (" + ",".join(["?"] * 35) + ")",
            batch,
        )

    out_cur.execute("CREATE INDEX idx_rs_bbox ON road_segments (min_x, max_x, min_y, max_y);")
    out_cur.execute("CREATE INDEX idx_rs_highway ON road_segments (highway);")
    out_cur.execute("CREATE INDEX idx_rs_risk_cat ON road_segments (risk_category);")
    out_cur.execute("CREATE INDEX idx_rs_urban ON road_segments (is_urban_pilot);")
    out_cur.execute("CREATE INDEX idx_rs_uv ON road_segments (u, v);")
    out_conn.commit()
    out_conn.close()
    src_conn.close()

    total = len(rows)
    qa = {
        "total_segments": total,
        "urban_pilot_segments": urban_count,
        "urban_bbox": URBAN_BBOX,
        "mean_risk_score": round(score_sum / total, 3),
        "mean_data_completeness": round(completeness_sum / total, 3),
        "risk_tier_distribution_all": dict(tier_counts),
        "risk_tier_distribution_urban": dict(urban_tier_counts),
        "thresholds": {"low_max": LOW_MAX, "medium_max": MEDIUM_MAX},
        "source_file": str(SRC_GPKG.relative_to(ROOT_DIR)),
        "output_file": str(OUT_SQLITE.relative_to(ROOT_DIR)),
    }
    QA_REPORT.write_text(json.dumps(qa, indent=2), encoding="utf-8")
    print(json.dumps(qa, indent=2))


if __name__ == "__main__":
    main()
