import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { useState, useMemo } from "react";
import { fetchProjects, Project } from "../lib/api";
import { Card, StatusDot, Badge, Loading } from "../components/ui";
import { Search, Github, ExternalLink } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

export default function Projects() {
  const { data: projects, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: fetchProjects,
  });
  const [search, setSearch] = useState("");
  const [lifecycle, setLifecycle] = useState<string>("all");
  const [client, setClient] = useState<string>("all");

  const filtered = useMemo(() => {
    if (!projects) return [];
    return projects.filter((p) => {
      if (search && !(`${p.name} ${p.slug} ${p.tech_stack.join(" ")}`.toLowerCase().includes(search.toLowerCase()))) return false;
      if (lifecycle !== "all" && p.lifecycle !== lifecycle) return false;
      if (client !== "all" && p.client !== client) return false;
      return true;
    });
  }, [projects, search, lifecycle, client]);

  const clients = useMemo(() => {
    const s = new Set(projects?.map((p) => p.client).filter(Boolean) as string[]);
    return Array.from(s);
  }, [projects]);

  if (isLoading) return <Loading />;

  return (
    <div className="p-8 max-w-7xl">
      <div className="mb-6">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // Registry
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight">Projects</h1>
        <div className="text-sm text-ink-muted mt-1">
          {filtered.length} of {projects?.length} projects
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3 mb-6">
        <div className="relative flex-1 max-w-md">
          <Search
            size={14}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-dim"
          />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search name, slug, or tech stack…"
            className="w-full bg-bg-elevated border border-border rounded-md pl-9 pr-3 py-2 text-sm focus:border-gold/50 focus:outline-none transition-colors"
          />
        </div>
        <FilterPill
          label="Lifecycle"
          value={lifecycle}
          onChange={setLifecycle}
          options={["all", "prod", "staging", "dev", "maintenance"]}
        />
        <FilterPill
          label="Client"
          value={client}
          onChange={setClient}
          options={["all", ...clients]}
        />
      </div>

      {/* Grid */}
      <div className="grid grid-cols-3 gap-4">
        {filtered.map((p) => (
          <ProjectCard key={p.id} p={p} />
        ))}
      </div>
    </div>
  );
}

function ProjectCard({ p }: { p: Project }) {
  return (
    <Link to={`/projects/${p.slug}`} className="block group">
      <Card hover className="p-5 h-full">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2.5">
            <span className="text-2xl">{p.emoji || "📦"}</span>
            <div>
              <div className="font-medium group-hover:text-gold transition-colors">
                {p.name}
              </div>
              <div className="text-2xs text-ink-dim font-mono">{p.slug}</div>
            </div>
          </div>
          <StatusDot status={p.health_status} pulse={p.health_status === "healthy"} />
        </div>

        {p.description && (
          <div className="text-xs text-ink-muted line-clamp-2 mb-3">
            {p.description}
          </div>
        )}

        <div className="flex flex-wrap gap-1 mb-3">
          <Badge variant={lifecycleVariant(p.lifecycle)}>{p.lifecycle}</Badge>
          {p.priority !== "medium" && (
            <Badge variant={p.priority === "critical" || p.priority === "high" ? "rust" : "default"}>
              {p.priority}
            </Badge>
          )}
          {p.client && <Badge>{p.client}</Badge>}
        </div>

        <div className="flex flex-wrap gap-1 mb-3">
          {p.tech_stack.slice(0, 4).map((t) => (
            <span key={t} className="chip">
              {t}
            </span>
          ))}
        </div>

        <div className="flex items-center justify-between pt-3 border-t border-border">
          {p.github_repo && (
            <div className="flex items-center gap-1 text-2xs text-ink-muted font-mono">
              <Github size={10} />
              {p.github_repo.split("/")[1]}
            </div>
          )}
          {p.last_deployed_at && (
            <div className="text-2xs text-ink-dim">
              {formatDistanceToNow(new Date(p.last_deployed_at), { addSuffix: true })}
            </div>
          )}
        </div>

        {p.domain && (
          <div className="flex items-center gap-1 text-2xs text-gold/80 mt-2 font-mono truncate">
            <ExternalLink size={10} />
            {p.domain}
          </div>
        )}
      </Card>
    </Link>
  );
}

function FilterPill({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: string[];
}) {
  return (
    <div className="flex items-center gap-1.5">
      <span className="text-2xs text-ink-dim font-mono uppercase tracking-wider">
        {label}:
      </span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="bg-bg-elevated border border-border rounded-md px-2 py-1.5 text-xs focus:border-gold/50 focus:outline-none"
      >
        {options.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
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
