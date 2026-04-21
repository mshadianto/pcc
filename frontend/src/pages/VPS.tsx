import { useQuery } from "@tanstack/react-query";
import { fetchVPS } from "../lib/api";
import { Card, StatusDot, Badge, Loading } from "../components/ui";
import { Server, Cpu, HardDrive, Terminal } from "lucide-react";

export default function VPSPage() {
  const { data: servers, isLoading } = useQuery({
    queryKey: ["vps"],
    queryFn: fetchVPS,
  });

  if (isLoading) return <Loading />;

  return (
    <div className="p-8 max-w-7xl">
      <div className="mb-6">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // Infrastructure
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight">VPS Servers</h1>
        <div className="text-sm text-ink-muted mt-1">
          {servers?.length} SumoPod servers
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {servers?.map((v) => (
          <Card key={v.id} hover className="p-6">
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-md bg-gold/10 border border-gold/20 grid place-items-center">
                  <Server size={18} className="text-gold" />
                </div>
                <div>
                  <div className="font-display font-medium">{v.name}</div>
                  <div className="text-2xs text-ink-dim font-mono">{v.ip}</div>
                </div>
              </div>
              <StatusDot status="healthy" pulse />
            </div>

            <div className="flex flex-wrap gap-1 mb-4">
              {v.panel && v.panel !== "none" && (
                <Badge variant="gold">{v.panel}</Badge>
              )}
              {v.provider && <Badge>{v.provider}</Badge>}
              {v.tags?.map((t) => (
                <span key={t} className="chip">
                  {t}
                </span>
              ))}
            </div>

            {v.notes && (
              <div className="text-xs text-ink-muted border-l-2 border-gold/30 pl-3 italic">
                {v.notes}
              </div>
            )}

            <div className="grid grid-cols-3 gap-3 mt-4 pt-4 border-t border-border">
              <MetricCell icon={<Cpu size={12} />} label="Load" value="—" />
              <MetricCell icon={<HardDrive size={12} />} label="Disk" value="—" />
              <MetricCell icon={<Terminal size={12} />} label="Services" value="—" />
            </div>

            <div className="text-2xs text-ink-dim font-mono mt-3">
              Metrics populate after first SSH poll cycle.
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

function MetricCell({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div>
      <div className="flex items-center gap-1 text-2xs text-ink-dim font-mono uppercase tracking-wider">
        {icon}
        {label}
      </div>
      <div className="font-display text-lg font-light mt-1">{value}</div>
    </div>
  );
}
