from decimal import Decimal
from pydantic import BaseModel


class CatalogProductDTO(BaseModel):
    id: str
    title: str
    platform: str
    price: Decimal
    in_stock: bool
    status: str


class SystemRequirementsDTO(BaseModel):
    product_id: str
    title: str
    minimum_text: str | None = None
    recommended_text: str | None = None


class OrderSummaryDTO(BaseModel):
    order_number: str
    user_id: str
    product_title: str
    platform: str
    payment_method: str
    payment_status: str
    key_revealed: bool
    purchased_at: str
    refund_eligible: bool