"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Shield, LayoutDashboard, BarChart3, Search, BookOpen,
  Settings, Activity, Database, FlaskConical,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/",          icon: LayoutDashboard, label: "Overview"     },
  { href: "/analyzer",  icon: Search,          label: "Analyzer"     },
  { href: "/analytics", icon: BarChart3,        label: "Analytics"    },
  { href: "/research",  icon: FlaskConical,     label: "Research"     },
  { href: "/datasets",  icon: Database,         label: "Datasets"     },
  { href: "/monitor",   icon: Activity,         label: "Live Monitor" },
  { href: "/reports",   icon: BookOpen,         label: "Reports"      },
  { href: "/settings",  icon: Settings,         label: "Settings"     },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="w-56 bg-slate-950 border-r border-slate-800 flex flex-col shrink-0">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <Shield size={22} className="text-blue-400" />
          <span className="font-semibold text-white text-sm tracking-wide">PersonaShield-X</span>
        </div>
        <p className="text-slate-600 text-xs mt-1">AI Security Research</p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {NAV_ITEMS.map(({ href, icon: Icon, label }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors",
                active
                  ? "bg-blue-600/20 text-blue-400 border border-blue-800/50"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/60"
              )}
            >
              <Icon size={16} />
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Status */}
      <div className="px-5 py-4 border-t border-slate-800">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
          <span className="text-slate-500 text-xs">Defense online</span>
        </div>
      </div>
    </aside>
  );
}
