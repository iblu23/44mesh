"""runtime/crawler/intelligence/tables.py
HTML table extraction strategies.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class TableExtractionStrategy(ABC):
    """Abstract table extractor: HTML → list of {headers, rows, caption}."""

    @abstractmethod
    def extract(self, html: str) -> List[Dict[str, Any]]:
        ...

    def __call__(self, html: str) -> List[Dict[str, Any]]:
        return self.extract(html)


class NoTableExtraction(TableExtractionStrategy):
    """No-op extractor."""

    def extract(self, html: str) -> List[Dict[str, Any]]:
        return []


class DefaultTableExtraction(TableExtractionStrategy):
    """LXML-backed table extractor (lazy import).

    Each table becomes a dict with keys: caption (str), headers (list[str]),
    rows (list[list[str]]), summary (str).
    """

    def __init__(self, max_tables: int = 100) -> None:
        self.max_tables = max_tables

    def extract(self, html: str) -> List[Dict[str, Any]]:
        try:
            from lxml import html as lhtml
        except Exception:
            return []

        try:
            tree = lhtml.fromstring(html)
        except Exception:
            return []

        tables: List[Dict[str, Any]] = []
        for el in tree.xpath("//table")[: self.max_tables]:
            caption_els = el.xpath(".//caption")
            caption = caption_els[0].text_content().strip() if caption_els else ""

            header_row = el.xpath(".//thead/tr[1]")
            headers: List[str] = []
            if header_row:
                for th in header_row[0].xpath(".//th"):
                    headers.append(th.text_content().strip())

            body_rows = el.xpath(".//tbody/tr")
            if not body_rows:
                body_rows = el.xpath(".//tr[not(ancestor::thead)]")

            rows: List[List[str]] = []
            for tr in body_rows:
                cells = tr.xpath(".//td | .//th")
                if not cells:
                    continue
                row = [c.text_content().strip() for c in cells]
                if not headers and not rows:
                    headers = row
                    continue
                if any(row):
                    rows.append(row)

            if not headers and rows:
                headers = [f"col_{i}" for i in range(len(rows[0]))]

            summary = f"{len(rows)} rows × {len(headers)} cols"
            tables.append(
                {
                    "caption": caption,
                    "headers": headers,
                    "rows": rows,
                    "summary": summary,
                }
            )

        return tables


class LLMTableExtraction(TableExtractionStrategy):
    """LLM-driven table extraction — stubbed until a provider is wired.

    The FREE TEKNO platform keeps LLM access in subsystem 26 (Model
    Intelligence Router). Until that integration is added, calling
    extract() returns an empty list.
    """

    def __init__(self, provider: Optional[str] = None) -> None:
        self.provider = provider

    def extract(self, html: str) -> List[Dict[str, Any]]:
        return []
