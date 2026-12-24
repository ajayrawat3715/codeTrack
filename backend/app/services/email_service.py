"""Transactional email delivery via Resend API or SMTP (with dry-run fallback)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
import logging
import smtplib

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

RESEND_EMAILS_URL = "https://api.resend.com/emails"


def is_email_configured() -> bool:
    """Return True when either Resend API or SMTP credentials are configured."""
    settings = get_settings()
    return bool((settings.RESEND_API_KEY or "").strip() or (settings.SMTP_HOST or "").strip())


def supports_provider_scheduling() -> bool:
    """Return True when the active email provider supports delayed `scheduled_at` sends."""
    settings = get_settings()
    return bool((settings.RESEND_API_KEY or "").strip())


def _resolved_from_address() -> str:
    settings = get_settings()
    if settings.EMAIL_FROM and settings.EMAIL_FROM.strip():
        return settings.EMAIL_FROM.strip()
    if settings.SMTP_FROM and settings.SMTP_FROM.strip() != "noreply@codetrack.local":
        return settings.SMTP_FROM.strip()
    if settings.RESEND_API_KEY and not (settings.SMTP_HOST or "").strip():
        return "CodeTrack <onboarding@resend.dev>"
    return settings.SMTP_FROM


def _send_smtp_sync(
    to_email: str,
    from_email: str,
    subject: str,
    text_body: str,
    html_body: str | None,
) -> None:
    settings = get_settings()
    assert settings.SMTP_HOST
    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(text_body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=12) as smtp:
        smtp.starttls()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(msg)


async def send_email(
    to_email: str,
    subject: str,
    text_body: str,
    *,
    html_body: str | None = None,
    scheduled_at: datetime | None = None,
) -> tuple[bool, str | None, str | None]:
    """Send (or schedule via Resend) an email.

    Returns ``(ok, provider_message_id, error_message)``.
    """
    settings = get_settings()
    from_email = _resolved_from_address()
    now = datetime.now(tz=UTC)

    resend_key = (settings.RESEND_API_KEY or "").strip()
    if resend_key:
        payload: dict[str, object] = {
            "from": from_email,
            "to": [to_email],
            "subject": subject,
            "text": text_body,
        }
        if html_body:
            payload["html"] = html_body
        if scheduled_at is not None:
            sched_utc = (
                scheduled_at.astimezone(UTC)
                if scheduled_at.tzinfo is not None
                else scheduled_at.replace(tzinfo=UTC)
            )
            if now + timedelta(seconds=60) <= sched_utc <= now + timedelta(days=30):
                payload["scheduled_at"] = sched_utc.isoformat()

        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    RESEND_EMAILS_URL,
                    headers={
                        "Authorization": f"Bearer {resend_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
            if 200 <= resp.status_code < 300:
                msg_id = (resp.json() or {}).get("id")
                return True, str(msg_id) if msg_id else None, None
            return False, None, f"Resend HTTP {resp.status_code}: {resp.text[:240]}"
        except Exception as exc:  # noqa: BLE001
            return False, None, f"Resend request failed: {exc}"

    if (settings.SMTP_HOST or "").strip():
        try:
            await asyncio.to_thread(
                _send_smtp_sync,
                to_email,
                from_email,
                subject,
                text_body,
                html_body,
            )
            return True, None, None
        except Exception as exc:  # noqa: BLE001
            return False, None, f"SMTP send failed: {exc}"

    logger.info("[Dry-run email] to=%s subject=%s", to_email, subject)
    return False, None, "Email delivery is not configured on the server (set RESEND_API_KEY or SMTP_HOST)."


async def cancel_scheduled_email(provider_email_id: str | None) -> None:
    """Best-effort cancellation of a previously scheduled Resend email."""
    if not provider_email_id:
        return
    resend_key = (get_settings().RESEND_API_KEY or "").strip()
    if not resend_key:
        return
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            await client.post(
                f"{RESEND_EMAILS_URL}/{provider_email_id}/cancel",
                headers={"Authorization": f"Bearer {resend_key}"},
            )
    except Exception:  # noqa: BLE001
        logger.debug("Ignoring Resend cancel failure for %s", provider_email_id)
