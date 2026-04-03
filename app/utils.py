from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.config import settings


def choose_message_by_time() -> tuple[str, str]:
    now_local = datetime.now(ZoneInfo(settings.app.timezone))
    if 10 <= now_local.hour < 23:
        return "day", settings.messages.day
    return "night", settings.messages.night


def calc_next_retry(
    gameboost_attempts: int,
    tg_attempts: int,
    retry_after: int = None,
) -> datetime:
    if retry_after is not None:
        delay = retry_after
    else:
        attempts = max(gameboost_attempts, tg_attempts, 1)
        delay = min(
            settings.delivery.default_retry_delay_seconds * (2 ** (attempts - 1)),
            settings.delivery.max_retry_delay_seconds,
        )

    return datetime.now(timezone.utc) + timedelta(seconds=delay)

def to_html(text):
    return text.replace("<", "&#60;").replace(">", "&#62;")
