"""Tests for HTML cleaning and fetching logic."""

from __future__ import annotations

import pytest

from scrape_ai.scraper import Scraper


@pytest.fixture
def scraper() -> Scraper:
    return Scraper()


class TestCleanHtml:
    def test_strips_script_tags(self, scraper: Scraper) -> None:
        html = "<html><body><p>Hello</p><script>alert(1)</script></body></html>"
        result = scraper.clean_html(html)
        assert "<script" not in result
        assert "alert" not in result
        assert "Hello" in result

    def test_strips_style_tags(self, scraper: Scraper) -> None:
        html = "<html><body><style>.x{color:red}</style><p>Content</p></body></html>"
        result = scraper.clean_html(html)
        assert "<style" not in result
        assert "color:red" not in result
        assert "Content" in result

    def test_strips_nav_and_footer(self, scraper: Scraper) -> None:
        html = (
            "<html><body>"
            "<nav><a href='/'>Home</a></nav>"
            "<main><p>Article</p></main>"
            "<footer>Copyright</footer>"
            "</body></html>"
        )
        result = scraper.clean_html(html)
        assert "Article" in result
        assert "<nav" not in result
        assert "<footer" not in result

    def test_strips_hidden_elements(self, scraper: Scraper) -> None:
        html = (
            '<html><body>'
            '<div hidden>Secret</div>'
            '<div style="display: none">Also secret</div>'
            '<p>Visible</p>'
            '</body></html>'
        )
        result = scraper.clean_html(html)
        assert "Visible" in result
        assert "Secret" not in result
        assert "Also secret" not in result

    def test_preserves_href_attributes(self, scraper: Scraper) -> None:
        html = (
            '<html><body>'
            '<a href="https://example.com" class="link" id="main">Click</a>'
            '</body></html>'
        )
        result = scraper.clean_html(html)
        assert 'href="https://example.com"' in result
        assert 'class=' not in result
        assert 'id=' not in result

    def test_compresses_whitespace(self, scraper: Scraper) -> None:
        html = "<html><body><p>Hello     world</p>\n\n\n\n\n<p>Next</p></body></html>"
        result = scraper.clean_html(html)
        assert "Hello world" in result
        # No more than two consecutive newlines
        assert "\n\n\n" not in result

    def test_truncates_large_html(self) -> None:
        scraper = Scraper(max_html_size=100)
        html = "<html><body><p>" + "x" * 500 + "</p></body></html>"
        result = scraper.clean_html(html)
        assert len(result.encode("utf-8")) <= 100

    def test_removes_html_comments(self, scraper: Scraper) -> None:
        html = "<html><body><!-- comment --><p>Real</p></body></html>"
        result = scraper.clean_html(html)
        assert "comment" not in result
        assert "Real" in result

    def test_strips_noscript(self, scraper: Scraper) -> None:
        html = "<html><body><noscript>Enable JS</noscript><p>Data</p></body></html>"
        result = scraper.clean_html(html)
        assert "Enable JS" not in result
        assert "Data" in result

    def test_empty_html(self, scraper: Scraper) -> None:
        result = scraper.clean_html("")
        assert result == ""

    def test_preserves_table_structure(self, scraper: Scraper) -> None:
        html = (
            "<html><body>"
            "<table><tr><td>Name</td><td>Price</td></tr>"
            "<tr><td>Widget</td><td>$9.99</td></tr></table>"
            "</body></html>"
        )
        result = scraper.clean_html(html)
        assert "<table>" in result
        assert "Widget" in result
        assert "$9.99" in result
