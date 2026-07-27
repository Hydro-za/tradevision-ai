"""Request/response models for chart analysis endpoints."""
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class Asset(str, Enum):
    XAUUSD = "XAUUSD"
    EURUSD = "EURUSD"
    GBPUSD = "GBPUSD"
    NAS100 = "NAS100"
    US30 = "US30"
    BTCUSD = "BTCUSD"
    CUSTOM = "CUSTOM"


class Timeframe(str, Enum):
    M1 = "M1"
    M5 = "M5"
    M15 = "M15"
    M30 = "M30"
    H1 = "H1"
    H4 = "H4"
    D1 = "D1"


class Strategy(str, Enum):
    ICT = "ICT"
    SMART_MONEY_CONCEPTS = "Smart Money Concepts"
    PRICE_ACTION = "Price Action"
    SUPPLY_DEMAND = "Supply & Demand"
    TREND_FOLLOWING = "Trend Following"


class Decision(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NO_TRADE = "NO_TRADE"


class AnalysisRequest(BaseModel):
    asset: Asset
    custom_asset: str | None = Field(
        default=None, description="Required when asset == CUSTOM"
    )
    timeframe: Timeframe
    strategy: Strategy


class AnalysisResult(BaseModel):
    decision: Decision
    confidence: int = Field(ge=0, le=100)
    entry: float | None = None
    stop_loss: float | None = None
    take_profit_1: float | None = None
    take_profit_2: float | None = None
    take_profit_3: float | None = None
    risk_reward: float | None = None
    trend: str
    analysis: str
    risks: str


class JobStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisOut(BaseModel):
    id: str
    status: JobStatus
    asset: str
    timeframe: str
    strategy: str
    result: AnalysisResult | None = None
    error_message: str | None = None
    chart_image_url: str
    created_at: datetime
    is_favorite: bool = False

    model_config = {"from_attributes": True}
