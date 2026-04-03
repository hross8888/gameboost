from datetime import datetime, timedelta, timezone

from tortoise.exceptions import IntegrityError
from tortoise.expressions import Q

from app.config import settings
from app.db.models import OrderNotification


class OrderRepository:
    @staticmethod
    async def clear_db() -> None:
        await OrderNotification.all().delete()

    @staticmethod
    async def create_if_not_exists(
        *,
        order_id: int,
        buyer_id: int,
        buyer_username: str | None,
        selected_message_type: str,
        selected_message_text: str,
        raw_payload: dict,
    ) -> bool:
        now = datetime.now(timezone.utc)

        try:
            await OrderNotification.create(
                order_id=order_id,
                buyer_id=buyer_id,
                buyer_username=buyer_username,
                selected_message_type=selected_message_type,
                selected_message_text=selected_message_text,
                raw_payload=raw_payload,
                next_retry_at=now,
                retry_until=now + timedelta(seconds=settings.delivery.retry_window_seconds),
            )
            return True
        except IntegrityError:
            return False

    @staticmethod
    async def get_pending_for_processing() -> list[OrderNotification]:
        now = datetime.now(timezone.utc)

        return await OrderNotification.filter(
            retry_until__gte=now,
        ).filter(
            Q(next_retry_at__isnull=True) | Q(next_retry_at__lte=now),
        ).filter(
            Q(is_sent_to_gameboost=False) | Q(is_sent_to_tg=False),
        ).limit(settings.delivery.process_batch_limit)

    @staticmethod
    async def save(order: OrderNotification) -> None:
        await order.save()

    @staticmethod
    async def mark_gameboost_sent(
        order: OrderNotification,
        *,
        sent_at: datetime,
    ) -> None:
        order.is_sent_to_gameboost = True
        order.sent_to_gameboost_at = sent_at
        order.gameboost_last_error = None
        await order.save()

    @staticmethod
    async def mark_gameboost_failed(
        order: OrderNotification,
        *,
        error_text: str,
        next_retry_at: datetime | None,
    ) -> None:
        order.gameboost_last_error = error_text
        order.next_retry_at = next_retry_at
        await order.save()

    @staticmethod
    async def mark_telegram_sent(
        order: OrderNotification,
        *,
        sent_at: datetime,
    ) -> None:
        order.is_sent_to_tg = True
        order.sent_to_tg_at = sent_at
        order.tg_last_error = None
        await order.save()

    @staticmethod
    async def mark_telegram_failed(
        order: OrderNotification,
        *,
        error_text: str,
        next_retry_at: datetime | None,
    ) -> None:
        order.tg_last_error = error_text
        order.next_retry_at = next_retry_at
        await order.save()

    @staticmethod
    async def finalize_delivery_state(
        order: OrderNotification,
        *,
        next_retry_at: datetime | None,
    ) -> None:
        order.next_retry_at = next_retry_at
        await order.save()