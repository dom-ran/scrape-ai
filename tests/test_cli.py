"""Tests for CLI argument parsing and basic behavior."""

from __future__ import annotations

from click.testing import CliRunner

from scrape_ai.cli import cli


class TestCliParsing:
    def test_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Extract structured data" in result.output

    def test_version(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_requires_query_and_url(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, [])
        assert result.exit_code != 0

    def test_invalid_format(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["query", "http://x.com", "--format", "xml"])
        assert result.exit_code != 0

    def test_pages_min_bound(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["q", "http://x.com", "--pages", "0"])
        assert result.exit_code != 0

    def test_pages_max_bound(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["q", "http://x.com", "--pages", "101"])
        assert result.exit_code != 0
