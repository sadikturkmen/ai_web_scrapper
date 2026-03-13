import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional during --help usage
    def load_dotenv() -> bool:
        return False


load_dotenv()

DEFAULT_QUERY = "Extract product name, price, currency, and stock status"
DEFAULT_MODEL = os.getenv("SCRAPER_MODEL", "gemini-1.5-flash")
DEFAULT_OUTPUT = os.getenv("SCRAPER_OUTPUT", "json")
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


def env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class ScraperSettings:
    headless: bool = field(default_factory=lambda: env_flag("HEADLESS", True))
    timeout_ms: int = field(
        default_factory=lambda: int(os.getenv("SCRAPER_TIMEOUT_MS", "30000"))
    )
    viewport: dict[str, int] = field(
        default_factory=lambda: {"width": 1920, "height": 1080}
    )
    user_agent: str = field(default_factory=lambda: DEFAULT_USER_AGENT)
    retry_count: int = field(
        default_factory=lambda: int(os.getenv("SCRAPER_RETRY_COUNT", "3"))
    )
    retry_delay: float = field(
        default_factory=lambda: float(os.getenv("SCRAPER_RETRY_DELAY", "2"))
    )
    model_name: str = field(default_factory=lambda: DEFAULT_MODEL)
    max_content_chars: int = field(
        default_factory=lambda: int(os.getenv("SCRAPER_MAX_CONTENT_CHARS", "12000"))
    )
    output_format: str = field(default_factory=lambda: DEFAULT_OUTPUT)
