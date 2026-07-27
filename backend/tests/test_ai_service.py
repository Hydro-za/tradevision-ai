"""
Tests for the OpenAI integration layer.

We can't reach api.openai.com from CI/this sandbox, so these tests verify
the two things that are actually ours to get wrong: the JSON schema we hand
to OpenAI is valid, and our parsing of a model response into AnalysisResult
works correctly (including the failure paths).
"""
import json
from unittest.mock import AsyncMock, patch

import jsonschema
import pytest

from app.schemas.analysis import Asset, AnalysisRequest, Strategy, Timeframe
from app.services.ai_service import AIAnalysisError, RESULT_JSON_SCHEMA, analyze_chart


def test_result_json_schema_is_valid_draft202012():
    """The schema we send to OpenAI must itself be syntactically valid."""
    jsonschema.Draft202012Validator.check_schema(RESULT_JSON_SCHEMA)


def test_result_json_schema_strict_mode_requirements():
    """OpenAI strict mode requires additionalProperties:false and every
    property present in `required` (nullable fields use a type union)."""
    assert RESULT_JSON_SCHEMA["additionalProperties"] is False
    assert set(RESULT_JSON_SCHEMA["required"]) == set(RESULT_JSON_SCHEMA["properties"].keys())


def _mock_openai_response(payload: dict):
    mock_message = type("M", (), {"content": json.dumps(payload)})()
    mock_choice = type("C", (), {"message": mock_message})()
    return type("R", (), {"choices": [mock_choice]})()


@pytest.mark.asyncio
async def test_analyze_chart_parses_valid_response():
    valid_payload = {
        "decision": "BUY",
        "confidence": 78,
        "entry": 2015.5,
        "stop_loss": 2008.0,
        "take_profit_1": 2025.0,
        "take_profit_2": 2035.0,
        "take_profit_3": None,
        "risk_reward": 2.1,
        "trend": "Bullish",
        "analysis": "Price swept liquidity below equal lows before reversing.",
        "risks": "News event risk around NFP release.",
    }
    request = AnalysisRequest(asset=Asset.XAUUSD, timeframe=Timeframe.H1, strategy=Strategy.ICT)

    with patch(
        "app.services.ai_service.client.chat.completions.create",
        new=AsyncMock(return_value=_mock_openai_response(valid_payload)),
    ):
        result = await analyze_chart(b"fake-image-bytes", request)

    assert result.decision == "BUY"
    assert result.confidence == 78
    assert result.entry == 2015.5
    assert result.take_profit_3 is None


@pytest.mark.asyncio
async def test_analyze_chart_rejects_malformed_response():
    bad_payload = {"decision": "MAYBE", "confidence": 999}  # invalid enum + out-of-range
    request = AnalysisRequest(asset=Asset.EURUSD, timeframe=Timeframe.M15, strategy=Strategy.PRICE_ACTION)

    with patch(
        "app.services.ai_service.client.chat.completions.create",
        new=AsyncMock(return_value=_mock_openai_response(bad_payload)),
    ):
        with pytest.raises(AIAnalysisError):
            await analyze_chart(b"fake-image-bytes", request)


@pytest.mark.asyncio
async def test_analyze_chart_handles_empty_response():
    empty_response = type(
        "R", (), {"choices": [type("C", (), {"message": type("M", (), {"content": None})()})()]}
    )()
    request = AnalysisRequest(asset=Asset.BTCUSD, timeframe=Timeframe.D1, strategy=Strategy.TREND_FOLLOWING)

    with patch(
        "app.services.ai_service.client.chat.completions.create",
        new=AsyncMock(return_value=empty_response),
    ):
        with pytest.raises(AIAnalysisError):
            await analyze_chart(b"fake-image-bytes", request)
