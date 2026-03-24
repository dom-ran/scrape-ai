"""Tests for the Claude extraction layer (mocked API)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from scrape_ai.extractor import Extractor, ExtractorError


def _mock_response(text: str) -> MagicMock:
    """Create a mock Anthropic message response."""
    content_block = MagicMock()
    content_block.text = text
    response = MagicMock()
    response.content = [content_block]
    return response


class TestExtractor:
    def test_basic_extraction(self) -> None:
        response_json = (
            '{"fields": ["name", "price"], '
            '"data": [{"name": "Widget", "price": "9.99"}]}'
        )
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response(response_json)
            mock_cls.return_value = mock_client

            extractor = Extractor()
            result = extractor.extract(
                query="product names and prices",
                html="<p>Widget $9.99</p>",
                url="https://example.com",
            )

        assert result.data == [{"name": "Widget", "price": "9.99"}]
        assert result.fields == ["name", "price"]
        assert result.url == "https://example.com"
        assert result.page_number == 1

    def test_handles_markdown_fences(self) -> None:
        response_json = (
            '```json\n'
            '{"fields": ["title"], "data": [{"title": "Hello"}]}\n'
            '```'
        )
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response(response_json)
            mock_cls.return_value = mock_client

            extractor = Extractor()
            result = extractor.extract(
                query="titles", html="<h1>Hello</h1>", url="https://example.com"
            )

        assert result.data == [{"title": "Hello"}]

    def test_empty_results(self) -> None:
        response_json = '{"fields": [], "data": []}'
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response(response_json)
            mock_cls.return_value = mock_client

            extractor = Extractor()
            result = extractor.extract(
                query="prices", html="<p>No products here</p>", url="https://example.com"
            )

        assert result.data == []
        assert result.fields == []

    def test_invalid_json_raises(self) -> None:
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response("not json at all")
            mock_cls.return_value = mock_client

            extractor = Extractor()
            with pytest.raises(ExtractorError, match="Failed to parse"):
                extractor.extract(
                    query="stuff", html="<p>x</p>", url="https://example.com"
                )

    def test_missing_data_key_raises(self) -> None:
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response('{"name": "oops"}')
            mock_cls.return_value = mock_client

            extractor = Extractor()
            with pytest.raises(ExtractorError, match="missing 'data'"):
                extractor.extract(
                    query="stuff", html="<p>x</p>", url="https://example.com"
                )

    def test_page_number_passed_through(self) -> None:
        response_json = '{"fields": ["x"], "data": [{"x": 1}]}'
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response(response_json)
            mock_cls.return_value = mock_client

            extractor = Extractor()
            result = extractor.extract(
                query="x", html="<p>1</p>", url="https://example.com", page_number=3
            )

        assert result.page_number == 3

    def test_multiple_items(self) -> None:
        response_json = (
            '{"fields": ["name"], "data": ['
            '{"name": "A"}, {"name": "B"}, {"name": "C"}]}'
        )
        with patch("scrape_ai.extractor.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = _mock_response(response_json)
            mock_cls.return_value = mock_client

            extractor = Extractor()
            result = extractor.extract(
                query="names", html="<ul><li>A</li><li>B</li><li>C</li></ul>",
                url="https://example.com",
            )

        assert len(result.data) == 3
        assert [r["name"] for r in result.data] == ["A", "B", "C"]
