"use client";

import { useCallback, useRef, useState } from "react";
import { motion } from "framer-motion";
import { UploadCloud, X } from "lucide-react";
import { Button } from "./Button";

interface ChartUploadProps {
  onFileSelected: (file: File) => void;
  previewUrl: string | null;
  onClear: () => void;
  error: string | null;
}

const ACCEPTED_TYPES = ["image/png", "image/jpeg", "image/jpg", "image/webp"];

export function ChartUpload({ onFileSelected, previewUrl, onClear, error }: ChartUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback(
    (file: File | undefined | null) => {
      if (!file) return;
      if (!ACCEPTED_TYPES.includes(file.type)) return;
      onFileSelected(file);
    },
    [onFileSelected]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      handleFile(e.dataTransfer.files?.[0]);
    },
    [handleFile]
  );

  const onPaste = useCallback(
    (e: React.ClipboardEvent) => {
      const item = Array.from(e.clipboardData.items).find((i) => i.type.startsWith("image/"));
      if (item) handleFile(item.getAsFile());
    },
    [handleFile]
  );

  if (previewUrl) {
    return (
      <div className="relative overflow-hidden rounded-xl border border-border bg-black">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={previewUrl} alt="Uploaded chart" className="max-h-[420px] w-full object-contain" />
        <button
          onClick={onClear}
          className="absolute right-3 top-3 rounded-full bg-black/70 p-1.5 text-white/80 hover:text-white"
          aria-label="Remove chart image"
        >
          <X size={16} />
        </button>
      </div>
    );
  }

  return (
    <div>
      <motion.div
        tabIndex={0}
        onPaste={onPaste}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        animate={{ borderColor: isDragging ? "#D4AF37" : "#2A2A2E" }}
        className="flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed bg-surface px-6 py-12 text-center outline-none"
      >
        <UploadCloud size={36} strokeWidth={1.25} className="text-white/50" />
        <div>
          <p className="text-sm text-white/70">Upload TradingView / MT5 screenshot</p>
          <p className="mt-1 text-xs text-white/35">PNG or JPG</p>
        </div>
        <Button variant="primary" type="button" onClick={() => inputRef.current?.click()} className="mt-1">
          <UploadCloud size={16} /> Choose Image
        </Button>
        <input
          ref={inputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          capture="environment"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </motion.div>
      {error && <p className="mt-2 text-sm text-sell">{error}</p>}
    </div>
  );
}
