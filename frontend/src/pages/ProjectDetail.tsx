import { useQuery } from "@tanstack/react-query";
import { useParams, Link } from "react-router-dom";
import { fetchProject } from "../lib/api";
import { Card, StatusDot, Badge, Loading } from "../components/ui";
import {
  ArrowLeft,
  Github,
  ExternalLink,
  Server,
  GitBranch,
  Clock,
  Tag,
} from "lucide-react";
import { formatDistanceToNow, format } from "date-fns";

export default function ProjectDetail() {
  const { slug } = useParams();
  const { data: p, isLoading } = useQuery({
    queryKey: ["project", slug],
    queryFn: () => fetchProject(slug!),
    enabled: !!slug,
  });

  if (isLoading) return <Loading />;
  if (!p) return <div className="p-8 text-ink-muted">Not found.</div>;

  return (
    <div className="p-8 max-w-5xl">
      <Link
        to="/projects"
        className="inline-flex items-center gap-1.5 text-2xs font-mono uppercase tracking-wider text-ink-dim hover:text-gold mb-6 transition-colors"
      >
        <ArrowLeft size={12} />
        back to projects
      </Link>

      <div className="flex items-start justify-between mb-6">
        <div className="flex items-center gap-4">
          <div className="text-5xl">{p.emoji || "📦"}</div>
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h1 className="font-display text-3xl font-light tracking-tight">
                {p.name}
              </h1>
              <StatusDot status={p.health_status} pulse={p.health_status === "healthy"} />
            </div>
            <div className="text-sm text-ink-dim font-mono">{p.slug}</div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {p.domain && (
            <a
              href={`https://${p.domain}`}
              target="_blank"
              rel="noreferrer"
              className="btn-outline"
            >
              <ExternalLink size={14} />
              Open site
            </a>
          )}
          {p.github_repo && (
            <a
              href={`https://github.com/${p.github_repo}`}
              target="_blank"
              rel="noreferrer"
              className="btn-outline"
            >
              <Github size={14} />
              Repo
            </a>
          )}
        </div>
      </div>

      {p.description && (
        <Card className="p-5 mb-6">
          <div className="text-sm leading-relaxed">{p.description}</div>
        </Card>
      )}

      <div className="grid grid-cols-3 gap-6">
        {/* Left - main info */}
        <div className="col-span-2 space-y-6">
          <Card className="p-5">
            <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-4 text-ink-muted">
              Classification
            </h3>
            <div className="grid grid-cols-2 gap-4">
              <DetailRow label="Lifecycle">
                <Badge variant={lifecycleVariant(p.lifecycle)}>{p.lifecycle}</Badge>
              </DetailRow>
              <DetailRow label="Priority">
                <Badge
                  variant={
                    p.priority === "critical" || p.priority === "high" ? "rust" : "default"
                  }
                >
                  {p.priority}
                </Badge>
              </DetailRow>
              <DetailRow label="Client">{p.client || "—"}</DetailRow>
              <DetailRow label="Category">{p.category || "—"}</DetailRow>
            </div>
          </Card>

          <Card className="p-5">
            <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-4 text-ink-muted">
              Tech Stack
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {p.tech_stack.map((t) => (
                <span key={t} className="chip text-xs">
                  {t}
                </span>
              ))}
              {p.framework && (
                <span className="chip text-xs">{p.framework}</span>
              )}
            </div>
          </Card>

          {p.notes && (
            <Card className="p-5">
              <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-3 text-ink-muted">
                Notes
              </h3>
              <div className="text-sm text-ink leading-relaxed italic border-l-2 border-gold/30 pl-4">
                {p.notes}
              </div>
            </Card>
          )}
        </div>

        {/* Right - sidebar */}
        <div className="space-y-4">
          <Card className="p-5">
            <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-4 text-ink-muted">
              Infrastructure
            </h3>
            <div className="space-y-3">
              {p.domain && (
                <InfoLine icon={<ExternalLink size={13} />} label="Domain" mono>
                  {p.domain}
                </InfoLine>
              )}
              {p.github_repo && (
                <InfoLine icon={<Github size={13} />} label="Repo" mono>
                  {p.github_repo}
                </InfoLine>
              )}
              {p.vps_id && (
                <InfoLine icon={<Server size={13} />} label="VPS">
                  <span className="text-xs">connected</span>
                </InfoLine>
              )}
            </div>
          </Card>

          <Card className="p-5">
            <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-4 text-ink-muted">
              Timeline
            </h3>
            <div className="space-y-3">
              {p.last_deployed_at && (
                <InfoLine icon={<GitBranch size={13} />} label="Last deploy">
                  <div className="text-xs">
                    {formatDistanceToNow(new Date(p.last_deployed_at), { addSuffix: true })}
                  </div>
                  <div className="text-2xs text-ink-dim font-mono">
                    {format(new Date(p.last_deployed_at), "PP p")}
                  </div>
                </InfoLine>
              )}
              {p.health_last_checked && (
                <InfoLine icon={<Clock size={13} />} label="Last check">
                  <div className="text-xs">
                    {formatDistanceToNow(new Date(p.health_last_checked), { addSuffix: true })}
                  </div>
                </InfoLine>
              )}
            </div>
          </Card>

          {p.tags && p.tags.length > 0 && (
            <Card className="p-5">
              <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-3 text-ink-muted flex items-center gap-1.5">
                <Tag size={12} />
                Tags
              </h3>
              <div className="flex flex-wrap gap-1">
                {p.tags.map((t) => (
                  <span key={t} className="chip">
                    {t}
                  </span>
                ))}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

function DetailRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-2xs font-mono uppercase tracking-wider text-ink-dim mb-1.5">
        {label}
      </div>
      <div className="text-sm">{children}</div>
    </div>
  );
}

function InfoLine({
  icon,
  label,
  children,
  mono,
}: {
  icon: React.ReactNode;
  label: string;
  children: React.ReactNode;
  mono?: boolean;
}) {
  return (
    <div>
      <div className="flex items-center gap-1.5 text-2xs text-ink-dim font-mono uppercase tracking-wider mb-1">
        {icon}
        {label}
      </div>
      <div className={mono ? "text-xs font-mono text-ink" : "text-sm text-ink"}>
        {children}
      </div>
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
