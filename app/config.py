from pathlib import Path

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseModel):
    host: str
    port: int
    timezone: str
    url_prefix: str
    bot_proxy: str


class DatabaseConfig(BaseModel):
    url: str


class RedisConfig(BaseModel):
    url: str
    wakeup_key: str
    wakeup_ttl_seconds: int


class GameBoostConfig(BaseModel):
    api_base_url: str
    api_base_url_debug: str


class TelegramConfig(BaseModel):
    chat_id: int


class MessagesConfig(BaseModel):
    day: str
    night: str


class LoopConfig(BaseModel):
    sleep_seconds: int
    db_check_interval_seconds: int


class DeliveryConfig(BaseModel):
    retry_window_seconds: int
    default_retry_delay_seconds: int
    max_retry_delay_seconds: int
    process_batch_limit: int


class SecretSettings(BaseSettings):
    gameboost_api_key: str = Field(alias="GAMEBOOST_API_KEY")
    gameboost_webhook_secret: str = Field(default="", alias="GAMEBOOST_WEBHOOK_SECRET")
    telegram_bot_token: str = Field(alias="TELEGRAM_BOT_TOKEN")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class Settings(BaseModel):
    app: AppConfig
    database: DatabaseConfig
    redis: RedisConfig
    gameboost: GameBoostConfig
    telegram: TelegramConfig
    messages: MessagesConfig
    loop: LoopConfig
    delivery: DeliveryConfig

    gameboost_api_key: str
    gameboost_webhook_secret: str
    telegram_bot_token: str

    debug: bool


def load_yaml_config(path: str = "config.yaml") -> dict:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_settings() -> Settings:
    yaml_data = load_yaml_config()
    secrets = SecretSettings()

    return Settings(
        **yaml_data,
        gameboost_api_key=secrets.gameboost_api_key,
        gameboost_webhook_secret=secrets.gameboost_webhook_secret,
        telegram_bot_token=secrets.telegram_bot_token,
    )


settings = load_settings()