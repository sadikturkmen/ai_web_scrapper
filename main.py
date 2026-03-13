import argparse
import asyncio
import logging
import os
import sys
from dataclasses import replace
from typing import Optional, Type


logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AI-assisted web scraping agent",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("url", help="Target URL to scrape")
    parser.add_argument(
        "--query",
        "-q",
        default=os.getenv(
            "SCRAPER_QUERY",
            "Extract product name, price, currency, and stock status",
        ),
        help="What do you want to extract? (natural language)",
    )
    parser.add_argument("--model", help="Override the AI model name")
    parser.add_argument("--timeout-ms", type=int, help="Page load timeout in milliseconds")
    parser.add_argument(
        "--max-content-chars",
        type=int,
        help="Maximum characters per cleaned AI content chunk",
    )
    parser.add_argument(
        "--output",
        choices=("json", "pretty"),
        help="Output format",
    )
    parser.add_argument(
        "--headless",
        dest="headless",
        action="store_true",
        help="Run Chromium in headless mode",
    )
    parser.add_argument(
        "--no-headless",
        dest="headless",
        action="store_false",
        help="Run Chromium with a visible window",
    )
    parser.set_defaults(headless=None)
    return parser


def build_settings(args: argparse.Namespace):
    from config.settings import ScraperSettings

    settings = ScraperSettings()
    overrides = {}
    if args.model:
        overrides["model_name"] = args.model
    if args.timeout_ms:
        overrides["timeout_ms"] = args.timeout_ms
    if args.max_content_chars:
        overrides["max_content_chars"] = args.max_content_chars
    if args.output:
        overrides["output_format"] = args.output
    if args.headless is not None:
        overrides["headless"] = args.headless
    if overrides:
        settings = replace(settings, **overrides)
    return settings


async def scrape_with_ai(
    url: str,
    query: str,
    settings,
    browser_cls: Optional[Type[object]] = None,
    ai_processor_cls: Optional[Type[object]] = None,
):
    from core.extractor import ProductExtractor
    from utils.helpers import (
        build_ai_ready_chunks,
        detect_page_warnings,
        merge_products,
        product_has_meaningful_data,
    )

    if browser_cls is None:
        from core.browser import BrowserManager

        browser_cls = BrowserManager

    if ai_processor_cls is None:
        from core.ai_processor import AIProcessor

        ai_processor_cls = AIProcessor

    browser = browser_cls(settings)

    try:
        html_content = await browser.fetch_page_html(url)
    except Exception as exc:
        logger.error(str(exc))
        await browser.close()
        return None

    try:
        for warning in detect_page_warnings(html_content):
            logger.warning(warning)

        deterministic_product = ProductExtractor(html_content).extract_product(url)
        ai_product = None
        prepared_chunks = build_ai_ready_chunks(
            html_content, max_chars=settings.max_content_chars
        )

        if prepared_chunks:
            try:
                ai_processor = ai_processor_cls(model_name=settings.model_name)
                ai_product = ai_processor.extract_data(prepared_chunks, query, url)
            except Exception as exc:
                logger.warning("AI extraction skipped or failed: %s", exc)

        merged_product = merge_products(ai_product, deterministic_product)
        if not product_has_meaningful_data(merged_product):
            logger.error(
                "Could not extract a reliable product payload from %s. Try a more specific page.",
                url,
            )
            return None

        return merged_product
    finally:
        await browser.close()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    settings = build_settings(args)

    product = asyncio.run(scrape_with_ai(args.url, args.query, settings))
    if product is None:
        return 1

    from utils.helpers import format_product_output

    print(format_product_output(product, settings.output_format))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
