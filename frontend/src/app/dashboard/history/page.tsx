"use client";

import { useEffect, useState } from "react";
import { Search, Clock, AlertTriangle } from "lucide-react";
import { api, API_URL, extractErrorMessage } from "@/lib/api";
import { AnalysisOut } from "@/types";
import { ResultsCard } from "@/components/ResultsCard";

function PendingCard({ item }: { item: AnalysisOut }) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-border bg-surface p-4 text-sm text-white/50">
      <Clock size={16} className="animate-pulse text-gold" />
      Still analyzing {item.asset} ({item.timeframe})...
    </div>
  );
}

function FailedCard({ item }: { item: AnalysisOut }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-sell/30 bg-sell/5 p-4 text-sm">
      <AlertTriangle size={16} className="mt-0.5 shrink-0 text-sell" />
      <div>
        <p className="text-white/70">
          {item.asset} ({item.timeframe}) analysis failed
        </p>
        <p className="mt-0.5 text-xs text-white/40">{item.error_message}</p>
      </div>
    </div>
  );
}

export default function HistoryPage() {
  const [items, setItems] = useState<AnalysisOut[]>([]);
  const [search, setSearch] = useState("");
  const [favoriteOnly, setFavoriteOnly] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const { data } = await api.get("/api/history", {
          params: { search: search || undefined, favorite_only: favoriteOnly || undefined },
        });
        setItems(data.items ?? []);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, [search, favoriteOnly]);

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-2xl font-semibold">Analysis History</h1>
      <p className="mt-1 text-sm text-white/40">Every chart you&apos;ve analyzed, searchable and filterable.</p>

      <div className="mt-6 flex gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by asset, strategy..."
            className="w-full rounded-md border border-border bg-surfaceMuted py-2 pl-9 pr-3 text-sm text-white placeholder:text-white/30 focus:border-gold focus:outline-none"
          />
        </div>
        <button
          onClick={() => setFavoriteOnly((v) => !v)}
          className={`rounded-md border px-3 py-2 text-sm ${
            favoriteOnly ? "border-gold text-gold bg-gold/10" : "border-border text-white/50"
          }`}
        >
          Favorites
        </button>
      </div>

      <div className="mt-6 space-y-4">
        {isLoading && <p className="text-sm text-white/40">Loading...</p>}
        {error && <p className="text-sm text-sell">{error}</p>}
        {!isLoading && !error && items.length === 0 && (
          <p className="rounded-xl border border-border bg-surface p-6 text-center text-sm text-white/40">
            No analyses yet. Run one from the Analyze Chart tab.
          </p>
        )}
        {items.map((item) => {
          if (item.status === "pending") return <PendingCard key={item.id} item={item} />;
          if (item.status === "failed") return <FailedCard key={item.id} item={item} />;
          if (!item.result) return null;
          return (
            <ResultsCard
              key={item.id}
              result={item.result}
              isFavorite={item.is_favorite}
              chartPreviewUrl={item.chart_image_url ? `${API_URL}${item.chart_image_url}` : null}
            />
          );
        })}
      </div>
    </div>
  );
}
