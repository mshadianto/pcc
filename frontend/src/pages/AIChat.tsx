import { useState, useRef, useEffect } from "react";
import { BrainCircuit, Send, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import { Card } from "../components/ui";

interface Msg {
  role: "user" | "ai";
  text: string;
  at: Date;
}

const SUGGESTIONS = [
  "Project apa saja yang butuh attention minggu ini?",
  "VPS mana yang paling banyak host aplikasi?",
  "Rangkuman deploy bulan ini",
  "Proyek BPKH yang statusnya masih dev, apa saja?",
];

export default function AIChat() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const send = async (text: string) => {
    if (!text.trim() || loading) return;
    setMessages((m) => [...m, { role: "user", text, at: new Date() }]);
    setInput("");
    setLoading(true);
    try {
      const r = await api.post<{ response: string }>("/ai/ask", { query: text });
      setMessages((m) => [
        ...m,
        { role: "ai", text: r.data.response || "(no response)", at: new Date() },
      ]);
    } catch (e: any) {
      setMessages((m) => [
        ...m,
        { role: "ai", text: `⚠️ Error: ${e?.message || "connection failed"}`, at: new Date() },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl flex flex-col h-screen">
      <div className="mb-4">
        <div className="text-2xs font-mono uppercase tracking-widest text-gold mb-2">
          // Agentic Mode
        </div>
        <h1 className="font-display text-3xl font-light tracking-tight flex items-center gap-2">
          <BrainCircuit size={28} className="text-gold" />
          AI Chat
        </h1>
        <div className="text-sm text-ink-muted mt-1">
          Natural language query ke portfolio Bapak. Powered by Groq LLaMA 3.3 70B.
        </div>
      </div>

      <Card className="flex-1 flex flex-col min-h-0">
        <div ref={scrollRef} className="flex-1 overflow-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-12 h-12 rounded-full bg-gold-gradient grid place-items-center mb-4 shadow-glow">
                <Sparkles size={20} className="text-bg" />
              </div>
              <div className="font-display text-lg mb-2">Ask anything about your portfolio</div>
              <div className="text-xs text-ink-muted mb-6 max-w-md">
                AI has context of all your projects, VPS, incidents, and recent deploys.
              </div>
              <div className="grid grid-cols-2 gap-2 max-w-xl w-full">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="text-left text-xs text-ink-muted border border-border rounded-md p-3 hover:border-gold/30 hover:text-ink hover:bg-bg-surface transition-all"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, i) => (
              <div
                key={i}
                className={`flex ${m.role === "user" ? "justify-end" : "justify-start"} animate-slide-up`}
              >
                <div
                  className={
                    m.role === "user"
                      ? "max-w-[75%] bg-gold/10 border border-gold/20 rounded-lg px-4 py-2.5 text-sm"
                      : "max-w-[85%] bg-bg-surface border border-border rounded-lg px-4 py-3 text-sm whitespace-pre-wrap"
                  }
                >
                  {m.text}
                </div>
              </div>
            ))
          )}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-bg-surface border border-border rounded-lg px-4 py-3">
                <div className="flex gap-1">
                  <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse" />
                  <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse [animation-delay:200ms]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-gold animate-pulse [animation-delay:400ms]" />
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="border-t border-border p-3 flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !loading && send(input)}
            placeholder="Ask about projects, deployments, incidents…"
            disabled={loading}
            className="flex-1 bg-bg-surface border border-border rounded-md px-3 py-2 text-sm focus:border-gold/50 focus:outline-none disabled:opacity-50"
          />
          <button
            onClick={() => send(input)}
            disabled={loading || !input.trim()}
            className="btn-primary disabled:opacity-40"
          >
            <Send size={14} />
          </button>
        </div>
      </Card>
    </div>
  );
}
