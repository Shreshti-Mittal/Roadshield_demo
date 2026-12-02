import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import {
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import {
  AlertTriangle,
  Compass,
  Gauge,
  Info,
  Navigation,
  Pause,
  Play,
  PlusCircle,
  RotateCcw,
  Route as RouteIcon,
  ShieldAlert,
} from "lucide-react";
import { api } from "../api/client";
import type {
  HazardItem,
  PredefinedRoute,
  RoadSegmentDetail,
  RoadSegmentLite,
  SpeedAdvisoryResult,
} from "../types/roadshield";

const AGRA_CENTER: [number, number] = [27.185, 78.022];

const AGRA_LANDMARKS: Array<{ name: string; lat: number; lng: number }> = [
  { name: "Bhagwan Talkies / NH-19", lat: 27.2042, lng: 78.0068 },
  { name: "Sanjay Place", lat: 27.1984, lng: 78.0052 },
  { name: "Agra Cantt Railway Station", lat: 27.1578, lng: 77.9901 },
  { name: "Taj East Gate", lat: 27.1665, lng: 78.0525 },
  { name: "Fatehabad Road (Tajganj)", lat: 27.1636, lng: 78.0365 },
  { name: "Yamuna Kinara / Agra Fort", lat: 27.1795, lng: 78.0242 },
  { name: "Sikandra Crossing", lat: 27.2165, lng: 77.9632 },
  { name: "Dayalbagh", lat: 27.2248, lng: 78.0126 },
];

function pinIcon(label: string, bg: string) {
  return L.divIcon({
    className: "",
    html: `<div style="display:flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:9999px;background:${bg};border:2px solid #ffffff;color:#ffffff;font-size:12px;font-weight:800;box-shadow:0 2px 8px rgba(0,0,0,0.6)">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

function riskColor(category: string): string {
  if (category.startsWith("High")) return "#f43f5e";
  if (category.startsWith("Medium")) return "#f59e0b";
  return "#22c55e";
}

function vehicleDivIcon(speed: number, level?: string) {
  const ring =
    level === "critical"
      ? "#ef4444"
      : level === "warning"
      ? "#f59e0b"
      : level === "caution"
      ? "#eab308"
      : "#22d3ee";
  return L.divIcon({
    className: "",
    html: `<div style="display:flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:9999px;background:#0f172a;border:3px solid ${ring};color:#fff;font-size:10px;font-weight:700;box-shadow:0 0 12px rgba(0,0,0,0.6)">${speed}</div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
  });
}

function ViewportLoader({
  onBoundsChange,
  pickMode,
  onPickCoord,
}: {
  onBoundsChange: (b: { min_lng: number; min_lat: number; max_lng: number; max_lat: number; zoom: number }) => void;
  pickMode: "none" | "origin" | "dest" | "hazard";
  onPickCoord: (lat: number, lng: number) => void;
}) {
  const map = useMap();

  const emit = useCallback(() => {
    const b = map.getBounds();
    onBoundsChange({
      min_lng: b.getWest(),
      min_lat: b.getSouth(),
      max_lng: b.getEast(),
      max_lat: b.getNorth(),
      zoom: map.getZoom(),
    });
  }, [map, onBoundsChange]);

  useEffect(() => {
    emit();
  }, [emit]);

  useMapEvents({
    moveend: emit,
    zoomend: emit,
    click: (e) => {
      if (pickMode !== "none") {
        onPickCoord(e.latlng.lat, e.latlng.lng);
      }
    },
  });

  return null;
}

function FitRouteBounds({ coords }: { coords: [number, number][] | null }) {
  const map = useMap();
  useEffect(() => {
    if (coords && coords.length > 1) {
      map.fitBounds(L.latLngBounds(coords), { padding: [40, 40] });
    }
  }, [coords, map]);
  return null;
}

export function LiveMapPage() {
  const [segments, setSegments] = useState<RoadSegmentLite[]>([]);
  const [layerDesc, setLayerDesc] = useState("Loading Agra road network...");
  const [tierFilter, setTierFilter] = useState<string>("");
  const [selectedSegment, setSelectedSegment] = useState<RoadSegmentDetail | null>(null);

  const [routes, setRoutes] = useState<PredefinedRoute[]>([]);
  const [routeNote, setRouteNote] = useState("");
  const [selectedRouteId, setSelectedRouteId] = useState<string>("route_a");
  const [fitCoords, setFitCoords] = useState<[number, number][] | null>(null);

  // Custom routing
  const [basemap, setBasemap] = useState<"osm" | "esri">("osm");
  const [pickMode, setPickMode] = useState<"none" | "origin" | "dest" | "hazard">("none");
  const [customOrigin, setCustomOrigin] = useState<[number, number] | null>(null);
  const [customDest, setCustomDest] = useState<[number, number] | null>(null);
  const [routeBusy, setRouteBusy] = useState(false);

  // Hazards & geolocation
  const [hazards, setHazards] = useState<HazardItem[]>([]);
  const [userPos, setUserPos] = useState<[number, number] | null>(null);
  const [geoMessage, setGeoMessage] = useState<string | null>(null);
  const [showHazardForm, setShowHazardForm] = useState(false);
  const [hazardForm, setHazardForm] = useState({
    title: "",
    hazard_type: "pothole",
    severity: "medium",
    lat: 27.185,
    lng: 78.02,
    road_name: "",
    description: "",
  });
  const [hazardFeedback, setHazardFeedback] = useState<string | null>(null);

  // Vehicle simulation & speed slider
  const [simRunning, setSimRunning] = useState(false);
  const [simSpeed, setSimSpeed] = useState(40);
  const [simSegIdx, setSimSegIdx] = useState(0);
  const [advisory, setAdvisory] = useState<SpeedAdvisoryResult | null>(null);
  const lastBoundsRef = useRef<{
    min_lng: number;
    min_lat: number;
    max_lng: number;
    max_lat: number;
    zoom: number;
  } | null>(null);

  const activeRoute = useMemo(
    () => routes.find((r) => r.id === selectedRouteId) ?? routes[0] ?? null,
    [routes, selectedRouteId]
  );

  const loadSegments = useCallback(
    (b: { min_lng: number; min_lat: number; max_lng: number; max_lat: number; zoom: number }) => {
      lastBoundsRef.current = b;
      api
        .getSegments({ ...b, risk_category: tierFilter || undefined })
        .then((res) => {
          setSegments(res.segments);
          setLayerDesc(res.layer_description);
        })
        .catch(() => {});
    },
    [tierFilter]
  );

  useEffect(() => {
    if (lastBoundsRef.current) {
      loadSegments(lastBoundsRef.current);
    }
  }, [tierFilter, loadSegments]);

  const refreshHazards = useCallback(() => {
    api.getHazards().then((res) => setHazards(res.hazards)).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .getPredefinedRoutes()
      .then((res) => {
        setRoutes(res.routes);
        setRouteNote(res.interpretation_note);
        if (res.routes.length > 0) {
          setSelectedRouteId(res.routes[0].id);
        }
      })
      .catch(() => {});
    refreshHazards();
  }, [refreshHazards]);

  // Current simulated vehicle segment & position
  const simSegments = activeRoute?.segments ?? [];
  const currentSimSegment = simSegments[Math.min(simSegIdx, Math.max(0, simSegments.length - 1))] ?? null;

  const vehicleLatLng: [number, number] | null = useMemo(() => {
    if (!currentSimSegment || currentSimSegment.coords.length === 0) return null;
    const mid = Math.floor(currentSimSegment.coords.length / 2);
    return currentSimSegment.coords[mid];
  }, [currentSimSegment]);

  // Evaluate speed advisory dynamically when speed or current simulated segment changes
  useEffect(() => {
    if (!currentSimSegment) return;
    api
      .evaluateSpeedAdvisory(currentSimSegment.id, simSpeed)
      .then((res) => setAdvisory(res))
      .catch(() => {});
  }, [currentSimSegment, simSpeed]);

  // Animation loop advancing vehicle along segments based on simulated speed
  useEffect(() => {
    if (!simRunning || simSegments.length === 0) return;
    const intervalMs = Math.max(350, Math.round(1800 - simSpeed * 12));
    const timer = window.setInterval(() => {
      setSimSegIdx((prev) => {
        if (prev + 1 >= simSegments.length) {
          setSimRunning(false);
          return prev;
        }
        return prev + 1;
      });
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [simRunning, simSpeed, simSegments.length]);

  const handleSelectSegment = async (id: number) => {
    try {
      const detail = await api.getSegmentDetail(id);
      setSelectedSegment(detail);
    } catch {
      // ignore
    }
  };

  const handleLocateMe = () => {
    if (!navigator.geolocation) {
      setGeoMessage("Browser geolocation is not supported on this device.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords: [number, number] = [pos.coords.latitude, pos.coords.longitude];
        setUserPos(coords);
        // Check proximity to verified hazards (~1 km rough check)
        const nearby = hazards.filter(
          (h) =>
            h.status === "verified" &&
            Math.hypot(h.lat - coords[0], h.lng - coords[1]) * 111 < 1.2
        );
        setGeoMessage(
          nearby.length > 0
            ? `Proximity alert: ${nearby.length} verified hazard(s) within ~1.2 km of your location.`
            : "Location acquired. No verified hazards within 1.2 km."
        );
      },
      () => {
        setGeoMessage("Location permission denied or unavailable.");
      }
    );
  };

  const handlePickCoord = (lat: number, lng: number) => {
    if (pickMode === "origin") {
      setCustomOrigin([lat, lng]);
      setPickMode("dest");
    } else if (pickMode === "dest") {
      setCustomDest([lat, lng]);
      setPickMode("none");
    } else if (pickMode === "hazard") {
      setHazardForm((f) => ({ ...f, lat: Number(lat.toFixed(6)), lng: Number(lng.toFixed(6)) }));
      setPickMode("none");
      setShowHazardForm(true);
    }
  };

  const handleComputeCustomRoutes = async () => {
    if (!customOrigin || !customDest) return;
    setRouteBusy(true);
    try {
      const res = await api.compareCustomRoutes({
        origin_lat: customOrigin[0],
        origin_lng: customOrigin[1],
        dest_lat: customDest[0],
        dest_lng: customDest[1],
      });
      setRoutes(res.routes);
      if (res.routes.length > 0) {
        setSelectedRouteId(res.routes[0].id);
        setSimSegIdx(0);
        setSimRunning(false);
        setFitCoords(res.routes[0].coords);
      }
    } catch (e) {
      setGeoMessage(e instanceof Error ? e.message : "Could not compute route");
    } finally {
      setRouteBusy(false);
    }
  };

  const handleResetPredefinedRoutes = () => {
    setCustomOrigin(null);
    setCustomDest(null);
    api.getPredefinedRoutes().then((res) => {
      setRoutes(res.routes);
      if (res.routes.length > 0) {
        setSelectedRouteId(res.routes[0].id);
        setSimSegIdx(0);
        setSimRunning(false);
        setFitCoords(res.routes[0].coords);
      }
    });
  };

  const handleSubmitHazard = async (e: React.FormEvent) => {
    e.preventDefault();
    setHazardFeedback(null);
    try {
      const res = await api.submitHazard({
        ...hazardForm,
        reported_by: "commuter_demo",
        source_type: "commuter_report",
      });
      setHazardFeedback(`Submitted #${res.id} (${res.status}). Authorities can verify it in the Dashboard.`);
      setShowHazardForm(false);
      setHazardForm({
        title: "",
        hazard_type: "pothole",
        severity: "medium",
        lat: 27.185,
        lng: 78.02,
        road_name: "",
        description: "",
      });
      refreshHazards();
    } catch (err) {
      setHazardFeedback(err instanceof Error ? err.message : "Submission failed");
    }
  };

  const advisoryColors = {
    safe: "border-emerald-500/40 bg-emerald-950/40 text-emerald-200",
    caution: "border-yellow-500/40 bg-yellow-950/40 text-yellow-200",
    warning: "border-amber-500/50 bg-amber-950/50 text-amber-200",
    critical: "border-rose-500/60 bg-rose-950/60 text-rose-200",
  };

  return (
    <div className="grid h-[calc(100vh-56px)] grid-cols-1 lg:grid-cols-12">
      {/* Left Control Column */}
      <div className="flex flex-col gap-3 overflow-y-auto border-r border-slate-800 bg-slate-900 p-3 lg:col-span-3">
        {/* Route Selection & Comparison */}
        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
          <div className="mb-2 flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-cyan-400">
              <RouteIcon className="h-4 w-4" />
              Agra Routes (OSM Network)
            </div>
            <button
              onClick={handleResetPredefinedRoutes}
              className="text-[11px] text-slate-400 hover:text-white"
            >
              Reset Demo
            </button>
          </div>

          <div className="space-y-2">
            {routes.map((r) => {
              const selected = r.id === activeRoute?.id;
              return (
                <button
                  key={r.id}
                  onClick={() => {
                    setSelectedRouteId(r.id);
                    setSimSegIdx(0);
                    setSimRunning(false);
                    setFitCoords(r.coords);
                  }}
                  className={`w-full rounded-lg border p-2.5 text-left transition ${
                    selected
                      ? "border-cyan-400 bg-cyan-950/30"
                      : "border-slate-800 bg-slate-900/70 hover:border-slate-700"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-white">{r.name}</span>
                    <span className="shrink-0 rounded bg-slate-800 px-1.5 py-0.5 text-[11px] font-bold text-cyan-300">
                      {r.avg_risk_score}/10
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-x-3 text-[11px] text-slate-400">
                    <span>{r.distance_km} km</span>
                    <span>~{r.estimated_travel_min} min</span>
                    <span>{r.junction_count} junctions</span>
                    <span>{r.high_risk_share_pct}% high-risk</span>
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400">{r.comparison_notes}</p>
                </button>
              );
            })}
          </div>
          {routeNote && (
            <p className="mt-2 text-[10px] leading-snug text-slate-400">{routeNote}</p>
          )}

          {/* Custom Map Routing */}
          <div className="mt-3 border-t border-slate-800 pt-2.5 space-y-2">
            <div className="text-[11px] font-medium text-slate-300">
              Custom Graph Route (Pick Landmark or Click Map)
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              <select
                value=""
                onChange={(e) => {
                  const lm = AGRA_LANDMARKS.find((l) => l.name === e.target.value);
                  if (lm) setCustomOrigin([lm.lat, lm.lng]);
                }}
                className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="">Origin Landmark...</option>
                {AGRA_LANDMARKS.map((l) => (
                  <option key={l.name} value={l.name}>
                    {l.name}
                  </option>
                ))}
              </select>
              <select
                value=""
                onChange={(e) => {
                  const lm = AGRA_LANDMARKS.find((l) => l.name === e.target.value);
                  if (lm) setCustomDest([lm.lat, lm.lng]);
                }}
                className="rounded border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-200"
              >
                <option value="">Dest Landmark...</option>
                {AGRA_LANDMARKS.map((l) => (
                  <option key={l.name} value={l.name}>
                    {l.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-wrap gap-1.5">
              <button
                onClick={() => setPickMode("origin")}
                className={`rounded px-2 py-1 text-[11px] font-medium ${
                  pickMode === "origin"
                    ? "bg-cyan-500 text-slate-950"
                    : customOrigin
                    ? "bg-emerald-600/30 text-emerald-300 border border-emerald-500/40"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {customOrigin ? `O: ${customOrigin[0].toFixed(3)}, ${customOrigin[1].toFixed(3)}` : "1. Pick Origin"}
              </button>
              <button
                onClick={() => setPickMode("dest")}
                className={`rounded px-2 py-1 text-[11px] font-medium ${
                  pickMode === "dest"
                    ? "bg-cyan-500 text-slate-950"
                    : customDest
                    ? "bg-sky-600/30 text-sky-300 border border-sky-500/40"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {customDest ? `D: ${customDest[0].toFixed(3)}, ${customDest[1].toFixed(3)}` : "2. Pick Dest"}
              </button>
              <button
                disabled={!customOrigin || !customDest || routeBusy}
                onClick={handleComputeCustomRoutes}
                className="rounded bg-emerald-500 px-2.5 py-1 text-[11px] font-semibold text-slate-950 disabled:opacity-40"
              >
                {routeBusy ? "..." : "Compare"}
              </button>
            </div>
          </div>
        </div>

        {/* Simulated Vehicle & Interactive Speed Slider */}
        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
          <div className="mb-2 flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-amber-300">
              <Gauge className="h-4 w-4" />
              Speed Simulation
            </div>
            <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
              SIMULATED
            </span>
          </div>

          <div className="mb-2 flex items-center gap-2">
            <button
              onClick={() => setSimRunning((v) => !v)}
              disabled={simSegments.length === 0}
              className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              {simRunning ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {simRunning ? "Pause Vehicle" : "Start Vehicle"}
            </button>
            <button
              onClick={() => {
                setSimRunning(false);
                setSimSegIdx(0);
              }}
              className="rounded-lg border border-slate-700 bg-slate-800 p-1.5 text-slate-300 hover:text-white"
              title="Reset vehicle to route start"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">Simulated Speed</span>
              <span className="font-bold text-cyan-300">{simSpeed} km/h</span>
            </div>
            <input
              type="range"
              min={20}
              max={100}
              step={5}
              value={simSpeed}
              onChange={(e) => setSimSpeed(Number(e.target.value))}
              className="w-full accent-cyan-400"
            />
            <div className="flex justify-between gap-1 pt-1">
              {[20, 40, 60, 80, 100].map((v) => (
                <button
                  key={v}
                  onClick={() => setSimSpeed(v)}
                  className={`flex-1 rounded py-0.5 text-[10px] font-medium ${
                    simSpeed === v ? "bg-cyan-500 text-slate-950" : "bg-slate-800 text-slate-300"
                  }`}
                >
                  {v}
                </button>
              ))}
            </div>
          </div>

          {currentSimSegment && (
            <div className="mt-2.5 text-[11px] text-slate-400">
              Segment {simSegIdx + 1}/{simSegments.length}:{" "}
              <span className="font-medium text-slate-200">{currentSimSegment.name}</span>
            </div>
          )}

          {advisory && (
            <div className={`mt-2.5 rounded-lg border p-2.5 text-xs ${advisoryColors[advisory.level]}`}>
              <div className="font-semibold">{advisory.headline}</div>
              <p className="mt-1 text-[11px] leading-snug opacity-95">{advisory.message}</p>
              <div className="mt-1.5 flex justify-between text-[10px] opacity-85">
                <span>Ref Limit: {advisory.segment_speed_reference_kmh} km/h</span>
                <span>Stop Dist: {advisory.stopping_distance_m} m</span>
              </div>
            </div>
          )}
          <p className="mt-2 text-[10px] text-slate-500">
            Controls simulated vehicle speed only — does not measure or control a physical vehicle.
          </p>
        </div>

        {/* Location & Hazard Actions */}
        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 space-y-2">
          <div className="flex gap-2">
            <button
              onClick={handleLocateMe}
              className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-700"
            >
              <Navigation className="h-3.5 w-3.5 text-cyan-400" />
              My Location
            </button>
            <button
              onClick={() => setPickMode("hazard")}
              className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-amber-500/40 bg-amber-500/10 px-2.5 py-1.5 text-xs text-amber-200 hover:bg-amber-500/20"
            >
              <PlusCircle className="h-3.5 w-3.5" />
              Report Hazard
            </button>
          </div>
          {geoMessage && <p className="text-[11px] text-cyan-300">{geoMessage}</p>}
          {hazardFeedback && <p className="text-[11px] text-emerald-300">{hazardFeedback}</p>}
        </div>
      </div>

      {/* Center Map */}
      <div className="relative h-[55vh] lg:col-span-6 lg:h-full">
        {/* Top Overlay Filter & Layer Status */}
        <div className="pointer-events-none absolute left-3 right-3 top-3 z-[500] flex flex-wrap items-center justify-between gap-2">
          <div className="pointer-events-auto rounded-lg border border-slate-700 bg-slate-950/90 px-3 py-1.5 text-xs text-slate-200 shadow-lg backdrop-blur">
            <span className="font-semibold text-cyan-400">{segments.length}</span> segments visible —{" "}
            <span className="text-slate-400">{layerDesc}</span>
            {pickMode !== "none" && (
              <span className="ml-2 rounded bg-cyan-500 px-2 py-0.5 font-semibold text-slate-950">
                Click map to pick {pickMode}
              </span>
            )}
          </div>

          <div className="pointer-events-auto flex items-center gap-2">
            <div className="flex gap-1 rounded-lg border border-slate-700 bg-slate-950/90 p-1 shadow-lg">
              <button
                onClick={() => setBasemap("osm")}
                className={`rounded px-2 py-1 text-[11px] font-medium ${
                  basemap === "osm" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                OSM Streets
              </button>
              <button
                onClick={() => setBasemap("esri")}
                className={`rounded px-2 py-1 text-[11px] font-medium ${
                  basemap === "esri" ? "bg-emerald-500 text-slate-950" : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                Esri Map
              </button>
            </div>
            <div className="flex gap-1 rounded-lg border border-slate-700 bg-slate-950/90 p-1 shadow-lg">
              {[
                ["", "All"],
                ["High estimated risk", "High"],
                ["Medium estimated risk", "Medium"],
                ["Low estimated risk", "Low"],
              ].map(([val, label]) => (
                <button
                  key={label}
                  onClick={() => setTierFilter(val)}
                  className={`rounded px-2 py-1 text-[11px] font-medium ${
                    tierFilter === val ? "bg-cyan-500 text-slate-950" : "text-slate-300 hover:bg-slate-800"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom Legend */}
        <div className="pointer-events-none absolute bottom-4 left-3 z-[500] rounded-lg border border-slate-700 bg-slate-950/90 px-3 py-2 text-[11px] text-slate-300 shadow-lg">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Low Risk
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> Medium Risk
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> High Risk
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full border border-white bg-cyan-400" /> Active Route
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-orange-500" /> Verified Hazard
            </span>
          </div>
        </div>

        <MapContainer center={AGRA_CENTER} zoom={13} className="h-full w-full">
          {basemap === "osm" ? (
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL)'
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
          ) : (
            <TileLayer
              attribution="Tiles &copy; Esri &mdash; OpenStreetMap contributors"
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
            />
          )}
          <ViewportLoader onBoundsChange={loadSegments} pickMode={pickMode} onPickCoord={handlePickCoord} />
          <FitRouteBounds coords={fitCoords} />

          {/* Custom Origin & Destination Markers */}
          {customOrigin && (
            <Marker position={customOrigin} icon={pinIcon("O", "#10b981")}>
              <Popup>Selected Origin ({customOrigin[0].toFixed(4)}, {customOrigin[1].toFixed(4)})</Popup>
            </Marker>
          )}
          {customDest && (
            <Marker position={customDest} icon={pinIcon("D", "#0284c7")}>
              <Popup>Selected Destination ({customDest[0].toFixed(4)}, {customDest[1].toFixed(4)})</Popup>
            </Marker>
          )}

          {/* Road Segments */}
          {segments.map((seg) => (
            <Polyline
              key={seg.id}
              positions={seg.coords}
              pathOptions={{
                color: riskColor(seg.risk_category),
                weight: selectedSegment?.id === seg.id ? 6 : seg.risk_category.startsWith("High") ? 3.5 : 2.2,
                opacity: selectedSegment?.id === seg.id ? 1 : 0.78,
              }}
              eventHandlers={{
                click: () => handleSelectSegment(seg.id),
              }}
            />
          ))}

          {/* Active Route Overlay */}
          {activeRoute && (
            <Polyline
              positions={activeRoute.coords}
              pathOptions={{ color: "#22d3ee", weight: 5.5, opacity: 0.92, dashArray: "10 6" }}
            />
          )}

          {/* Simulated Vehicle Marker */}
          {vehicleLatLng && (
            <Marker position={vehicleLatLng} icon={vehicleDivIcon(simSpeed, advisory?.level)}>
              <Popup>
                <div className="text-xs">
                  <strong>Simulated Vehicle</strong>
                  <br />
                  Speed: {simSpeed} km/h (Simulated)
                  <br />
                  Road: {currentSimSegment?.name}
                </div>
              </Popup>
            </Marker>
          )}

          {/* User Geolocation */}
          {userPos && (
            <CircleMarker center={userPos} radius={8} pathOptions={{ color: "#38bdf8", fillColor: "#38bdf8", fillOpacity: 0.8 }}>
              <Popup>Your current browser location</Popup>
            </CircleMarker>
          )}

          {/* Hazard Markers (Verified + Pending Demo) */}
          {hazards
            .filter((h) => h.status === "verified" || h.status === "pending")
            .map((h) => (
              <CircleMarker
                key={h.id}
                center={[h.lat, h.lng]}
                radius={h.status === "verified" ? 8 : 6}
                pathOptions={{
                  color: h.status === "verified" ? "#f97316" : "#94a3b8",
                  fillColor: h.status === "verified" ? "#ea580c" : "#64748b",
                  fillOpacity: 0.9,
                }}
              >
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold">{h.title}</div>
                    <div>
                      Type: {h.hazard_type} | Status: <strong>{h.status}</strong>
                    </div>
                    <div>
                      Source: <em>{h.source_type === "simulated_demo" ? "Simulated Demo Record" : "User Report"}</em>
                    </div>
                    <div>{h.description}</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
        </MapContainer>

        {/* Submit Hazard Modal */}
        {showHazardForm && (
          <div className="absolute inset-0 z-[600] flex items-center justify-center bg-slate-950/75 p-4">
            <form
              onSubmit={handleSubmitHazard}
              className="w-full max-w-md space-y-3 rounded-xl border border-slate-700 bg-slate-900 p-5 shadow-2xl"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">Submit Hazard Report (Pending Verification)</h3>
                <button
                  type="button"
                  onClick={() => setShowHazardForm(false)}
                  className="text-xs text-slate-400 hover:text-white"
                >
                  Close
                </button>
              </div>
              <input
                required
                placeholder="Short title (e.g., Waterlogging near Taj East Gate)"
                value={hazardForm.title}
                onChange={(e) => setHazardForm((f) => ({ ...f, title: e.target.value }))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
              <div className="grid grid-cols-2 gap-2">
                <select
                  value={hazardForm.hazard_type}
                  onChange={(e) => setHazardForm((f) => ({ ...f, hazard_type: e.target.value }))}
                  className="rounded border border-slate-700 bg-slate-950 px-2 py-2 text-xs text-white"
                >
                  <option value="pothole">Pothole</option>
                  <option value="waterlogging">Waterlogging</option>
                  <option value="roadblock">Roadblock</option>
                  <option value="accident">Accident</option>
                  <option value="closure">Road Closure</option>
                </select>
                <select
                  value={hazardForm.severity}
                  onChange={(e) => setHazardForm((f) => ({ ...f, severity: e.target.value }))}
                  className="rounded border border-slate-700 bg-slate-950 px-2 py-2 text-xs text-white"
                >
                  <option value="low">Low Severity</option>
                  <option value="medium">Medium Severity</option>
                  <option value="high">High Severity</option>
                </select>
              </div>
              <input
                placeholder="Road name (optional)"
                value={hazardForm.road_name}
                onChange={(e) => setHazardForm((f) => ({ ...f, road_name: e.target.value }))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
              <textarea
                required
                rows={3}
                placeholder="Describe hazard details..."
                value={hazardForm.description}
                onChange={(e) => setHazardForm((f) => ({ ...f, description: e.target.value }))}
                className="w-full rounded border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              />
              <div className="text-[11px] text-slate-400">
                Coordinates: {hazardForm.lat}, {hazardForm.lng}
              </div>
              <button
                type="submit"
                className="w-full rounded-lg bg-cyan-500 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
              >
                Submit Report for Review
              </button>
            </form>
          </div>
        )}
      </div>

      {/* Right Segment Inspector */}
      <div className="overflow-y-auto border-l border-slate-800 bg-slate-900 p-4 lg:col-span-3">
        {!selectedSegment ? (
          <div className="flex h-full flex-col items-center justify-center space-y-2 text-center text-slate-400">
            <Compass className="h-8 w-8 text-cyan-400/70" />
            <div className="text-sm font-semibold text-slate-200">Select Any Agra Road Segment</div>
            <p className="text-xs">
              Click any colored road line on the map to inspect its infrastructure attributes, data completeness,
              explainable risk factors, and caution advisory.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                  {selectedSegment.highway}
                </span>
                <span
                  className="rounded px-2 py-0.5 text-[11px] font-bold text-slate-950"
                  style={{ backgroundColor: riskColor(selectedSegment.risk_category) }}
                >
                  {selectedSegment.risk_score} / 10
                </span>
              </div>
              <h2 className="mt-2 text-base font-bold text-white">{selectedSegment.name}</h2>
              <p className="text-xs font-medium" style={{ color: riskColor(selectedSegment.risk_category) }}>
                {selectedSegment.risk_category}
              </p>
            </div>

            {/* Infrastructure Attributes */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2">
                <div className="text-[10px] text-slate-400">Length</div>
                <div className="font-semibold text-white">{selectedSegment.length_m.toFixed(0)} m</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2">
                <div className="text-[10px] text-slate-400">Lanes / Flow</div>
                <div className="font-semibold text-white">
                  {selectedSegment.lanes} ({selectedSegment.oneway ? "One-way" : "Two-way"})
                </div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2">
                <div className="text-[10px] text-slate-400">Ref Speed</div>
                <div className="font-semibold text-white">{selectedSegment.maxspeed} km/h</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2">
                <div className="text-[10px] text-slate-400">Junction Degree</div>
                <div className="font-semibold text-white">{selectedSegment.junction_degree} edges</div>
              </div>
            </div>

            {/* Data Completeness */}
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-1 font-medium text-slate-300">
                  <Info className="h-3.5 w-3.5 text-cyan-400" />
                  OSM Data Completeness
                </span>
                <span className="font-bold text-amber-300">
                  {Math.round(selectedSegment.data_completeness * 100)}%
                </span>
              </div>
              <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full bg-amber-400"
                  style={{ width: `${Math.round(selectedSegment.data_completeness * 100)}%` }}
                />
              </div>
              <p className="mt-2 text-[11px] text-slate-400">{selectedSegment.missing_attributes_note}</p>
            </div>

            {/* Explainable Factors */}
            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-300">
                Explainable Risk Contributions
              </div>
              {selectedSegment.contributing_factors.map((f, i) => (
                <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-white">{f.label}</span>
                    <span
                      className={`font-bold ${
                        f.delta > 0 ? "text-rose-400" : f.delta < 0 ? "text-emerald-400" : "text-slate-400"
                      }`}
                    >
                      {f.delta > 0 ? `+${f.delta}` : f.delta}
                    </span>
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400">{f.detail}</p>
                </div>
              ))}
            </div>

            {/* Advisory & Macro Context */}
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-950/20 p-3 text-xs">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-cyan-300">
                <ShieldAlert className="h-3.5 w-3.5" />
                Recommended Caution Advisory
              </div>
              <p className="text-slate-200">{selectedSegment.advisory_message}</p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-[11px] text-slate-400">
              <div className="mb-1 flex items-center gap-1 font-semibold text-slate-300">
                <AlertTriangle className="h-3 w-3 text-amber-400" />
                Macro Accident Context
              </div>
              {selectedSegment.historical_accident_context}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
