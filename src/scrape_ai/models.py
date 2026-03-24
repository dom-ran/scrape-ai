"""Pydantic models for scrape-ai."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ScrapeConfig(BaseModel):
    """Configuration for a scraping job."""

    query: str = Field(description="Natural language description of data to extract")
    url: str = Field(description="Target URL to scrape")
    output_format: str = Field(default="json", pattern="^(json|csv|jsonl)$")
    output_file: str | None = Field(default=None, description="Path to write output file")
    max_pages: int = Field(default=1, ge=1, le=100, description="Maximum pages to follow")
    delay: float = Field(default=1.0, ge=0.0, description="Delay between requests in seconds")
    timeout: float = Field(default=30.0, ge=1.0, description="HTTP request timeout in seconds")
    max_html_size: int = Field(
        default=100_000, description="Max cleaned HTML size in bytes sent to Claude"
    )
    model: str = Field(default="claude-sonnet-4-20250514", description="Claude model to use")


class PageContent(BaseModel):
    """Fetched and cleaned page content."""

    url: str
    raw_html: str
    cleaned_html: str
    status_code: int


class ExtractionResult(BaseModel):
    """Result of a Claude extraction from a single page."""

    url: str
    data: list[dict[str, Any]]
    fields: list[str] = Field(default_factory=list)
    page_number: int = 1


class ScrapeResult(BaseModel):
    """Aggregated result across all pages."""

    query: str
    source_url: str
    total_items: int
    pages_scraped: int
    data: list[dict[str, Any]]
    fields: list[str] = Field(default_factory=list)
