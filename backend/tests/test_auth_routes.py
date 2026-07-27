"""
Auth endpoint tests against the real Postgres database — covers the
security-critical edge cases (duplicate email, wrong password, reset token
reuse, missing auth on protected routes).
"""
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app

TEST_EMAIL = "auth_edge_case_test@example.com"


@pytest_asyncio.fixture(autouse=True)
async def _cleanup():
    yield
    import asyncpg
    from app.config import settings

    dsn = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(dsn)
    await conn.execute("DELETE FROM users WHERE email = $1", TEST_EMAIL)
    await conn.close()


@pytest.mark.asyncio
async def test_register_login_and_protected_route_flow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Register
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        assert reg.status_code == 201

        # Duplicate registration rejected
        dup = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        assert dup.status_code == 409

        # Wrong password rejected
        bad_login = await client.post(
            "/api/auth/login", json={"email": TEST_EMAIL, "password": "wrong-password"}
        )
        assert bad_login.status_code == 401

        # Correct login succeeds
        login = await client.post(
            "/api/auth/login", json={"email": TEST_EMAIL, "password": "testpass123"}
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        # Protected route without token rejected
        no_auth = await client.get("/api/history")
        assert no_auth.status_code == 403

        # Protected route with token succeeds
        with_auth = await client.get("/api/history", headers={"Authorization": f"Bearer {token}"})
        assert with_auth.status_code == 200


@pytest.mark.asyncio
async def test_forgot_password_reset_flow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "oldpass123", "full_name": "Edge Case Tester"},
        )

        forgot = await client.post("/api/auth/forgot-password", json={"email": TEST_EMAIL})
        assert forgot.status_code == 202
        reset_token = forgot.json()["dev_reset_token"]

        reset = await client.post(
            "/api/auth/reset-password", json={"token": reset_token, "new_password": "newpass456"}
        )
        assert reset.status_code == 200

        old_login = await client.post(
            "/api/auth/login", json={"email": TEST_EMAIL, "password": "oldpass123"}
        )
        assert old_login.status_code == 401

        new_login = await client.post(
            "/api/auth/login", json={"email": TEST_EMAIL, "password": "newpass456"}
        )
        assert new_login.status_code == 200

        # Reset token cannot be reused
        reuse = await client.post(
            "/api/auth/reset-password", json={"token": reset_token, "new_password": "anotherpass"}
        )
        assert reuse.status_code == 400


@pytest.mark.asyncio
async def test_refresh_token_flow():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        refresh_token = reg.json()["refresh_token"]

        refreshed = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
        assert refreshed.status_code == 200
        new_access = refreshed.json()["access_token"]
        new_refresh = refreshed.json()["refresh_token"]
        assert new_refresh != refresh_token  # rotated

        # New access token actually works
        me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"})
        assert me.status_code == 200
        assert me.json()["email"] == TEST_EMAIL


@pytest.mark.asyncio
async def test_refresh_rejects_access_token_used_as_refresh_token():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        access_token = reg.json()["access_token"]

        resp = await client.post("/api/auth/refresh", json={"refresh_token": access_token})
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_garbage_token():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/auth/refresh", json={"refresh_token": "not-a-real-token"})
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint_returns_current_user():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        token = reg.json()["access_token"]

        me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        body = me.json()
        assert body["email"] == TEST_EMAIL
        assert body["full_name"] == "Edge Case Tester"
        assert "id" in body and "created_at" in body


@pytest.mark.asyncio
async def test_me_endpoint_rejects_missing_auth():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/auth/me")
        assert resp.status_code == 403


@pytest.mark.asyncio
async def test_forgot_password_does_not_reveal_unknown_email():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/auth/forgot-password", json={"email": "definitely-not-registered@example.com"}
        )
        assert resp.status_code == 202
        assert "dev_reset_token" not in resp.json()


@pytest.mark.asyncio
async def test_malformed_uuid_in_path_returns_404_not_500():
    """Regression test: analysis_id/history_id path params are user-controlled
    (any authenticated user can send anything). A malformed UUID here used to
    raise an unhandled ValueError -> 500; it must return a clean 404 instead."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={"email": TEST_EMAIL, "password": "testpass123", "full_name": "Edge Case Tester"},
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        get_resp = await client.get("/api/analysis/not-a-valid-uuid", headers=headers)
        assert get_resp.status_code == 404

        delete_resp = await client.delete("/api/history/not-a-valid-uuid", headers=headers)
        assert delete_resp.status_code == 404

        favorite_resp = await client.patch("/api/history/not-a-valid-uuid/favorite", headers=headers)
        assert favorite_resp.status_code == 404


@pytest.mark.asyncio
async def test_malformed_sub_claim_returns_404_not_500():
    """Regression test: a validly-signed token with a non-UUID sub claim
    used to crash /me with an unhandled 500; must return a clean 404."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        import datetime

        import jwt as pyjwt

        from app.config import settings

        # This bypasses normal token creation to simulate the edge case —
        # in practice create_access_token always uses a real UUID subject.
        bad_token = pyjwt.encode(
            {
                "sub": "not-a-valid-uuid",
                "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5),
                "type": "access",
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

        resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad_token}"})
        assert resp.status_code == 404
