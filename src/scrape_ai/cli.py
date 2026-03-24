"""Click CLI for scrape-ai."""

from __future__ import annotations

import asyncio

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from scrape_ai.exporters import export
from scrape_ai.extractor import Extractor, ExtractorError
from scrape_ai.models import ScrapeResult
from scrape_ai.pagination import PaginationDetector
from scrape_ai.scraper import Scraper, ScraperError

console = Console(stderr=True)
output_console = Console()


@click.command()
@click.argument("query")
@click.argument("url")
@click.option(
    "--output", "-o",
    type=click.Path(),
    default=None,
    help="Write output to a file instead of stdout.",
)
@click.option(
    "--format", "-f", "fmt",
    type=click.Choice(["json", "csv", "jsonl"], case_sensitive=False),
    default="json",
    show_default=True,
    help="Output format.",
)
@click.option(
    "--pages", "-p",
    type=click.IntRange(min=1, max=100),
    default=1,
    show_default=True,
    help="Maximum number of pages to scrape (pagination).",
)
@click.option(
    "--delay", "-d",
    type=float,
    default=1.0,
    show_default=True,
    help="Delay in seconds between paginated requests.",
)
@click.option(
    "--timeout", "-t",
    type=float,
    default=30.0,
    show_default=True,
    help="HTTP request timeout in seconds.",
)
@click.option(
    "--model", "-m",
    type=str,
    default="claude-sonnet-4-20250514",
    show_default=True,
    help="Claude model to use for extraction.",
)
@click.version_option(package_name="scrape-ai")
def cli(
    query: str,
    url: str,
    output: str | None,
    fmt: str,
    pages: int,
    delay: float,
    timeout: float,
    model: str,
) -> None:
    """Extract structured data from any website using natural language.

    QUERY is a plain-English description of the data you want, e.g.
    "Extract all product names and prices".

    URL is the web page to scrape.
    """
    try:
        result = asyncio.run(
            _run(
                query=query,
                url=url,
                fmt=fmt,
                pages=pages,
                delay=delay,
                timeout=timeout,
                model=model,
            )
        )
    except (ScraperError, ExtractorError) as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise SystemExit(1) from exc
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted.[/yellow]")
        raise SystemExit(130) from None

    formatted = export(result.data, fmt=fmt, fields=result.fields)

    if output:
        with open(output, "w", encoding="utf-8") as fh:
            fh.write(formatted)
        console.print(f"[green]Wrote {result.total_items} items to {output}[/green]")
    else:
        output_console.print(formatted, highlight=False)

    console.print(
        Panel(
            f"[bold]{result.total_items}[/bold] items extracted from "
            f"[bold]{result.pages_scraped}[/bold] page(s)",
            title="scrape-ai",
            border_style="cyan",
        )
    )


async def _run(
    *,
    query: str,
    url: str,
    fmt: str,
    pages: int,
    delay: float,
    timeout: float,
    model: str,
) -> ScrapeResult:
    scraper = Scraper(timeout=timeout)
    extractor = Extractor(model=model)
    paginator = PaginationDetector(model=model)

    all_data: list[dict] = []
    fields: list[str] = []
    current_url: str | None = url
    pages_scraped = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        for page_num in range(1, pages + 1):
            if current_url is None:
                break

            task = progress.add_task(f"Fetching page {page_num}: {current_url}")

            page = await scraper.fetch(current_url)
            progress.update(task, description=f"Extracting data from page {page_num}...")

            result = extractor.extract(
                query=query,
                html=page.cleaned_html,
                url=page.url,
                page_number=page_num,
            )

            all_data.extend(result.data)
            if result.fields and not fields:
                fields = result.fields
            pages_scraped += 1

            progress.remove_task(task)

            console.print(
                f"  [dim]Page {page_num}:[/dim] {len(result.data)} items from {page.url}"
            )

            # Pagination
            if page_num < pages:
                next_url = paginator.find_next_url(page.raw_html, page.url)
                if next_url and next_url != current_url:
                    current_url = next_url
                    if delay > 0:
                        await asyncio.sleep(delay)
                else:
                    current_url = None

    return ScrapeResult(
        query=query,
        source_url=url,
        total_items=len(all_data),
        pages_scraped=pages_scraped,
        data=all_data,
        fields=fields,
    )
