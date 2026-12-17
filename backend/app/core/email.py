import asyncio
import html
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
    msg["Reply-To"] = settings.smtp_from_email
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
                    "reply_to": settings.smtp_from_email,
                    "subject": subject,
                    "text": text_body,
                    "html": html_body,
                },
            )
            if getattr(resp, "status_code", 200) >= 400:
                _LOGGER.warning(
                    "Resend API rejected email (status=%s, from=%s)",
                    getattr(resp, "status_code", "unknown"),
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
    """Send transactional email via verified domain (Resend) or Gmail SMTP, with fallback."""
    has_custom_resend_domain = bool(
        settings.resend_api_key
        and settings.resend_from_email
        and not settings.resend_from_email.strip().lower().endswith("@resend.dev")
    )
    has_smtp = bool(settings.smtp_password and settings.smtp_host)

    # Prefer verified custom Resend domain, else Gmail SMTP when configured (avoids sandbox spam),
    # else Resend sandbox (`onboarding@resend.dev`).
    if settings.resend_api_key and (has_custom_resend_domain or not has_smtp):
        resend_result = await _send_resend_https(
            settings=settings,
            to_email=to_email,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        if resend_result.sent or not has_smtp:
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
    token: str | None = None,
    details: list[tuple[str, str]] | None = None,
    footnote: str | None = None,
) -> str:
    detail_rows = ""
    if details:
        rows_html = "".join(
            '<tr>'
            '<td style="padding:10px 14px;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,Arial,sans-serif;'
            'font-size:13px;font-weight:500;color:#64748B;border-bottom:1px solid #E2E8F0;'
            f'width:36%;vertical-align:top;">{html.escape(label)}</td>'
            '<td style="padding:10px 14px;font-family:\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace;'
            'font-size:13px;color:#0F172A;border-bottom:1px solid #E2E8F0;'
            f'word-break:break-word;vertical-align:top;">{html.escape(value)}</td>'
            '</tr>'
            for label, value in details
        )
        detail_rows = (
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
            'style="margin:22px 0;background-color:#F8FAFC;border:1px solid #E2E8F0;'
            'border-radius:10px;border-collapse:collapse;">'
            f"{rows_html}"
            "</table>"
        )

    token_block = ""
    if token:
        token_block = (
            '<div style="margin:20px 0 0;padding:14px 16px;background-color:#F8FAFC;'
            'border:1px solid #E2E8F0;border-radius:10px;">'
            '<p style="margin:0 0 6px;font-size:11px;font-weight:600;letter-spacing:0.08em;'
            'text-transform:uppercase;color:#64748B;">Or paste this code</p>'
            '<p style="margin:0;font-family:\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace;'
            f'font-size:13px;line-height:1.5;color:#0F172A;word-break:break-all;">{html.escape(token)}</p>'
            "</div>"
        )

    safe_url = html.escape(cta_url, quote=True)
    footer_note = html.escape(
        footnote
        or "EvidenceLedger · Verifiable Scientific Research Platform"
    )

    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1.0"></head>'
        '<body style="margin:0;padding:0;background-color:#F4F2ED;'
        'font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,Helvetica,Arial,sans-serif;'
        '-webkit-font-smoothing:antialiased;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="background-color:#F4F2ED;padding:36px 16px;">'
        '<tr><td align="center">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="max-width:580px;background-color:#FFFFFF;border:1px solid #E2E0D8;'
        'border-top:4px solid #1D4ED8;border-radius:12px;overflow:hidden;'
        'box-shadow:0 4px 20px rgba(15,23,42,0.06);">'
        '<tr><td style="padding:22px 28px;border-bottom:1px solid #F1F5F9;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr>'
        '<td style="vertical-align:middle;">'
        '<span style="display:inline-block;padding:5px 9px;border-radius:6px;'
        'background-color:#0F172A;color:#FFFFFF;font-family:\'SFMono-Regular\',Consolas,monospace;'
        'font-size:11px;font-weight:700;letter-spacing:0.06em;">EL</span>'
        '<span style="margin-left:10px;font-size:15px;font-weight:700;'
        'color:#0F172A;letter-spacing:-0.02em;">EvidenceLedger</span>'
        "</td>"
        '<td style="text-align:right;vertical-align:middle;">'
        '<span style="display:inline-block;padding:4px 10px;border-radius:999px;'
        'background-color:#EFF6FF;border:1px solid #BFDBFE;font-size:11px;font-weight:600;'
        f'letter-spacing:0.04em;text-transform:uppercase;color:#1D4ED8;">{html.escape(eyebrow)}</span>'
        "</td></tr></table></td></tr>"
        '<tr><td style="padding:30px 28px 26px;">'
        f'<h1 style="margin:0 0 12px;font-size:24px;line-height:1.25;'
        f'font-weight:700;color:#0F172A;letter-spacing:-0.025em;">{html.escape(heading)}</h1>'
        f'<p style="margin:0;font-size:15px;line-height:1.65;color:#334155;">{html.escape(body)}</p>'
        f"{detail_rows}"
        '<table role="presentation" cellspacing="0" cellpadding="0" style="margin:24px 0 14px;"><tr>'
        '<td style="border-radius:8px;background-color:#1D4ED8;">'
        f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer" '
        'style="display:inline-block;padding:13px 26px;font-size:15px;font-weight:600;'
        f'color:#FFFFFF;text-decoration:none;border-radius:8px;">{html.escape(cta_label)}</a>'
        "</td></tr></table>"
        '<p style="margin:0;font-size:12px;line-height:1.5;color:#64748B;word-break:break-all;">'
        f'Direct link: <a href="{safe_url}" target="_blank" rel="noopener noreferrer" '
        f'style="color:#1D4ED8;text-decoration:underline;">{safe_url}</a></p>'
        f"{token_block}"
        "</td></tr>"
        '<tr><td style="padding:16px 28px;background-color:#F8FAFC;border-top:1px solid #F1F5F9;">'
        f'<p style="margin:0;font-size:12px;line-height:1.5;color:#64748B;">{footer_note}</p>'
        "</td></tr></table>"
        "</td></tr></table></body></html>"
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
        eyebrow="Welcome",
        heading=f"Welcome to EvidenceLedger, @{username}",
        body=(
            "Your workspace is ready. Ask an LLM inference efficiency question, inspect the "
            "extracted PICO structure, trace every claim back to its source passage, and compare "
            "results under matched hardware and serving conditions."
        ),
        cta_url=workspace_url,
        cta_label="Open Workspace",
        details=[
            ("Researcher Handle", f"@{username}"),
            ("Capabilities", "PICO Synthesis · Source Tracing · Condition Comparison"),
        ],
        footnote="You are receiving this welcome note because your EvidenceLedger account was just activated.",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_signin_alert_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    device_label: str,
    ip_address: str,
    signed_in_at: str,
    method: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Notify researcher of a new sign-in with device, IP, method, and timestamp."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    security_url = f"{base}/app/security"
    subject = "New sign-in detected on EvidenceLedger"
    text_body = (
        f"Hello @{username},\n\n"
        "A new sign-in to your EvidenceLedger account was detected:\n\n"
        f"- Method: {method}\n"
        f"- Device: {device_label}\n"
        f"- IP Address: {ip_address}\n"
        f"- Time: {signed_in_at}\n\n"
        f"If this was you, no action is needed. Otherwise, review your security settings: {security_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="Security Alert",
        heading="New sign-in detected",
        body=(
            f"A sign-in to @{username} just completed. If this was you, no action is needed. "
            "If you do not recognize this activity, change your password and review active sessions."
        ),
        cta_url=security_url,
        cta_label="Review Security & Sessions",
        details=[
            ("Account", f"@{username}"),
            ("Method", method),
            ("Device", device_label),
            ("IP Address", ip_address),
            ("Time", signed_in_at),
        ],
        footnote="Security notification from EvidenceLedger. Enable 2FA in Security Settings for stronger protection.",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_password_updated_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    device_label: str,
    ip_address: str,
    updated_at: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Notify researcher that their password was changed or reset."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    recover_url = f"{base}/auth/recover-account"
    subject = "Your EvidenceLedger password was updated"
    text_body = (
        f"Hello @{username},\n\n"
        "Your EvidenceLedger account password was just updated, and all active sessions were signed out.\n\n"
        f"- Device: {device_label}\n"
        f"- IP Address: {ip_address}\n"
        f"- Time: {updated_at}\n\n"
        f"If you did not make this change, start account recovery immediately: {recover_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="Password Updated",
        heading="Your password was updated",
        body=(
            f"The password for @{username} has been changed and all previous sessions were signed out. "
            "If you made this change, no further action is needed."
        ),
        cta_url=recover_url,
        cta_label="If This Wasn't You, Recover Account",
        details=[
            ("Account", f"@{username}"),
            ("Device", device_label),
            ("IP Address", ip_address),
            ("Time", updated_at),
        ],
        footnote="Security confirmation from EvidenceLedger. All prior refresh tokens have been revoked.",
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
        eyebrow="Welcome",
        heading=f"Welcome to EvidenceLedger, @{username}",
        body=(
            "Your workspace is ready. Ask an LLM inference efficiency question, inspect the "
            "extracted PICO structure, trace every claim back to its source passage, and compare "
            "results under matched hardware and serving conditions."
        ),
        cta_url=workspace_url,
        cta_label="Open Workspace",
        details=[
            ("Researcher Handle", f"@{username}"),
            ("Capabilities", "PICO Synthesis · Source Tracing · Condition Comparison"),
        ],
        footnote="You are receiving this welcome note because your EvidenceLedger account was just activated.",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_signin_alert_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    device_label: str,
    ip_address: str,
    signed_in_at: str,
    method: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Notify researcher of a new sign-in with device, IP, method, and timestamp."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    security_url = f"{base}/app/security"
    subject = "New sign-in detected on EvidenceLedger"
    text_body = (
        f"Hello @{username},\n\n"
        "A new sign-in to your EvidenceLedger account was detected:\n\n"
        f"- Method: {method}\n"
        f"- Device: {device_label}\n"
        f"- IP Address: {ip_address}\n"
        f"- Time: {signed_in_at}\n\n"
        f"If this was you, no action is needed. Otherwise, review your security settings: {security_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="Security Alert",
        heading="New sign-in detected",
        body=(
            f"A sign-in to @{username} just completed. If this was you, no action is needed. "
            "If you do not recognize this activity, change your password and review active sessions."
        ),
        cta_url=security_url,
        cta_label="Review Security & Sessions",
        details=[
            ("Account", f"@{username}"),
            ("Method", method),
            ("Device", device_label),
            ("IP Address", ip_address),
            ("Time", signed_in_at),
        ],
        footnote="Security notification from EvidenceLedger. Enable 2FA in Security Settings for stronger protection.",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )


async def send_password_updated_email(
    *,
    settings: Settings,
    to_email: str,
    username: str,
    device_label: str,
    ip_address: str,
    updated_at: str,
    frontend_base: str | None = None,
) -> EmailDeliveryResult:
    """Notify researcher that their password was changed or reset."""
    base = (frontend_base or settings.frontend_base_url).rstrip("/")
    recover_url = f"{base}/auth/recover-account"
    subject = "Your EvidenceLedger password was updated"
    text_body = (
        f"Hello @{username},\n\n"
        "Your EvidenceLedger account password was just updated, and all active sessions were signed out.\n\n"
        f"- Device: {device_label}\n"
        f"- IP Address: {ip_address}\n"
        f"- Time: {updated_at}\n\n"
        f"If you did not make this change, start account recovery immediately: {recover_url}\n"
    )
    html_body = _render_email_card(
        eyebrow="Password Updated",
        heading="Your password was updated",
        body=(
            f"The password for @{username} has been changed and all previous sessions were signed out. "
            "If you made this change, no further action is needed."
        ),
        cta_url=recover_url,
        cta_label="If This Wasn't You, Recover Account",
        details=[
            ("Account", f"@{username}"),
            ("Device", device_label),
            ("IP Address", ip_address),
            ("Time", updated_at),
        ],
        footnote="Security confirmation from EvidenceLedger. All prior refresh tokens have been revoked.",
    )
    return await send_transactional_email(
        settings=settings,
        to_email=to_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )
