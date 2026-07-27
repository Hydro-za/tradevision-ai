"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Home, History, BookOpen, User } from "lucide-react";
import clsx from "clsx";

const TABS = [
  { href: "/dashboard", label: "Home", icon: Home },
  { href: "/dashboard/history", label: "History", icon: History },
  { href: "/dashboard/settings", label: "Plans", icon: BookOpen },
  { href: "/dashboard/profile", label: "Profile", icon: User },
];

export function MobileNav() {
  const pathname = usePathname();

  return (
    <nav className="fixed inset-x-0 bottom-0 z-40 flex border-t border-border bg-surface/95 backdrop-blur md:hidden">
      {TABS.map(({ href, label, icon: Icon }, i) => {
        const active = pathname === href;
        return (
          <Link
            key={label + i}
            href={href}
            className={clsx(
              "flex flex-1 flex-col items-center gap-1 py-2.5 text-[11px]",
              active ? "text-gold" : "text-white/40"
            )}
          >
            <Icon size={20} strokeWidth={1.75} />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
