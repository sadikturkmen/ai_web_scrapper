from pathlib import Path

from utils.helpers import build_ai_ready_chunks, extract_price


FIXTURE = Path(__file__).parent / "fixtures" / "product_page.html"


def test_extract_price_turkish_format():
    price, currency = extract_price("1.299,90 TL")
    assert str(price) == "1299.90"
    assert currency == "TRY"


def test_extract_price_usd_format():
    price, currency = extract_price("$1,299.90")
    assert str(price) == "1299.90"
    assert currency == "USD"


def test_extract_price_empty_string():
    price, currency = extract_price("")
    assert price is None
    assert currency is None


def test_extract_price_without_currency():
    price, currency = extract_price("999,50")
    assert str(price) == "999.50"
    assert currency is None


def test_build_ai_ready_chunks_keeps_product_text_and_drops_noise():
    html = FIXTURE.read_text()
    chunks = build_ai_ready_chunks(html, max_chars=300)

    assert chunks
    joined = "\n".join(chunks)
    assert "Hackathon Headphones" in joined
    assert "1.299,90 TL" in joined
    assert "Cookie preferences" not in joined
    assert "Footer links" not in joined
