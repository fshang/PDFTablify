"""Utility functions for text cleaning and column operations."""

import re
from typing import List


def clean_line(line: str) -> str:
    if not line or not isinstance(line, str):
        return ""
    return line.strip()


def split_columns(line: str, min_spaces: int = 2) -> List[str]:
    pattern = rf"\s{{{min_spaces},}}"
    cols = re.split(pattern, line.strip())
    return [c.strip() for c in cols if c.strip()]


def is_empty_row(row: List[str]) -> bool:
    return all(cell == "" for cell in row)


def pad_row(row: List[str], target_len: int, fill: str = "") -> List[str]:
    while len(row) < target_len:
        row.append(fill)
    return row


def normalize_rows(rows: List[List[str]]) -> List[List[str]]:
    cleaned = []
    max_len = max((len(r) for r in rows), default=0)
    for r in rows:
        if not is_empty_row(r):
            r = [c.strip() for c in r]
            cleaned.append(pad_row(r, max_len))
    return cleaned


def clean_table_cell(cell: str | None) -> str:
    if cell is None:
        return ""
    return cell.strip()


def clean_table_row(row: tuple) -> List[str]:
    return [clean_table_cell(c) for c in row]


def strip_trailing_empty_cols(rows: List[List[str]]) -> List[List[str]]:
    if not rows:
        return rows
    max_cols = 0
    for row in rows:
        non_empty = 0
        for i in range(len(row) - 1, -1, -1):
            if row[i] != "":
                non_empty = i + 1
                break
        max_cols = max(max_cols, non_empty)
    return [row[:max_cols] for row in rows]


def strip_leading_empty_cols(rows: List[List[str]]) -> List[List[str]]:
    if not rows:
        return rows
    min_start = len(rows[0])
    for row in rows:
        for i, cell in enumerate(row):
            if cell.strip():
                min_start = min(min_start, i)
                break
    return [row[min_start:] for row in rows]


def merge_fragmented_columns(rows: List[List[str]]) -> List[List[str]]:
    if not rows or len(rows[0]) <= 2:
        return rows

    col_usage = [0] * len(rows[0])
    for row in rows:
        for i, cell in enumerate(row):
            if cell.strip():
                col_usage[i] += 1

    total_rows = len(rows)
    merge_pairs = []
    i = 0
    while i < len(col_usage):
        if col_usage[i] > 0 and col_usage[i] < total_rows * 0.5:
            if i > 0 and col_usage[i - 1] > 0:
                merge_pairs.append((i - 1, i))
                col_usage[i] = col_usage[i - 1]
            elif i + 1 < len(col_usage) and col_usage[i + 1] > 0:
                merge_pairs.append((i, i + 1))
                col_usage[i + 1] = col_usage[i]
        i += 1

    if not merge_pairs:
        return rows

    merged = []
    for row in rows:
        new_row = list(row)
        for src, dst in merge_pairs:
            if new_row[dst]:
                if new_row[src]:
                    new_row[src] += new_row[dst]
                else:
                    new_row[src] = new_row[dst]
                new_row[dst] = ""
        merged.append([c for c in new_row if c.strip() or True])
        merged[-1] = [c for i, c in enumerate(new_row) if i not in {d for _, d in merge_pairs}]

    return strip_leading_empty_cols(merged)


def detect_column_boundaries(chars: list, gap_threshold: float = 8.0) -> List[float]:
    lines = {}
    for c in chars:
        top_key = round(c["top"], 0)
        lines.setdefault(top_key, []).append(c)

    all_midpoints = []
    for top_key in sorted(lines):
        line_chars = sorted(lines[top_key], key=lambda x: x["x0"])
        for i in range(len(line_chars) - 1):
            gap = line_chars[i + 1]["x0"] - line_chars[i]["x1"]
            if gap > gap_threshold:
                mid = (line_chars[i]["x1"] + line_chars[i + 1]["x0"]) / 2.0
                all_midpoints.append(round(mid, 1))

    if not all_midpoints:
        return []

    all_midpoints.sort()
    clusters = []
    current_cluster = [all_midpoints[0]]
    for m in all_midpoints[1:]:
        if m - current_cluster[-1] <= 10.0:
            current_cluster.append(m)
        else:
            clusters.append(sum(current_cluster) / len(current_cluster))
            current_cluster = [m]
    clusters.append(sum(current_cluster) / len(current_cluster))

    return [round(c, 1) for c in clusters]


def split_chars_to_columns(chars: list, boundaries: List[float]) -> List[str]:
    if not boundaries:
        text = "".join(c["text"] for c in sorted(chars, key=lambda x: x["x0"]))
        return [text.strip()]

    bounds = [-float("inf")] + boundaries + [float("inf")]
    cols = [""] * (len(bounds) - 1)

    for c in sorted(chars, key=lambda x: (x["x0"], x["x1"])):
        cx = (c["x0"] + c["x1"]) / 2.0
        for i in range(len(bounds) - 1):
            if bounds[i] <= cx < bounds[i + 1]:
                cols[i] += c["text"]
                break

    return [col.strip() for col in cols]
