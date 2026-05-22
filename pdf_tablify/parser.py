"""Table parsers for different PDF table layouts."""

from typing import Any


def _clean_dict(d: dict) -> dict:
    return {k: v for k, v in d.items() if k}


class HeaderTableParser:
    """First row is header, subsequent rows are data."""

    def __init__(self, rows: list[list[str]]):
        self.rows = rows

    def parse(self) -> list[dict[str, Any]]:
        if not self.rows or len(self.rows) < 2:
            return []

        headers = self.rows[0]
        num_cols = len(headers)

        results: list[dict[str, Any]] = []
        for row in self.rows[1:]:
            while len(row) < num_cols:
                row.append("")
            row = row[:num_cols]
            results.append(_clean_dict(dict(zip(headers, row))))

        return results


class TitleTableParser:
    """First row is title, second row is header, rest is data."""

    def __init__(self, rows: list[list[str]]):
        self.rows = rows

    def parse(self) -> dict[str, Any]:
        if not self.rows or len(self.rows) < 3:
            return {"_title": "", "rows": []}

        title = self.rows[0][0] if self.rows[0] else ""
        headers = self.rows[1]
        num_cols = len(headers)

        results: list[dict[str, Any]] = []
        for row in self.rows[2:]:
            while len(row) < num_cols:
                row.append("")
            row = row[:num_cols]
            results.append(_clean_dict(dict(zip(headers, row))))

        return {"_title": title, "rows": results}


class MultiColumnKeyValueParser:
    """Odd columns are keys, even columns are values (multi-column KV layout)."""

    def __init__(self, rows: list[list[str]]):
        self.rows = rows

    def parse(self) -> list[dict[str, str]]:
        result: dict[str, str] = {}
        for row in self.rows:
            for i in range(0, len(row), 2):
                if i + 1 < len(row):
                    key = row[i].strip().rstrip(":")
                    value = row[i + 1].strip()
                    if key:
                        result[key] = value
        return [result]


class KeyValueParser:
    """Left column is key, right column is value."""

    def __init__(self, rows: list[list[str]]):
        self.rows = rows

    def parse(self) -> list[dict[str, str]]:
        result: dict[str, str] = {}
        for row in self.rows:
            if len(row) >= 2:
                key = row[0].strip().rstrip(":")
                value = " ".join(
                    col.strip() for col in row[1:] if col.strip()
                )
                if key:
                    result[key] = value
        return [result]
