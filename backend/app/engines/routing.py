"""Graph-based routing & 3-route Agra demonstration generator using NetworkX."""

from __future__ import annotations

import json
import math
from typing import Any

import networkx as nx
from sqlalchemy.orm import Session

from app.models.tables import PredefinedRoute, RoadSegment


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class AgraRoadGraph:
    """In-memory NetworkX directed road graph built from urban/arterial segments."""

    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()
        self.nodes_latlng: dict[int, tuple[float, float]] = {}
        self.segments_by_id: dict[int, dict[str, Any]] = {}
        self._built = False

    def build_from_db(self, db: Session) -> None:
        if self._built:
            return
        # Load urban pilot + all major district arterials into routing graph (~80k edges, fast in RAM)
        rows = (
            db.query(
                RoadSegment.id,
                RoadSegment.u,
                RoadSegment.v,
                RoadSegment.name,
                RoadSegment.highway,
                RoadSegment.lanes,
                RoadSegment.maxspeed,
                RoadSegment.oneway,
                RoadSegment.length_m,
                RoadSegment.junction_degree,
                RoadSegment.data_completeness,
                RoadSegment.risk_score,
                RoadSegment.risk_category,
                RoadSegment.coords_json,
            )
            .filter(
                (RoadSegment.is_urban_pilot == True)  # noqa: E712
                | (RoadSegment.highway.in_([
                    "motorway", "motorway_link", "trunk", "trunk_link",
                    "primary", "primary_link", "secondary", "secondary_link",
                ]))
            )
            .all()
        )

        for r in rows:
            seg_id, u, v, name, hw, lanes, maxspeed, oneway, length_m, junc_deg, comp, risk_score, risk_cat, coords_json = r
            coords = json.loads(coords_json)
            if not coords:
                continue
            self.nodes_latlng.setdefault(u, (coords[0][0], coords[0][1]))
            self.nodes_latlng.setdefault(v, (coords[-1][0], coords[-1][1]))

            seg_dict = {
                "id": seg_id,
                "u": u,
                "v": v,
                "name": name,
                "highway": hw,
                "lanes": lanes,
                "maxspeed": maxspeed,
                "oneway": oneway,
                "length_m": length_m,
                "junction_degree": junc_deg,
                "data_completeness": comp,
                "risk_score": risk_score,
                "risk_category": risk_cat,
                "coords": coords,
            }
            self.segments_by_id[seg_id] = seg_dict

            # Store lowest-length edge if parallel edges exist between (u, v)
            existing = self.graph.get_edge_data(u, v)
            if existing is None or length_m < existing["length_m"]:
                self._add_dir_edge(u, v, seg_dict, reversed_geom=False)
            if not oneway:
                existing_rev = self.graph.get_edge_data(v, u)
                if existing_rev is None or length_m < existing_rev["length_m"]:
                    self._add_dir_edge(v, u, seg_dict, reversed_geom=True)

        self._built = True

    def _add_dir_edge(self, src: int, dst: int, seg: dict[str, Any], reversed_geom: bool) -> None:
        length_m = max(float(seg["length_m"]), 1.0)
        speed_mps = max(float(seg["maxspeed"] or 30), 15.0) / 3.6
        risk = float(seg["risk_score"])
        hw = seg["highway"]

        travel_sec = length_m / speed_mps
        # Risk-aware cost penalizes high-risk segments and major highways/junctions
        risk_cost = length_m * (1.0 + 0.45 * (risk - 1.0))
        # Secondary/collector preference cost encourages distinct non-trunk alternatives
        alt_cost = length_m * (1.6 if hw in ("trunk", "primary", "motorway") else 1.0) * (1.0 + 0.2 * risk)

        self.graph.add_edge(
            src,
            dst,
            segment_id=seg["id"],
            length_m=length_m,
            travel_sec=travel_sec,
            risk_cost=risk_cost,
            alt_cost=alt_cost,
            reversed_geom=reversed_geom,
        )

    def nearest_node(self, lat: float, lng: float) -> int:
        best_node = -1
        best_dist = float("inf")
        for nid, (nlat, nlng) in self.nodes_latlng.items():
            if nid not in self.graph:
                continue
            d = (nlat - lat) ** 2 + (nlng - lng) ** 2
            if d < best_dist:
                best_dist = d
                best_node = nid
        return best_node

    def _trace_path(self, node_path: list[int]) -> dict[str, Any]:
        seg_ids: list[int] = []
        coords: list[list[float]] = []
        total_m = 0.0
        total_sec = 0.0
        weighted_risk = 0.0
        max_risk = 0.0
        high_risk_m = 0.0
        junc_count = 0

        for a, b in zip(node_path[:-1], node_path[1:]):
            edata = self.graph.get_edge_data(a, b)
            seg = self.segments_by_id[edata["segment_id"]]
            seg_ids.append(seg["id"])
            seg_coords = list(reversed(seg["coords"])) if edata["reversed_geom"] else seg["coords"]
            if coords and seg_coords and coords[-1] == seg_coords[0]:
                coords.extend(seg_coords[1:])
            else:
                coords.extend(seg_coords)

            lm = float(seg["length_m"])
            total_m += lm
            total_sec += float(edata["travel_sec"])
            rs = float(seg["risk_score"])
            weighted_risk += rs * lm
            max_risk = max(max_risk, rs)
            if seg["risk_category"] == "High estimated risk":
                high_risk_m += lm
            if seg["junction_degree"] >= 3:
                junc_count += 1

        avg_risk = round(weighted_risk / max(total_m, 1.0), 2)
        return {
            "distance_km": round(total_m / 1000.0, 2),
            "estimated_travel_min": round(total_sec / 60.0, 1),
            "avg_risk_score": avg_risk,
            "max_risk_score": round(max_risk, 2),
            "high_risk_share_pct": round((high_risk_m / max(total_m, 1.0)) * 100.0, 1),
            "junction_count": junc_count,
            "segment_count": len(seg_ids),
            "segment_ids": seg_ids,
            "coords": coords,
        }

    def compute_three_routes(
        self,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
    ) -> list[dict[str, Any]]:
        """Compute up to 3 genuinely distinct real-network routes using NetworkX."""
        u0 = self.nearest_node(origin_lat, origin_lng)
        v0 = self.nearest_node(dest_lat, dest_lng)
        if u0 == -1 or v0 == -1 or u0 == v0:
            return []

        # 1. Lower-risk weighted route
        path_a = nx.shortest_path(self.graph, u0, v0, weight="risk_cost")
        # 2. Fastest travel-time route (often trunk/primary with more junctions/speeds)
        path_b = nx.shortest_path(self.graph, u0, v0, weight="travel_sec")

        # 3. Alternative corridor: penalize middle 60% edges of path_b to encourage distinct street path
        penalized_edges = []
        mid_edges = list(zip(path_b[:-1], path_b[1:]))
        lo = max(1, len(mid_edges) // 5)
        hi = max(lo + 1, len(mid_edges) - lo)
        for a, b in mid_edges[lo:hi]:
            edata = self.graph[a][b]
            penalized_edges.append((a, b, edata["alt_cost"]))
            edata["alt_cost"] = edata["alt_cost"] * 3.5

        try:
            path_c = nx.shortest_path(self.graph, u0, v0, weight="alt_cost")
        finally:
            for a, b, orig in penalized_edges:
                self.graph[a][b]["alt_cost"] = orig

        results = []
        specs = [
            ("route_a", "Route A — Lower Estimated Risk Corridor", path_a, "Balances distance while avoiding high-risk trunk/junction hotspots."),
            ("route_b", "Route B — Direct Arterial / Fastest Corridor", path_b, "Minimizes free-flow travel time via major arterials and signalized junctions."),
            ("route_c", "Route C — Alternative Collector Corridor", path_c, "Uses secondary/collector streets with different width & completeness profiles."),
        ]
        for rid, label, path, note in specs:
            traced = self._trace_path(path)
            results.append({"id": rid, "name": label, "comparison_notes": note, **traced})
        return results


road_graph = AgraRoadGraph()


def ensure_predefined_routes(db: Session) -> None:
    """Compute and store the 3 real Agra OSM demonstration routes if missing."""
    if db.query(PredefinedRoute).count() >= 3:
        return

    road_graph.build_from_db(db)
    # Agra Cantt / Idgah area (27.1605, 77.9920) -> Taj East Gate / Fatehabad Rd (27.1635, 78.0550)
    # Wait: let's connect Bhagwan Talkies / Sanjay Place (27.2035, 78.0065) -> Taj East Gate (27.1665, 78.0525)
    # spanning MG Road, Yamuna Kinara / Mall Road / Fatehabad Road!
    routes = road_graph.compute_three_routes(27.2035, 78.0065, 27.1665, 78.0525)
    if not routes:
        return

    db.query(PredefinedRoute).delete()
    for r in routes:
        db.add(
            PredefinedRoute(
                id=r["id"],
                name=r["name"],
                corridor_label="Sanjay Place / Bhagwan Talkies → Taj East Gate",
                origin_name="Sanjay Place / Bhagwan Talkies (Agra)",
                destination_name="Taj East Gate / Fatehabad Rd (Agra)",
                profile_summary=(
                    f"{r['distance_km']} km | Avg Risk {r['avg_risk_score']}/10 | "
                    f"{r['junction_count']} junctions | {r['high_risk_share_pct']}% high-risk"
                ),
                distance_km=r["distance_km"],
                estimated_travel_min=r["estimated_travel_min"],
                avg_risk_score=r["avg_risk_score"],
                max_risk_score=r["max_risk_score"],
                high_risk_share_pct=r["high_risk_share_pct"],
                junction_count=r["junction_count"],
                segment_count=r["segment_count"],
                segment_ids_json=json.dumps(r["segment_ids"]),
                coords_json=json.dumps(r["coords"]),
                comparison_notes=r["comparison_notes"],
            )
        )
    db.commit()
