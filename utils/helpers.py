import re
from decimal import Decimal
from typing import Optional, Sequence, Tuple

import html2text
from bs4 import BeautifulSoup

from models.product import Product

NOISE_TAGS = {
    "script",
    "style",
    "noscript",
    "svg",
    "iframe",
    "canvas",
    "form",
    "header",
    "footer",
    "nav",
    "aside",
}
NOISE_HINTS = {
    "cookie",
    "consent",
    "gdpr",
    "newsletter",
    "recommend",
    "related",
    "upsell",
    "cross-sell",
    "breadcrumb",
    "review",
    "search",
    "menu",
    "social",
}
PRODUCT_HINTS = {
    "product",
    "price",
    "sale",
    "buy",
    "cart",
    "stock",
    "availability",
    "detail",
    "sku",
    "amount",
    "currency",
}
CAPTCHA_HINTS = {
    "captcha",
    "verify you are human",
    "human verification",
    "robot check",
}
CONSENT_HINTS = {
    "cookie",
    "consent",
    "privacy preference",
    "allow all",
    "reject all",
}
STOCK_PHRASES = {
    "in stock": "In Stock",
    "out of stock": "Out of Stock",
    "available": "Available",
    "sold out": "Sold Out",
    "stokta var": "In Stock",
    "tukendi": "Out of Stock",
    "stokta yok": "Out of Stock",
}


def clean_text(text: str) -> str:
    """Remove extra whitespace and normalize newlines."""
    if not text:
        return ""
    return " ".join(text.split())


def html_to_markdown(html_content: str) -> str:
    """Convert HTML into markdown while dropping visual noise."""
    converter = html2text.HTML2Text()
    converter.ignore_links = True
    converter.ignore_images = True
    converter.ignore_emphasis = False
    converter.body_width = 0
    return converter.handle(html_content)


def extract_price(price_str: str) -> Tuple[Optional[Decimal], Optional[str]]:
    """
    Extract numeric price and currency from a string.
    Example: "1.299,90 TL" -> (1299.90, "TRY")
    """
    if not price_str:
        return None, None

    price_str = clean_text(price_str)
    currency_map = {
        "$": "USD",
        "usd": "USD",
        "€": "EUR",
        "eur": "EUR",
        "£": "GBP",
        "gbp": "GBP",
        "tl": "TRY",
        "try": "TRY",
        "₺": "TRY",
    }

    detected_currency = None
    lowered = price_str.lower()
    for symbol, code in currency_map.items():
        if symbol in lowered:
            detected_currency = code
            break

    clean_num_str = re.sub(r"[^\d.,]", "", price_str)
    if not clean_num_str:
        return None, detected_currency

    try:
        if "," in clean_num_str and "." in clean_num_str:
            if clean_num_str.rfind(",") > clean_num_str.rfind("."):
                clean_num_str = clean_num_str.replace(".", "").replace(",", ".")
            else:
                clean_num_str = clean_num_str.replace(",", "")
        elif "," in clean_num_str:
            parts = clean_num_str.split(",")
            if len(parts) == 2 and len(parts[1]) == 2:
                clean_num_str = clean_num_str.replace(",", ".")
            else:
                clean_num_str = clean_num_str.replace(",", "")

        return Decimal(clean_num_str), detected_currency
    except Exception:
        return None, detected_currency


def _element_signature(element) -> str:
    attrs = getattr(element, "attrs", None) or {}
    classes = attrs.get("class", [])
    if isinstance(classes, str):
        classes = [classes]
    attrs = [
        element.name or "",
        attrs.get("id", ""),
        classes,
        attrs.get("role", ""),
        attrs.get("aria-label", ""),
    ]
    normalized = []
    for part in attrs:
        if isinstance(part, list):
            normalized.append(" ".join(part))
        elif part:
            normalized.append(part)
    return " ".join(normalized).lower()


def strip_noise_from_html(html_content: str) -> str:
    """Remove obvious site chrome before extraction."""
    soup = BeautifulSoup(html_content, "html.parser")

    for tag_name in NOISE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    for element in list(soup.find_all(True)):
        if getattr(element, "attrs", None) is None:
            continue
        signature = _element_signature(element)
        if signature and any(hint in signature for hint in NOISE_HINTS):
            if element.name not in {"body", "main", "article"}:
                element.decompose()

    body = soup.body or soup
    return str(body)


def _score_candidate(element, text: str) -> int:
    signature = _element_signature(element)
    lowered_text = text.lower()
    score = 0
    if element.name in {"main", "article"}:
        score += 4
    if element.find("h1"):
        score += 3
    if any(hint in signature for hint in PRODUCT_HINTS):
        score += 4
    if any(hint in lowered_text for hint in PRODUCT_HINTS):
        score += 2
    if any(symbol in text for symbol in ("$", "€", "£", "₺")):
        score += 3
    if re.search(r"\b\d[\d.,]+\b", text):
        score += 2
    return score


