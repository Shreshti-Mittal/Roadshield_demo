export interface AccidentStat {
  state: string;
  city: string;
  year: number;
  total_accidents: number;
  persons_killed: number;
  persons_injured: number;
  two_wheelers_involved: number;
  pedestrians_killed: number;
  fatality_rate: number;
  injury_rate: number;
  source_note: string;
}

export interface OverviewData {
  study_area: string;
  total_segments: number;
  urban_pilot_segments: number;
  mean_risk_score: number;
  mean_data_completeness: number;
  risk_tier_counts: Record<string, number>;
  hazard_status_counts: Record<string, number>;
  accident_records: AccidentStat[];
  guardrails: string[];
}

export interface RoadSegmentLite {
  id: number;
  name: string;
  ref: string | null;
  highway: string;
  lanes: number;
  maxspeed: number;
  oneway: boolean;
  length_m: number;
  junction_degree: number;
  data_completeness: number;
  risk_score: number;
  risk_category: "Low estimated risk" | "Medium estimated risk" | "High estimated risk" | string;
  advisory_message: string;
  coords: [number, number][];
}

export interface ContributingFactor {
  factor: string;
  label: string;
  delta: number;
  detail: string;
}

export interface RoadSegmentDetail extends RoadSegmentLite {
  u: number;
  v: number;
  osmid: string | null;
  is_name_mapped: boolean;
  bridge: string | null;
  tunnel: string | null;
  junction: string | null;
  width_m: number | null;
  u_degree: number;
  v_degree: number;
  missing_attributes_note: string;
  contributing_factors: ContributingFactor[];
  explanation: string;
  is_urban_pilot: boolean;
  historical_accident_context: string;
}

export interface RouteSegmentItem {
  id: number;
  name: string;
  highway: string;
  lanes: number;
  maxspeed: number;
  oneway: boolean;
  length_m: number;
  junction_degree: number;
  data_completeness: number;
  risk_score: number;
  risk_category: string;
  explanation: string;
  advisory_message: string;
  coords: [number, number][];
}

export interface PredefinedRoute {
  id: string;
  name: string;
  corridor_label?: string;
  origin_name?: string;
  destination_name?: string;
  profile_summary?: string;
  distance_km: number;
  estimated_travel_min: number;
  avg_risk_score: number;
  max_risk_score: number;
  high_risk_share_pct: number;
  junction_count: number;
  segment_count: number;
  coords: [number, number][];
  comparison_notes: string;
  segments?: RouteSegmentItem[];
}

export interface SpeedAdvisoryResult {
  level: "safe" | "caution" | "warning" | "critical";
  headline: string;
  message: string;
  simulated_speed_kmh: number;
  segment_speed_reference_kmh: number;
  advisory_ceiling_kmh: number;
  stopping_distance_m: number;
  baseline_stopping_distance_m: number;
  baseline_risk_score: number;
  dynamic_risk_score: number;
  risk_category: string;
  is_simulated: boolean;
}

export interface ExperimentResult {
  id?: number;
  title?: string;
  experiment_type: string;
  route_name: string;
  params: Record<string, number | string>;
  baseline: Record<string, number>;
  modified: Record<string, number>;
  interpretation: string;
  assumptions: string[];
  is_simulated?: boolean;
}

export interface HazardHistoryItem {
  status: string;
  actor: string;
  timestamp: string;
  note: string;
}

export interface HazardItem {
  id: number;
  title: string;
  hazard_type: "pothole" | "waterlogging" | "roadblock" | "accident" | "closure";
  severity: "low" | "medium" | "high";
  status: "pending" | "verified" | "rejected" | "resolved";
  source_type: "simulated_demo" | "commuter_report" | "authority";
  lat: number;
  lng: number;
  road_name: string | null;
  segment_id: number | null;
  description: string;
  reported_by: string;
  verified_by: string | null;
  resolution_note: string | null;
  history: HazardHistoryItem[];
  created_at: string | null;
  updated_at: string | null;
}

export interface AuthSession {
  access_token: string;
  username: string;
  role: string;
  full_name: string;
}

export interface AuthoritySummary {
  authenticated_as: { username: string; full_name: string; role: string };
  priority_segments: Array<{
    id: number;
    name: string;
    highway: string;
    risk_score: number;
    risk_category: string;
    junction_degree: number;
    lanes: number;
    maxspeed: number;
    data_completeness: number;
    length_m: number;
  }>;
  highway_class_breakdown: Array<{
    highway: string;
    segment_count: number;
    avg_risk_score: number;
    avg_completeness: number;
  }>;
}
