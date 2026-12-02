import html
import re
from decimal import Decimal
from html.parser import HTMLParser
import httpx
from app.integrations.aurora.client import (
    AuroraIntegrationError,
    get_aurora_http_client,
    is_mock_enabled,
)
from app.integrations.aurora.schemas import CatalogProductDTO, SystemRequirementsDTO


class _SteamHTMLStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"br", "li", "p"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _sanitize_requirements_text(raw_text: str | None) -> str:
    if not raw_text or not raw_text.strip():
        return "Not informed."

    stripper = _SteamHTMLStripper()
    stripper.feed(html.unescape(raw_text))
    text = "".join(stripper.parts)

    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    clean_lines = [
        line.lstrip("- ").strip()
        for line in lines
        if line and line.lower() not in {
            "minimum:",
            "recommended:",
        }
    ]
    return "\n".join(f"- {line}" for line in clean_lines) if clean_lines else "Not informed."


_MOCK_CATALOG = [
    CatalogProductDTO(
        id="prod-1",
        title="Cyberpunk 2077",
        platform="STEAM",
        price=Decimal("99.90"),
        in_stock=True,
        status="ACTIVE",
    ),
    CatalogProductDTO(
        id="prod-2",
        title="Elden Ring",
        platform="STEAM",
        price=Decimal("179.90"),
        in_stock=True,
        status="ACTIVE",
    ),
    CatalogProductDTO(
        id="prod-3",
        title="The Witcher 3: Wild Hunt",
        platform="GOG",
        price=Decimal("39.90"),
        in_stock=True,
        status="ACTIVE",
    ),
]

_MOCK_REQUIREMENTS: dict[str, SystemRequirementsDTO] = {
    "prod-1": SystemRequirementsDTO(
        product_id="prod-1",
        title="Cyberpunk 2077",
        minimum_text=(
            "- OS: 64-bit Windows 10\n"
            "- Processor: Core i7-6700 or Ryzen 5 1600\n"
            "- Memory: 12 GB RAM\n"
            "- Graphics: GeForce GTX 1060 6GB or Radeon RX 580 8GB\n"
            "- Storage: 70 GB available space (SSD required)"
        ),
        recommended_text=(
            "- OS: 64-bit Windows 10\n"
            "- Processor: Core i7-12700 or Ryzen 7 7800X3D\n"
            "- Memory: 16 GB RAM\n"
            "- Graphics: GeForce RTX 2060 SUPER or Radeon RX 5700 XT"
        ),
    ),
    "prod-2": SystemRequirementsDTO(
        product_id="prod-2",
        title="Elden Ring",
        minimum_text=(
            "- OS: Windows 10\n"
            "- Processor: INTEL CORE I5-8400 or AMD RYZEN 3 3300X\n"
            "- Memory: 12 GB RAM\n"
            "- Graphics: NVIDIA GEFORCE GTX 1060 3 GB or AMD RADEON RX 580 4 GB"
        ),
        recommended_text=None,
    ),
}


async def fetch_catalog_products(
    query: str,
    platform: str | None = None,
    max_price: float | None = None,
    only_in_stock: bool = True,
) -> list[CatalogProductDTO]:
    if is_mock_enabled():
        q = query.lower().strip()
        return [
            item
            for item in _MOCK_CATALOG
            if (not q or q in item.title.lower())
            and (not platform or platform.upper() == "ALL" or item.platform == platform.upper())
            and (max_price is None or float(item.price) <= max_price)
            and (not only_in_stock or item.in_stock)
        ]

    params: dict[str, str | float | bool] = {"q": query, "onlyInStock": only_in_stock}
    if platform and platform.upper() != "ALL":
        params["platform"] = platform.upper()
    if max_price is not None:
        params["maxPrice"] = max_price

    try:
        async with get_aurora_http_client() as client:
            response = await client.get("/internal/catalog/search", params=params)
            response.raise_for_status()
            return [CatalogProductDTO.model_validate(item) for item in response.json()]
    except httpx.HTTPError as exc:
        raise AuroraIntegrationError(f"Error fetching catalog products: {exc}") from exc


async def fetch_game_requirements(product_id: str) -> SystemRequirementsDTO | None:
    if is_mock_enabled():
        data = _MOCK_REQUIREMENTS.get(product_id)
    else:
        try:
            async with get_aurora_http_client() as client:
                response = await client.get(f"/internal/catalog/{product_id}/requirements")
                if response.status_code == 404:
                    return None
                response.raise_for_status()
                data = SystemRequirementsDTO.model_validate(response.json())
        except httpx.HTTPError as exc:
            raise AuroraIntegrationError(
                f"Error fetching game requirements for product {product_id}: {exc}"
            ) from exc

    if not data:
        return None

    return SystemRequirementsDTO(
        product_id=data.product_id,
        title=data.title,
        minimum_text=_sanitize_requirements_text(data.minimum_text),
        recommended_text=_sanitize_requirements_text(data.recommended_text),
    )