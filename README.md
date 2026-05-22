# PDFTablify

PDFTablify is parse library based on pdfplumber which can parse  PDFs into structured JSON, CSV, or Excel.

## Features

- **Automatic table type detection** — identifies four layouts:
  - **Header table** — first row is header, rest is data
  - **Title table** — first row is title, second row is header; title is prefixed to each column key
  - **Key-Value table** — left column is key, right column is value, merged into one dict
  - **Multi-Column Key-Value table** — even number of columns, odd cols are keys and even cols are values; auto-detected via score-based structural analysis across column pairs and rows
- **Multi-strategy table extraction** — uses pdfplumber's `extract_tables()` with fallback strategies, then char-position-based splitting as last resort
- **Auto-splitting by empty rows** — single PDF page can contain multiple tables separated by blank lines; each is parsed independently
- **Position-aware column detection** — for PDFs without clear visual table borders, falls back to character-level x-position analysis to detect column boundaries

## Installation

```bash
pip install pdfplumber pandas openpyxl
# Optional (future OCR): pdf2image pytesseract
```

Then install the package:

```bash
git clone https://github.com/yourname/PDFTablify.git
cd PDFTablify
pip install -e .
```

## Quick Start

### Python API

```python
from pdf_tablify import parse_pdf_to_json, export_json

data = parse_pdf_to_json("report.pdf")
export_json(data, "output.json")
```

### CLI

```bash
pdf-tablify report.pdf output.json
pdf-tablify report.pdf output.xlsx --format excel
pdf-tablify report.pdf output.csv --format csv --page-range 1-3
```

## API Reference

### `parse_pdf_to_json(pdf_path, config=None, **kwargs)`

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `pdf_path` | `str` | required | Path to input PDF |
| `config` | `Config` | `None` | Configuration object |
| `page_range` | `str` | `None` | e.g. `"1-3,5"` |
| `password` | `str` | `None` | PDF password |

Returns `list[dict]` — each entry is a parsed table row. No metadata fields in the output.

### `export_json(data, path)`
### `export_excel(data, path)`
### `export_csv(data, path)`

### `Config` options

| Field | Default | Description |
|-------|---------|-------------|
| `min_column_spacing` | `2` | Min character gap (points) to detect column boundary |
| `detect_title` | `True` | Auto-detect title tables |
| `detect_key_value` | `True` | Auto-detect key-value tables |
| `page_range` | `None` | Page range string |
| `password` | `None` | PDF password |

## CLI Usage

```
usage: pdf-tablify input_pdf output [--format {json,excel,csv}] [--ocr]
                                    [--page-range PAGE_RANGE]
                                    [--password PASSWORD]
```

## How It Works

### Extraction Strategy (3-layer fallback)

1. **`extract_tables()`** — pdfplumber's default table detection (handles most Excel-exported PDFs)
2. **`extract_tables(text_strategy)`** — text-based vertical/horizontal strategy for PDFs without visible grid lines
3. **Char-position fallback** — extracts character-level position data, detects column boundaries via gap clustering, and splits columns by x-coordinate

### Table Splitting

A single PDF page can contain multiple logical tables. The tool splits extracted tables at empty rows, then parses each sub-table independently.

### Table Type Detection

Detection runs in this priority order:

1. **Key-Value** — all rows have exactly 2 non-empty columns → merged into one dict
2. **Title + KV** — first row has 1 column (title), remaining rows are 2-column KV pairs → title is skipped, rest becomes KV
3. **Title table** — first row has 1 column (title), second row has 3+ columns (header) → each column key is prefixed with `{title}_`
4. **Multi-Column Key-Value** — even column count (≥4), first row shows alternating high/low keyness pattern, pattern holds across all rows → merged into one dict
5. **Header table** — default: first row is column headers, rest is data

The multi-column KV detection uses relative scoring (keyness) to compare each `(left, right)` cell pair, rather than absolute type classification, making it robust to mixed-text scenarios.

### Output Format

- **Header tables**: `[{"Col1": "val1", "Col2": "val2"}, ...]`
- **Title tables**: `[{"Title_Col1": "val1", "Title_Col2": "val2"}, ...]`
- **KV tables**: `[{"key1": "val1", "key2": "val2", ...}]`
- **Multi-Column KV tables**: `[{"key1": "val1", "key3": "val3", ...}]` — keys from all odd columns, values from even columns, merged into one dict


## Output Examples

### Header table (sample_header_table.pdf)
```json
[
  {"Product": "MacBook Pro", "Category": "Laptop", "Price": "1999", "Stock": "45"},
  {"Product": "iPhone 15", "Category": "Phone", "Price": "999", "Stock": "120"}
]
```

### Title table (sample_title_table.pdf)
```json
[
  {"Q2 2026 Sales Report_Region": "North", "Q2 2026 Sales Report_Revenue": "1200000", ...},
  {"Q2 2026 Sales Report_Region": "South", "Q2 2026 Sales Report_Revenue": "950000", ...}
]
```

### Key-Value table (sample_kv_table.pdf)
```json
[
  {
    "Company Name": "Acme Corp",
    "Address": "123 Main Street, New York, NY 10001",
    "Phone": "+1 (555) 123-4567",
    "Email": "contact@acme.com",
    "Tax ID": "12-3456789",
    "Founded": "2005"
  }
]
```

### Multi-Column Key-Value table (multi_column_data.pdf)
```json
[
  {
    "ID": "101",
    "ProductID": "P1001",
    "productDate": "10/3/2005",
    "Name": "Alice",
    "ProductName": "Laptop",
    "productCode": "PC-10034521",
    "others": "1. Mouse\n2. Keyboard\n3. Monitor\n4. Headset\n5. Webcam"
  }
]
```

## Project Structure

```
PDFTablify/
├── pdf_tablify/
│   ├── __init__.py         # Package init, exports parse_pdf_to_json and exporters
│   ├── core.py             # Main logic: multi-strategy extraction, table splitting, detection
│   ├── parser.py           # HeaderTableParser, TitleTableParser, KeyValueParser, MultiColumnKeyValueParser
│   ├── utils.py            # Text cleaning, char-position column detection, row normalization
│   ├── export.py           # export_json / excel / csv
│   └── config.py           # Config dataclass
├── scripts/
│   └── pdf_tablify_cli.py  # CLI entry point
├── examples/
│   ├── run_example.py              # Demo: run all 5 test PDFs
│   ├── sample_header_table.pdf     # Test: standard header table
│   ├── sample_title_table.pdf      # Test: title + header + data
│   ├── sample_kv_table.pdf         # Test: key-value pairs
│   ├── sample_complex_report.pdf   # Test: mixed types, tight columns
│   └── sample_complex_report_whitline.pdf  # Test: mixed types, spaced columns
├── tests/
│   └── test_core.py        # Unit tests for all parsers and exporters
├── requirements.txt
├── setup.py
└── LICENSE
```

## License

MIT
