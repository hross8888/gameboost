from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode

from app.config import settings
from app.utils import to_html


class TelegramSenderClient:
    def __init__(self, bot_token: str) -> None:
        self._bot = Bot(bot_token)
        if settings.app.bot_proxy:
            session = AiohttpSession(proxy=settings.app.bot_proxy)
        else:
            session = None
        self._bot = Bot(bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML), session=session)

    async def send_notification(
        self,
        chat_id: int,
        buyer_username: str | None,
        order_id: str,
    ) -> None:
        username = buyer_username or "без ника"
        text = f"Покупатель {username} ожидает помощи.\norder_id: {order_id}"
        text = to_html(text)
        await self._bot.send_message(chat_id=chat_id, text=text)

    async def close(self) -> None:
        await self._bot.session.close()