from pydantic import BaseModel, ConfigDict


class BuyerDTO(BaseModel):
    id: int | None = None
    username: str | None = None

    model_config = ConfigDict(extra="ignore")


class PurchasedPayloadDTO(BaseModel):
    id: int | None = None
    buyer: BuyerDTO | None = None

    model_config = ConfigDict(extra="ignore")


class PurchasedWebhookDTO(BaseModel):
    payload: PurchasedPayloadDTO | None = None

    model_config = ConfigDict(extra="ignore")

class TestMessageDTO(BaseModel):
    message: str
