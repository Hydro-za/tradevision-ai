"""
End-to-end integration test across auth -> analysis -> history, run against
the real Postgres database configured via DATABASE_URL. The only mocked
boundary is the OpenAI call itself (ai_service.analyze_chart) — everything
else (DB writes, JWT auth, image validation/compression, file storage,
favorite/delete) is exercised for real.
"""
import io
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from PIL import Image

from app.main import app
from app.schemas.analysis import AnalysisResult

TEST_EMAIL = "integration_test_user@example.com"


@pytest_asyncio.fixture(autouse=True)
async def _cleanup():
    yield
    import asyncpg
    from app.config import settings

    dsn = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(dsn)
    await conn.execute("DELETE FROM users WHERE email = $1", TEST_EMAIL)
    await conn.close()


def _fake_chart_bytes() -> bytes:
    """A synthetic candlestick-chart-like image with enough texture to pass
    the blur/quality check — a flat color square would legitimately fail it."""
    import random

    from PIL import ImageDraw

    img = Image.new("RGB", (800, 500), color=(10, 10, 12))
    draw = ImageDraw.Draw(img)
    random.seed(7)
    x = 20
    for _ in range(50):
        o = random.randint(150, 350)
        c = o + random.randint(-40, 40)
        high = min(o, c) - random.randint(5, 30)
        low = max(o, c) + random.randint(5, 30)
        color = (22, 199, 132) if c < o else (234, 57, 67)
        draw.line([(x, high), (x, low)], fill=color, width=1)
        draw.rectangle([x - 3, min(o, c), x + 3, max(o, c)], fill=color)
        x += 14
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


FAKE_AI_RESULT = AnalysisResult(
    decision="BUY",
    confidence=82,
    entry=2015.0,
    stop_loss=2005.0,
    take_profit_1=2030.0,
    take_profit_2=None,
    take_profit_3=None,
    risk_reward=1.5,
    trend="Bullish",
    analysis="Test analysis text.",
    risks="Test risk warning.",
)


@pytest.mark.asyncio
async def test_analysis_job_failure_path():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Integration Test"},
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        from app.services.ai_service import AIAnalysisError

        with patch(
            "app.services.ai_service.analyze_chart",
            new=AsyncMock(side_effect=AIAnalysisError("Analysis service is temporarily unavailable.")),
        ):
            files = {"file": ("chart.png", _fake_chart_bytes(), "image/png")}
            data = {"asset": "EURUSD", "timeframe": "M15", "strategy": "Price Action"}
            resp = await client.post("/api/analysis/analyze", files=files, data=data, headers=headers)
            assert resp.status_code == 202
            analysis_id = resp.json()["id"]

            import asyncio

            body = None
            for _ in range(20):
                poll = await client.get(f"/api/analysis/{analysis_id}", headers=headers)
                body = poll.json()
                if body["status"] != "pending":
                    break
                await asyncio.sleep(0.1)

        assert body["status"] == "failed"
        assert body["error_message"] == "Analysis service is temporarily unavailable."
        assert body["result"] is None


@pytest.mark.asyncio
async def test_analyze_rate_limit_enforced_end_to_end():
    """Hit /analyze more than ANALYZE_RATE_LIMIT_PER_MINUTE times in a row
    (default 5) and confirm the extra request(s) get a 429, not a 5xx or a
    silent pass-through."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Rate Limit Test"},
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        from app.config import settings

        limit = settings.ANALYZE_RATE_LIMIT_PER_MINUTE

        with patch(
            "app.services.ai_service.analyze_chart", new=AsyncMock(return_value=FAKE_AI_RESULT)
        ):
            statuses = []
            for _ in range(limit + 2):
                files = {"file": ("chart.png", _fake_chart_bytes(), "image/png")}
                data = {"asset": "XAUUSD", "timeframe": "H1", "strategy": "ICT"}
                resp = await client.post(
                    "/api/analysis/analyze", files=files, data=data, headers=headers
                )
                statuses.append(resp.status_code)

        assert 429 in statuses, statuses
        # Everything before the limit was hit should have been accepted
        assert statuses[:limit] == [202] * limit


@pytest.mark.asyncio
async def test_full_flow_register_analyze_history():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Register
        email = TEST_EMAIL
        reg = await client.post(
            "/api/auth/register",
            json={"email": email, "password": "testpass123", "full_name": "Integration Test"},
        )
        assert reg.status_code == 201, reg.text
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Analyze (AI call mocked — no network access to OpenAI from here).
        # POST returns immediately with status=pending; poll until the
        # background job completes.
        with patch(
            "app.services.ai_service.analyze_chart", new=AsyncMock(return_value=FAKE_AI_RESULT)
        ):
            files = {"file": ("chart.png", _fake_chart_bytes(), "image/png")}
            data = {"asset": "XAUUSD", "timeframe": "H1", "strategy": "ICT"}
            resp = await client.post("/api/analysis/analyze", files=files, data=data, headers=headers)

            assert resp.status_code == 202, resp.text
            body = resp.json()
            assert body["status"] in ("pending", "completed")
            analysis_id = body["id"]

            import asyncio

            for _ in range(20):
                poll = await client.get(f"/api/analysis/{analysis_id}", headers=headers)
                assert poll.status_code == 200
                if poll.json()["status"] != "pending":
                    body = poll.json()
                    break
                await asyncio.sleep(0.1)

        assert body["status"] == "completed", body
        assert body["result"]["decision"] == "BUY"
        assert body["asset"] == "XAUUSD"
        analysis_id = body["id"]

        # History list includes it
        hist = await client.get("/api/history", headers=headers)
        assert hist.status_code == 200
        ids = [item["id"] for item in hist.json()["items"]]
        assert analysis_id in ids

        # Search filters correctly
        hist_search = await client.get("/api/history", params={"search": "XAUUSD"}, headers=headers)
        assert any(item["id"] == analysis_id for item in hist_search.json()["items"])

        hist_miss = await client.get("/api/history", params={"search": "NOMATCH"}, headers=headers)
        assert all(item["id"] != analysis_id for item in hist_miss.json()["items"])

        # Favorite toggle
        fav = await client.patch(f"/api/history/{analysis_id}/favorite", headers=headers)
        assert fav.status_code == 200
        assert fav.json()["is_favorite"] is True

        # Favorite-only filter includes it now
        hist_fav = await client.get("/api/history", params={"favorite_only": True}, headers=headers)
        assert any(item["id"] == analysis_id for item in hist_fav.json()["items"])

        # Delete
        deleted = await client.delete(f"/api/history/{analysis_id}", headers=headers)
        assert deleted.status_code == 204

        hist_after = await client.get("/api/history", headers=headers)
        assert all(item["id"] != analysis_id for item in hist_after.json()["items"])
