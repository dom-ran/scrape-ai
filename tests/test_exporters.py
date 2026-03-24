"""Tests for output formatters."""

from __future__ import annotations

import json

import pytest

from scrape_ai.exporters import ExporterError, export, to_csv, to_json, to_jsonl

SAMPLE_DATA = [
    {"name": "Widget", "price": 9.99},
    {"name": "Gadget", "price": 24.50},
]


class TestToJson:
    def test_basic(self) -> None:
        result = to_json(SAMPLE_DATA)
        parsed = json.loads(result)
        assert parsed == SAMPLE_DATA

    def test_empty_list(self) -> None:
        result = to_json([])
        assert json.loads(result) == []

    def test_unicode(self) -> None:
        data = [{"city": "Zurich"}]
        result = to_json(data)
        assert "Zurich" in result  # not escaped


class TestToJsonl:
    def test_basic(self) -> None:
        result = to_jsonl(SAMPLE_DATA)
        lines = result.strip().split("\n")
        assert len(lines) == 2
        assert json.loads(lines[0]) == {"name": "Widget", "price": 9.99}
        assert json.loads(lines[1]) == {"name": "Gadget", "price": 24.50}

    def test_empty_list(self) -> None:
        result = to_jsonl([])
        assert result == ""

    def test_trailing_newline(self) -> None:
        result = to_jsonl([{"a": 1}])
        assert result.endswith("\n")


class TestToCsv:
    def test_basic(self) -> None:
        result = to_csv(SAMPLE_DATA)
        lines = result.strip().split("\n")
        assert lines[0] == "name,price"
        assert "Widget" in lines[1]
        assert "9.99" in lines[1]

    def test_empty_list(self) -> None:
        result = to_csv([])
        assert result == ""

    def test_explicit_fields(self) -> None:
        result = to_csv(SAMPLE_DATA, fields=["price", "name"])
        header = result.strip().split("\n")[0]
        assert header == "price,name"

    def test_missing_keys_in_some_rows(self) -> None:
        data = [
            {"name": "A", "price": 1},
            {"name": "B"},
        ]
        result = to_csv(data)
        lines = result.strip().split("\n")
        assert len(lines) == 3  # header + 2 rows
        # Second data row should have empty price
        assert lines[2] == "B,"

    def test_field_order_preserved(self) -> None:
        data = [{"z": 1, "a": 2, "m": 3}]
        result = to_csv(data)
        header = result.strip().split("\n")[0]
        assert header == "z,a,m"


class TestExportDispatch:
    def test_json_format(self) -> None:
        result = export(SAMPLE_DATA, fmt="json")
        assert json.loads(result) == SAMPLE_DATA

    def test_jsonl_format(self) -> None:
        result = export(SAMPLE_DATA, fmt="jsonl")
        lines = result.strip().split("\n")
        assert len(lines) == 2

    def test_csv_format(self) -> None:
        result = export(SAMPLE_DATA, fmt="csv")
        assert "name,price" in result

    def test_csv_with_fields(self) -> None:
        result = export(SAMPLE_DATA, fmt="csv", fields=["price", "name"])
        header = result.strip().split("\n")[0]
        assert header == "price,name"

    def test_unknown_format_raises(self) -> None:
        with pytest.raises(ExporterError, match="Unknown format"):
            export(SAMPLE_DATA, fmt="xml")
