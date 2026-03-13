from pathlib import Path

from core.extractor import ProductExtractor


FIXTURE = Path(__file__).parent / "fixtures" / "product_page.html"


def test_product_extractor_reads_fixture_product():
    html = FIXTURE.read_text()
    product = ProductExtractor(html).extract_product("https://example.com/product/1")

    assert product is not None
    assert product.name == "Hackathon Headphones"
    assert str(product.price) == "1299.90"
    assert product.currency == "TRY"
    assert product.stock_status == "In Stock"
