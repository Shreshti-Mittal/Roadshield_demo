import { AlertTriangle, CheckCircle2, Database, MapPin, ShieldAlert, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  ComposedChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { OverviewData } from "../types/roadshield";

interface Props {
  overview: OverviewData | null;
  onNavigate: (tab: "overview" | "map" | "lab" | "authority") => void;
}

export function OverviewPage({ overview, onNavigate }: Props) {
  if (!overview) {
    return (
      <div className="p-8 text-center text-slate-400">
        Loading Agra RoadShield dataset summary...
      </div>
    );
  }

  const tierChartData = [
    {
      tier: "Low Risk",
      segments: overview.risk_tier_counts["Low estimated risk"] ?? 0,
    },
    {
      tier: "Medium Risk",
      segments: overview.risk_tier_counts["Medium estimated risk"] ?? 0,
    },
    {
      tier: "High Risk",
      segments: overview.risk_tier_counts["High estimated risk"] ?? 0,
    },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6 p-4 md:p-6">
      {/* Hero Banner */}
      <div className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900 via-slate-900 to-cyan-950/40 p-6 shadow-xl">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
              <MapPin className="h-3.5 w-3.5" />
              Pilot City: {overview.study_area} (Extensible Multi-City Architecture)
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-white md:text-3xl">
              RoadShield — Road Safety Intelligence & Decision Support
            </h1>
            <p className="max-w-3xl text-sm text-slate-300">
              Connecting OpenStreetMap geospatial engineering, explainable 3-tier infrastructure risk
              analysis, risk-aware Agra route comparison, interactive vehicle speed simulation, and
              an Authority hazard-verification workflow.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => onNavigate("map")}
              className="rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
            >
              Open Live Risk Map
            </button>
            <button
              onClick={() => onNavigate("lab")}
              className="rounded-lg border border-slate-700 bg-slate-800 px-4 py-2.5 text-sm font-semibold text-slate-100 transition hover:bg-slate-700"
            >
              Open Experiment Lab
            </button>
          </div>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Agra Road Segments (OSM)</span>
            <Database className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white">
            {overview.total_segments.toLocaleString()}
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {overview.urban_pilot_segments.toLocaleString()} inside Agra urban pilot zone
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>High Estimated Risk Segments</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-400">
            {(overview.risk_tier_counts["High estimated risk"] ?? 0).toLocaleString()}
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Mean network score: {overview.mean_risk_score} / 10.0
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Mean OSM Data Completeness</span>
            <CheckCircle2 className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-amber-300">
            {Math.round(overview.mean_data_completeness * 100)}%
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Missing fields flagged explicitly, never equated to hazard
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>NCRB Fatality Rate (2017–2021)</span>
            <TrendingUp className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white">0.560 mean</div>
          <p className="mt-1 text-xs text-slate-400">
            Citywide macro context (5 annual aggregate rows)
          </p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">
                Agra Road Risk Tier Distribution (Rule-Based Baseline)
              </h2>
              <p className="text-xs text-slate-400">
                Calibrated 3-tier classification across all {overview.total_segments.toLocaleString()} segments
              </p>
            </div>
            <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-cyan-300">
              Historical / Static
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={tierChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="tier" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                />
                <Bar dataKey="segments" name="Road Segments" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/90 p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">
                NCRB Historical Agra Accident Macro Context (2017–2021)
              </h2>
              <p className="text-xs text-slate-400">
                Citywide annual totals — kept strictly separate from segment-level scoring
              </p>
            </div>
            <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[11px] text-amber-300">
              City Aggregate
            </span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={overview.accident_records}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="year" stroke="#94a3b8" fontSize={12} />
                <YAxis yAxisId="left" stroke="#94a3b8" fontSize={12} />
                <YAxis yAxisId="right" orientation="right" stroke="#f43f5e" fontSize={12} domain={[0.4, 0.7]} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
                />
                <Legend />
                <Bar yAxisId="left" dataKey="total_accidents" name="Total Accidents" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="left" dataKey="persons_killed" name="Persons Killed" fill="#f97316" radius={[4, 4, 0, 0]} />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="fatality_rate"
                  name="Fatality Rate"
                  stroke="#f43f5e"
                  strokeWidth={2.5}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Methodological Guardrails */}
      <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-5">
        <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-amber-300">
          <AlertTriangle className="h-4 w-4" />
          Methodological Transparency & Data Guardrails
        </div>
        <ul className="grid grid-cols-1 gap-2 text-xs text-slate-300 md:grid-cols-2">
          {overview.guardrails.map((g, i) => (
            <li key={i} className="flex items-start gap-2 rounded-lg bg-slate-900/70 p-2.5">
              <span className="mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
              <span>{g}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
