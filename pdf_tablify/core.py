"""Main logic: open PDF, extract tables, detect type, and parse."""

import re
from typing import Any, List

import pdfplumber

from .config import Config
from .parser import (
    HeaderTableParser,
    KeyValueParser,
    MultiColumnKeyValueParser,
    TitleTableParser,
)
from .utils import (
    clean_table_row,
    detect_column_boundaries,
    is_empty_row,
    normalize_rows,
    split_chars_to_columns,
    strip_trailing_empty_cols,
)


def parse_pdf_to_json(
    pdf_path: str, config: Config | None = None, **kwargs
) -> List[dict[str, Any]]:
    cfg = config or Config(**kwargs)

    with pdfplumber.open(pdf_path, password=cfg.password) as pdf:
        pages = _resolve_pages(pdf.pages, cfg.page_range)

        all_results = []
        for page in pages:
            tables = _extract_tables(page)
            if tables:
                for rows in tables:
                    table_type, table_data = _detect_and_parse(rows, cfg)
                    all_results.extend(_finalize(table_type, table_data))
            else:
                rows = _extract_rows_from_chars(page, cfg)
                if rows:
                    table_type, table_data = _detect_and_parse(rows, cfg)
                    all_results.extend(_finalize(table_type, table_data))

    return all_results


def _extract_tables(page) -> List[List[List[str]]]:
    strategies = [
        {},
        {"vertical_strategy": "text", "horizontal_strategy": "text"},
    ]

    for strategy in strategies:
        raw = page.extract_tables(strategy)
        if raw:
            tables = []
            for table in raw:
                rows = [clean_table_row(r) for r in table]
                rows = strip_trailing_empty_cols(rows)

                sub_tables = _split_by_empty_rows(rows)
                for sub in sub_tables:
                    sub = normalize_rows(sub)
                    if sub:
                        tables.append(sub)
            if tables:
                return tables
    return []


def _split_by_empty_rows(rows: List[List[str]]) -> List[List[List[str]]]:
    sub_tables = []
    current = []
    for row in rows:
        if is_empty_row(row):
            if current:
                sub_tables.append(current)
                current = []
        else:
            current.append(row)
    if current:
        sub_tables.append(current)
    return sub_tables


def _extract_rows_from_chars(page, cfg) -> List[List[str]]:
    chars = page.chars
    if not chars:
        return []

    words = page.extract_words()
    boundaries = _detect_column_boundaries_from_words(words)

    if not boundaries:
        boundaries = detect_column_boundaries(chars, cfg.min_column_spacing)

    lines = {}
    for c in chars:
        top_key = round(c["top"], 0)
        lines.setdefault(top_key, []).append(c)

    all_rows = []
    for top_key in sorted(lines):
        cols = split_chars_to_columns(lines[top_key], boundaries)
        if any(col.strip() for col in cols):
            all_rows.append(cols)

    return normalize_rows(all_rows)


