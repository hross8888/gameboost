import asyncio
from datetime import datetime, timezone, timedelta

from loguru import logger

from app.config import settings
from app.db.order_repository import OrderRepository
from app.clients.gameboost_client import GameBoostClient
from app.redis_connector import RedisConnector
from app.services.delivery.delivery_service import process_pending_orders
from app.clients.telegram_sender_client import TelegramSenderClient


async def notifications_loop(
    *,
    redis_connector: RedisConnector,
    repository: OrderRepository,
    gameboost_client: GameBoostClient,
    telegram_sender: TelegramSenderClient,
) -> None:
    last_check_at = datetime.now(timezone.utc) - timedelta(
        seconds=settings.loop.db_check_interval_seconds
    )
    logger.debug("notifications_loop STARTED")
    while True:
        wakeups = await redis_connector.consume_wakeup_counter()
        now = datetime.now(timezone.utc)

        need_check = (
            wakeups > 0
            or (now - last_check_at).total_seconds() >= settings.loop.db_check_interval_seconds
        )

        if need_check:
            await process_pending_orders(
                repository=repository,
                gameboost_client=gameboost_client,
                telegram_sender=telegram_sender,
            )
            last_check_at = now


        await asyncio.sleep(settings.loop.sleep_seconds)