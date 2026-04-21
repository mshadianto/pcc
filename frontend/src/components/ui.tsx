import { clsx } from "clsx";
import { ReactNode } from "react";

export function StatusDot({
  status,
  pulse = false,
}: {
  status: string;
  pulse?: boolean;
}) {
  const colors: Record<string, string> = {
    healthy: "bg-emerald",
    degraded: "bg-amber",
    down: "bg-rust",
    unknown: "bg-ink-dim",
  };
  return (
    <span className="relative inline-flex">
      <span className={clsx("status-dot", colors[status] ?? "bg-ink-dim")} />
      {pulse && status !== "unknown" && (
        <span
          className={clsx(
            "absolute inset-0 status-dot animate-ping opacity-75",
            colors[status]
          )}
        />
      )}
    </span>
  );
}

export function Badge({
  children,
  variant = "default",
}: {
  children: ReactNode;
  variant?: "default" | "gold" | "emerald" | "rust" | "amber" | "violet";
}) {
  const variants: Record<string, string> = {
    default: "bg-bg-surface border border-border text-ink-muted",
    gold: "bg-gold/10 border border-gold/30 text-gold-light",
    emerald: "bg-emerald/10 border border-emerald/30 text-emerald",
    rust: "bg-rust/10 border border-rust/30 text-rust",
    amber: "bg-amber/10 border border-amber/30 text-amber",
    violet: "bg-violet/10 border border-violet/30 text-violet",
  };
  return <span className={clsx("badge", variants[variant])}>{children}</span>;
}

export function Card({
  children,
  className,
  hover = false,
}: {
  children: ReactNode;
  className?: string;
  hover?: boolean;
}) {
  return (
    <div className={clsx("card", hover && "card-hover", className)}>{children}</div>
  );
}

export function Stat({
  label,
  value,
  sub,
  accent = false,
}: {
  label: string;
  value: string | number;
  sub?: string;
  accent?: boolean;
}) {
  return (
    <div className="card p-4">
      <div className="text-2xs font-mono uppercase tracking-wider text-ink-dim mb-2">
        {label}
      </div>
      <div
        className={clsx(
          "font-display text-3xl font-light tracking-tight",
          accent ? "text-gold" : "text-ink"
        )}
      >
        {value}
      </div>
      {sub && <div className="text-xs text-ink-muted mt-1">{sub}</div>}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
}: {
  icon?: ReactNode;
  title: string;
  description?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {icon && <div className="text-ink-dim mb-3">{icon}</div>}
      <div className="text-ink font-medium">{title}</div>
      {description && (
        <div className="text-sm text-ink-muted mt-1 max-w-sm">{description}</div>
      )}
    </div>
  );
}

export function Loading() {
  return (
    <div className="flex items-center justify-center py-12">
      <div className="w-6 h-6 border-2 border-gold/30 border-t-gold rounded-full animate-spin" />
    </div>
  );
}
