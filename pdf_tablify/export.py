"""Export parsed data to JSON, Excel, or CSV."""

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


def _is_kv_table(data: List[Dict[str, Any]]) -> bool:
    if len(data) != 1:
        return False
    keys = list(data[0].keys())
    if len(keys) < 2:
        return False
    return True


def _to_kv_rows(data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    result = []
    for row in data:
        for k, v in row.items():
            result.append({"Key": k, "Value": v})
    return result


def export_json(data: List[Dict[str, Any]], path: str | Path, **kwargs) -> None:
    if not data:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, **kwargs)


def export_excel(
    data: List[Dict[str, Any]], path: str | Path, sheet_name: str = "Sheet1", **kwargs
) -> None:
    if not data:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = _to_kv_rows(data) if _is_kv_table(data) else data
    df = pd.DataFrame(out)
    df.to_excel(path, sheet_name=sheet_name, index=False, **kwargs)


def export_csv(data: List[Dict[str, Any]], path: str | Path, **kwargs) -> None:
    if not data:
        return
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = _to_kv_rows(data) if _is_kv_table(data) else data
    df = pd.DataFrame(out)
    df.to_csv(path, index=False, **kwargs)
