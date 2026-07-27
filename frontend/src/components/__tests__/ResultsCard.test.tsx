import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ResultsCard } from "../ResultsCard";
import { AnalysisResult } from "@/types";

const BUY_RESULT: AnalysisResult = {
  decision: "BUY",
  confidence: 87,
  entry: 2362.1,
  stop_loss: 2355.2,
  take_profit_1: 2371.8,
  take_profit_2: 2378.8,
  take_profit_3: null,
  risk_reward: 2.42,
  trend: "Bullish",
  analysis: "Price reacting from a bullish order block.",
  risks: "News event risk.",
};

const NO_TRADE_RESULT: AnalysisResult = {
  decision: "NO_TRADE",
  confidence: 40,
  entry: null,
  stop_loss: null,
  take_profit_1: null,
  take_profit_2: null,
  take_profit_3: null,
  risk_reward: null,
  trend: "Ranging",
  analysis: "No clear setup on this chart.",
  risks: "N/A",
};

describe("ResultsCard", () => {
  it("renders the decision and confidence", () => {
    render(<ResultsCard result={BUY_RESULT} />);
    expect(screen.getByText("BUY")).toBeInTheDocument();
    expect(screen.getByText("87%")).toBeInTheDocument();
  });

  it("renders populated trade levels", () => {
    render(<ResultsCard result={BUY_RESULT} />);
    expect(screen.getByText("2362.1")).toBeInTheDocument();
    expect(screen.getByText("2355.2")).toBeInTheDocument();
    expect(screen.getByText("2371.8")).toBeInTheDocument();
  });

  it("does not render a row for null trade levels", () => {
    render(<ResultsCard result={BUY_RESULT} />);
    expect(screen.queryByText("Take Profit 3")).not.toBeInTheDocument();
  });

  it("renders NO_TRADE without any price rows", () => {
    render(<ResultsCard result={NO_TRADE_RESULT} />);
    expect(screen.getByText("NO TRADE")).toBeInTheDocument();
    expect(screen.queryByText("Entry")).not.toBeInTheDocument();
    expect(screen.queryByText("Stop Loss")).not.toBeInTheDocument();
  });

  it("shows the analysis and risk text", () => {
    render(<ResultsCard result={BUY_RESULT} />);
    expect(screen.getByText(/bullish order block/i)).toBeInTheDocument();
    expect(screen.getByText(/News event risk/i)).toBeInTheDocument();
  });

  it("only renders action buttons that are actually passed in", () => {
    render(<ResultsCard result={BUY_RESULT} onSave={() => {}} />);
    expect(screen.getByText("Save")).toBeInTheDocument();
    expect(screen.queryByText("Delete")).not.toBeInTheDocument();
    expect(screen.queryByText("Share")).not.toBeInTheDocument();
  });

  it("calls onSave when the Save button is clicked", async () => {
    const onSave = vi.fn();
    const user = userEvent.setup();
    render(<ResultsCard result={BUY_RESULT} onSave={onSave} />);

    await user.click(screen.getByText("Save"));
    expect(onSave).toHaveBeenCalledOnce();
  });

  it("calls onDelete when the Delete button is clicked", async () => {
    const onDelete = vi.fn();
    const user = userEvent.setup();
    render(<ResultsCard result={BUY_RESULT} onDelete={onDelete} />);

    await user.click(screen.getByText("Delete"));
    expect(onDelete).toHaveBeenCalledOnce();
  });

  it("renders the chart preview image when a URL is provided", () => {
    render(<ResultsCard result={BUY_RESULT} chartPreviewUrl="https://example.com/chart.jpg" />);
    const img = screen.getByAltText("Analyzed chart") as HTMLImageElement;
    expect(img.src).toBe("https://example.com/chart.jpg");
  });

  it("does not render a chart preview when no URL is provided", () => {
    render(<ResultsCard result={BUY_RESULT} />);
    expect(screen.queryByAltText("Analyzed chart")).not.toBeInTheDocument();
  });
});