def _detect_column_boundaries_from_words(words: list) -> List[float]:
    lines = {}
    for w in words:
        top_key = round(w["top"], 0)
        lines.setdefault(top_key, []).append(w)

    sorted_lines = sorted(lines.items(), key=lambda kv: len(kv[1]), reverse=True)
    top_lines = sorted_lines[: max(3, len(sorted_lines) // 4)]

    all_midpoints = []
    for top_key, line_words in top_lines:
        line_words = sorted(line_words, key=lambda x: x["x0"])
        gaps = []
        for i in range(len(line_words) - 1):
            gap = line_words[i + 1]["x0"] - line_words[i]["x1"]
            gaps.append(gap)
        large_gaps = [g for g in gaps if g > 12]
        if len(large_gaps) >= 2:
            for i, gap in enumerate(gaps):
                if gap > 12:
                    mid = (line_words[i]["x1"] + line_words[i + 1]["x0"]) / 2.0
                    all_midpoints.append(round(mid, 1))

    if len(all_midpoints) < 2:
        return []

    all_midpoints.sort()
    clusters = []
    current = [all_midpoints[0]]
    for m in all_midpoints[1:]:
        if m - current[-1] <= 10.0:
            current.append(m)
        else:
            clusters.append(sum(current) / len(current))
            current = [m]
    clusters.append(sum(current) / len(current))

    return [round(c, 1) for c in clusters]


def _resolve_pages(pages, page_range: str | None):
    if page_range is None:
        return pages
    indices: list[int] = []
    for part in page_range.split(","):
        if "-" in part:
            start, end = part.split("-")
            indices.extend(range(int(start) - 1, int(end)))
        else:
            indices.append(int(part) - 1)
    return [pages[i] for i in indices if 0 <= i < len(pages)]


def _score_keyness(text: str) -> float:
    """Higher score = more key-like, for relative comparison within a pair."""
    t = text.strip()
    if not t:
        return -999.0

    score = 0.0

    if t.isdigit():
        score -= 3.0
    elif re.match(r'^[\d,.\-]+$', t):
        score -= 2.0
    if re.match(r'\d{1,4}[/\-]\d{1,2}[/\-]\d{1,4}', t):
        score -= 3.0

    if re.search(r'\d', t):
        score -= 0.5

    if t.endswith(':'):
        score += 3.0

    if t[0].isupper():
        score += 1.0
    if ' ' in t:
        score += 1.0
    if t[0].islower() and any(c.isupper() for c in t[1:]):
        score += 2.0

    if 2 <= len(t) <= 25:
        score += 0.5
    elif len(t) > 50:
        score -= 1.0

    return score


def _is_multi_column_kv(rows: List[List[str]]) -> bool:
    if not rows or len(rows) < 2:
        return False

    num_cols = max(len(r) for r in rows)
    if num_cols < 4 or num_cols % 2 != 0:
        return False

    normalized = [r + [''] * (num_cols - len(r)) for r in rows]
    num_pairs = num_cols // 2

    if num_pairs < 2:
        return False

    first = normalized[0]
    first_valid_pairs = 0
    for i in range(0, num_cols, 2):
        left = first[i].strip()
        right = first[i + 1].strip()
        if not left or not right:
            continue
        if _score_keyness(left) > _score_keyness(right):
            first_valid_pairs += 1
        else:
            return False

    if first_valid_pairs < 2:
        return False

    positive_votes = 0
    total_votes = 0

    for row in normalized:
        for i in range(0, num_cols, 2):
            left = row[i].strip()
            right = row[i + 1].strip()
            if not left and not right:
                continue
            total_votes += 1
            ls = _score_keyness(left)
            rs = _score_keyness(right)
            if ls > rs:
                positive_votes += 1
            elif ls < rs:
                positive_votes -= 1

    if total_votes == 0:
        return False

    return positive_votes / total_votes > 0.3


def _detect_and_parse(rows: List[List[str]], cfg: Config):
    if not rows:
        return "header", []

    first = rows[0]
    non_empty_first = sum(1 for c in first if c.strip())

    all_two_col = all(
        sum(1 for c in r if c.strip()) == 2 for r in rows
    )

    if cfg.detect_key_value and all_two_col:
        kv = KeyValueParser(rows).parse()
        if kv:
            return "key_value", kv

    if cfg.detect_key_value and non_empty_first == 1 and len(rows) >= 2:
        rest_all_two = all(
            sum(1 for c in r if c.strip()) == 2 for r in rows[1:]
        )
        if rest_all_two:
            kv = KeyValueParser(rows[1:]).parse()
            if kv:
                return "key_value", kv

    if cfg.detect_title and len(rows) >= 3 and non_empty_first == 1:
        second_non_empty = sum(1 for c in rows[1] if c.strip())
        if second_non_empty >= 3:
            title_parser = TitleTableParser(rows)
            result = title_parser.parse()
            if result["rows"]:
                return "title", result

    if cfg.detect_key_value and _is_multi_column_kv(rows):
        kv = MultiColumnKeyValueParser(rows).parse()
        if kv:
            return "multi_column_kv", kv

    header_parser = HeaderTableParser(rows)
    return "header", header_parser.parse()


def _finalize(table_type: str, table_data: Any) -> List[dict[str, Any]]:
    if table_type == "key_value":
        merged = {}
        for item in table_data:
            merged.update(item)
        return [merged]

    if table_type == "multi_column_kv":
        return table_data

    if table_type == "title":
        title = table_data["_title"]
        rows = []
        for row in table_data["rows"]:
            rows.append({f"{title}_{k}": v for k, v in row.items()})
        return rows

    return table_data
