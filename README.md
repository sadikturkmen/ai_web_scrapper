# AI Web Scraper

An AI-assisted command-line tool for extracting structured product data from e-commerce pages.

## Project Overview

AI Web Scraper accepts a product page URL and returns a validated product record containing the product name, price, currency, stock status, and source URL. It combines browser automation, deterministic HTML parsing, and Google Gemini-based extraction so that it can work with both conventional and JavaScript-rendered product pages.

The result can be printed as JSON for downstream processing or as a human-readable summary:

```json
{
  "name": "Sample Product",
  "price": "199.99",
  "currency": "TRY",
  "stock_status": "In Stock",
  "url": "https://example.com/product/123"
}
```

## Problem

Product pages do not share a consistent DOM structure. Important information may be rendered dynamically, hidden behind consent overlays, loaded only after scrolling, or surrounded by navigation and promotional content. Selector-only scrapers are therefore brittle, while sending an entire raw page to an AI model adds noise, cost, and unnecessary context.

This project addresses those problems with a focused hybrid pipeline that:

- Renders dynamic pages in a real browser context
- Removes common overlays and triggers lazy-loaded content
- Extracts common product fields with deterministic heuristics
- Sends only relevant, cleaned content chunks to the AI model
- Merges both extraction results into one validated data model

## My Contribution

- Designed and implemented the end-to-end scraping workflow as an asynchronous Python CLI
- Built Playwright browser lifecycle management with configurable timeouts, retries, headless mode, consent handling, and automatic scrolling
- Developed the deterministic product extractor for product titles, prices, currencies, and stock states
- Created the content-cleaning and relevance-scoring pipeline used before AI extraction
- Integrated Google Gemini through LangChain and enforced structured output with Pydantic
- Added field-level merging so deterministic data can complete missing AI fields or keep the scraper useful when AI extraction is unavailable
- Added environment-based configuration, JSON and pretty output modes, user-facing error handling, and lazy imports
- Added automated tests for extraction helpers, AI processing, CLI orchestration, fallback behavior, and smoke scenarios

## Technologies

| Technology | Purpose |
| --- | --- |
| Python 3.10+ | Application and asynchronous orchestration |
| Playwright | Browser automation and JavaScript-rendered page capture |
| Beautiful Soup | HTML parsing, cleanup, and deterministic extraction |
| Pydantic | Product schema validation and JSON serialization |
| LangChain | Prompt composition and structured AI output parsing |
| Google Gemini | AI-assisted extraction from cleaned page content |
| html2text | Conversion of relevant HTML sections to model-friendly Markdown |
| python-dotenv | Local environment variable loading |
| Pytest / pytest-asyncio | Unit, orchestration, and asynchronous testing |

## Methodology / Architecture

```text
CLI input
   |
   v
ScraperSettings
   |
   v
BrowserManager (load -> dismiss overlays -> auto-scroll -> retry)
   |
   v
Captured HTML
   |-------------------------------|
   v                               v
Deterministic extractor       Content preparation
(name, price, stock)          (clean -> score -> convert -> chunk)
   |                               |
   |                               v
   |                          Gemini extraction
   |-------------------------------|
                   |
                   v
          Field-level merge
                   |
                   v
       Pydantic validation -> JSON / pretty output
```

1. The CLI validates runtime options and builds immutable settings from command-line arguments and environment variables.
2. Playwright opens the target page, waits for the DOM, handles common consent elements, scrolls for lazy content, and retries failed loads.
3. The deterministic extractor cleans the HTML and searches metadata, semantic attributes, common product selectors, price patterns, and stock phrases.
4. The AI path removes noisy page chrome, scores product-like sections, converts them to Markdown, and splits them into bounded chunks.
5. Gemini extracts a schema-compatible product record from the prepared chunks.
6. AI output is merged with deterministic output field by field and validated as a `Product` model before being printed.

## Results

- Produces a consistent, schema-validated product payload instead of unstructured page text
- Avoids sending the complete raw page to the model by selecting and chunking relevant product content
- Continues with deterministic results when the API key is missing or AI extraction fails
- Handles common dynamic-page concerns such as lazy loading, cookie overlays, page-load failures, and configurable timeouts
- Supports machine-readable JSON and human-readable terminal output
- Automated test status: **11 passed**

The scraper is intended for product detail pages rather than general-purpose crawling. Sites with CAPTCHAs or advanced bot protection may still prevent complete extraction.

## How to Run

### 1. Create the environment

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
playwright install chromium
```

### 2. Configure the API key

```bash
cp .env.example .env
```

Open `.env` and set:

```dotenv
GOOGLE_API_KEY=your_google_api_key
```

Do not commit `.env`. If a real key has previously been exposed in repository history, revoke or rotate it in Google Cloud.

### 3. Run the scraper

Basic usage:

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
  --output pretty \
  --headless
```

Available options:

| Option | Description |
| --- | --- |
| `url` | Product page URL to scrape |
| `--query`, `-q` | Natural-language extraction instruction |
| `--model` | Override the Gemini model name |
| `--timeout-ms` | Set the page-load timeout in milliseconds |
| `--max-content-chars` | Set the maximum size of each cleaned AI chunk |
| `--output {json,pretty}` | Select the output format |
| `--headless` | Run Chromium without a visible window |
| `--no-headless` | Run Chromium with a visible window |

Run the test suite with:

```bash
pytest
```

## Screenshots or Demo

Example terminal session:

```console
$ python3 main.py "https://example.com/product/123" --output pretty
Name: Sample Product
Price: 199.99
Currency: TRY
Stock: In Stock
URL: https://example.com/product/123
```

No screenshots or recorded demo are currently included in the repository. A terminal recording or GIF can be added here when a representative live target is available.
