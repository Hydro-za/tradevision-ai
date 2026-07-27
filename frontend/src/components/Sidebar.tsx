"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LineChart, History, Settings, User, LogOut } from "lucide-react";
import clsx from "clsx";
import { useAuthStore } from "@/lib/store";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Analyze Chart", icon: LineChart },
  { href: "/dashboard/history", label: "History", icon: History },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const logout = useAuthStore((s) => s.logout);

  return (
    <aside className="hidden md:flex w-64 shrink-0 flex-col border-r border-border bg-surface px-4 py-6">
      <div className="mb-8 flex items-center gap-2 px-2">
        <div className="h-2 w-2 rounded-full bg-gold" />
        <span className="text-lg font-semibold tracking-tight">
          TradeVision <span className="text-gold">AI</span>
        </span>
      </div>

      <nav className="flex-1 space-y-1">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={clsx(
                "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors",
                active
                  ? "bg-surfaceMuted text-gold border border-gold/20"
                  : "text-white/60 hover:text-white hover:bg-surfaceMuted"
              )}
            >
              <Icon size={18} strokeWidth={1.75} />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="space-y-1 border-t border-border pt-4">
        <Link
          href="/dashboard/profile"
          className={clsx(
            "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors",
            pathname === "/dashboard/profile"
              ? "bg-surfaceMuted text-gold border border-gold/20"
              : "text-white/60 hover:text-white hover:bg-surfaceMuted"
          )}
        >
          <User size={18} strokeWidth={1.75} />
          Profile
        </Link>
        <button
          onClick={logout}
          className="flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-sm text-white/60 hover:text-sell transition-colors"
        >
          <LogOut size={18} strokeWidth={1.75} />
          Log out
        </button>
      </div>
    </aside>
  );
}
