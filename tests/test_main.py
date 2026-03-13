import subprocess
import sys
from pathlib import Path

import pytest

from config.settings import ScraperSettings
from core.ai_processor import AIConfigurationError, AIExtractionError
from core.browser import BrowserManager, PageLoadError
from main import scrape_with_ai


FIXTURE = Path(__file__).parent / "fixtures" / "product_page.html"


class FakeBrowser:
    def __init__(self, settings, html=None, error=None):
        self.settings = settings
        self.html = html or FIXTURE.read_text()
        self.error = error
        self.closed = False

    async def fetch_page_html(self, url):
        if self.error:
            raise self.error
        return self.html

    async def close(self):
        self.closed = True


class FakeAIProcessor:
    def __init__(self, model_name):
        self.model_name = model_name

    def extract_data(self, content_chunks, query, url):
        raise AIConfigurationError("missing GOOGLE_API_KEY")


class BrokenAIProcessor:
    def __init__(self, model_name):
        self.model_name = model_name

    def extract_data(self, content_chunks, query, url):
        raise AIExtractionError("invalid model")


class FakePage:
    def __init__(self, html):
        self.html = html
        self.goto_calls = []
        self.wait_states = []
        self.wait_timeouts = []
        self.evaluate_scripts = []
        self.heights = [1200, 1800, 1800, 1800]
        self.closed = False

    async def goto(self, url, wait_until, timeout):
        self.goto_calls.append((url, wait_until, timeout))

    async def wait_for_load_state(self, state, timeout):
        self.wait_states.append((state, timeout))

    async def wait_for_timeout(self, timeout):
        self.wait_timeouts.append(timeout)

    async def evaluate(self, script):
        self.evaluate_scripts.append(script)
        if "scrollHeight" in script:
            return {"height": self.heights.pop(0)}
        return None

    async def content(self):
        return self.html

    async def close(self):
        self.closed = True


class StubBrowserManager(BrowserManager):
    def __init__(self, settings, page):
        super().__init__(settings)
        self.page = page

    async def start(self):
        return None

    async def get_page(self):
        return self.page


@pytest.mark.asyncio
async def test_scrape_with_ai_uses_heuristic_fallback_when_api_key_is_missing():
    product = await scrape_with_ai(
        "https://example.com/product/1",
        "Extract product name, price, currency, and stock status",
        ScraperSettings(),
        browser_cls=FakeBrowser,
        ai_processor_cls=FakeAIProcessor,
    )

    assert product is not None
    assert product.name == "Hackathon Headphones"
    assert str(product.price) == "1299.90"


@pytest.mark.asyncio
async def test_scrape_with_ai_returns_none_when_page_load_fails():
    class FailingBrowser(FakeBrowser):
        def __init__(self, settings):
            super().__init__(settings, error=PageLoadError("timeout"))

    product = await scrape_with_ai(
        "https://example.com/product/1",
        "Extract product name, price, currency, and stock status",
        ScraperSettings(),
        browser_cls=FailingBrowser,
        ai_processor_cls=BrokenAIProcessor,
    )

    assert product is None


@pytest.mark.asyncio
async def test_browser_manager_prepares_page_for_lazy_loaded_content():
    page = FakePage(FIXTURE.read_text())
    browser = StubBrowserManager(ScraperSettings(retry_count=1), page=page)

    html = await browser.fetch_page_html("https://example.com/product/1")

    assert "Hackathon Headphones" in html
    assert any(state == "networkidle" for state, _ in page.wait_states)
    assert any("cookie" in script.lower() for script in page.evaluate_scripts)
    assert len(page.evaluate_scripts) >= 3
    assert page.wait_timeouts == [500]
    assert page.closed is True


def test_main_help_works_without_playwright_imports():
    result = subprocess.run(
        [sys.executable, "main.py", "--help"],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "--max-content-chars" in result.stdout
    assert "--no-headless" in result.stdout
