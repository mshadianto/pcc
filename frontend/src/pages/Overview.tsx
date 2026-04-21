import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  fetchSummary,
  fetchProjects,
  fetchVPS,
  fetchIncidents,
  triggerMonitor,
} from "../lib/api";
import { Card, StatusDot, Badge, Loading, Stat } from "../components/ui";
import {
  Activity,
  RefreshCw,
  GitBranch,
  ExternalLink,
  Zap,
  AlertTriangle,
} from "lucide-react";
import { useState } from "react";
import { formatDistanceToNow } from "date-fns";

export default function Overview() {
  const { data: summary } = useQuery({ queryKey: ["summary"], queryFn: fetchSummary });
  const { data: projects } = useQuery({ queryKey: ["projects"], queryFn: fetchProjects });
  const { data: vps } = useQuery({ queryKey: ["vps"], queryFn: fetchVPS });
  const { data: incidents } = useQuery({
    queryKey: ["incidents", "open"],
    queryFn: () => fetchIncidents("open"),
  });
  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await triggerMonitor();
    } finally {
      setTimeout(() => setRefreshing(false), 1500);
    }
  };

  const h = summary?.health_distribution || {};
  const healthyPct = summary?.total_projects
    ? Math.round(((h.healthy || 0) / summary.total_projects) * 100)
    : 0;

  return (
    <div className="p-8 max-w-7xl">
      {/* Header */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
            // Mission Control
          </div>
          <h1 className="font-display text-3xl font-light tracking-tight mb-1">
            Portfolio Overview
          </h1>
          <div className="text-sm text-ink-muted">
            Real-time pulse of {summary?.total_projects ?? "…"} projects across{" "}
            {summary?.total_vps ?? "…"} servers.
          </div>
        </div>
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="btn-outline"
        >
          <RefreshCw size={14} className={refreshing ? "animate-spin" : ""} />
          {refreshing ? "Scanning…" : "Refresh"}
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        <Stat label="Projects" value={summary?.total_projects ?? "—"} sub="registered" />
        <Stat
          label="Healthy"
          value={`${healthyPct}%`}
          sub={`${h.healthy ?? 0} of ${summary?.total_projects ?? 0}`}
          accent
        />
        <Stat
          label="VPS Servers"
          value={summary?.total_vps ?? "—"}
          sub="SumoPod active"
        />
        <Stat
          label="Incidents"
          value={summary?.open_incidents ?? 0}
          sub="currently open"
        />
      </div>

      {/* Health Band */}
      <Card className="p-5 mb-8 grid-bg">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Activity size={16} className="text-gold" />
            <div className="font-display text-sm font-medium uppercase tracking-wider">
              Health Distribution
            </div>
          </div>
          <div className="text-2xs text-ink-dim font-mono">last polled: live</div>
        </div>
        <HealthBar dist={h} total={summary?.total_projects ?? 0} />
      </Card>

      {/* Two columns */}
      <div className="grid grid-cols-3 gap-6">
        {/* Projects */}
        <div className="col-span-2">
          <SectionHeader
            title="Projects"
            link="/projects"
            count={projects?.length}
          />
          <div className="grid grid-cols-2 gap-3">
            {projects?.slice(0, 8).map((p) => (
              <Link
                key={p.id}
                to={`/projects/${p.slug}`}
                className="card card-hover p-4 animate-fade-in"
              >
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-lg">{p.emoji || "📦"}</span>
                    <div className="min-w-0">
                      <div className="font-medium text-sm truncate">{p.name}</div>
                      <div className="text-2xs text-ink-dim font-mono truncate">
                        {p.slug}
                      </div>
                    </div>
                  </div>
                  <StatusDot status={p.health_status} pulse={p.health_status === "healthy"} />
                </div>
                <div className="flex flex-wrap gap-1 mt-2">
                  <Badge variant={lifecycleVariant(p.lifecycle)}>{p.lifecycle}</Badge>
                  {p.client && <Badge>{p.client}</Badge>}
                </div>
                {p.domain && (
                  <div className="flex items-center gap-1 text-2xs text-ink-muted mt-2 font-mono truncate">
                    <ExternalLink size={10} />
                    {p.domain}
                  </div>
                )}
              </Link>
            ))}
          </div>
        </div>

        {/* Right side */}
        <div className="space-y-6">
          {/* VPS */}
          <div>
            <SectionHeader title="VPS" link="/vps" count={vps?.length} />
            <Card className="divide-y divide-border">
              {vps?.map((v) => (
                <div key={v.id} className="p-3 flex items-center gap-3">
                  <StatusDot status="healthy" pulse />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium truncate">{v.name}</div>
                    <div className="text-2xs text-ink-dim font-mono">{v.ip}</div>
                  </div>
                  {v.panel && v.panel !== "none" && (
                    <span className="text-2xs text-ink-muted font-mono">
                      {v.panel}
                    </span>
                  )}
                </div>
              ))}
            </Card>
          </div>

          {/* Incidents */}
          <div>
            <SectionHeader
              title="Open Incidents"
              link="/incidents"
              count={incidents?.length}
            />
            <Card>
              {!incidents || incidents.length === 0 ? (
                <div className="p-6 text-center">
                  <Zap size={20} className="text-emerald mx-auto mb-2" />
                  <div className="text-sm text-ink-muted">All systems nominal</div>
                </div>
              ) : (
                <div className="divide-y divide-border">
                  {incidents.slice(0, 5).map((i) => (
                    <div key={i.id} className="p-3">
                      <div className="flex items-start gap-2">
                        <AlertTriangle
                          size={14}
                          className={
                            i.severity === "critical" || i.severity === "high"
                              ? "text-rust"
                              : "text-amber"
                          }
                        />
                        <div className="flex-1 min-w-0">
                          <div className="text-xs font-medium truncate">
                            {i.title}
                          </div>
                          <div className="text-2xs text-ink-dim mt-0.5">
                            {formatDistanceToNow(new Date(i.detected_at), {
                              addSuffix: true,
                            })}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}

// ──────── helpers ────────
function HealthBar({ dist, total }: { dist: Record<string, number>; total: number }) {
  if (total === 0) return <Loading />;
  const bars = [
    { key: "healthy", color: "bg-emerald", label: "Healthy" },
    { key: "degraded", color: "bg-amber", label: "Degraded" },
    { key: "down", color: "bg-rust", label: "Down" },
    { key: "unknown", color: "bg-ink-dim", label: "Unknown" },
  ];
  return (
    <div>
      <div className="flex h-2 rounded-full overflow-hidden bg-bg-surface">
        {bars.map((b) => {
          const count = dist[b.key] || 0;
          const pct = (count / total) * 100;
          if (pct === 0) return null;
          return <div key={b.key} className={b.color} style={{ width: `${pct}%` }} />;
        })}
      </div>
      <div className="grid grid-cols-4 gap-4 mt-4">
        {bars.map((b) => (
          <div key={b.key} className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${b.color}`} />
            <div>
              <div className="font-display text-lg font-light">{dist[b.key] || 0}</div>
              <div className="text-2xs text-ink-dim font-mono uppercase">
                {b.label}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function SectionHeader({
  title,
  link,
  count,
}: {
  title: string;
  link?: string;
  count?: number;
}) {
  return (
    <div className="flex items-center justify-between mb-3">
      <div className="flex items-center gap-2">
        <h2 className="font-display text-sm font-medium uppercase tracking-wider">
          {title}
        </h2>
        {count !== undefined && (
          <span className="text-2xs text-ink-dim font-mono">[{count}]</span>
        )}
      </div>
      {link && (
        <Link to={link} className="text-2xs text-gold hover:underline font-mono">
          view all →
        </Link>
      )}
    </div>
  );
}

function lifecycleVariant(
  lc: string
): "gold" | "emerald" | "rust" | "amber" | "violet" | "default" {
  switch (lc) {
    case "prod":
      return "emerald";
    case "staging":
      return "amber";
    case "dev":
      return "violet";
    case "maintenance":
      return "rust";
    default:
      return "default";
  }
}
