"""
OpenAI chart analysis service (Milestone 6).

Uses OpenAI's Structured Outputs (response_format=json_schema, strict=True)
so the model is constrained to return JSON matching AnalysisResult exactly —
no manual regex/markdown-fence stripping, no silently-malformed fields.

NOTE ON TESTING: this sandbox has no network access to api.openai.com, so
this code has NOT been exercised against the real API. What IS verified
(see tests/test_ai_service.py): the JSON schema built from AnalysisResult
is valid, and the response-parsing path correctly turns a model response
into a validated AnalysisResult (via a mocked client). Verify the real
call once OPENAI_API_KEY is live in your environment.
"""
import base64
import logging

from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError
from pydantic import ValidationError

from app.config import settings
from app.schemas.analysis import AnalysisRequest, AnalysisResult

logger = logging.getLogger("tradevision.ai")

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

SYSTEM_PROMPT = """You are a professional trading chart analyst. You are given \
a chart screenshot, an asset, a timeframe, and a strategy to apply \
(ICT / Smart Money Concepts / Price Action / Supply & Demand / Trend Following).

Analyze: trend, market structure, BOS, CHOCH, liquidity sweeps, equal highs/lows, \
fair value gaps, order blocks, breaker blocks, mitigation blocks, premium/discount, \
support/resistance, supply/demand, candlestick confirmation, momentum, and risk.

If no valid setup exists, decision must be "NO_TRADE" — never force a trade. \
If the screenshot quality is too poor to analyze confidently, set decision to \
"NO_TRADE" and explain why in `analysis`. Prices (entry/stop_loss/take_profit_*) \
must be null when decision is "NO_TRADE"."""

# Structured Outputs requires additionalProperties:false and every property
# listed in "required" (nullable fields use a ["type","null"] union instead
# of being omitted from "required").
RESULT_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["BUY", "SELL", "NO_TRADE"]},
        "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
        "entry": {"type": ["number", "null"]},
        "stop_loss": {"type": ["number", "null"]},
        "take_profit_1": {"type": ["number", "null"]},
        "take_profit_2": {"type": ["number", "null"]},
        "take_profit_3": {"type": ["number", "null"]},
        "risk_reward": {"type": ["number", "null"]},
        "trend": {"type": "string"},
        "analysis": {"type": "string"},
        "risks": {"type": "string"},
    },
    "required": [
        "decision", "confidence", "entry", "stop_loss", "take_profit_1",
        "take_profit_2", "take_profit_3", "risk_reward", "trend", "analysis", "risks",
    ],
    "additionalProperties": False,
}


class AIAnalysisError(Exception):
    """Raised when the OpenAI call fails or returns an unusable response."""


def _build_user_prompt(request: AnalysisRequest) -> str:
    asset_label = request.custom_asset if request.asset.value == "CUSTOM" else request.asset.value
    return (
        f"Asset: {asset_label}\n"
        f"Timeframe: {request.timeframe.value}\n"
        f"Strategy: {request.strategy.value}\n\n"
        "Analyze the attached chart screenshot accordingly."
    )


async def analyze_chart(image_bytes: bytes, request: AnalysisRequest) -> AnalysisResult:
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    try:
        response = await client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": _build_user_prompt(request)},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"},
                        },
                    ],
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "chart_analysis_result",
                    "schema": RESULT_JSON_SCHEMA,
                    "strict": True,
                },
            },
            max_tokens=1500,
            timeout=45,
        )
    except RateLimitError as exc:
        logger.warning("OpenAI rate limit hit: %s", exc)
        raise AIAnalysisError("Analysis service is busy. Please try again shortly.") from exc
    except APITimeoutError as exc:
        logger.warning("OpenAI request timed out: %s", exc)
        raise AIAnalysisError("Analysis timed out. Please try again.") from exc
    except APIError as exc:
        logger.error("OpenAI API error: %s", exc)
        raise AIAnalysisError("Analysis service is temporarily unavailable.") from exc

    raw_content = response.choices[0].message.content
    if not raw_content:
        raise AIAnalysisError("Analysis service returned an empty response.")

    try:
        return AnalysisResult.model_validate_json(raw_content)
    except ValidationError as exc:
        logger.error("Model response failed schema validation: %s", exc)
        raise AIAnalysisError("Analysis service returned an unexpected response.") from exc
