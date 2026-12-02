from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from app.integrations.aurora.client import AuroraIntegrationError
from app.integrations.aurora.order_service import fetch_user_order


@tool
async def get_order_details(order_number: str, config: RunnableConfig) -> str:
    """
    Get the details of a user's order by its order number.
    
    Args: 
        order_number (str): The unique identifier of the order.
    Returns:
        str: A formatted string with the order details or an appropriate message if the order is not found or if there is an error.
    
    """
    user_id = (config.get("configurable") or {}).get("user_id")
    if not user_id:
        return "User not authenticated. Please log in before checking orders."

    try:
        order = await fetch_user_order(order_number=order_number, user_id=user_id)
    except AuroraIntegrationError:
        return "Its not possible to check the order system at the moment. Please try again later."
    if not order:
        return f"Order {order_number} not found for the current account."

    key_status = "Already viewed by the client" if order.key_revealed else "not yet viewed by the client"
    eligible_text = "yes" if order.refund_eligible else "No (key already revealed or order outside the refund period)"

    return (
        f"Order #{order.order_number}:\n"
        f"- Game: {order.product_title} ({order.platform})\n"
        f"- Payment: {order.payment_status} via {order.payment_method}\n"
        f"- Key status: {key_status}\n"
        f"- Eligible for automatic refund: {eligible_text}"
    )