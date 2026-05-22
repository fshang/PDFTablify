"""Tests for PDFTablify core functionality."""

import json
import tempfile
from pathlib import Path

import pytest

from pdf_tablify.config import Config
from pdf_tablify.core import _detect_and_parse, _is_multi_column_kv
from pdf_tablify.export import export_json
from pdf_tablify.parser import (
    HeaderTableParser,
    KeyValueParser,
    MultiColumnKeyValueParser,
    TitleTableParser,
)


class TestHeaderTableParser:
    def test_basic(self):
        rows = [["Name", "Age"], ["Alice", "30"], ["Bob", "25"]]
        result = HeaderTableParser(rows).parse()
        assert result == [
            {"Name": "Alice", "Age": "30"},
            {"Name": "Bob", "Age": "25"},
        ]

    def test_empty(self):
        assert HeaderTableParser([]).parse() == []
        assert HeaderTableParser([["H"]]).parse() == []

    def test_padded_rows(self):
        rows = [["A", "B"], ["x"], ["y", "z", "w"]]
        result = HeaderTableParser(rows).parse()
        assert result == [{"A": "x", "B": ""}, {"A": "y", "B": "z"}]


class TestTitleTableParser:
    def test_basic(self):
        rows = [
            ["Sales Report"],
            ["Product", "Revenue"],
            ["Foo", "100"],
            ["Bar", "200"],
        ]
        result = TitleTableParser(rows).parse()
        assert result["_title"] == "Sales Report"
        assert result["rows"] == [
            {"Product": "Foo", "Revenue": "100"},
            {"Product": "Bar", "Revenue": "200"},
        ]

    def test_too_few_rows(self):
        result = TitleTableParser([["Only"]]).parse()
        assert result["_title"] == ""
        assert result["rows"] == []


class TestKeyValueParser:
    def test_basic(self):
        rows = [["Name", "Alice"], ["Age", "30"], ["City", "NYC"]]
        result = KeyValueParser(rows).parse()
        assert result == [{"Name": "Alice", "Age": "30", "City": "NYC"}]

    def test_trailing_colon(self):
        rows = [["Name:", "Alice"], ["Age:", "30"]]
        result = KeyValueParser(rows).parse()
        assert result == [{"Name": "Alice", "Age": "30"}]


class TestMultiColumnKeyValueParser:
    def test_basic(self):
        rows = [
            ["ID", "101", "ProductID", "P1001", "productDate", "10/3/2005"],
            ["Name", "Alice", "ProductName", "Laptop", "productCode", "PC-10034521"],
            ["others", "1. Mouse\n2. Keyboard\n3. Monitor", "", "", "", ""],
        ]
        result = MultiColumnKeyValueParser(rows).parse()
        assert result == [{
            "ID": "101",
            "ProductID": "P1001",
            "productDate": "10/3/2005",
            "Name": "Alice",
            "ProductName": "Laptop",
            "productCode": "PC-10034521",
            "others": "1. Mouse\n2. Keyboard\n3. Monitor",
        }]

    def test_trailing_colon(self):
        rows = [["Name:", "Alice", "Age:", "30"]]
        result = MultiColumnKeyValueParser(rows).parse()
        assert result == [{"Name": "Alice", "Age": "30"}]


class TestMultiColumnKvDetection:
    def test_detect_multi_column_kv(self):
        rows = [
            ["ID", "101", "ProductID", "P1001", "productDate", "10/3/2005"],
            ["Name", "Alice", "ProductName", "Laptop", "productCode", "PC-10034521"],
            ["others", "1. Mouse\n2. Keyboard", "", "", "", ""],
        ]
        assert _is_multi_column_kv(rows) is True

    def test_not_multi_column_kv_header_table(self):
        rows = [
            ["Product", "Category", "Price", "Stock"],
            ["MacBook Pro", "Laptop", "1999", "45"],
            ["iPhone 15", "Phone", "999", "120"],
            ["iPad Air", "Tablet", "699", "78"],
        ]
        assert _is_multi_column_kv(rows) is False

    def test_not_multi_column_kv_title_table(self):
        rows = [
            ["Q2 2026 Sales Report", "", "", ""],
            ["Region", "Revenue", "Growth", "Target"],
            ["North", "1200000", "12%", "1000000"],
            ["South", "950000", "8%", "900000"],
        ]
        assert _is_multi_column_kv(rows) is False

    def test_not_multi_column_kv_single_pair(self):
        rows = [["A", "1"], ["B", "2"]]
        assert _is_multi_column_kv(rows) is False

    def test_not_multi_column_kv_odd_columns(self):
        rows = [
            ["A", "1", "B"],
            ["C", "2", "D"],
        ]
        assert _is_multi_column_kv(rows) is False

    def test_not_multi_column_kv_all_text_value(self):
        rows = [
            ["Country", "China", "Capital", "Beijing"],
            ["Country", "USA", "Capital", "Washington"],
        ]
        assert _is_multi_column_kv(rows) is False


class TestDetectAndParseIntegration:
    def test_multi_column_kv_detection_in_pipeline(self):
        rows = [
            ["ID", "101", "ProductID", "P1001", "productDate", "10/3/2005"],
            ["Name", "Alice", "ProductName", "Laptop", "productCode", "PC-10034521"],
        ]
        cfg = Config(detect_key_value=True, detect_title=True)
        table_type, table_data = _detect_and_parse(rows, cfg)
        assert table_type == "multi_column_kv"
        assert table_data == [{
            "ID": "101", "ProductID": "P1001", "productDate": "10/3/2005",
            "Name": "Alice", "ProductName": "Laptop", "productCode": "PC-10034521",
        }]

    def test_header_table_not_misidentified(self):
        rows = [
            ["Product", "Category", "Price", "Stock"],
            ["MacBook Pro", "Laptop", "1999", "45"],
            ["iPhone 15", "Phone", "999", "120"],
        ]
        cfg = Config(detect_key_value=True, detect_title=True)
        table_type, _ = _detect_and_parse(rows, cfg)
        assert table_type == "header"

    def test_title_table_not_misidentified(self):
        rows = [
            ["Q2 2026 Sales Report", "", "", ""],
            ["Region", "Revenue", "Growth", "Target"],
            ["North", "1200000", "12%", "1000000"],
        ]
        cfg = Config(detect_key_value=True, detect_title=True)
        table_type, _ = _detect_and_parse(rows, cfg)
        assert table_type == "title"

    def test_detect_disabled(self):
        rows = [
            ["ID", "101", "ProductID", "P1001"],
            ["Name", "Alice", "ProductName", "Laptop"],
        ]
        cfg = Config(detect_key_value=False, detect_title=True)
        table_type, _ = _detect_and_parse(rows, cfg)
        assert table_type == "header"


class TestExport:
    def test_export_json(self):
        data = [{"a": 1, "b": 2}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            export_json(data, path)
            with open(path) as f:
                assert json.load(f) == data
