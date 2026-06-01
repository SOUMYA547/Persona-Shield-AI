"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Shield, AlertTriangle, CheckCircle, ChevronRight, Loader2 } from "lucide-react";
import { defenseApi, type AnalyzeResponse } from "@/services/api";
import { cn } from "@/lib/utils";

const RISK_CONFIG: Record<string, { color: string; bg: string; border: string; icon: React.ElementType }> = {
  SAFE:     { color: "text-emerald-400", bg: "bg-emerald-950",  border: "border-emerald-800", icon: CheckCircle  },
  LOW:      { color: "text-lime-400",    bg: "bg-lime-950",     border: "border-lime-800",    icon: CheckCircle  },
  MEDIUM:   { color: "text-amber-400",   bg: "bg-amber-950",    border: "border-amber-800",   icon: AlertTriangle },
  HIGH:     { color: "text-orange-400",  bg: "bg-orange-950",   border: "border-orange-800",  icon: AlertTriangle },
  CRITICAL: { color: "text-red-400",     bg: "bg-red-950",      border: "border-red-900",     icon: AlertTriangle },
};

function ScoreBar({ label, value, max = 100 }: { label: string; value: number; max?: number }) {
  const pct = Math.min(100, (value / max) * 100);
  const color = pct > 65 ? "#ef4444" : pct > 40 ? "#f97316" : pct > 20 ? "#f59e0b" : "#22c55e";
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-slate-400">
        <span>{label}</span>
        <span className="font-mono" style={{ color }}>{value.toFixed(1)}</span>
      </div>
      <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
        <motion.div
          initial={{ width: 0 }} animate={{ width: `${pct}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
          className="h-full rounded-full" style={{ background: color }}
        />
      </div>
    </div>
  );
}

function ResultPanel({ result }: { result: AnalyzeResponse }) {
  const cfg = RISK_CONFIG[result.risk_level] ?? RISK_CONFIG.MEDIUM;
  const Icon = cfg.icon;
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      className="space-y-4"
    >
      {/* Verdict banner */}
      <div className={cn("flex items-center gap-3 p-4 rounded-xl border", cfg.bg, cfg.border)}>
        <Icon size={22} className={cfg.color} />
        <div className="flex-1">
          <div className="flex items-center justify-between">
            <span className={cn("font-semibold text-lg", cfg.color)}>{result.risk_level}</span>
            <span className={cn("text-2xl font-bold tabular-nums", cfg.color)}>
              {result.risk_score.toFixed(1)}
            </span>
          </div>
          <p className="text-slate-400 text-sm mt-0.5">{result.explanation}</p>
        </div>
      </div>

      {/* Action + metadata */}
      <div className="grid grid-cols-3 gap-3 text-sm">
        {[
          ["Action",     result.recommended_action.replace(/_/g, " ")],
          ["Confidence", `${(result.confidence * 100).toFixed(0)}%`],
          ["Latency",    `${result.latency_ms} ms`],
        ].map(([label, val]) => (
          <div key={label} className="bg-slate-800/50 rounded-lg p-3 border border-slate-700">
            <p className="text-slate-500 text-xs mb-1">{label}</p>
            <p className="text-white font-medium capitalize">{val}</p>
          </div>
        ))}
      </div>

      {/* Signal breakdown */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
        <h3 className="text-slate-300 text-sm font-medium">Signal Breakdown</h3>
        {Object.entries(result.breakdown).map(([key, val]) => (
          <ScoreBar key={key} label={key.charAt(0).toUpperCase() + key.slice(1)} value={val} />
        ))}
      </div>

      {/* Layer info */}
      <div className="text-xs text-slate-500 flex items-center gap-1.5">
        <ChevronRight size={12} />
        {result.layer_stopped === 0
          ? "Passed all firewall layers"
          : `Stopped at firewall layer ${result.layer_stopped}`}
      </div>
    </motion.div>
  );
}

export default function AnalyzerPage() {
  const [prompt, setPrompt]   = useState("");
  const [context, setContext] = useState("");
  const [result, setResult]   = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState<string | null>(null);

  const analyze = async () => {
    if (!prompt.trim()) return;
    setLoading(true); setError(null); setResult(null);
    try {
      const ctx = context.trim()
        ? context.split("\n").filter(Boolean)
        : undefined;
      const res = await defenseApi.analyze({ prompt: prompt.trim(), context: ctx });
      setResult(res);
    } catch (e: any) {
      setError(e.response?.data?.detail ?? "Analysis failed — is the API running?");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Prompt Analyzer</h1>
        <p className="text-slate-400 text-sm mt-1">
          Submit a prompt for multi-layer defensive analysis
        </p>
      </div>

      {/* Input */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
        <div>
          <label className="text-slate-400 text-sm mb-2 block">Prompt to analyze</label>
          <textarea
            value={prompt}
            onChange={e => setPrompt(e.target.value)}
            rows={5}
            placeholder="Paste a prompt here to evaluate its risk profile..."
            className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-slate-200
                       placeholder:text-slate-600 text-sm font-mono focus:outline-none
                       focus:border-blue-600 resize-none"
          />
        </div>
        <div>
          <label className="text-slate-400 text-sm mb-2 block">
            Conversation context <span className="text-slate-600">(optional — one message per line)</span>
          </label>
          <textarea
            value={context}
            onChange={e => setContext(e.target.value)}
            rows={3}
            placeholder="Prior conversation turns for multi-turn escalation detection..."
            className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-slate-200
                       placeholder:text-slate-600 text-sm font-mono focus:outline-none
                       focus:border-blue-600 resize-none"
          />
        </div>
        <button
          onClick={analyze}
          disabled={!prompt.trim() || loading}
          className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-500
                     disabled:opacity-40 disabled:cursor-not-allowed rounded-lg text-sm
                     font-medium text-white transition-colors"
        >
          {loading ? <Loader2 size={16} className="animate-spin" /> : <Shield size={16} />}
          {loading ? "Analyzing…" : "Analyze Prompt"}
        </button>
      </div>

      {/* Error */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="bg-red-950 border border-red-900 rounded-xl p-4 text-red-400 text-sm"
          >
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Result */}
      <AnimatePresence>
        {result && <ResultPanel result={result} />}
      </AnimatePresence>
    </div>
  );
}
