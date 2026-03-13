# AI Web Scraper

The first half of this README is in English. The second half continues in Turkish.

## English

### Overview

`AI Web Scraper` is a small CLI project that extracts product data from e-commerce pages.
It combines two approaches:

- A deterministic HTML extractor for fast and cheap first-pass parsing
- An AI fallback for pages where the DOM is noisy or less predictable

The project started with a hackathon mindset, but it now has a cleaner flow, better
error handling, safer configuration, and automated tests.

### What It Does

Given a product URL, the scraper tries to return a structured payload like:

```json
{
  "name": "Sample Product",
  "price": "199.99",
  "currency": "TRY",
  "stock_status": "In Stock",
  "url": "https://example.com/product/123"
}
```

### How It Works

The runtime flow is:

1. Open the page with Playwright
2. Wait for the page to settle
3. Dismiss common cookie/consent overlays
4. Auto-scroll to trigger lazy-loaded content
5. Clean noisy HTML blocks such as nav, footer, script, and unrelated sections
6. Try a heuristic product extractor
7. Prepare focused content chunks for the AI model
8. Merge AI output with deterministic extraction

This makes the scraper more stable than sending the full raw page into a model.

### Project Highlights

- Retry support for unstable page loads
- Configurable model, timeout, output format, and chunk size
- `--headless` / `--no-headless` support
- Lazy runtime imports so `--help` works even before Playwright is installed
- Secret-safe `.env.example`
- Tests for helpers, extraction, orchestration, and smoke cases

### Tech Stack

- Python 3
- Playwright
- BeautifulSoup
- Pydantic
- LangChain + Google Gemini
- Pytest

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Then open `.env` and set a fresh `GOOGLE_API_KEY`.

Important:
The old key that previously lived in the project should be revoked or rotated in Google Cloud.

### Usage

Basic example:

```bash
python3 main.py "https://example.com/product"
```

Full example:

```bash
python3 main.py "https://example.com/product" \
  --query "Extract product name, price, currency, and stock status" \
  --model "gemini-1.5-flash" \
  --timeout-ms 30000 \
  --max-content-chars 12000 \
  --output json \
  --headless
```

### CLI Options

- `url`: target product page
- `--query`, `-q`: natural-language extraction instruction
- `--model`: override AI model name
- `--timeout-ms`: page load timeout
- `--max-content-chars`: maximum size per cleaned AI chunk
- `--output`: `json` or `pretty`
- `--headless`: run browser in headless mode
- `--no-headless`: run browser with a visible window

### Output Modes

`json` output:

```bash
python3 main.py "https://example.com/product" --output json
```

`pretty` output:

```bash
python3 main.py "https://example.com/product" --output pretty
```

### Run Tests

```bash
pytest
```

### Notes

- This project is designed for product detail pages, not general crawling.
- Some sites may still block automation with advanced bot protection.
- If the page is heavily JS-driven, Playwright installation is required for real scraping.

---

## Turkce

### Genel Bakis

`AI Web Scraper`, e-ticaret urun sayfalarindan yapilandirilmis veri cikarmak icin
hazirlanmis kucuk bir komut satiri aracidir.

Projede iki farkli yaklasim birlikte kullanilir:

- Hizli ve maliyeti dusuk bir deterministic HTML extractor
- DOM yapisi karmasik oldugunda devreye giren AI fallback katmani

Proje ilk olarak hackathon ruhuyla baslamis olsa da, su an daha temiz bir akis,
daha iyi hata yonetimi, daha guvenli konfigurasyon ve test kapsami ile ilerliyor.

### Ne Yapar

Bir urun linki verildiginde su tipte bir cikti uretmeye calisir:

```json
{
  "name": "Ornek Urun",
  "price": "199.99",
  "currency": "TRY",
  "stock_status": "In Stock",
  "url": "https://example.com/product/123"
}
```

### Nasil Calisir

Calisma akisinda su adimlar izlenir:

1. Sayfa Playwright ile acilir
2. Sayfanin oturmasi beklenir
3. Cookie ve consent katmanlari temizlenmeye calisilir
4. Lazy-load icerikler gelsin diye otomatik scroll yapilir
5. Navbar, footer, script ve alakasiz bloklar temizlenir
6. Once heuristic extractor ile veri cikarilmaya calisilir
7. AI icin daha hedefli ve temiz icerik parcaciklari hazirlanir
8. Deterministic sonuc ile AI sonucu birlestirilir

Bu sayede tum HTML'i modele oldugu gibi gondermek yerine daha kontrollu ve daha
istikrarli bir extraction akisi elde edilir.

### One Cikan Ozellikler

- Basarisiz sayfa yuklemeleri icin retry destegi
- Model, timeout, output ve chunk boyutu icin esnek ayarlar
- `--headless` ve `--no-headless` secenekleri
- Playwright kurulu olmasa bile `--help` komutunun calisabilmesi
- Guvenli `.env.example` dosyasi
- Helper, extractor, orchestration ve smoke test kapsami

### Teknolojiler

- Python 3
- Playwright
- BeautifulSoup
- Pydantic
- LangChain + Google Gemini
- Pytest

### Kurulum

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

Ardindan `.env` dosyasini acip yeni bir `GOOGLE_API_KEY` tanimla.

Onemli not:
Projede daha once bulunmus olan eski anahtarin Google Cloud tarafinda revoke veya
rotate edilmesi gerekir.

### Kullanim

Temel kullanim:

```bash
python3 main.py "https://example.com/product"
```

Daha detayli kullanim:

```bash
python3 main.py "https://example.com/product" \
  --query "Extract product name, price, currency, and stock status" \
  --model "gemini-1.5-flash" \
  --timeout-ms 30000 \
  --max-content-chars 12000 \
  --output pretty \
  --no-headless
```

### Komut Secenekleri

- `url`: hedef urun sayfasi
- `--query`, `-q`: dogal dil ile extraction istegi
- `--model`: kullanilacak AI modeli
- `--timeout-ms`: sayfa yukleme timeout suresi
- `--max-content-chars`: AI'ya gidecek temiz icerik parcasi boyutu
- `--output`: `json` veya `pretty`
- `--headless`: tarayiciyi gorunmez modda calistirir
- `--no-headless`: tarayiciyi gorunur modda acar

### Testleri Calistirma

```bash
pytest
```

### Notlar

- Bu proje genel web crawling yerine urun detay sayfalarina odaklidir.
- Bazi siteler gelismis bot korumasi kullandigi icin scraping zorlasabilir.
- Cok agir JavaScript kullanan sayfalarda gercek scraping icin Playwright kurulumu gerekir.
