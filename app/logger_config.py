from loguru import logger
import sys

from app.config import settings

logger.remove()

logger.add(f"log/app.log",
           enqueue=False,
           mode="a",
           rotation="50 MB",  # Ротация файла по размеру
           retention="10 days",  # Сохранение логов за последние 10 дней
           compression="zip",  # Архивация старых логов
           level="INFO",  # Уровень логирования
           format="{time:YYYY-MM-DD HH:mm:ss:SSS} | {level} | {message}")  # Формат вывода

if settings.debug:
    logger.add(
        sys.stdout,
        level="DEBUG",  # Уровень логирования
        format="<green>{time:YYYY-MM-DD HH:mm:ss:SSS}</green> | <level>{level}</level> | {message}")  # Формат
