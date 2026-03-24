"""Pagination detection and URL following."""

from __future__ import annotations

import json
import re
from urllib.parse import urljoin

import anthropic
from bs4 import BeautifulSoup

# Common selectors / link text for "next page"
_NEXT_PATTERNS = re.compile(
    r"(next|next\s*page|next\s*›|next\s*»|›|»|>|→|older\s*posts)",
    re.IGNORECASE,
)

PAGINATION_SYSTEM_PROMPT = """\
You are a pagination detector. Given HTML from a web page, find the URL for the
next page of results.

Rules:
- Return ONLY a JSON object: {"next_url": "<url>"} or {"next_url": null}.
- The URL can be relative or absolute.
- If there is no next page, return {"next_url": null}.
- Output only JSON, no markdown fences, no commentary.\
"""


class PaginationDetector:
    """Detects the 'next page' link on a page using heuristics and Claude fallback."""

    def __init__(
        self,
        *,
        model: str = "claude-sonnet-4-20250514",
        api_key: str | None = None,
    ) -> None:
        self.model = model
        self.client = anthropic.Anthropic(api_key=api_key)

    def find_next_url(self, html: str, current_url: str) -> str | None:
        """Return the absolute next-page URL, or None if there is no next page.

        First tries cheap heuristic detection; falls back to Claude if that fails.
        """
        url = self._heuristic_detect(html, current_url)
        if url is not None:
            return url
        return self._claude_detect(html, current_url)

    @staticmethod
    def _heuristic_detect(html: str, current_url: str) -> str | None:
        """Look for common next-page link patterns."""
        soup = BeautifulSoup(html, "html.parser")

        # Check rel="next"
        link = soup.find("a", attrs={"rel": "next"})
        if link and link.get("href"):
            return urljoin(current_url, link["href"])

        # Check aria-label="next" or aria-label containing "next"
        link = soup.find("a", attrs={"aria-label": re.compile(r"next", re.IGNORECASE)})
        if link and link.get("href"):
            return urljoin(current_url, link["href"])

        # Check link text
        for a_tag in soup.find_all("a", href=True):
            text = a_tag.get_text(strip=True)
            if _NEXT_PATTERNS.fullmatch(text):
                return urljoin(current_url, a_tag["href"])

        # Check class/id containing "next"
        for a_tag in soup.find_all("a", href=True):
            classes = " ".join(a_tag.get("class", []))
            tag_id = a_tag.get("id", "")
            if re.search(r"next", classes + " " + tag_id, re.IGNORECASE):
                return urljoin(current_url, a_tag["href"])

        return None

    def _claude_detect(self, html: str, current_url: str) -> str | None:
        """Ask Claude to find the next-page URL when heuristics fail."""
        # Truncate HTML to keep the prompt reasonable
        truncated = html[:50_000]

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=256,
                system=PAGINATION_SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": f"Current URL: {current_url}\n\nHTML:\n{truncated}",
                    }
                ],
            )
        except anthropic.APIError:
            return None

        raw = response.content[0].text.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None

        next_url = parsed.get("next_url")
        if next_url:
            return urljoin(current_url, next_url)
        return None
