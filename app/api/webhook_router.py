import json

from fastapi import APIRouter, HTTPException, Request, Header
from fastapi.responses import JSONResponse
from loguru import logger

from app.api._dto import PurchasedWebhookDTO
from app.config import settings
from app.db.order_repository import OrderRepository
from app.redis_connector import RedisConnector
from app.services.delivery.delivery_service import create_order_if_not_exists
from app.services.webhooks.signature import verify_webhook_signature

router = APIRouter(prefix=settings.app.url_prefix, tags=["WEBHOOKS"])


class WebhookRouterContext:
    def __init__(self) -> None:
        self.redis_connector: RedisConnector | None = None
        self.order_repository: OrderRepository | None = None

    def setup(
        self,
        *,
        redis_connector: RedisConnector,
        order_repository: OrderRepository,
    ) -> None:
        self.redis_connector = redis_connector
        self.order_repository = order_repository

    def get_redis_connector(self) -> RedisConnector:
        if self.redis_connector is None:
            raise RuntimeError("Webhook не настроен: параметр redis_connector не задан.")
        return self.redis_connector

    def get_order_repository(self) -> OrderRepository:
        if self.order_repository is None:
            raise RuntimeError("Webhook не настроен: параметр order_repository не задан.")
        return self.order_repository


context = WebhookRouterContext()

@router.post("/webhooks/gameboost")
async def gameboost_webhook(
        body: PurchasedWebhookDTO,
        request: Request,
        signature: str = Header(None, alias="Signature")
) -> JSONResponse:
    raw_body = await request.body()
    # signature = request.headers.get("Signature", "")

    if not verify_webhook_signature(raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    logger.info("Incoming GameBoost webhook: {}", payload)

    # try:
    #     data = extract_order_data(payload)
    # except ValueError as exc:
    #     logger.warning("Webhook skipped: {} | payload={}", exc, payload)
    #     return JSONResponse(
    #         {
    #             "ok": True,
    #             "skipped": True,
    #             "reason": str(exc),
    #         }
    #     )

    created = await create_order_if_not_exists(
        repository=context.get_order_repository(),
        payload=payload,
        order_id=body.payload.id,
        buyer_id=body.payload.buyer.id,
        buyer_username=body.payload.buyer.username,
    )

    if created:
        await context.get_redis_connector().signal_new_order()

    return JSONResponse({"ok": True, "created": created})