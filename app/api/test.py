from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api._dto import TestMessageDTO
from app.config import settings

router = APIRouter(prefix=f"{settings.app.url_prefix}/account-orders", tags=["WEBHOOKS"])


@router.post("/{order_id}/messages")
async def test_order_message(
        order_id: int,
        body: TestMessageDTO,
        request: Request,
) -> JSONResponse:
    return JSONResponse(content={
        "data": {
            "id": order_id,
            "type": "user_message",
            "text": body.message,
            "attachment": {},
            "sender": {
                "id": 123,
                "username": "<string>",
                "is_admin": True
            },
            "sent_at": 123
        }
    })
