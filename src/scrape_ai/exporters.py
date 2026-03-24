"""Output formatters for JSON, CSV, and JSONL."""

from __future__ import annotations

import csv
import io
import json
from typing import Any


class ExporterError(Exception):
    """Raised when export fails."""


def to_json(data: list[dict[str, Any]], *, indent: int = 2) -> str:
    """Serialize data as a pretty-printed JSON array."""
    return json.dumps(data, indent=indent, ensure_ascii=False, default=str)


def to_jsonl(data: list[dict[str, Any]]) -> str:
    """Serialize data as newline-delimited JSON (one object per line)."""
    lines = [json.dumps(row, ensure_ascii=False, default=str) for row in data]
    return "\n".join(lines) + ("\n" if lines else "")


def to_csv(data: list[dict[str, Any]], *, fields: list[str] | None = None) -> str:
    """Serialize data as CSV.

    If *fields* is not provided, the union of all keys across rows is used,
    preserving the order they first appear.
    """
    if not data:
        return ""

    if fields is None:
        fields = _infer_fields(data)

    buf = io.StringIO(newline="")
    writer = csv.DictWriter(
        buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(data)
    return buf.getvalue()


def export(
    data: list[dict[str, Any]],
    *,
    fmt: str = "json",
    fields: list[str] | None = None,
) -> str:
    """Dispatch to the correct formatter.

    Args:
        data: List of extracted records.
        fmt: One of ``"json"``, ``"csv"``, or ``"jsonl"``.
        fields: Optional ordered field list (used for CSV headers).

    Returns:
        Formatted string ready to print or write to a file.
    """
    match fmt:
        case "json":
            return to_json(data)
        case "jsonl":
            return to_jsonl(data)
        case "csv":
            return to_csv(data, fields=fields)
        case _:
            raise ExporterError(f"Unknown format: {fmt!r}. Use json, csv, or jsonl.")


def _infer_fields(data: list[dict[str, Any]]) -> list[str]:
    """Collect the union of keys in insertion order."""
    seen: dict[str, None] = {}
    for row in data:
        for key in row:
            seen.setdefault(key, None)
    return list(seen)
