"""Claude-powered structured data extraction."""

from __future__ import annotations

import json
import re
from typing import Any

import anthropic

from scrape_ai.models import ExtractionResult

EXTRACTION_SYSTEM_PROMPT = """\
You are a precise data-extraction engine. The user will give you:
1. A natural-language description of the data they want.
2. Cleaned HTML from a web page.

Your job:
- Identify every item on the page that matches the user's request.
- Return a JSON object with exactly two keys:
  "fields": a list of the column/field names you inferred from the query.
  "data": a JSON array of objects, one per item, using those field names as keys.
- Normalize values: strip extra whitespace, remove currency symbols from numeric
  prices (but keep the number), convert dates to ISO 8601 where possible.
- If no matching data exists on the page, return {"fields": [], "data": []}.
- Output ONLY the JSON object. No commentary, no markdown fences.\
"""

EXTRACTION_USER_TEMPLATE = """\
Extract the following from the HTML below:

Query: {query}

HTML:
{html}\
"""


class ExtractorError(Exception):
    """Raised when extraction fails."""


class Extractor:
    """Uses Claude to extract structured data from cleaned HTML."""

    def __init__(
        self,
        *,
        model: str = "claude-sonnet-4-20250514",
        api_key: str | None = None,
    ) -> None:
        self.model = model
        # anthropic.Anthropic reads ANTHROPIC_API_KEY from env when api_key is None
        self.client = anthropic.Anthropic(api_key=api_key)

    def extract(
        self,
        *,
        query: str,
        html: str,
        url: str,
        page_number: int = 1,
    ) -> ExtractionResult:
        """Send cleaned HTML to Claude and parse the structured response."""
        user_message = EXTRACTION_USER_TEMPLATE.format(query=query, html=html)

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=EXTRACTION_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
        except anthropic.APIError as exc:
            raise ExtractorError(f"Claude API error: {exc}") from exc

        raw_text = response.content[0].text
        parsed = self._parse_response(raw_text)

        return ExtractionResult(
            url=url,
            data=parsed.get("data", []),
            fields=parsed.get("fields", []),
            page_number=page_number,
        )

    @staticmethod
    def _parse_response(text: str) -> dict[str, Any]:
        """Parse Claude's JSON response, tolerating markdown fences."""
        # Strip markdown code fences if present
        cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip())
        cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            result = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ExtractorError(
                f"Failed to parse Claude response as JSON: {exc}\nRaw response:\n{text}"
            ) from exc

        if not isinstance(result, dict):
            raise ExtractorError(
                f"Expected a JSON object with 'fields' and 'data', got {type(result).__name__}"
            )

        # Accept a bare list as well (treat as data-only)
        if "data" not in result and isinstance(result.get("fields"), list):
            result.setdefault("data", [])
        elif "data" not in result:
            raise ExtractorError(
                "Claude response missing 'data' key. Raw response:\n" + text
            )

        if not isinstance(result["data"], list):
            raise ExtractorError("'data' must be a JSON array")

        return result
