from datetime import timezone, datetime

from loguru import logger

from app.config import settings
from app.db.order_repository import OrderRepository
from app.clients.gameboost_client import GameBoostClient, GameBoostAPIError
from app.clients.telegram_sender_client import TelegramSenderClient
from app.utils import choose_message_by_time, calc_next_retry


async def create_order_if_not_exists(
    *,
    repository: OrderRepository,
    payload: dict,
    order_id: int,
    buyer_id: int,
    buyer_username: str | None = None,
) -> bool:
    message_type, message_text = choose_message_by_time()

    return await repository.create_if_not_exists(
        order_id=order_id,
        buyer_id=buyer_id,
        buyer_username=buyer_username,
        selected_message_type=message_type,
        selected_message_text=message_text,
        raw_payload=payload,
    )


async def try_deliver_order(
    *,
    repository: OrderRepository,
    order,
    gameboost_client: GameBoostClient,
    telegram_sender: TelegramSenderClient,
) -> None:
    now = datetime.now(timezone.utc)

    if order.retry_until and now > order.retry_until:
        logger.warning(
            "Retry window expired for order_id={} buyer_id={}",
            order.order_id,
            order.buyer_id,
        )
        return

    if not order.is_sent_to_gameboost:
        try:
            order.gameboost_attempts += 1
            await repository.save(order)

            await gameboost_client.send_order_message(
                order_id=order.order_id,
                message=order.selected_message_text,
            )

            logger.info(
                "GameBoost message sent. order_id={} buyer_id={} message={}",
                order.order_id,
                order.buyer_id,
                order.selected_message_text,
            )

            await repository.mark_gameboost_sent(order, sent_at=now)

            order.is_sent_to_gameboost = True
            order.gameboost_sent_at = now
            order.gameboost_error_text = None

        except GameBoostAPIError as exc:
            logger.exception(
                "GameBoost send failed. order_id={} buyer_id={} status={} message={} request_id={}",
                order.order_id,
                order.buyer_id,
                exc.status_code,
                exc.message,
                exc.request_id,
            )

            next_retry_at = calc_next_retry(
                gameboost_attempts=order.gameboost_attempts,
                tg_attempts=order.tg_attempts,
                retry_after=exc.retry_after,
            )

            await repository.mark_gameboost_failed(
                order,
                error_text=f"status={exc.status_code}; message={exc.message}; request_id={exc.request_id}",
                next_retry_at=next_retry_at,
            )

            order.is_sent_to_gameboost = False
            order.next_retry_at = next_retry_at
            order.gameboost_error_text = (
                f"status={exc.status_code}; message={exc.message}; request_id={exc.request_id}"
            )

        except Exception as exc:
            logger.exception(
                "Unexpected GameBoost send error. order_id={} buyer_id={}",
                order.order_id,
                order.buyer_id,
            )

            next_retry_at = calc_next_retry(
                gameboost_attempts=order.gameboost_attempts,
                tg_attempts=order.tg_attempts,
            )

            await repository.mark_gameboost_failed(
                order,
                error_text=f"unexpected_error={exc!r}",
                next_retry_at=next_retry_at,
            )

            order.is_sent_to_gameboost = False
            order.next_retry_at = next_retry_at
            order.gameboost_error_text = f"unexpected_error={exc!r}"

    if not order.is_sent_to_tg:
        try:
            order.tg_attempts += 1
            await repository.save(order)

            await telegram_sender.send_notification(
                chat_id=settings.telegram.chat_id,
                buyer_username=order.buyer_username,
                order_id=order.order_id,
            )

            logger.info(
                "Telegram notification sent. order_id={} buyer_id={}",
                order.order_id,
                order.buyer_id,
            )

            await repository.mark_telegram_sent(order, sent_at=now)

            order.is_sent_to_tg = True
            order.tg_sent_at = now
            order.tg_error_text = None

        except Exception as exc:
            logger.exception(
                "Telegram send failed. order_id={} buyer_id={}",
                order.order_id,
                order.buyer_id,
            )

            next_retry_at = order.next_retry_at
            if next_retry_at is None:
                next_retry_at = calc_next_retry(
                    gameboost_attempts=order.gameboost_attempts,
                    tg_attempts=order.tg_attempts,
                )

            await repository.mark_telegram_failed(
                order,
                error_text=f"{exc!r}",
                next_retry_at=next_retry_at,
            )

            order.is_sent_to_tg = False
            order.next_retry_at = next_retry_at
            order.tg_error_text = f"{exc!r}"

    if order.is_sent_to_gameboost and order.is_sent_to_tg:
        await repository.finalize_delivery_state(order, next_retry_at=None)
        order.next_retry_at = None

    elif order.next_retry_at is None:
        next_retry_at = calc_next_retry(
            gameboost_attempts=order.gameboost_attempts,
            tg_attempts=order.tg_attempts,
        )
        await repository.finalize_delivery_state(order, next_retry_at=next_retry_at)
        order.next_retry_at = next_retry_at


async def process_pending_orders(
    *,
    repository: OrderRepository,
    gameboost_client: GameBoostClient,
    telegram_sender: TelegramSenderClient,
) -> int:
    orders = await repository.get_pending_for_processing()
    logger.debug("pending orders count={}", len(orders))

    processed = 0
    for order in orders:
        logger.debug(
            "Processing order_id={} buyer_id={} gb_sent={} tg_sent={} next_retry_at={}",
            order.order_id,
            order.buyer_id,
            order.is_sent_to_gameboost,
            order.is_sent_to_tg,
            order.next_retry_at,
        )

        await try_deliver_order(
            repository=repository,
            order=order,
            gameboost_client=gameboost_client,
            telegram_sender=telegram_sender,
        )
        processed += 1

    return processed