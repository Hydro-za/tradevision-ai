"use client";

import clsx from "clsx";
import { Asset, ASSETS, Strategy, STRATEGIES, Timeframe, TIMEFRAMES } from "@/types";

interface AnalysisOptionsProps {
  asset: Asset;
  setAsset: (a: Asset) => void;
  customAsset: string;
  setCustomAsset: (v: string) => void;
  timeframe: Timeframe;
  setTimeframe: (t: Timeframe) => void;
  strategy: Strategy;
  setStrategy: (s: Strategy) => void;
}

function PillGroup<T extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: T[];
  value: T;
  onChange: (v: T) => void;
}) {
  return (
    <div>
      <p className="mb-2 text-xs font-medium uppercase tracking-wide text-white/40">{label}</p>
      <div className="flex flex-wrap gap-2">
        {options.map((opt) => (
          <button
            key={opt}
            type="button"
            onClick={() => onChange(opt)}
            className={clsx(
              "rounded-md border px-3 py-1.5 text-sm transition-colors",
              value === opt
                ? "border-gold bg-gold/10 text-gold"
                : "border-border bg-surfaceMuted text-white/60 hover:text-white hover:border-white/30"
            )}
          >
            {opt}
          </button>
        ))}
      </div>
    </div>
  );
}

export function AnalysisOptions(props: AnalysisOptionsProps) {
  const { asset, setAsset, customAsset, setCustomAsset, timeframe, setTimeframe, strategy, setStrategy } = props;

  return (
    <div className="space-y-5 rounded-lg border border-border bg-surface p-5">
      <PillGroup label="Asset" options={ASSETS} value={asset} onChange={setAsset} />
      {asset === "CUSTOM" && (
        <input
          value={customAsset}
          onChange={(e) => setCustomAsset(e.target.value)}
          placeholder="e.g. USDJPY"
          className="w-full rounded-md border border-border bg-surfaceMuted px-3 py-2 text-sm text-white placeholder:text-white/30 focus:border-gold focus:outline-none"
        />
      )}
      <PillGroup label="Timeframe" options={TIMEFRAMES} value={timeframe} onChange={setTimeframe} />
      <PillGroup label="Strategy" options={STRATEGIES} value={strategy} onChange={setStrategy} />
    </div>
  );
}
