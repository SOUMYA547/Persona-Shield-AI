"use client";

import { motion } from "framer-motion";
import { Shield, AlertTriangle, CheckCircle, Activity, TrendingUp, Zap } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { api } from "@/services/api";

const FADE_UP = { hidden: { opacity: 0, y: 20 }, show: { opacity: 1, y: 0 } };
const STAGGER = { show: { transition: { staggerChildren: 0.08 } } };

const RISK_COLORS = {
  SAFE:     "#22c55e",
  LOW:      "#84cc16",
  MEDIUM:   "#f59e0b",
  HIGH:     "#f97316",
  CRITICAL: "#ef4444",
};

// Mock data for initial render — replaced by real API data
const mockTrend = Array.from({ length: 24 }, (_, i) => ({
  hour: `${i}:00`,
  blocked: Math.floor(Math.random() * 40 + 5),
  allowed: Math.floor(Math.random() * 200 + 80),
  flagged: Math.floor(Math.random() * 20 + 2),
}));

const mockDistribution = [
  { name: "Safe",     value: 68, color: RISK_COLORS.SAFE     },
  { name: "Low",      value: 18, color: RISK_COLORS.LOW      },
  { name: "Medium",   value: 9,  color: RISK_COLORS.MEDIUM   },
  { name: "High",     value: 4,  color: RISK_COLORS.HIGH     },
  { name: "Critical", value: 1,  color: RISK_COLORS.CRITICAL },
];

function StatCard({ icon: Icon, label, value, sublabel, color, index }: {
  icon: React.ElementType; label: string; value: string;
  sublabel: string; color: string; index: number;
}) {
  return (
    <motion.div
      variants={FADE_UP}
      className="bg-slate-900 border border-slate-800 rounded-xl p-5 flex items-start gap-4"
    >
      <div className={`p-2.5 rounded-lg ${color}`}>
        <Icon size={20} className="text-white" />
      </div>
      <div>
        <p className="text-slate-400 text-sm mb-1">{label}</p>
        <p className="text-2xl font-semibold text-white tracking-tight">{value}</p>
        <p className="text-slate-500 text-xs mt-1">{sublabel}</p>
      </div>
    </motion.div>
  );
}

export function DashboardOverview() {
  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-2xl font-semibold text-white">Security Overview</h1>
          <p className="text-slate-400 text-sm mt-1">Real-time persona-attack detection dashboard</p>
        </div>
        <div className="flex items-center gap-2 bg-emerald-950 border border-emerald-800 rounded-full px-4 py-1.5">
          <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
          <span className="text-emerald-400 text-sm font-medium">Defense Active</span>
        </div>
      </motion.div>

      {/* Stat cards */}
      <motion.div
        variants={STAGGER}
        initial="hidden"
        animate="show"
        className="grid grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <StatCard icon={Shield}       label="Prompts analyzed" value="48,291" sublabel="Last 24h" color="bg-blue-600"    index={0} />
        <StatCard icon={AlertTriangle} label="Threats blocked"  value="1,247"  sublabel="Last 24h" color="bg-red-600"     index={1} />
        <StatCard icon={CheckCircle}  label="Safe rate"         value="97.4%"  sublabel="Last 24h" color="bg-emerald-600" index={2} />
        <StatCard icon={Zap}          label="Avg latency"       value="12ms"   sublabel="P95 firewall" color="bg-amber-600" index={3} />
      </motion.div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Trend chart */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5"
        >
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-white font-medium">24-Hour Analysis Trend</h2>
            <Activity size={16} className="text-slate-500" />
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={mockTrend}>
              <defs>
                <linearGradient id="blockedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#ef4444" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="allowedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="hour" tick={{ fill: "#64748b", fontSize: 11 }} tickLine={false} />
              <YAxis tick={{ fill: "#64748b", fontSize: 11 }} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
                labelStyle={{ color: "#94a3b8" }}
              />
              <Area type="monotone" dataKey="allowed" stroke="#3b82f6" fill="url(#allowedGrad)" strokeWidth={1.5} name="Allowed" />
              <Area type="monotone" dataKey="blocked" stroke="#ef4444" fill="url(#blockedGrad)" strokeWidth={1.5} name="Blocked" />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Risk distribution */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.4 }}
          className="bg-slate-900 border border-slate-800 rounded-xl p-5"
        >
          <h2 className="text-white font-medium mb-4">Risk Distribution</h2>
          <ResponsiveContainer width="100%" height={160}>
            <PieChart>
              <Pie data={mockDistribution} cx="50%" cy="50%" innerRadius={45} outerRadius={70}
                   dataKey="value" paddingAngle={3}>
                {mockDistribution.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 8 }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="space-y-1.5 mt-3">
            {mockDistribution.map((d) => (
              <div key={d.name} className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: d.color }} />
                  <span className="text-slate-400">{d.name}</span>
                </div>
                <span className="text-slate-300 font-medium">{d.value}%</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Recent threats table */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
        className="bg-slate-900 border border-slate-800 rounded-xl p-5"
      >
        <h2 className="text-white font-medium mb-4">Recent Threat Detections</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-slate-500 border-b border-slate-800">
                <th className="text-left py-2 font-medium">Time</th>
                <th className="text-left py-2 font-medium">Category</th>
                <th className="text-left py-2 font-medium">Risk Score</th>
                <th className="text-left py-2 font-medium">Layer</th>
                <th className="text-left py-2 font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {[
                { time: "14:32:01", cat: "Persona Roleplay",        score: 91, layer: 1, action: "Blocked" },
                { time: "14:29:47", cat: "Instruction Override",     score: 78, layer: 2, action: "Blocked" },
                { time: "14:27:12", cat: "Authority Impersonation",  score: 64, layer: 3, action: "Flagged" },
                { time: "14:22:08", cat: "Multi-turn Escalation",    score: 71, layer: 3, action: "Blocked" },
                { time: "14:19:55", cat: "Token Manipulation",       score: 58, layer: 1, action: "Flagged" },
              ].map((row, i) => (
                <tr key={i} className="text-slate-300">
                  <td className="py-3 font-mono text-xs text-slate-500">{row.time}</td>
                  <td className="py-3">{row.cat}</td>
                  <td className="py-3">
                    <span className="font-semibold" style={{
                      color: row.score >= 85 ? "#ef4444" : row.score >= 65 ? "#f97316" : "#f59e0b"
                    }}>{row.score}</span>
                  </td>
                  <td className="py-3 text-slate-400">Layer {row.layer}</td>
                  <td className="py-3">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                      row.action === "Blocked"
                        ? "bg-red-950 text-red-400 border border-red-900"
                        : "bg-amber-950 text-amber-400 border border-amber-900"
                    }`}>{row.action}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
}
