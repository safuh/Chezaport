"""Scheduled Telegram digest publisher for the ChezaPort sync worker."""
from __future__ import annotations

import html
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from chezaport.core.config import get_settings

logger = logging.getLogger(__name__)
_NAIROBI = ZoneInfo("Africa/Nairobi")
_last_published_slot: str | None = None


def _slot(now: datetime) -> str | None:
    if now.hour == 8 and now.minute < 12:
        return f"{now.date().isoformat()}-morning"
    if now.hour == 16 and now.minute < 12:
        return f"{now.date().isoformat()}-afternoon"
    return None


def _format_fixture(item: dict[str, object]) -> str:
    kickoff = str(item.get("kickoff_at") or "")
    try:
        local_time = datetime.fromisoformat(kickoff.replace("Z", "+00:00"))
        when = local_time.astimezone(_NAIROBI).strftime("%a %d %b, %H:%M EAT")
    except ValueError:
        when = "Time TBC"
    home = html.escape(str(item.get("home_team_name") or "Home team"))
    away = html.escape(str(item.get("away_team_name") or "Away team"))
    return f"• <b>{home} vs {away}</b> — {when}"


async def publish_digest_if_due(client: httpx.AsyncClient) -> bool:
    """Publish one live fixture digest in each Nairobi morning/afternoon window."""
    global _last_published_slot
    settings = get_settings()
    token = settings.telegram_bot_token
    if not token:
        return False

    now = datetime.now(_NAIROBI)
    slot = _slot(now)
    if not slot or slot == _last_published_slot:
        return False

    base_url = settings.public_site_url.rstrip("/")
    try:
        response = await client.get(
            f"{base_url}/api/v1/fixtures",
            params={"upcoming_only": "true", "limit": 6},
            timeout=httpx.Timeout(12.0),
        )
        response.raise_for_status()
        payload = response.json()
        fixtures = payload.get("items", []) if isinstance(payload, dict) else []
        lines = [
            _format_fixture(item)
            for item in fixtures[:6]
            if isinstance(item, dict)
        ]
        if lines:
            intro = "Upcoming fixtures from our live football data:"
            body = "\n".join(lines)
        else:
            intro = (
                "We are refreshing our football data. Check the live dashboard "
                "for the latest verified fixtures and results."
            )
            body = ""

        message = (
            "⚽ <b>CHEZAPORT MATCH DESK</b>\n\n"
            f"{intro}\n{body}\n\n"
            f"📊 <a href=\"{html.escape(base_url, quote=True)}\">Explore ChezaPort</a>\n"
            "📣 <a href=\"https://t.me/ChezaPortMatchDesk\">Follow the Match Desk</a>\n\n"
            "<i>Statistical forecasts are estimates, not guarantees or betting advice.</i>"
        )
        sent = await client.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": settings.telegram_channel_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": False,
            },
            timeout=httpx.Timeout(15.0),
        )
        sent.raise_for_status()
        if not sent.json().get("ok"):
            raise RuntimeError("Telegram API rejected the scheduled message")
        _last_published_slot = slot
        logger.info("Telegram fixture digest published for slot %s", slot)
        return True
    except Exception as exc:
        logger.warning("Telegram digest publish failed (%s)", type(exc).__name__)
        return False
