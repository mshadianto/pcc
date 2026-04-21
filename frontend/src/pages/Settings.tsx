import { Card } from "../components/ui";
import { Settings as Cog, Bell, Shield, Database } from "lucide-react";

export default function SettingsPage() {
  return (
    <div className="p-8 max-w-4xl">
      <div className="mb-8">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // Configuration
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight">Settings</h1>
      </div>

      <div className="space-y-4">
        <SettingGroup icon={<Bell size={16} />} title="Notifications">
          <Toggle label="Daily digest (07:00 WIB)" defaultOn />
          <Toggle label="Weekly report (Senin 07:00 WIB)" defaultOn />
          <Toggle label="Incident alerts (realtime)" defaultOn />
          <Toggle label="Deploy success notification" defaultOn />
          <Toggle label="GitHub push events" defaultOn />
        </SettingGroup>

        <SettingGroup icon={<Shield size={16} />} title="Security">
          <InfoField label="Allowed WA senders" value="6281596588833" />
          <InfoField label="JWT expiry" value="7 days" />
          <InfoField label="SSH key fingerprint" value="not configured" dim />
        </SettingGroup>

        <SettingGroup icon={<Database size={16} />} title="Data">
          <InfoField label="Database" value="PostgreSQL 16 (Supabase)" />
          <InfoField label="Redis" value="7.x" />
          <InfoField label="AI model" value="Groq LLaMA 3.3 70B" />
        </SettingGroup>

        <SettingGroup icon={<Cog size={16} />} title="Monitoring Intervals">
          <InfoField label="SSH poll" value="every 10 minutes" />
          <InfoField label="HTTP probe" value="every 5 minutes" />
          <InfoField label="GitHub sync" value="every 30 minutes" />
        </SettingGroup>
      </div>
    </div>
  );
}

function SettingGroup({
  icon,
  title,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <Card className="p-5">
      <div className="flex items-center gap-2 mb-4">
        <span className="text-gold">{icon}</span>
        <h3 className="font-display text-sm font-medium uppercase tracking-wider">
          {title}
        </h3>
      </div>
      <div className="space-y-3">{children}</div>
    </Card>
  );
}

function Toggle({ label, defaultOn }: { label: string; defaultOn?: boolean }) {
  return (
    <label className="flex items-center justify-between text-sm cursor-pointer">
      <span className="text-ink">{label}</span>
      <div
        className={
          "relative w-9 h-5 rounded-full transition-colors " +
          (defaultOn ? "bg-gold" : "bg-border")
        }
      >
        <div
          className={
            "absolute top-0.5 w-4 h-4 rounded-full bg-bg transition-all " +
            (defaultOn ? "left-4" : "left-0.5")
          }
        />
      </div>
    </label>
  );
}

function InfoField({
  label,
  value,
  dim,
}: {
  label: string;
  value: string;
  dim?: boolean;
}) {
  return (
    <div className="flex items-center justify-between text-sm py-2 border-b border-border last:border-0">
      <span className="text-ink-muted">{label}</span>
      <span className={"font-mono text-xs " + (dim ? "text-ink-dim" : "text-ink")}>
        {value}
      </span>
    </div>
  );
}
