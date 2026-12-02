import httpx
from app.integrations.aurora.client import (
    AuroraIntegrationError,
    get_aurora_http_client,
    is_mock_enabled,
)
from app.integrations.aurora.schemas import OrderSummaryDTO

_MOCK_ORDERS: dict[str, OrderSummaryDTO] = {
    "ORD-1042": OrderSummaryDTO(
        order_number="ORD-1042",
        user_id="daniel.mitchell",
        product_title="Elden Ring",
        platform="STEAM",
        payment_method="PIX",
        payment_status="PAID",
        key_revealed=False,
        purchased_at="2026-11-30T14:20:00Z",
        refund_eligible=True,
    ),
    "ORD-1099": OrderSummaryDTO(
        order_number="ORD-1099",
        user_id="james.wilson",
        product_title="Cyberpunk 2077",
        platform="STEAM",
        payment_method="CREDIT_CARD",
        payment_status="PAID",
        key_revealed=True,
        purchased_at="2026-11-28T10:05:00Z",
        refund_eligible=False,
    ),
}


async def fetch_user_order(order_number: str, user_id: str) -> OrderSummaryDTO | None:
    normalized_order = order_number.strip().upper()

    if is_mock_enabled():
        order = _MOCK_ORDERS.get(normalized_order)
        if not order or order.user_id != user_id:
            return None
        return order

    try:
        async with get_aurora_http_client() as client:
            response = await client.get(
                f"/internal/orders/{normalized_order}",
                params={"userId": user_id},
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return OrderSummaryDTO.model_validate(response.json())
    except httpx.HTTPError as exc:
        raise AuroraIntegrationError(f"Error fetching order {normalized_order}: {exc}") from exc