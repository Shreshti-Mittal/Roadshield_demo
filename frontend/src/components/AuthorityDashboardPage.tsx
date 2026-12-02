import { useCallback, useEffect, useState } from "react";
import { CheckCircle, Lock, LogOut, ShieldCheck, Wrench, XCircle } from "lucide-react";
import { api } from "../api/client";
import type { AuthSession, AuthoritySummary, HazardItem } from "../types/roadshield";

export function AuthorityDashboardPage() {
  const [session, setSession] = useState<AuthSession | null>(() => {
    const raw = localStorage.getItem("roadshield_auth");
    return raw ? (JSON.parse(raw) as AuthSession) : null;
  });
  const [username, setUsername] = useState("authority_admin");
  const [password, setPassword] = useState("RoadShield@Agra2026");
  const [loginError, setLoginError] = useState<string | null>(null);

  const [summary, setSummary] = useState<AuthoritySummary | null>(null);
  const [hazards, setHazards] = useState<HazardItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [actionNote, setActionNote] = useState<Record<number, string>>({});

  const loadDashboardData = useCallback(async (token: string) => {
    try {
      const [sumRes, hazRes] = await Promise.all([
        api.getAuthoritySummary(token),
        api.getHazards(statusFilter || undefined),
      ]);
      setSummary(sumRes);
      setHazards(hazRes.hazards);
    } catch {
      // Token expired or invalid
      localStorage.removeItem("roadshield_auth");
      setSession(null);
    }
  }, [statusFilter]);

  useEffect(() => {
    if (session) {
      loadDashboardData(session.access_token);
    }
  }, [session, loadDashboardData]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError(null);
    try {
      const auth = await api.login(username, password);
      localStorage.setItem("roadshield_auth", JSON.stringify(auth));
      setSession(auth);
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Authentication failed");
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("roadshield_auth");
    setSession(null);
    setSummary(null);
  };

  const handleReview = async (id: number, action: "verify" | "reject" | "resolve") => {
    if (!session) return;
    await api.reviewHazard(id, action, actionNote[id] ?? "", session.access_token);
    loadDashboardData(session.access_token);
  };

  if (!session) {
    return (
      <div className="mx-auto mt-12 max-w-md p-4">
        <form
          onSubmit={handleLogin}
          className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl"
        >
          <div className="flex items-center gap-2 text-cyan-400">
            <Lock className="h-5 w-5" />
            <span className="text-xs font-semibold uppercase tracking-wider">Module 4 — Authority Portal</span>
          </div>
          <h1 className="text-xl font-bold text-white">Authority Sign-In</h1>
          <p className="text-xs text-slate-400">
            Sign in to review pending hazard reports, prioritize high-risk corridors, and update resolution history.
          </p>

          <div>
            <label className="mb-1 block text-xs text-slate-300">Username</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          {loginError && (
            <div className="rounded border border-rose-500/40 bg-rose-950/30 p-2 text-xs text-rose-300">
              {loginError}
            </div>
          )}
          <button
            type="submit"
            className="w-full rounded-lg bg-cyan-500 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
          >
            Sign In to Authority Dashboard
          </button>
          <div className="rounded-lg bg-slate-950/80 p-2.5 text-[11px] text-slate-400">
            Demo credentials pre-filled: <code>authority_admin</code> / <code>RoadShield@Agra2026</code>
          </div>
        </form>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 p-4 md:p-6">
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900 p-5 md:flex-row md:items-center">
        <div>
          <div className="flex items-center gap-2 text-cyan-400">
            <ShieldCheck className="h-5 w-5" />
            <span className="text-xs font-semibold uppercase tracking-wider">
              Authority Monitoring & Hazard Verification
            </span>
          </div>
          <h1 className="mt-1 text-xl font-bold text-white">{session.full_name}</h1>
          <p className="text-xs text-slate-400">
            Signed in as <code>{session.username}</code> ({session.role})
          </p>
        </div>
        <button
          onClick={handleLogout}
          className="flex items-center gap-1.5 self-start rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
        >
          <LogOut className="h-3.5 w-3.5" /> Sign Out
        </button>
      </div>

      {/* Hazard Management Queue */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-white">Hazard Report Verification Workflow</h2>
            <p className="text-xs text-slate-400">
              Pending → Verified / Rejected → Resolved (verified hazards appear prominently on the Live Map)
            </p>
          </div>
          <div className="flex gap-1.5">
            {["", "pending", "verified", "resolved", "rejected"].map((st) => (
              <button
                key={st || "all"}
                onClick={() => setStatusFilter(st)}
                className={`rounded-lg px-3 py-1 text-xs font-medium capitalize ${
                  statusFilter === st ? "bg-cyan-500 text-slate-950" : "bg-slate-800 text-slate-300"
                }`}
              >
                {st || "All"}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-3">
          {hazards.map((h) => (
            <div key={h.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="flex flex-col justify-between gap-3 md:flex-row md:items-start">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-white">{h.title}</span>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-cyan-300">
                      {h.hazard_type}
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        h.status === "verified"
                          ? "bg-orange-500/20 text-orange-300"
                          : h.status === "pending"
                          ? "bg-amber-500/20 text-amber-300"
                          : h.status === "resolved"
                          ? "bg-emerald-500/20 text-emerald-300"
                          : "bg-slate-700 text-slate-300"
                      }`}
                    >
                      {h.status}
                    </span>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-400">
                      {h.source_type === "simulated_demo" ? "Simulated Demo Record" : "Commuter Submission"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{h.description}</p>
                  <div className="text-[11px] text-slate-400">
                    {h.road_name ? `${h.road_name} • ` : ""}
                    ({h.lat.toFixed(4)}, {h.lng.toFixed(4)}) • Reported by {h.reported_by}
                  </div>
                </div>

                <div className="flex shrink-0 flex-col gap-2 md:w-72">
                  <input
                    placeholder="Authority review / resolution note..."
                    value={actionNote[h.id] ?? ""}
                    onChange={(e) => setActionNote((n) => ({ ...n, [h.id]: e.target.value }))}
                    className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-white"
                  />
                  <div className="flex gap-1.5">
                    {h.status === "pending" && (
                      <>
                        <button
                          onClick={() => handleReview(h.id, "verify")}
                          className="flex flex-1 items-center justify-center gap-1 rounded bg-emerald-500 px-2 py-1.5 text-xs font-semibold text-slate-950"
                        >
                          <CheckCircle className="h-3.5 w-3.5" /> Verify
                        </button>
                        <button
                          onClick={() => handleReview(h.id, "reject")}
                          className="flex flex-1 items-center justify-center gap-1 rounded bg-rose-500/20 px-2 py-1.5 text-xs font-semibold text-rose-300"
                        >
                          <XCircle className="h-3.5 w-3.5" /> Reject
                        </button>
                      </>
                    )}
                    {h.status === "verified" && (
                      <button
                        onClick={() => handleReview(h.id, "resolve")}
                        className="flex flex-1 items-center justify-center gap-1 rounded bg-cyan-500 px-2 py-1.5 text-xs font-semibold text-slate-950"
                      >
                        <Wrench className="h-3.5 w-3.5" /> Mark Resolved
                      </button>
                    )}
                  </div>
                </div>
              </div>
              {h.history.length > 0 && (
                <div className="mt-2 border-t border-slate-800/80 pt-2 text-[11px] text-slate-500">
                  Latest log: {h.history[h.history.length - 1].status.toUpperCase()} by{" "}
                  {h.history[h.history.length - 1].actor} — {h.history[h.history.length - 1].note}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Priority High-Risk Corridors */}
      {summary && (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h2 className="mb-3 text-base font-semibold text-white">
            Maintenance & Investigation Priority Corridors (Top Urban Risk Segments)
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Road Name</th>
                  <th className="py-2 pr-4">Class</th>
                  <th className="py-2 pr-4">Risk Score</th>
                  <th className="py-2 pr-4">Junction Degree</th>
                  <th className="py-2 pr-4">Ref Speed</th>
                  <th className="py-2">Completeness</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {summary.priority_segments.map((s) => (
                  <tr key={s.id} className="text-slate-200">
                    <td className="py-2 pr-4 font-medium">{s.name}</td>
                    <td className="py-2 pr-4 text-slate-400">{s.highway}</td>
                    <td className="py-2 pr-4 font-bold text-rose-400">{s.risk_score} / 10</td>
                    <td className="py-2 pr-4">{s.junction_degree}</td>
                    <td className="py-2 pr-4">{s.maxspeed} km/h</td>
                    <td className="py-2">{Math.round(s.data_completeness * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
