import hashlib
import hmac

from app.config import settings


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    if not settings.gameboost_webhook_secret:
        return True

    if not signature:
        return False

    expected_signature = hmac.new(
        settings.gameboost_webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(signature, expected_signature)