export type Asset = "XAUUSD" | "EURUSD" | "GBPUSD" | "NAS100" | "US30" | "BTCUSD" | "CUSTOM";
export type Timeframe = "M1" | "M5" | "M15" | "M30" | "H1" | "H4" | "D1";
export type Strategy =
  | "ICT"
  | "Smart Money Concepts"
  | "Price Action"
  | "Supply & Demand"
  | "Trend Following";
export type Decision = "BUY" | "SELL" | "NO_TRADE";
export type JobStatus = "pending" | "completed" | "failed";

export interface AnalysisResult {
  decision: Decision;
  confidence: number;
  entry: number | null;
  stop_loss: number | null;
  take_profit_1: number | null;
  take_profit_2: number | null;
  take_profit_3: number | null;
  risk_reward: number | null;
  trend: string;
  analysis: string;
  risks: string;
}

export interface AnalysisOut {
  id: string;
  status: JobStatus;
  asset: string;
  timeframe: string;
  strategy: string;
  result: AnalysisResult | null;
  error_message: string | null;
  chart_image_url: string;
  created_at: string;
  is_favorite: boolean;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  created_at: string;
}

export const ASSETS: Asset[] = ["XAUUSD", "EURUSD", "GBPUSD", "NAS100", "US30", "BTCUSD", "CUSTOM"];
export const TIMEFRAMES: Timeframe[] = ["M1", "M5", "M15", "M30", "H1", "H4", "D1"];
export const STRATEGIES: Strategy[] = [
  "ICT",
  "Smart Money Concepts",
  "Price Action",
  "Supply & Demand",
  "Trend Following",
];
