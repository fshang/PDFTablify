from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Config:
    min_column_spacing: int = 2
    max_empty_rows: int = 3
    detect_title: bool = True
    detect_key_value: bool = True
    header_rows: Optional[int] = None
    footer_rows: Optional[int] = None
    page_range: Optional[str] = None
    password: Optional[str] = None
    ocr_fallback: bool = False
    ocr_lang: str = "eng"

    export_kwargs: dict = field(default_factory=dict)
