import asyncio
from typing import Any

from config.settings import ScraperSettings


class BrowserUnavailableError(RuntimeError):
    """Raised when Playwright is not available."""


class PageLoadError(RuntimeError):
    """Raised when a page cannot be loaded after retries."""


class BrowserManager:
    def __init__(self, settings: ScraperSettings):
        self.settings = settings
        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None

    async def start(self) -> None:
        """Initialize a browser context lazily so CLI help works without Playwright."""
        if self.context:
            return

        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise BrowserUnavailableError(
                "Playwright is not installed. Run `pip install -r requirements.txt` "
                "and `playwright install chromium`."
            ) from exc

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.settings.headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        self.context = await self.browser.new_context(
            viewport=self.settings.viewport,
            user_agent=self.settings.user_agent,
        )
        self.context.set_default_timeout(self.settings.timeout_ms)

    async def get_page(self) -> Any:
        if not self.context:
            await self.start()
        return await self.context.new_page()

    async def prepare_page(self, page: Any) -> None:
        try:
            await page.wait_for_load_state("networkidle", timeout=min(self.settings.timeout_ms, 5000))
        except Exception:
            pass

        await self.dismiss_common_overlays(page)
        await self.auto_scroll(page)
        await page.wait_for_timeout(500)

    async def dismiss_common_overlays(self, page: Any) -> None:
        await page.evaluate(
            """
            () => {
              const textHints = ['accept', 'agree', 'allow all', 'got it', 'kabul', 'tamam'];
              for (const button of document.querySelectorAll('button, [role="button"]')) {
                const text = (button.innerText || button.textContent || '').trim().toLowerCase();
                if (textHints.some((hint) => text.includes(hint))) {
                  button.click();
                }
              }

              for (const element of document.querySelectorAll('*')) {
                const signature = [
                  element.id || '',
                  element.className || '',
                  element.getAttribute('aria-label') || '',
                ].join(' ').toLowerCase();

                if (
                  signature.includes('cookie') ||
                  signature.includes('consent') ||
                  signature.includes('gdpr')
                ) {
                  if (typeof element.remove === 'function') {
                    element.remove();
                  }
                }
              }
            }
            """
        )

    async def auto_scroll(self, page: Any, max_rounds: int = 5) -> None:
        previous_height = 0
        stable_rounds = 0

        for _ in range(max_rounds):
            state = await page.evaluate(
                """
                async () => {
                  const previousHeight = document.body.scrollHeight;
                  window.scrollTo(0, previousHeight);
                  await new Promise((resolve) => setTimeout(resolve, 350));
                  return { height: document.body.scrollHeight };
                }
                """
            )
            height = (state or {}).get("height", previous_height)
            if height <= previous_height:
                stable_rounds += 1
            else:
                stable_rounds = 0
            previous_height = height
            if stable_rounds >= 2:
                break

    async def fetch_page_html(self, url: str) -> str:
        last_error: Exception | None = None

        for attempt in range(1, self.settings.retry_count + 1):
            page = None
            try:
                page = await self.get_page()
                await page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=self.settings.timeout_ms,
                )
                await self.prepare_page(page)
                html = await page.content()
                if html and html.strip():
                    return html
                raise PageLoadError("Page content was empty after load.")
            except Exception as exc:
                last_error = exc
                if attempt < self.settings.retry_count:
                    await asyncio.sleep(self.settings.retry_delay)
            finally:
                if page is not None:
                    await page.close()

        raise PageLoadError(
            f"Failed to load {url} after {self.settings.retry_count} attempts: {last_error}"
        )

    async def close(self) -> None:
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self.context = None
        self.browser = None
        self.playwright = None
