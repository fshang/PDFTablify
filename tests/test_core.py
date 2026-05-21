"""Tests for PDFTablify core functionality."""

import json
import tempfile
from pathlib import Path

import pytest

from pdf_tablify.config import Config
from pdf_tablify.export import export_json
from pdf_tablify.parser import HeaderTableParser, KeyValueParser, TitleTableParser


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


class TestExport:
    def test_export_json(self):
        data = [{"a": 1, "b": 2}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            export_json(data, path)
            with open(path) as f:
                assert json.load(f) == data
