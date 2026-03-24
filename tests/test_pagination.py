"""Tests for pagination detection heuristics."""

from __future__ import annotations

from scrape_ai.pagination import PaginationDetector


class TestHeuristicDetect:
    def test_rel_next(self) -> None:
        html = '<a rel="next" href="/page/2">Next</a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com/page/1")
        assert url == "https://example.com/page/2"

    def test_aria_label_next(self) -> None:
        html = '<a aria-label="Next page" href="/p2">></a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com/p1")
        assert url == "https://example.com/p2"

    def test_link_text_next(self) -> None:
        html = '<a href="/items?page=3">Next</a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com/items?page=2")
        assert url == "https://example.com/items?page=3"

    def test_link_text_chevron(self) -> None:
        for text in ["\u203a", "\u00bb", ">"]:
            html = f'<a href="/next">{text}</a>'
            url = PaginationDetector._heuristic_detect(html, "https://example.com")
            assert url == "https://example.com/next", f"Failed for text={text!r}"

    def test_class_containing_next(self) -> None:
        html = '<a class="btn-next" href="/pg2">2</a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com/pg1")
        assert url == "https://example.com/pg2"

    def test_no_next_link(self) -> None:
        html = '<a href="/about">About</a><a href="/contact">Contact</a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com")
        assert url is None

    def test_relative_url_resolved(self) -> None:
        html = '<a rel="next" href="page/2">Next</a>'
        url = PaginationDetector._heuristic_detect(
            html, "https://example.com/blog/"
        )
        assert url == "https://example.com/blog/page/2"

    def test_next_page_text(self) -> None:
        html = '<a href="/results?p=5">Next Page</a>'
        url = PaginationDetector._heuristic_detect(html, "https://example.com/results?p=4")
        assert url == "https://example.com/results?p=5"
