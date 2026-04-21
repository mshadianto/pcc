import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "/api";

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

// ────────── Types ──────────
export interface Project {
  id: string;
  slug: string;
  name: string;
  emoji?: string;
  description?: string;
  category?: string;
  client?: string;
  lifecycle: "idea" | "dev" | "staging" | "prod" | "maintenance" | "sunset";
  priority: "low" | "medium" | "high" | "critical";
  tech_stack: string[];
  framework?: string;
  domain?: string;
  github_repo?: string;
  health_status: "healthy" | "degraded" | "down" | "unknown";
  health_last_checked?: string;
  last_deployed_at?: string;
  uptime_percentage?: number;
  vps_id?: string;
  tags: string[];
  notes?: string;
}

export interface VPS {
  id: string;
  name: string;
  ip: string;
  hostname?: string;
  provider?: string;
  panel?: string;
  tags: string[];
  notes?: string;
}

export interface Incident {
  id: string;
  title: string;
  description?: string;
  severity: "low" | "medium" | "high" | "critical";
  status: "open" | "acknowledged" | "investigating" | "resolved" | "closed";
  detected_at: string;
  project_id?: string;
  vps_id?: string;
}

export interface DashboardSummary {
  total_projects: number;
  total_vps: number;
  open_incidents: number;
  health_distribution: Record<string, number>;
  lifecycle_distribution: Record<string, number>;
}

// ────────── Endpoints ──────────
export const fetchProjects = () => api.get<Project[]>("/projects").then((r) => r.data);
export const fetchProject = (slug: string) =>
  api.get<Project>(`/projects/${slug}`).then((r) => r.data);
export const fetchVPS = () => api.get<VPS[]>("/vps").then((r) => r.data);
export const fetchIncidents = (status = "open") =>
  api.get<Incident[]>(`/incidents?status=${status}`).then((r) => r.data);
export const fetchSummary = () =>
  api.get<DashboardSummary>("/dashboard/summary").then((r) => r.data);
export const triggerMonitor = () => api.post("/admin/monitor-now").then((r) => r.data);
export const triggerDigest = () => api.post("/admin/digest-now").then((r) => r.data);
