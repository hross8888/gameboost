from tortoise import Tortoise

from app.config import settings


TORTOISE_ORM = {
    "connections": {
        "default": settings.database.url,
    },
    "apps": {
        "models": {
            "models": ["app.db.models"],
            "default_connection": "default",
        }
    },
    "use_tz": True,
    "timezone": "UTC",
}


async def init_db() -> None:
    await Tortoise.init(config=TORTOISE_ORM)
    # await Tortoise.generate_schemas()


async def close_db() -> None:
    await Tortoise.close_connections()