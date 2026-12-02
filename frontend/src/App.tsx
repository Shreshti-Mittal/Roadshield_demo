import { useEffect, useState } from "react";
import { FlaskConical, LayoutDashboard, Map, Shield, ShieldCheck } from "lucide-react";
import { api } from "./api/client";
import { AuthorityDashboardPage } from "./components/AuthorityDashboardPage";
import { ExperimentLabPage } from "./components/ExperimentLabPage";
import { LiveMapPage } from "./components/LiveMapPage";
import { OverviewPage } from "./components/OverviewPage";
import type { OverviewData } from "./types/roadshield";

type Tab = "overview" | "map" | "lab" | "authority";

export default function App() {
  const [tab, setTab] = useState<Tab>("overview");
  const [overview, setOverview] = useState<OverviewData | null>(null);

  useEffect(() => {
    api.getOverview().then(setOverview).catch(() => {});
  }, []);

  const navItems: Array<{ id: Tab; label: string; icon: typeof Shield }> = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "map", label: "Live Road Risk Map", icon: Map },
    { id: "lab", label: "Experiment Lab", icon: FlaskConical },
    { id: "authority", label: "Authority Dashboard", icon: ShieldCheck },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="sticky top-0 z-[700] flex h-14 items-center justify-between border-b border-slate-800 bg-slate-950/95 px-4 backdrop-blur">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500 text-slate-950">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <span className="text-sm font-bold tracking-tight text-white">RoadShield</span>
            <span className="ml-2 hidden rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-cyan-300 sm:inline">
              Agra Pilot • Semester 1
            </span>
          </div>
        </div>

        <nav className="flex items-center gap-1">
          {navItems.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setTab(id)}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === id
                  ? "bg-cyan-500 text-slate-950"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span className="hidden md:inline">{label}</span>
            </button>
          ))}
        </nav>
      </header>

      <main>
        {tab === "overview" && <OverviewPage overview={overview} onNavigate={setTab} />}
        {tab === "map" && <LiveMapPage />}
        {tab === "lab" && <ExperimentLabPage />}
        {tab === "authority" && <AuthorityDashboardPage />}
      </main>
    </div>
  );
}
