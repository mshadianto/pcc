import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { fetchIncidents } from "../lib/api";
import { Card, Badge, Loading, EmptyState } from "../components/ui";
import { Zap, AlertTriangle, Clock } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

export default function Incidents() {
  const [status, setStatus] = useState("open");
  const { data, isLoading } = useQuery({
    queryKey: ["incidents", status],
    queryFn: () => fetchIncidents(status),
  });

  return (
    <div className="p-8 max-w-5xl">
      <div className="mb-6">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // Alerts
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight">Incidents</h1>
        <div className="text-sm text-ink-muted mt-1">{data?.length || 0} shown</div>
      </div>

      <div className="flex gap-2 mb-4">
        {["open", "acknowledged", "resolved", "all"].map((s) => (
          <button
            key={s}
            onClick={() => setStatus(s)}
            className={
              status === s
                ? "btn bg-gold/10 border border-gold/30 text-gold"
                : "btn-outline"
            }
          >
            {s}
          </button>
        ))}
      </div>

      {isLoading ? (
        <Loading />
      ) : !data || data.length === 0 ? (
        <Card>
          <EmptyState
            icon={<Zap size={32} className="text-emerald" />}
            title="All systems nominal"
            description="No incidents match the current filter."
          />
        </Card>
      ) : (
        <div className="space-y-2">
          {data.map((i) => (
            <Card key={i.id} className="p-4 flex items-start gap-3">
              <AlertTriangle
                size={18}
                className={sevColor(i.severity)}
              />
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-3">
                  <div className="font-medium">{i.title}</div>
                  <Badge variant={sevVariant(i.severity)}>{i.severity}</Badge>
                </div>
                {i.description && (
                  <div className="text-xs text-ink-muted mt-1 line-clamp-2">
                    {i.description}
                  </div>
                )}
                <div className="flex items-center gap-3 mt-2">
                  <Badge>{i.status}</Badge>
                  <span className="flex items-center gap-1 text-2xs text-ink-dim font-mono">
                    <Clock size={10} />
                    {formatDistanceToNow(new Date(i.detected_at), { addSuffix: true })}
                  </span>
                  <span className="text-2xs text-ink-dim font-mono">
                    {String(i.id).slice(0, 8)}
                  </span>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function sevColor(s: string) {
  return s === "critical" || s === "high"
    ? "text-rust"
    : s === "medium"
    ? "text-amber"
    : "text-ink-muted";
}
function sevVariant(
  s: string
): "rust" | "amber" | "default" {
  return s === "critical" || s === "high" ? "rust" : s === "medium" ? "amber" : "default";
}
