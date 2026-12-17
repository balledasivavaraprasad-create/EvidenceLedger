import asyncio
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Literal

import httpx

from app.core.config import Settings

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailDeliveryResult:
    """Outcome of sending a transactional auth email via SMTP."""

    sent: bool
    status: Literal["sent", "dev_fallback", "smtp_error"]
    note: str


def _send_smtp_blocking(
    *,
    settings: Settings,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    password = (settings.smtp_password or "").strip()
    username = (settings.smtp_username or settings.smtp_from_email).strip()

    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=12) as server:
            server.login(username, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=12) as server:
            server.ehlo()
            if settings.smtp_use_tls:
                server.starttls()
                server.ehlo()
            server.login(username, password)
            server.send_message(msg)


async def _send_resend_https(
    *,
    settings: Settings,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> EmailDeliveryResult:
    from_addr = (settings.resend_from_email or "onboarding@resend.dev").strip()
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": f"{settings.smtp_from_name} <{from_addr}>",
                    "to": [to_email],
                    "subject": subject,
                    "text": text_body,
                    "html": html_body,
                },
            )
            if resp.status_code >= 400:
                _LOGGER.warning(
                    "Resend API rejected email (status=%s, from=%s)",
                    resp.status_code,
                    from_addr,
                )
            resp.raise_for_status()
        return EmailDeliveryResult(
            sent=True,
            status="sent",
            note=f"Verification message sent via HTTPS (Resend) from {from_addr}.",
        )
    except Exception as exc:  # noqa: BLE001
        _LOGGER.warning("HTTPS email delivery failed (%s)", type(exc).__name__)
        return EmailDeliveryResult(
            sent=False,
            status="smtp_error",
            note="Email delivery failed via HTTPS provider.",
        )


async def send_transactional_email(
    *,
    settings: Settings,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str,
) -> EmailDeliveryResult:
    """Send transactional email via HTTPS (Resend) when configured, falling back to SMTP."""
    if settings.resend_api_key:
        resend_result = await _send_resend_https(
            settings=settings,
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        if resend_result.sent or not settings.smtp_password or not settings.smtp_host:
            return resend_result
    if not settings.smtp_password or not settings.smtp_host:
        return EmailDeliveryResult(
            sent=False,
            status="dev_fallback",
            note=(
                f"SMTP_PASSWORD is not configured for {settings.smtp_from_email}; "
                "using local development verification fallback."
            ),
        )

    try:
        await asyncio.to_thread(
            _send_smtp_blocking,
            settings=settings,
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        return EmailDeliveryResult(
            sent=True,
            status="sent",
            note=f"Verification message sent via {settings.smtp_from_email}.",
        )
    except Exception as exc:  # noqa: BLE001
        _LOGGER.warning("SMTP delivery failed (%s)", type(exc).__name__)
        return EmailDeliveryResult(
            sent=False,
            status="smtp_error",
            note=(
                f"Email delivery via {settings.smtp_from_email} encountered {type(exc).__name__}."
            ),
        )


def _render_email_card(
    *,
    eyebrow: str,
    heading: str,
    body: str,
    cta_url: str,
    cta_label: str,
    token: str,
) -> str:
    return (
        '<div style="font-family:Inter,Arial,sans-serif;max-width:560px;margin:0 auto;'
        'padding:24px;background:#080B12;color:#F4F2ED;border-radius:12px;">'
        '<p style="font-family:monospace;font-size:11px;letter-spacing:2px;'
        f'color:#60A5FA;text-transform:uppercase;">{eyebrow}</p>'
        f'<h2 style="margin:8px 0 12px;font-size:20px;">{heading}</h2>'
        f'<p style="font-size:14px;line-height:1.6;color:#C8D0DC;">{body}</p>'
        f'<p style="margin:24px 0;"><a href="{cta_url}" '
        'style="display:inline-block;padding:12px 22px;background:#2563EB;color:#FFFFFF;'
        f'text-decoration:none;border-radius:8px;font-weight:600;font-size:14px;">{cta_label}</a></p>'
        '<p style="font-size:12px;color:#9BA6B6;">Or copy this token if needed:<br>'
        f'<code style="color:#93C5FD;">{token}</code></p></div>'
    )


async def send_verification_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    token: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Send account email verification link and fallback code."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    verify_url = f"{base}/auth/verify-email?token={token}"
    subject = "Verify your EvidenceLedger researcher account"
    text_body = (
        f"Hello @{username},\n\n"
        "Complete your EvidenceLedger registration by verifying your email address:\n\n"
        f"{verify_url}\n\n"
        f"Or enter this verification token manually: {token}\n\n"
        "This link expires in 24 hours.\n"
    )
    html_body = _render_email_card(
        eyebrow="EvidenceLedger · Email Verification",
        heading=f"Verify your identity, @{username}",
        body="Click below to verify your email address and open your EvidenceLedger workspace.",
        cta_url=verify_url,
        cta_label="Verify Email Address",
        token=token,
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_welcome_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Send a welcome message once a researcher verifies their account or finishes onboarding."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    workspace_url = f"{base}/app"
    subject = "Welcome to EvidenceLedger"
    text_body = (
        f"Welcome to EvidenceLedger, @{username}.\n\n"
        "Your researcher workspace is ready. Ask an LLM inference efficiency question, "
        "inspect extracted PICO structure, trace claims back to source passages, "
        "and compare results under matched experimental conditions.\n\n"
        f"Open your workspace: {workspace_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="EvidenceLedger · Welcome",
        heading=f"Welcome to EvidenceLedger, @{username}",
        body=(
            "Your workspace is active. You can now run PICO-structured literature syntheses, "
            "trace every claim to its source passage, and compare results under matched hardware "
            "and serving conditions."
        ),
        cta_url=workspace_url,
        cta_label="Open Workspace",
        token=f"@{username}",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_recovery_email(
    *,
    settings: Settings,
    to_email: str,
    token: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Send password reset email via SMTP."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    reset_url = f"{base}/auth/reset-password?token={token}"
    subject = "Reset your EvidenceLedger password"
    text_body = (
        "A password recovery request was submitted for your EvidenceLedger account.\n\n"
        f"Reset link: {reset_url}\n\n"
        f"Single-use reset token: {token}\n\n"
        "This link expires in 1 hour. Ignore if you did not request this.\n"
    )
    html_body = _render_email_card(
        eyebrow="EvidenceLedger · Account Recovery",
        heading="Reset your password",
        body="Use the single-use recovery button below within 1 hour to choose a new password.",
        cta_url=reset_url,
        cta_label="Reset Password",
        token=token,
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_welcome_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Send a welcome message once a researcher verifies their account or finishes onboarding."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    workspace_url = f"{base}/app"
    subject = "Welcome to EvidenceLedger"
    text_body = (
        f"Welcome to EvidenceLedger, @{username}.\n\n"
        "Your researcher workspace is ready. Ask an LLM inference efficiency question, "
        "inspect extracted PICO structure, trace claims back to source passages, "
        "and compare results under matched experimental conditions.\n\n"
        f"Open your workspace: {workspace_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="EvidenceLedger · Welcome",
        heading=f"Welcome to EvidenceLedger, @{username}",
        body=(
            "Your workspace is active. You can now run PICO-structured literature syntheses, "
            "trace every claim to its source passage, and compare results under matched hardware "
            "and serving conditions."
        ),
        cta_url=workspace_url,
        cta_label="Open Workspace",
        token=f"@{username}",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )
