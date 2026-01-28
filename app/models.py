from pydantic import BaseModel, Field
from datetime import datetime

class WebhookMessage(BaseModel):
    message_id: str = Field(..., example="m1")
    from_msisdn: str = Field(..., alias="from", example="+919876543210")
    to: str = Field(..., example="+14155550100")
    ts: datetime = Field(..., example="2025-01-15T10:00:00Z")
    text: str = Field(..., example="Hello")

    class Config:
        populate_by_name = True
