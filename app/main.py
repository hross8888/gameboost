from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.logger_config import logger
from app.api.webhook_router import router as webhook_router, context as webhook_router_context
from app.api.test import router as test_router
from app.config import settings
from app.db.order_repository import OrderRepository
from app.db.tortoise_orm import init_db, close_db
from app.clients.gameboost_client import GameBoostClient
from app.redis_connector import RedisConnector
from app.services.delivery.notification_loop import notifications_loop
from app.task_manager import TaskManager
from app.clients.telegram_sender_client import TelegramSenderClient


def create_app() -> FastAPI:
    redis_connector = RedisConnector(
        url=settings.redis.url,
        wakeup_key=settings.redis.wakeup_key,
        wakeup_ttl_seconds=settings.redis.wakeup_ttl_seconds,
    )
    gameboost_client = GameBoostClient(
        base_url=(
            settings.gameboost.api_base_url
            if not settings.debug
            else settings.gameboost.api_base_url_debug
        ),
        api_key=settings.gameboost_api_key,
    )
    telegram_sender = TelegramSenderClient(settings.telegram_bot_token)
    order_repository = OrderRepository()
    task_manager = TaskManager()

    webhook_router_context.setup(
        redis_connector=redis_connector,
        order_repository=order_repository,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await init_db()
        await order_repository.clear_db()
        await redis_connector.init()

        task_manager.register(
            "notifications_loop",
            lambda: notifications_loop(
                redis_connector=redis_connector,
                repository=order_repository,
                gameboost_client=gameboost_client,
                telegram_sender=telegram_sender,
            ),
        )
        await task_manager.start()

        logger.info("Application started")

        try:
            yield
        finally:
            logger.info("Application stopping")
            await task_manager.aclose()
            await redis_connector.close()
            await gameboost_client.close()
            await telegram_sender.close()
            await close_db()
            logger.info("Application stopped")

    app = FastAPI(
        debug=settings.debug,
        lifespan=lifespan,
        docs_url=f"{settings.app.url_prefix}/docs" if settings.debug else None,
        redoc_url=None,
        openapi_url=f"{settings.app.url_prefix}/openapi.json" if settings.debug else None
    )
    app.include_router(webhook_router)
    if settings.debug:
        app.include_router(test_router)
    return app


app = create_app()