import secrets
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import Settings
from app.core.email import send_recovery_email


@pytest.mark.asyncio
async def test_email_sender_reports_dev_fallback_without_smtp_password() -> None:
    settings = Settings(
        _env_file=None,
        app_env="development",
        jwt_secret_key=secrets.token_hex(24),
        smtp_password=None,
    )
    res = await send_recovery_email(
        settings=settings,
        to_email="researcher@example.org",
        code="012345",
    )
    assert res.sent is False
    assert res.status == "dev_fallback"
    assert settings.smtp_from_email in res.note


@pytest.mark.asyncio
async def test_email_sender_uses_configured_gmail_smtp_starttls() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        cookie_secure=True,
        jwt_secret_key=secrets.token_hex(24),
        smtp_password=secrets.token_urlsafe(12),
        smtp_from_email="balledasivavaraprasad@gmail.com",
        smtp_username="balledasivavaraprasad@gmail.com",
    )
    smtp_instance = MagicMock()
    smtp_cm = MagicMock()
    smtp_cm.__enter__.return_value = smtp_instance

    with patch("app.core.email.smtplib.SMTP", return_value=smtp_cm) as smtp_cls:
        res = await send_recovery_email(
            settings=settings,
            to_email="researcher@example.org",
            code="012345",
        )

    assert res.sent is True
    assert res.status == "sent"
    smtp_cls.assert_called_once_with("smtp.gmail.com", 587, timeout=12)
    smtp_instance.starttls.assert_called_once()
    smtp_instance.login.assert_called_once()
    smtp_instance.send_message.assert_called_once()
    sent_msg = smtp_instance.send_message.call_args[0][0]
    assert "balledasivavaraprasad@gmail.com" in sent_msg["From"]
    assert sent_msg["To"] == "researcher@example.org"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [201, 403])
async def test_brevo_reset_email(status: int) -> None:
    settings = Settings(
        _env_file=None, brevo_api_key=secrets.token_hex(16), brevo_from_email="sender@example.org"
    )
    with patch("httpx.AsyncClient.post") as post:
        post.return_value = httpx.Response(
            status,
            json={"messageId": "id"},
            request=httpx.Request("POST", "https://api.brevo.com/v3/smtp/email"),
        )
        result = await send_recovery_email(
            settings=settings, to_email="ada@example.org", code="012345"
        )
        assert result.sent == (status == 201)
        assert post.await_args is not None
        body = post.await_args.kwargs["json"]
        assert "012345" in body["textContent"] and "012345" in body["htmlContent"]
        assert "token=" not in str(body)
