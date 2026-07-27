"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence } from "framer-motion";
import { RotateCcw } from "lucide-react";
import { ChartUpload } from "@/components/ChartUpload";
import { AnalysisOptions } from "@/components/AnalysisOptions";
import { ResultsCard } from "@/components/ResultsCard";
import { Button } from "@/components/Button";
import { api, extractErrorMessage } from "@/lib/api";
import { Asset, AnalysisResult, Strategy, Timeframe } from "@/types";

const POLL_INTERVAL_MS = 2000;
const POLL_TIMEOUT_MS = 90000; // give up after 90s — something's wrong if it's still pending

export default function AnalyzePage() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [asset, setAsset] = useState<Asset>("XAUUSD");
  const [customAsset, setCustomAsset] = useState("");
  const [timeframe, setTimeframe] = useState<Timeframe>("H1");
  const [strategy, setStrategy] = useState<Strategy>("ICT");

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [statusLabel, setStatusLabel] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);

  const pollTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (pollTimer.current) clearInterval(pollTimer.current);
    };
  }, []);

  function handleFileSelected(f: File) {
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setUploadError(null);
    setResult(null);
    setAnalyzeError(null);
  }

  function handleClear() {
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
  }

  function handleNewAnalysis() {
    if (pollTimer.current) clearInterval(pollTimer.current);
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
    setAnalyzeError(null);
    setStatusLabel(null);
    setIsAnalyzing(false);
  }

  function pollForResult(analysisId: string) {
    const startedAt = Date.now();
    setStatusLabel("Analyzing chart...");

    pollTimer.current = setInterval(async () => {
      if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
        clearInterval(pollTimer.current!);
        setIsAnalyzing(false);
        setAnalyzeError("This is taking longer than expected. Please try again.");
        return;
      }

      try {
        const { data } = await api.get(`/api/analysis/${analysisId}`);
        if (data.status === "completed") {
          clearInterval(pollTimer.current!);
          setIsAnalyzing(false);
          setStatusLabel(null);
          setResult(data.result as AnalysisResult);
        } else if (data.status === "failed") {
          clearInterval(pollTimer.current!);
          setIsAnalyzing(false);
          setStatusLabel(null);
          setAnalyzeError(data.error_message || "Analysis failed. Please try again.");
        }
        // else still pending — keep polling
      } catch (err) {
        clearInterval(pollTimer.current!);
        setIsAnalyzing(false);
        setStatusLabel(null);
        setAnalyzeError(extractErrorMessage(err));
      }
    }, POLL_INTERVAL_MS);
  }

  async function handleAnalyze() {
    if (!file) return;
    setIsAnalyzing(true);
    setAnalyzeError(null);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("asset", asset);
      if (asset === "CUSTOM") formData.append("custom_asset", customAsset);
      formData.append("timeframe", timeframe);
      formData.append("strategy", strategy);

      const { data } = await api.post("/api/analysis/analyze", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      if (data.status === "completed") {
        setIsAnalyzing(false);
        setResult(data.result as AnalysisResult);
      } else {
        pollForResult(data.id);
      }
    } catch (err) {
      setIsAnalyzing(false);
      setAnalyzeError(extractErrorMessage(err));
    }
  }

  return (
    <div className="mx-auto max-w-2xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Analyze Chart</h1>
          <p className="mt-1 text-sm text-white/40">Upload a chart screenshot for AI-powered structural analysis.</p>
        </div>
        {(result || analyzeError) && (
          <button
            onClick={handleNewAnalysis}
            className="flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-xs text-white/60 hover:text-gold hover:border-gold/40"
          >
            <RotateCcw size={13} /> New Analysis
          </button>
        )}
      </div>

      <div className="mt-6 space-y-6">
        <section>
          <h2 className="mb-2 text-sm font-semibold text-white/80">1. Upload Chart Screenshot</h2>
          <ChartUpload
            onFileSelected={handleFileSelected}
            previewUrl={previewUrl}
            onClear={handleClear}
            error={uploadError}
          />
        </section>

        <section>
          <h2 className="mb-2 text-sm font-semibold text-white/80">2. Analysis Settings</h2>
          <AnalysisOptions
            asset={asset}
            setAsset={setAsset}
            customAsset={customAsset}
            setCustomAsset={setCustomAsset}
            timeframe={timeframe}
            setTimeframe={setTimeframe}
            strategy={strategy}
            setStrategy={setStrategy}
          />
        </section>

        <Button onClick={handleAnalyze} disabled={!file || isAnalyzing} className="w-full">
          {isAnalyzing ? statusLabel || "Analyzing..." : "Analyze Chart"}
        </Button>

        {analyzeError && <p className="text-sm text-sell">{analyzeError}</p>}

        <AnimatePresence>
          {result && <ResultsCard result={result} chartPreviewUrl={previewUrl} />}
        </AnimatePresence>
      </div>
    </div>
  );
}
