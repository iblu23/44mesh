"""runtime/crawler/infrastructure/pdf.py
PDF processor: text + table extraction from PDF bytes/URLs.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PDFPageResult:
    page_number: int
    text: str = ""
    tables: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PDFExtractionResult:
    pages: List[PDFPageResult] = field(default_factory=list)
    total_pages: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class PDFProcessor:
    """Extract text and tables from a PDF.

    Lazy-loads pypdf for text and pdfplumber (if available) for tables.
    Falls back gracefully when neither is installed.
    """

    def __init__(self, extract_tables: bool = True) -> None:
        self.extract_tables = extract_tables

    async def process_bytes(self, pdf_bytes: bytes) -> PDFExtractionResult:
        return await asyncio.to_thread(self._process_bytes_sync, pdf_bytes)

    async def process_url(self, url: str) -> PDFExtractionResult:
        return await asyncio.to_thread(self._process_url_sync, url)

    def _process_url_sync(self, url: str) -> PDFExtractionResult:
        try:
            import urllib.request

            with urllib.request.urlopen(url, timeout=30) as resp:
                return self._process_bytes_sync(resp.read())
        except Exception as exc:
            return PDFExtractionResult(error=str(exc))

    def _process_bytes_sync(self, pdf_bytes: bytes) -> PDFExtractionResult:
        if not pdf_bytes:
            return PDFExtractionResult(error="empty_pdf_bytes")
        try:
            from pypdf import PdfReader
        except Exception:
            try:
                from PyPDF2 import PdfReader
            except Exception as exc:
                return PDFExtractionResult(error=f"no_pdf_library: {exc}")

        try:
            import io
            reader = PdfReader(io.BytesIO(pdf_bytes))
        except Exception as exc:
            return PDFExtractionResult(error=f"pdf_parse_failed: {exc}")

        pages: List[PDFPageResult] = []
        for idx, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            tables: List[Dict[str, Any]] = []
            if self.extract_tables:
                tables = self._extract_tables_for_page(pdf_bytes, idx)
            pages.append(PDFPageResult(page_number=idx + 1, text=text, tables=tables))

        metadata: Dict[str, Any] = {}
        try:
            if reader.metadata:
                metadata = {k: str(v) for k, v in dict(reader.metadata).items()}
        except Exception:
            pass

        return PDFExtractionResult(pages=pages, total_pages=len(pages), metadata=metadata)

    def _extract_tables_for_page(self, pdf_bytes: bytes, page_idx: int) -> List[Dict[str, Any]]:
        try:
            import io
            import pdfplumber
        except Exception:
            return []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                if page_idx >= len(pdf.pages):
                    return []
                page = pdf.pages[page_idx]
                tables = page.extract_tables() or []
                result: List[Dict[str, Any]] = []
                for t in tables:
                    if not t:
                        continue
                    headers = [str(c or "").strip() for c in t[0]] if t[0] else []
                    rows = [[str(c or "").strip() for c in row] for row in t[1:] if any(row)]
                    result.append({"headers": headers, "rows": rows})
                return result
        except Exception:
            return []