def select_relevant_html_sections(html_content: str, limit: int = 4) -> list[str]:
    """Select the most product-like HTML sections for deterministic and AI extraction."""
    soup = BeautifulSoup(strip_noise_from_html(html_content), "html.parser")
    candidates: list[tuple[int, int, str]] = []

    for element in soup.find_all(["main", "article", "section", "div"]):
        text = clean_text(element.get_text(" ", strip=True))
        if len(text) < 40:
            continue
        score = _score_candidate(element, text)
        if score <= 0:
            continue
        candidates.append((score, len(text), str(element)))

    if not candidates:
        body = soup.body or soup
        return [str(body)]

    candidates.sort(key=lambda item: (-item[0], item[1]))
    seen = set()
    sections: list[str] = []
    for _, _, html_section in candidates:
        normalized = clean_text(BeautifulSoup(html_section, "html.parser").get_text(" "))
        signature = normalized[:160]
        if signature in seen:
            continue
        seen.add(signature)
        sections.append(html_section)
        if len(sections) >= limit:
            break
    return sections


def chunk_text(text: str, max_chars: int) -> list[str]:
    """Split large text into paragraph-preserving chunks."""
    normalized = clean_text(text)
    if not normalized:
        return []
    if len(normalized) <= max_chars:
        return [normalized]

    chunks: list[str] = []
    current = []
    current_len = 0
    paragraphs = [part.strip() for part in text.splitlines() if part.strip()]

    if not paragraphs:
        paragraphs = [normalized[i : i + max_chars] for i in range(0, len(normalized), max_chars)]

    for paragraph in paragraphs:
        paragraph = clean_text(paragraph)
        if not paragraph:
            continue
        paragraph_len = len(paragraph)
        if paragraph_len > max_chars:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_len = 0
            chunks.extend(
                paragraph[i : i + max_chars] for i in range(0, paragraph_len, max_chars)
            )
            continue
        if current_len + paragraph_len + 1 > max_chars and current:
            chunks.append(" ".join(current))
            current = [paragraph]
            current_len = paragraph_len
        else:
            current.append(paragraph)
            current_len += paragraph_len + 1

    if current:
        chunks.append(" ".join(current))

    return chunks


def build_ai_ready_chunks(html_content: str, max_chars: int) -> list[str]:
    """Produce cleaned markdown chunks instead of sending the full page HTML."""
    chunks: list[str] = []
    for section in select_relevant_html_sections(html_content):
        markdown = html_to_markdown(section)
        chunks.extend(chunk_text(markdown, max_chars))
    return [chunk for chunk in chunks if chunk.strip()]


def detect_page_warnings(html_content: str) -> list[str]:
    """Return human-readable warnings about page interstitials."""
    lowered = clean_text(BeautifulSoup(html_content, "html.parser").get_text(" ")).lower()
    warnings = []
    if any(hint in lowered for hint in CAPTCHA_HINTS):
        warnings.append(
            "Page appears to contain CAPTCHA or anti-bot messaging; extraction may be incomplete."
        )
    if any(hint in lowered for hint in CONSENT_HINTS):
        warnings.append(
            "Page appears to include a cookie or consent banner; some content may be hidden."
        )
    return warnings


def product_has_meaningful_data(product: Optional[Product]) -> bool:
    if not product:
        return False
    return bool(product.name and product.name != "Unknown Product") and bool(
        product.price is not None or product.stock_status
    )


def merge_products(primary: Optional[Product], fallback: Optional[Product]) -> Optional[Product]:
    if primary is None:
        return fallback
    if fallback is None:
        return primary

    primary_data = primary.model_dump()
    fallback_data = fallback.model_dump()
    merged = {}
    for key in ("name", "price", "currency", "stock_status", "url"):
        merged[key] = primary_data.get(key) or fallback_data.get(key)
    return Product.model_validate(merged)


def format_product_output(product: Product, output_format: str) -> str:
    if output_format == "pretty":
        return "\n".join(
            [
                f"Name: {product.name}",
                f"Price: {product.price if product.price is not None else 'N/A'}",
                f"Currency: {product.currency or 'N/A'}",
                f"Stock: {product.stock_status or 'N/A'}",
                f"URL: {product.url}",
            ]
        )
    return product.model_dump_json(indent=2)


def first_non_empty_text(values: Sequence[str]) -> Optional[str]:
    for value in values:
        normalized = clean_text(value)
        if normalized:
            return normalized
    return None
