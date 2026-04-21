import { useState } from "react";
import { Card } from "../components/ui";
import { MessageSquare, Check, Copy } from "lucide-react";

const COMMANDS = [
  { cmd: "/status", desc: "Ringkasan semua proyek" },
  { cmd: "/status <slug>", desc: "Detail 1 proyek" },
  { cmd: "/vps", desc: "Status 4 VPS SumoPod" },
  { cmd: "/vps <name>", desc: "Metrics 1 VPS" },
  { cmd: "/deploy <slug> [branch]", desc: "Trigger deploy" },
  { cmd: "/restart <slug>", desc: "Restart service" },
  { cmd: "/logs <slug> [lines]", desc: "Lihat logs" },
  { cmd: "/incidents", desc: "List incident terbuka" },
  { cmd: "/ack <id>", desc: "Acknowledge incident" },
  { cmd: "/digest", desc: "Ringkasan harian" },
  { cmd: "/week", desc: "Weekly report" },
  { cmd: "/ai <pertanyaan>", desc: "Tanya AI tentang portfolio" },
];

export default function WhatsAppPage() {
  const [copied, setCopied] = useState<string | null>(null);

  const copy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(text);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <div className="p-8 max-w-5xl">
      <div className="mb-8">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // WhatsApp Bridge
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight flex items-center gap-2">
          <MessageSquare size={28} className="text-emerald" />
          WhatsApp
        </h1>
        <div className="text-sm text-ink-muted mt-1">
          Control portfolio dari nomor WA 08159658833.
        </div>
      </div>

      {/* Status */}
      <Card className="p-5 mb-6">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-2xs font-mono uppercase tracking-wider text-ink-dim">
              Session Status
            </div>
            <div className="font-display text-xl mt-1">WAHA Connected</div>
            <div className="text-xs text-ink-muted mt-1">
              Whitelist: 08159658833
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald animate-pulse" />
            <span className="text-sm text-emerald">Online</span>
          </div>
        </div>
      </Card>

      {/* Setup Steps */}
      <Card className="p-6 mb-6">
        <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-4 text-ink-muted">
          Setup Steps
        </h3>
        <ol className="space-y-3 text-sm">
          <StepItem n={1}>
            Akses WAHA dashboard di{" "}
            <code className="bg-bg-surface px-1.5 py-0.5 rounded text-xs">
              http://localhost:3000
            </code>{" "}
            (via SSH tunnel)
          </StepItem>
          <StepItem n={2}>
            Start session baru, scan QR dengan WhatsApp di HP (pilih: WhatsApp Web)
          </StepItem>
          <StepItem n={3}>
            Set webhook URL di WAHA ke{" "}
            <code className="bg-bg-surface px-1.5 py-0.5 rounded text-xs">
              http://backend:8800/webhooks/whatsapp
            </code>
          </StepItem>
          <StepItem n={4}>
            Test dengan kirim{" "}
            <code className="bg-bg-surface px-1.5 py-0.5 rounded text-xs">/help</code>{" "}
            dari nomor 08159658833 ke nomor yang sudah login
          </StepItem>
        </ol>
      </Card>

      {/* Commands */}
      <h3 className="font-display text-sm font-medium uppercase tracking-wider mb-3 text-ink-muted">
        Available Commands
      </h3>
      <Card className="divide-y divide-border">
        {COMMANDS.map((c) => (
          <div
            key={c.cmd}
            className="p-3 flex items-center justify-between hover:bg-bg-surface transition-colors group"
          >
            <div className="flex-1">
              <code className="text-xs font-mono text-gold">{c.cmd}</code>
              <div className="text-xs text-ink-muted mt-0.5">{c.desc}</div>
            </div>
            <button
              onClick={() => copy(c.cmd)}
              className="opacity-0 group-hover:opacity-100 p-1.5 rounded hover:bg-bg-elevated transition-all"
            >
              {copied === c.cmd ? (
                <Check size={12} className="text-emerald" />
              ) : (
                <Copy size={12} className="text-ink-dim" />
              )}
            </button>
          </div>
        ))}
      </Card>

      <div className="mt-6 p-4 border border-gold/20 bg-gold/5 rounded-lg">
        <div className="text-xs text-gold-light font-medium mb-1">💡 Pro tip</div>
        <div className="text-xs text-ink-muted">
          Pesan natural tanpa slash otomatis diarahkan ke AI mode. Contoh: "Project
          mana yang butuh attention minggu ini?" akan dijawab AI berdasarkan data
          portfolio terkini.
        </div>
      </div>
    </div>
  );
}

function StepItem({ n, children }: { n: number; children: React.ReactNode }) {
  return (
    <li className="flex items-start gap-3">
      <span className="w-6 h-6 rounded-full bg-gold/10 border border-gold/30 text-gold text-xs font-mono grid place-items-center shrink-0 mt-0.5">
        {n}
      </span>
      <div className="flex-1">{children}</div>
    </li>
  );
}
