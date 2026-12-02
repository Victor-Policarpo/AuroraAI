from app.tools.catalog_tools import (
    get_game_requirements,
    search_catalog,
)
from app.tools.knowledge_tools import consult_store_policies
from app.tools.order_tools import get_order_details

ALL_SUPPORT_TOOLS = [
    search_catalog,
    get_game_requirements,
    get_order_details,
    consult_store_policies,
]