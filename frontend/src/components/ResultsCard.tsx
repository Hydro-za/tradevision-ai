"use client";

import { motion } from "framer-motion";
import clsx from "clsx";
import { ArrowUpRight, ArrowDownRight, Minus, Copy, Heart, Share2, Trash2 } from "lucide-react";
import { AnalysisResult } from "@/types";

interface ResultsCardProps {
  result: AnalysisResult;
  chartPreviewUrl?: string | null;
  onSave?: () => void;
  onDelete?: () => void;
  onShare?: () => void;
  onCopy?: () => void;
  isFavorite?: boolean;
}

const DECISION_META: Record<string, { color: string; bg: string; icon: typeof ArrowUpRight; subtitle: string }> = {
  BUY: { color: "text-buy", bg: "bg-buy/10 border-buy/30", icon: ArrowUpRight, subtitle: "High Probability Setup" },
  SELL: { color: "text-sell", bg: "bg-sell/10 border-sell/30", icon: ArrowDownRight, subtitle: "High Probability Setup" },
  NO_TRADE: { color: "text-white/50", bg: "bg-white/5 border-white/10", icon: Minus, subtitle: "No Valid Setup" },
};

function StatRow({ label, value, color }: { label: string; value: string | number | null; color?: string }) {
  if (value === null || value === undefined) return null;
  return (
    <div className="flex items-center justify-between border-b border-border/60 py-2.5 text-sm last:border-0">
      <span className="text-white/40">{label}</span>
      <span className={clsx("font-mono font-medium", color || "text-white")}>{value}</span>
    </div>
  );
}

export function ResultsCard({ result, chartPreviewUrl, onSave, onDelete, onShare, onCopy, isFavorite }: ResultsCardProps) {
  const meta = DECISION_META[result.decision];
  const Icon = meta.icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
      className="space-y-4"
    >
      {/* Header */}
      <div className="rounded-xl border border-border bg-surface p-5">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className={clsx("flex h-10 w-10 items-center justify-center rounded-full border", meta.bg)}>
              <Icon size={20} className={meta.color} strokeWidth={2.25} />
            </div>
            <div>
              <p className={clsx("text-xl font-bold tracking-tight", meta.color)}>
                {result.decision.replace("_", " ")}
              </p>
              <p className="text-xs text-white/40">{meta.subtitle}</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-xs text-white/40">Confidence</p>
            <p className="text-xl font-bold text-gold">{result.confidence}%</p>
          </div>
        </div>
      </div>

      {/* Trade levels */}
      <div className="rounded-xl border border-border bg-surface p-5">
        <StatRow label="Entry" value={result.entry} />
        <StatRow label="Stop Loss" value={result.stop_loss} color="text-sell" />
        <StatRow label="Take Profit 1" value={result.take_profit_1} color="text-buy" />
        <StatRow label="Take Profit 2" value={result.take_profit_2} color="text-buy" />
        <StatRow label="Take Profit 3" value={result.take_profit_3} color="text-buy" />
        <div className="mt-1 flex gap-3 border-t border-border/60 pt-3">
          <div className="flex-1 rounded-lg bg-surfaceMuted px-3 py-2 text-center">
            <p className="text-[11px] text-white/40">Risk : Reward</p>
            <p className="text-sm font-semibold text-white">
              {result.risk_reward ? `1 : ${result.risk_reward}` : "—"}
            </p>
          </div>
          <div className="flex-1 rounded-lg bg-surfaceMuted px-3 py-2 text-center">
            <p className="text-[11px] text-white/40">Trend</p>
            <p className="text-sm font-semibold text-white">{result.trend}</p>
          </div>
        </div>
      </div>

      {/* AI reasoning */}
      <div className="rounded-xl border border-border bg-surface p-5">
        <p className="mb-2 text-xs font-medium uppercase tracking-wide text-white/40">AI Reasoning</p>
        <p className="text-sm leading-relaxed text-white/80">{result.analysis}</p>
        <p className="mt-3 border-t border-border/60 pt-3 text-xs leading-relaxed text-white/50">
          <span className="font-medium text-white/70">Risk warnings: </span>
          {result.risks}
        </p>
      </div>

      {/* Chart preview */}
      {chartPreviewUrl && (
        <div className="overflow-hidden rounded-xl border border-border bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={chartPreviewUrl} alt="Analyzed chart" className="max-h-72 w-full object-contain" />
        </div>
      )}

      {(onSave || onDelete || onShare || onCopy) && (
        <div className="flex gap-2 rounded-xl border border-border bg-surface p-2">
          {onSave && (
            <button onClick={onSave} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs text-white/60 hover:text-gold hover:bg-surfaceMuted">
              <Heart size={14} className={isFavorite ? "fill-gold text-gold" : ""} /> Save
            </button>
          )}
          {onCopy && (
            <button onClick={onCopy} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs text-white/60 hover:text-white hover:bg-surfaceMuted">
              <Copy size={14} /> Copy
            </button>
          )}
          {onShare && (
            <button onClick={onShare} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs text-white/60 hover:text-white hover:bg-surfaceMuted">
              <Share2 size={14} /> Share
            </button>
          )}
          {onDelete && (
            <button onClick={onDelete} className="flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs text-white/60 hover:text-sell hover:bg-surfaceMuted">
              <Trash2 size={14} /> Delete
            </button>
          )}
        </div>
      )}
    </motion.div>
  );
}
