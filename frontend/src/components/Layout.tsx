import { NavLink, Outlet } from "react-router-dom";
import { LayoutGrid, Server, AlertTriangle, BrainCircuit, Activity, Settings, MessageSquare } from "lucide-react";
import { clsx } from "clsx";

const NAV = [
  { to: "/", icon: LayoutGrid, label: "Overview", end: true },
  { to: "/projects", icon: Activity, label: "Projects" },
  { to: "/vps", icon: Server, label: "VPS" },
  { to: "/incidents", icon: AlertTriangle, label: "Incidents" },
  { to: "/ai", icon: BrainCircuit, label: "AI Chat" },
  { to: "/whatsapp", icon: MessageSquare, label: "WhatsApp" },
  { to: "/settings", icon: Settings, label: "Settings" },
];

export default function Layout() {
  return (
    <div className="min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-60 border-r border-border bg-bg-elevated/50 backdrop-blur flex flex-col">
        <div className="p-5 border-b border-border">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-md bg-gold-gradient grid place-items-center shadow-glow">
              <span className="font-display font-bold text-bg text-sm">P</span>
            </div>
            <div>
              <div className="font-display font-semibold text-sm tracking-tight">
                PCC
              </div>
              <div className="text-2xs text-ink-dim font-mono uppercase tracking-wider">
                Command Center
              </div>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-0.5">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                clsx(
                  "flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors",
                  isActive
                    ? "bg-gold/10 text-gold border border-gold/20"
                    : "text-ink-muted hover:text-ink hover:bg-bg-surface"
                )
              }
            >
              <item.icon size={16} strokeWidth={1.75} />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-border">
          <div className="text-2xs text-ink-dim font-mono">
            v1.0.0 · ms hadianto
          </div>
          <div className="text-2xs text-ink-dim mt-1 italic">
            "Curious → Coding → Deploy"
          </div>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}
