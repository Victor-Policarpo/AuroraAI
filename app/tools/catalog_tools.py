from langchain_core.tools import tool
from app.integrations.aurora.catalog_service import (
    fetch_catalog_products,
    fetch_game_requirements,
)
from app.integrations.aurora.client import AuroraIntegrationError


@tool
async def search_catalog(
    query: str,
    platform: str | None = None,
    max_price: float | None = None,
    only_in_stock: bool = True,
) -> str:
    """
    Get a list of games from the Aurora catalog based on a search query and optional filters.

    Args: 
        query (str): The search query for the game title.
        platform (str | None): Optional filter for the platform (e.g., "STEAM", "EPIC", "ALL").
        max_price (float | None): Optional filter for the maximum price of the game.
        only_in_stock (bool): Optional filter to return only games that are in stock. Defaults to True.
    Returns:
        str: A formatted string listing the games found in the catalog or an appropriate message if no games are found or if there is an error.
    """
    try:
        products = await fetch_catalog_products(
            query=query,
            platform=platform,
            max_price=max_price,
            only_in_stock=only_in_stock,
        )
    except AuroraIntegrationError:
        return "Not possible to check the catalog at the moment. Please try again later."

    if not products:
        return f"No games found in the catalog for '{query}' with the specified filters."

    lines = [
        f"- [ID: {p.id}] {p.title} ({p.platform}) | R$ {p.price:.2f} | Status: {p.status}"
        for p in products
    ]
    return "Jogos encontrados no catálogo:\n" + "\n".join(lines)


@tool
async def get_game_requirements(product_id: str) -> str:
    """
    Get the system requirements for a specific game in the Aurora catalog by its product ID.

    Args:
        product_id (str): The unique identifier of the game in the catalog.
    Returns:
        str: A formatted string with the minimum and recommended system requirements or an appropriate message if not found or if there is an error. 
    """
    try:
        reqs = await fetch_game_requirements(product_id=product_id)
    except AuroraIntegrationError:
        return "Not possible to check the system requirements at the moment. Please try again later."

    if not reqs:
        return f"System requirements not found for the product '{product_id}'."

    return (
        f"System requirements for {reqs.title}:\n\n"
        f"Minimum:\n{reqs.minimum_text}\n\n"
        f"Recommended:\n{reqs.recommended_text}"
    )