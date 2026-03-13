import re
from typing import Optional

from bs4 import BeautifulSoup

from models.product import Product
from utils.helpers import (
    STOCK_PHRASES,
    clean_text,
    extract_price,
    first_non_empty_text,
    select_relevant_html_sections,
    strip_noise_from_html,
)


class ProductExtractor:
    """Deterministic first pass extractor used before the LLM fallback."""

    def __init__(self, html_content: str):
        cleaned_html = strip_noise_from_html(html_content)
        self.soup = BeautifulSoup(cleaned_html, "html.parser")

    def extract_text(self, selector: str) -> Optional[str]:
        if not selector:
            return None
        element = self.soup.select_one(selector)
        if element:
            return clean_text(element.get_text(" ", strip=True))
        return None

    def _extract_name(self) -> Optional[str]:
        meta_candidates = [
            self.soup.select_one("meta[property='og:title']"),
            self.soup.select_one("meta[name='twitter:title']"),
        ]
        for meta in meta_candidates:
            if meta and meta.get("content"):
                return clean_text(meta["content"])

        title_candidates = [
            self.extract_text("h1"),
            self.extract_text("[itemprop='name']"),
            self.extract_text(".product-title"),
            self.extract_text(".product-name"),
            self.extract_text("[data-testid='product-title']"),
        ]
        title = first_non_empty_text(title_candidates)
        if title:
            return title

        if self.soup.title and self.soup.title.string:
            raw_title = clean_text(self.soup.title.string)
            return raw_title.split("|")[0].split("-")[0].strip()
        return None

    def _extract_price(self) -> tuple[Optional[object], Optional[str]]:
        selectors = [
            "[itemprop='price']",
            ".price",
            ".product-price",
            ".sale-price",
            ".current-price",
            "[data-testid='price']",
            "[class*='price']",
            "[id*='price']",
        ]

        for selector in selectors:
            for element in self.soup.select(selector):
                price, currency = extract_price(element.get_text(" ", strip=True))
                if price is not None:
                    return price, currency

        for section in select_relevant_html_sections(str(self.soup), limit=2):
            text = clean_text(BeautifulSoup(section, "html.parser").get_text(" ", strip=True))
            for match in re.findall(r"(?:[$€£₺]\s?\d[\d.,]*|\d[\d.,]*\s?(?:TL|TRY|USD|EUR|GBP))", text, re.I):
                price, currency = extract_price(match)
                if price is not None:
                    return price, currency

        return None, None

    def _extract_stock_status(self) -> Optional[str]:
        selectors = [
            "[itemprop='availability']",
            ".stock",
            ".stock-status",
            ".availability",
            "[class*='stock']",
            "[id*='stock']",
        ]
        for selector in selectors:
            for element in self.soup.select(selector):
                text = clean_text(element.get_text(" ", strip=True)).lower()
                for phrase, normalized in STOCK_PHRASES.items():
                    if phrase in text:
                        return normalized

        whole_page = clean_text(self.soup.get_text(" ", strip=True)).lower()
        for phrase, normalized in STOCK_PHRASES.items():
            if phrase in whole_page:
                return normalized
        return None

    def extract_product(
        self, url: str, selectors: Optional[dict[str, str]] = None
    ) -> Optional[Product]:
        try:
            if selectors:
                name = self.extract_text(selectors.get("name", ""))
                price_raw = self.extract_text(selectors.get("price", ""))
                stock_status = self.extract_text(selectors.get("stock_status", ""))
                price_val, currency_val = extract_price(price_raw)
            else:
                name = self._extract_name()
                price_val, currency_val = self._extract_price()
                stock_status = self._extract_stock_status()

            if not any([name, price_val, stock_status]):
                return None

            return Product(
                name=name or "Unknown Product",
                price=price_val,
                currency=currency_val,
                stock_status=stock_status or "Unknown",
                url=url,
            )
        except Exception:
            return None
