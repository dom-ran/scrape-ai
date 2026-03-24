# scrape-ai

A natural language web scraper powered by Claude. Describe what you want, get structured data.

Instead of writing CSS selectors or XPath queries, just tell `scrape-ai` what data you need in plain English. Claude analyzes the page and extracts exactly what you asked for as clean JSON, CSV, or JSONL.

## Installation

```bash
pip install -e .
```

Set your Anthropic API key:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

## Quick Start

```bash
# Extract product data
scrape-ai "Extract all product names and prices" https://example.com/products

# Save to a file
scrape-ai "Get company name, description, and founding year" https://example.com/about -o companies.json

# CSV output
scrape-ai "Extract article titles, authors, and dates" https://example.com/blog -f csv

# Follow pagination (up to 5 pages)
scrape-ai "Get all job titles and salaries" https://example.com/jobs --pages 5

# Pipe-friendly JSONL
scrape-ai "Extract emails and phone numbers" https://example.com/contact -f jsonl | jq .
```

## CLI Reference

```
Usage: scrape-ai [OPTIONS] QUERY URL

  Extract structured data from any website using natural language.

  QUERY  Plain-English description of the data you want.
  URL    The web page to scrape.

Options:
  -o, --output PATH         Write output to a file instead of stdout.
  -f, --format [json|csv|jsonl]
                            Output format. [default: json]
  -p, --pages INTEGER       Max pages to scrape (pagination). [default: 1]
  -d, --delay FLOAT         Delay between paginated requests in seconds. [default: 1.0]
  -t, --timeout FLOAT       HTTP request timeout in seconds. [default: 30.0]
  -m, --model TEXT          Claude model to use. [default: claude-sonnet-4-20250514]
  --version                 Show the version and exit.
  --help                    Show this message and exit.
```

## Python API

You can also use `scrape-ai` as a library:

```python
import asyncio
from scrape_ai import Scraper, Extractor

async def main():
    scraper = Scraper()
    extractor = Extractor()

    # Fetch and clean the page
    page = await scraper.fetch("https://example.com/products")

    # Extract structured data
    result = extractor.extract(
        query="product names and prices",
        html=page.cleaned_html,
        url=page.url,
    )

    for item in result.data:
        print(item)

asyncio.run(main())
```

## How It Works

1. **Fetch** -- `httpx` fetches the target URL with proper headers, timeouts, and retries.
2. **Clean** -- `BeautifulSoup` strips scripts, styles, nav, footer, hidden elements, and non-content markup. Only meaningful HTML structure is kept (tables, lists, headings, links).
3. **Extract** -- The cleaned HTML and your natural language query are sent to Claude, which infers the data schema and returns structured JSON.
4. **Paginate** -- If `--pages > 1`, the tool detects "next page" links using heuristics (rel="next", aria labels, link text) with a Claude fallback, then repeats steps 1-3.
5. **Export** -- Results are formatted as JSON, CSV, or JSONL and written to stdout or a file.

## Rate Limiting and Ethical Scraping

`scrape-ai` is designed for respectful scraping:

- **Configurable delay** between paginated requests (default: 1 second).
- **Proper User-Agent** string that identifies the tool.
- **Timeout protection** to avoid hanging connections.
- **Page limits** to prevent runaway pagination.

Always check a site's `robots.txt` and terms of service before scraping. Use this tool responsibly.

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -v

# Lint
ruff check src/ tests/
```

## n8n Integration

This tool integrates with [n8n](https://n8n.io) for workflow automation. See the [`n8n/`](./n8n/) directory for importable workflow templates.

For a complete collection of n8n AI workflow templates, see [n8n-ai-workflows](https://github.com/dom-ran/n8n-ai-workflows).

## Contributing

Contributions are welcome. Please open an issue or pull request on [GitHub](https://github.com/dom-ran/scrape-ai).

## License

MIT License. See [LICENSE](LICENSE) for details.
