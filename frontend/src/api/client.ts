import type {
  AuthSession,
  AuthoritySummary,
  ExperimentResult,
  HazardItem,
  OverviewData,
  PredefinedRoute,
  RoadSegmentDetail,
  RoadSegmentLite,
  SpeedAdvisoryResult,
} from "../types/roadshield";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => request<OverviewData>("/api/overview"),

  getSegments: (params: {
    min_lng: number;
    min_lat: number;
    max_lng: number;
    max_lat: number;
    zoom: number;
    risk_category?: string;
  }) => {
    const qs = new URLSearchParams({
      min_lng: String(params.min_lng),
      min_lat: String(params.min_lat),
      max_lng: String(params.max_lng),
      max_lat: String(params.max_lat),
      zoom: String(params.zoom),
    });
    if (params.risk_category) qs.set("risk_category", params.risk_category);
    return request<{
      count: number;
      zoom: number;
      layer_description: string;
      data_source_type: string;
      segments: RoadSegmentLite[];
    }>(`/api/segments?${qs.toString()}`);
  },

  getSegmentDetail: (id: number) => request<RoadSegmentDetail>(`/api/segments/${id}`),

  getPredefinedRoutes: () =>
    request<{ routes: PredefinedRoute[]; interpretation_note: string }>("/api/routes/predefined"),

  compareCustomRoutes: (body: {
    origin_lat: number;
    origin_lng: number;
    dest_lat: number;
    dest_lng: number;
  }) =>
    request<{ routes: PredefinedRoute[] }>("/api/routes/compare", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  evaluateSpeedAdvisory: (segment_id: number, simulated_speed_kmh: number) =>
    request<SpeedAdvisoryResult>("/api/simulate/speed-advisory", {
      method: "POST",
      body: JSON.stringify({ segment_id, simulated_speed_kmh }),
    }),

  runExperiment: (payload: Record<string, unknown>) =>
    request<ExperimentResult>("/api/experiments/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getExperimentHistory: () =>
    request<{
      experiments: Array<{
        id: number;
        experiment_type: string;
        title: string;
        params: Record<string, unknown>;
        baseline: Record<string, number>;
        modified: Record<string, number>;
        interpretation: string;
        created_at: string | null;
      }>;
    }>("/api/experiments/history"),

  getHazards: (statusFilter?: string) => {
    const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
    return request<{ hazards: HazardItem[] }>(`/api/hazards${qs}`);
  },

  submitHazard: (payload: {
    title: string;
    hazard_type: string;
    severity: string;
    lat: number;
    lng: number;
    road_name?: string;
    description: string;
    reported_by: string;
    source_type: "commuter_report" | "simulated_demo";
  }) =>
    request<{ id: number; status: string; message: string }>("/api/hazards", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (username: string, password: string) =>
    request<AuthSession>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  reviewHazard: (id: number, action: "verify" | "reject" | "resolve", note: string, token: string) =>
    request<{ id: number; status: string }>(`/api/hazards/${id}/review`, {
      method: "PATCH",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify({ action, note }),
    }),

  getAuthoritySummary: (token: string) =>
    request<AuthoritySummary>("/api/authority/summary", {
      headers: { Authorization: `Bearer ${token}` },
    }),
};
