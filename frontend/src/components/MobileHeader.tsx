"use client";

import { Menu, Crown } from "lucide-react";

export function MobileHeader() {
  return (
    <header className="sticky top-0 z-30 flex items-center justify-between border-b border-border bg-surface/95 px-4 py-3 backdrop-blur md:hidden">
      <Menu size={22} className="text-white/70" strokeWidth={1.75} />
      <span className="text-sm font-bold tracking-wide text-gold">TRADEVISION AI</span>
      <Crown size={20} className="text-gold" fill="currentColor" strokeWidth={1} />
    </header>
  );
}
