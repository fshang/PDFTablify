#!/usr/bin/env python3
"""Example usage of PDFTablify — test all 5 sample PDFs."""

import sys
from pathlib import Path
from typing import Any

from pdf_tablify import parse_pdf_to_json, export_json, export_csv, export_excel


EXAMPLES_DIR = Path(__file__).parent


def test_header_table():
    pdf = EXAMPLES_DIR / "sample_header_table.pdf"
    out = EXAMPLES_DIR / "output_header_table"
    print(f"\n{'='*60}")
    print(f"1. sample_header_table.pdf")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def test_title_table():
    pdf = EXAMPLES_DIR / "sample_title_table.pdf"
    out = EXAMPLES_DIR / "output_title_table"
    print(f"\n{'='*60}")
    print(f"2. sample_title_table.pdf")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def test_kv_table():
    pdf = EXAMPLES_DIR / "sample_kv_table.pdf"
    out = EXAMPLES_DIR / "output_kv_table"
    print(f"\n{'='*60}")
    print(f"3. sample_kv_table.pdf")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def test_complex_report():
    pdf = EXAMPLES_DIR / "sample_complex_report.pdf"
    out = EXAMPLES_DIR / "output_complex_report"
    print(f"\n{'='*60}")
    print(f"4. sample_complex_report.pdf  (no whitespace between cells)")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def test_multi_column_kv():
    pdf = EXAMPLES_DIR / "multi_column_data.pdf"
    out = EXAMPLES_DIR / "output_multi_column_kv"
    print(f"\n{'='*60}")
    print(f"6. multi_column_data.pdf  (multi-column key-value)")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def test_complex_report_whitline():
    pdf = EXAMPLES_DIR / "sample_complex_report_whitline.pdf"
    out = EXAMPLES_DIR / "output_complex_report_whitline"
    print(f"\n{'='*60}")
    print(f"5. sample_complex_report_whitline.pdf  (with whitespace)")
    print(f"{'='*60}")
    data = parse_pdf_to_json(str(pdf))
    _report(data)
    _export_all(data, out)
    return data


def _report(data: list) -> None:
    for i, entry in enumerate(data):
        print(f"\n  Row {i + 1}: {entry}")


def _export_all(data: list, stem: Path) -> None:
    export_json(data, stem.with_suffix(".json"))
    print(f"  -> JSON: {stem.with_suffix('.json')}")
    export_csv(data, stem.with_suffix(".csv"))
    print(f"  -> CSV:  {stem.with_suffix('.csv')}")
    if len(data) == 1:
        export_excel(data, stem.with_suffix(".xlsx"))
        print(f"  -> XLSX: {stem.with_suffix('.xlsx')}")


def main():
    if len(sys.argv) > 1:
        pdf = sys.argv[1]
        out = EXAMPLES_DIR / f"output_{Path(pdf).stem}"
        print(f"\nParsing: {pdf}")
        data = parse_pdf_to_json(pdf)
        _report(data)
        _export_all(data, out)
        return

    test_header_table()
    test_title_table()
    test_kv_table()
    test_complex_report()
    test_complex_report_whitline()
    test_multi_column_kv()

    print(f"\n{'='*60}")
    print("All 6 tests completed. Output files in examples/")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
