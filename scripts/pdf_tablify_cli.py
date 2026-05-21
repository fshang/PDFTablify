#!/usr/bin/env python3
"""CLI tool for PDFTablify."""

import argparse
import sys
from pathlib import Path

from pdf_tablify import parse_pdf_to_json, export_json, export_excel, export_csv


def main():
    parser = argparse.ArgumentParser(
        description="Parse text-based PDF tables into structured output."
    )
    parser.add_argument("input_pdf", type=str, help="Path to input PDF file")
    parser.add_argument("output", type=str, help="Path to output file")
    parser.add_argument(
        "--format",
        type=str,
        choices=["json", "excel", "csv"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument("--ocr", action="store_true", help="Enable OCR fallback (future)")
    parser.add_argument(
        "--page-range", type=str, default=None, help="Page range, e.g. 1-3,5"
    )
    parser.add_argument("--password", type=str, default=None, help="PDF password")

    args = parser.parse_args()

    if not Path(args.input_pdf).is_file():
        print(f"Error: file not found: {args.input_pdf}", file=sys.stderr)
        sys.exit(1)

    print(f"Parsing PDF: {args.input_pdf}")

    data = parse_pdf_to_json(
        args.input_pdf, page_range=args.page_range, password=args.password
    )

    if not data:
        print("No data found in PDF.")
        sys.exit(0)

    exporters = {
        "json": export_json,
        "excel": export_excel,
        "csv": export_csv,
    }
    exporters[args.format](data, args.output)

    record_count = sum(
        len(d) if isinstance(d, list) else 1 for d in data
    )
    print(f"Exported {len(data)} table(s) to {args.output}")


if __name__ == "__main__":
    main()
