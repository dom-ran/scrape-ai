"""HTTP fetching and HTML cleaning."""

from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup, Comment

from scrape_ai.models import PageContent

# Tags that rarely contain useful extractable data
STRIP_TAGS = {
    "script",
    "style",
    "noscript",
    "iframe",
    "svg",
    "path",
    "meta",
    "link",
    "head",
}

# Tags to remove when they appear as top-level navigation/chrome
STRIP_SEMANTIC_TAGS = {"nav", "footer", "header"}

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; scrape-ai/0.1; +https://github.com/dom-ran/scrape-ai)"
)


class ScraperError(Exception):
    """Raised when fetching or cleaning a page fails."""


class Scraper:
    """Async HTTP client that fetches pages and cleans their HTML for extraction."""

    def __init__(
        self,
        *,
        timeout: float = 30.0,
        max_html_size: int = 100_000,
        user_agent: str = DEFAULT_USER_AGENT,
        max_retries: int = 2,
    ) -> None:
        self.timeout = timeout
        self.max_html_size = max_html_size
        self.user_agent = user_agent
        self.max_retries = max_retries

    async def fetch(self, url: str) -> PageContent:
        """Fetch a URL and return cleaned content.

        Retries on transient errors (5xx, timeouts) up to ``max_retries`` times.
        """
        transport = httpx.AsyncHTTPTransport(retries=self.max_retries)
        async with httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True,
            headers={"User-Agent": self.user_agent},
        ) as client:
            try:
                response = await client.get(url)
            except httpx.TimeoutException as exc:
                raise ScraperError(f"Request timed out for {url}") from exc
            except httpx.RequestError as exc:
                raise ScraperError(f"Request failed for {url}: {exc}") from exc

        if response.status_code >= 400:
            raise ScraperError(
                f"HTTP {response.status_code} when fetching {url}"
            )

        raw_html = response.text
        cleaned = self.clean_html(raw_html)

        return PageContent(
            url=str(response.url),
            raw_html=raw_html,
            cleaned_html=cleaned,
            status_code=response.status_code,
        )

    def clean_html(self, html: str) -> str:
        """Strip non-content elements and compress whitespace.

        Returns simplified HTML that retains structural tags (tables, lists,
        headings, links) so Claude can reason about the page layout.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Remove comments
        for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
            comment.extract()

        # Remove unwanted tags entirely
        for tag_name in STRIP_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        # Remove semantic chrome tags
        for tag_name in STRIP_SEMANTIC_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        # Remove hidden elements
        for tag in soup.find_all(attrs={"hidden": True}):
            tag.decompose()
        for tag in soup.find_all(
            attrs={"style": re.compile(r"display\s*:\s*none", re.IGNORECASE)}
        ):
            tag.decompose()

        # Strip all attributes except href (useful for links/pagination)
        for tag in soup.find_all(True):
            allowed = {}
            if tag.get("href"):
                allowed["href"] = tag["href"]
            tag.attrs = allowed

        # Serialize and compress whitespace
        text = soup.decode_contents()
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = text.strip()

        # Truncate to stay within context limits
        if len(text.encode("utf-8")) > self.max_html_size:
            encoded = text.encode("utf-8")[: self.max_html_size]
            text = encoded.decode("utf-8", errors="ignore")

        return text
