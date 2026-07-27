"""
Tests for the Resend email integration.

This sandbox has no network access to Resend's API, so the real HTTP call
is mocked. What's verified: the reset link is built correctly from
FRONTEND_URL, the unconfigured path returns False without raising, and a
failed send is caught rather than propagating and breaking the
forgot-password request.
"""
from unittest.mock import patch

from app.services.email_service import _build_reset_email, send_password_reset_email


def test_build_reset_email_includes_correct_reset_link():
    email = _build_reset_email("user@example.com", "abc123token")
    assert "user@example.com" in email["to"]
    assert "abc123token" in email["html"]
    assert "/reset-password?token=abc123token" in email["html"]


def test_send_returns_false_when_resend_not_configured():
    with patch("app.services.email_service.settings.RESEND_API_KEY", ""):
        result = send_password_reset_email("user@example.com", "token123")
    assert result is False


def test_send_returns_true_on_successful_send():
    with patch("app.services.email_service.settings.RESEND_API_KEY", "re_fake_key"):
        with patch("app.services.email_service.resend.Emails.send") as mock_send:
            mock_send.return_value = {"id": "fake-email-id"}
            result = send_password_reset_email("user@example.com", "token123")
    assert result is True
    mock_send.assert_called_once()


def test_send_returns_false_and_does_not_raise_on_api_failure():
    with patch("app.services.email_service.settings.RESEND_API_KEY", "re_fake_key"):
        with patch("app.services.email_service.resend.Emails.send") as mock_send:
            mock_send.side_effect = Exception("Resend API error")
            result = send_password_reset_email("user@example.com", "token123")
    assert result is False  # should not raise
