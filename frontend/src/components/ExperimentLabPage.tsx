import { useEffect, useState } from "react";
import { FlaskConical, Play, AlertCircle, History } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { ExperimentResult, PredefinedRoute } from "../types/roadshield";

type ExpType = "speed_management" | "route_comparison" | "traffic_variation" | "lane_closure" | "signal_timing";

export function ExperimentLabPage() {
  const [routes, setRoutes] = useState<PredefinedRoute[]>([]);
  const [activeTab, setActiveTab] = useState<ExpType>("speed_management");
  const [routeId, setRouteId] = useState("route_b");

  // Controls
  const [modifiedSpeed, setModifiedSpeed] = useState(70);
  const [volumeMult, setVolumeMult] = useState(1.4);
  const [closedLanes, setClosedLanes] = useState(1);
  const [baseCycle, setBaseCycle] = useState(90);
  const [baseGreen, setBaseGreen] = useState(0.45);
  const [modCycle, setModCycle] = useState(110);
  const [modGreen, setModGreen] = useState(0.58);
  const [arrivalFlow, setArrivalFlow] = useState(780);

  const [result, setResult] = useState<ExperimentResult | null>(null);
  const [history, setHistory] = useState<
    Array<{ id: number; title: string; experiment_type: string; interpretation: string; created_at: string | null }>
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getPredefinedRoutes().then((res) => setRoutes(res.routes)).catch(() => {});
    api.getExperimentHistory().then((res) => setHistory(res.experiments)).catch(() => {});
  }, []);

  const runSelectedExperiment = async () => {
    if (activeTab === "route_comparison") return;
    setLoading(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        experiment_type: activeTab,
        route_id: routeId,
      };
      if (activeTab === "speed_management") payload.modified_speed_kmh = modifiedSpeed;
      if (activeTab === "traffic_variation") payload.volume_multiplier = volumeMult;
      if (activeTab === "lane_closure") payload.closed_lanes = closedLanes;
      if (activeTab === "signal_timing") {
        payload.baseline_cycle_s = baseCycle;
        payload.baseline_green_ratio = baseGreen;
        payload.modified_cycle_s = modCycle;
        payload.modified_green_ratio = modGreen;
        payload.arrival_flow_vph = arrivalFlow;
      }
      const res = await api.runExperiment(payload);
      setResult(res);
      const hist = await api.getExperimentHistory();
      setHistory(hist.experiments);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to run experiment");
    } finally {
      setLoading(false);
    }
  };

  // Run initial experiment automatically when switching non-route tabs
  useEffect(() => {
    if (activeTab !== "route_comparison" && routes.length > 0) {
      runSelectedExperiment();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab, routes.length]);

  const metricChartData = result
    ? Object.keys(result.baseline).map((key) => ({
        metric: key.replace(/_/g, " "),
        Baseline: result.baseline[key],
        Modified: result.modified[key],
      }))
    : [];

  const routeComparisonChart = routes.map((r) => ({
    name: r.id.toUpperCase(),
    "Avg Risk": r.avg_risk_score,
    "Distance (km)": r.distance_km,
    "Travel Time (min)": r.estimated_travel_min,
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6 p-4 md:p-6">
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-5 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2 text-cyan-400">
            <FlaskConical className="h-5 w-5" />
            <span className="text-xs font-semibold uppercase tracking-wider">
              Module 3 — Virtual Decision-Support Sandbox
            </span>
          </div>
          <h1 className="mt-1 text-xl font-bold text-white">RoadShield Experiment Lab</h1>
          <p className="text-xs text-slate-400">
            Test hypothetical speed, route, traffic volume (BPR), lane-closure, and signal timing scenarios on real Agra corridors.
          </p>
        </div>
        <span className="self-start rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-300">
          Simulated Deterministic Models — Not Live Telemetry
        </span>
      </div>

      {/* Experiment Type Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["speed_management", "Exp A: Speed Management"],
            ["route_comparison", "Exp B: Route Comparison"],
            ["traffic_variation", "Exp C: Traffic Volume (BPR)"],
            ["lane_closure", "Exp D: Lane Closure"],
            ["signal_timing", "Exp E: Signal Timing"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            onClick={() => setActiveTab(id)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
              activeTab === id
                ? "bg-cyan-500 text-slate-950"
                : "border border-slate-800 bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "route_comparison" ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="mb-3 text-base font-semibold text-white">
              Three Agra OSM Demonstration Routes — Comparative Metrics
            </h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={routeComparisonChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                  <Legend />
                  <Bar dataKey="Avg Risk" fill="#f43f5e" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Distance (km)" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Travel Time (min)" fill="#22c55e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-base font-semibold text-white">Corridor Breakdown & Caveats</h2>
            {routes.map((r) => (
              <div key={r.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-cyan-300">{r.name}</span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-200">
                    Avg Risk: {r.avg_risk_score}/10
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-400">{r.profile_summary}</p>
                <p className="mt-1 text-xs text-slate-300">{r.comparison_notes}</p>
              </div>
            ))}
            <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-3 text-xs text-amber-200">
              Note: A lower average risk score does not automatically guarantee the safest overall trip when exposure length or unmapped attribute ratios differ substantially.
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Controls Panel */}
          <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-5">
            <h2 className="text-base font-semibold text-white">Scenario Parameters</h2>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Agra Corridor</label>
              <select
                value={routeId}
                onChange={(e) => setRouteId(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                {routes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name} ({r.distance_km} km)
                  </option>
                ))}
              </select>
            </div>

            {activeTab === "speed_management" && (
              <div>
                <label className="mb-1 flex justify-between text-xs text-slate-300">
                  <span>Simulated Vehicle Speed</span>
                  <span className="font-bold text-cyan-400">{modifiedSpeed} km/h</span>
                </label>
                <input
                  type="range"
                  min={20}
                  max={100}
                  step={5}
                  value={modifiedSpeed}
                  onChange={(e) => setModifiedSpeed(Number(e.target.value))}
                  className="w-full accent-cyan-400"
                />
                <div className="mt-1 flex justify-between text-[11px] text-slate-500">
                  <span>20 km/h</span>
                  <span>60 km/h</span>
                  <span>100 km/h</span>
                </div>
              </div>
            )}

            {activeTab === "traffic_variation" && (
              <div>
                <label className="mb-1 flex justify-between text-xs text-slate-300">
                  <span>Simulated Traffic Demand Multiplier</span>
                  <span className="font-bold text-cyan-400">{volumeMult.toFixed(2)}x</span>
                </label>
                <input
                  type="range"
                  min={0.5}
                  max={2.0}
                  step={0.05}
                  value={volumeMult}
                  onChange={(e) => setVolumeMult(Number(e.target.value))}
                  className="w-full accent-cyan-400"
                />
                <div className="mt-1 flex justify-between text-[11px] text-slate-500">
                  <span>0.5x (Reduced)</span>
                  <span>1.0x (Base)</span>
                  <span>2.0x (Peak)</span>
                </div>
              </div>
            )}

            {activeTab === "lane_closure" && (
              <div>
                <label className="mb-1 flex justify-between text-xs text-slate-300">
                  <span>Simulated Closed Lanes</span>
                  <span className="font-bold text-rose-400">{closedLanes} lane(s)</span>
                </label>
                <input
                  type="range"
                  min={0}
                  max={2}
                  step={1}
                  value={closedLanes}
                  onChange={(e) => setClosedLanes(Number(e.target.value))}
                  className="w-full accent-rose-400"
                />
                <p className="mt-1 text-[11px] text-slate-400">
                  0 = baseline open, 1 = partial lane bottleneck, 2 = full corridor closure & detour.
                </p>
              </div>
            )}

            {activeTab === "signal_timing" && (
              <div className="space-y-3 text-xs">
                <div>
                  <label className="flex justify-between text-slate-300">
                    <span>Baseline Cycle / Green Split</span>
                    <span>
                      {baseCycle}s / {(baseGreen * 100).toFixed(0)}%
                    </span>
                  </label>
                  <input
                    type="range"
                    min={60}
                    max={150}
                    step={5}
                    value={baseCycle}
                    onChange={(e) => setBaseCycle(Number(e.target.value))}
                    className="w-full accent-slate-400"
                  />
                  <input
                    type="range"
                    min={0.3}
                    max={0.65}
                    step={0.05}
                    value={baseGreen}
                    onChange={(e) => setBaseGreen(Number(e.target.value))}
                    className="w-full accent-slate-400"
                  />
                </div>
                <div>
                  <label className="flex justify-between text-cyan-300">
                    <span>Modified Cycle / Green Split</span>
                    <span>
                      {modCycle}s / {(modGreen * 100).toFixed(0)}%
                    </span>
                  </label>
                  <input
                    type="range"
                    min={60}
                    max={150}
                    step={5}
                    value={modCycle}
                    onChange={(e) => setModCycle(Number(e.target.value))}
                    className="w-full accent-cyan-400"
                  />
                  <input
                    type="range"
                    min={0.3}
                    max={0.7}
                    step={0.05}
                    value={modGreen}
                    onChange={(e) => setModGreen(Number(e.target.value))}
                    className="w-full accent-cyan-400"
                  />
                </div>
                <div>
                  <label className="flex justify-between text-slate-300">
                    <span>Simulated Arrival Flow</span>
                    <span>{arrivalFlow} veh/hr</span>
                  </label>
                  <input
                    type="range"
                    min={300}
                    max={1200}
                    step={30}
                    value={arrivalFlow}
                    onChange={(e) => setArrivalFlow(Number(e.target.value))}
                    className="w-full accent-cyan-400"
                  />
                </div>
              </div>
            )}

            <button
              onClick={runSelectedExperiment}
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {loading ? "Computing Simulation..." : "Run & Save Scenario"}
            </button>

            {error && (
              <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-2.5 text-xs text-rose-300">
                {error}
              </div>
            )}
          </div>

          {/* Results & Chart */}
          <div className="space-y-4 lg:col-span-2">
            {result && (
              <>
                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="text-base font-semibold text-white">
                      Baseline vs. Modified Comparison — {result.route_name}
                    </h2>
                    <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-[11px] text-cyan-300">
                      Run #{result.id ?? "Preview"}
                    </span>
                  </div>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={metricChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="metric" stroke="#94a3b8" fontSize={11} />
                        <YAxis stroke="#94a3b8" fontSize={11} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                        <Legend />
                        <Bar dataKey="Baseline" fill="#64748b" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="Modified" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
                    {Object.keys(result.baseline).map((k) => {
                      const bVal = result.baseline[k];
                      const mVal = result.modified[k];
                      const diff = Number((mVal - bVal).toFixed(2));
                      return (
                        <div key={k} className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                          <div className="text-[11px] uppercase text-slate-400">{k.replace(/_/g, " ")}</div>
                          <div className="mt-1 flex items-baseline gap-2">
                            <span className="text-xs text-slate-400">{bVal}</span>
                            <span className="text-xs text-slate-600">→</span>
                            <span className="text-sm font-bold text-white">{mVal}</span>
                            <span
                              className={`text-[11px] font-medium ${
                                diff === 0 ? "text-slate-400" : diff > 0 ? "text-amber-400" : "text-emerald-400"
                              }`}
                            >
                              ({diff > 0 ? `+${diff}` : diff})
                            </span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
                  <div className="text-sm font-semibold text-white">Interpretation</div>
                  <p className="text-xs leading-relaxed text-slate-300">{result.interpretation}</p>
                  <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-3">
                    <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-amber-300">
                      <AlertCircle className="h-3.5 w-3.5" />
                      Model Assumptions & Limitations
                    </div>
                    <ul className="list-disc space-y-1 pl-4 text-[11px] text-amber-100/90">
                      {result.assumptions.map((a, idx) => (
                        <li key={idx}>{a}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* Saved Runs History */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <History className="h-4 w-4 text-cyan-400" />
          Recent Saved Experiment Runs
        </div>
        {history.length === 0 ? (
          <p className="text-xs text-slate-400">Run any scenario above to record it in the database.</p>
        ) : (
          <div className="space-y-2">
            {history.slice(0, 6).map((h) => (
              <div
                key={h.id}
                className="flex flex-col justify-between gap-1 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs md:flex-row md:items-center"
              >
                <div>
                  <span className="font-semibold text-cyan-300">{h.title}</span>
                  <p className="text-slate-400">{h.interpretation}</p>
                </div>
                <span className="shrink-0 text-[11px] text-slate-500">
                  {h.created_at ? new Date(h.created_at).toLocaleString() : ""}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
