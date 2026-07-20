"""runtime/crawler/intelligence/markdown.py
Markdown generation from cleaned HTML.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin

from runtime.crawler.core.models import MarkdownResult


class MarkdownGenerationStrategy(ABC):
    """Abstract HTML → Markdown converter."""

    @abstractmethod
    def generate_markdown(
        self,
        html: str,
        base_url: str = "",
        url_paths: Optional[Dict[str, str]] = None,
    ) -> MarkdownResult:
        ...

    def __call__(self, html: str, base_url: str = "") -> MarkdownResult:
        return self.generate_markdown(html, base_url=base_url)


def _fast_urljoin(base: str, url: str) -> str:
    if not base:
        return url
    try:
        return urljoin(base, url)
    except Exception:
        return url


_TAG_MAP = {
    "h1": "# ",
    "h2": "## ",
    "h3": "### ",
    "h4": "#### ",
    "h5": "##### ",
    "h6": "###### ",
    "p": "",
    "li": "- ",
    "strong": "**",
    "b": "**",
    "em": "*",
    "i": "*",
    "code": "`",
    "blockquote": "> ",
}


class DefaultMarkdownGenerator(MarkdownGenerationStrategy):
    """LXML-backed HTML → Markdown converter.

    Produces raw_markdown, markdown_with_citations (numbered references
    for inline links), and references_markdown (the reference list).
    """

    def __init__(
        self,
        content_filter: Optional[object] = None,
        ignore_links: bool = False,
        body_width: int = 0,
    ) -> None:
        self.content_filter = content_filter
        self.ignore_links = ignore_links
        self.body_width = body_width

    def convert_links_to_citations(
        self,
        markdown: str,
        base_url: str = "",
    ) -> Tuple[str, str]:
        refs: List[str] = []
        index: Dict[str, int] = {}

        def _sub(match: re.Match) -> str:
            text = match.group(1).strip()
            href = match.group(2).strip()
            full = _fast_urljoin(base_url, href)
            if full not in index:
                index[full] = len(refs) + 1
                refs.append(f"[{len(refs) + 1}]: {full}")
            return f"[{text}][{index[full]}]"

        with_cites = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _sub, markdown)
        references = "\n".join(refs)
        return with_cites, references

    def generate_markdown(
        self,
        html: str,
        base_url: str = "",
        url_paths: Optional[Dict[str, str]] = None,
    ) -> MarkdownResult:
        try:
            from lxml import html as lhtml
        except Exception:
            return MarkdownResult(raw_markdown="")

        try:
            tree = lhtml.fromstring(html or "<html></html>")
        except Exception:
            return MarkdownResult(raw_markdown="")

        for el in tree.xpath("//script | //style | //noscript"):
            el.getparent().remove(el)

        lines: List[str] = []
        for el in tree.iter():
            if not isinstance(el.tag, str):
                continue
            tag = el.tag.lower()
            text = (el.text or "").strip()
            if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                if text:
                    lines.append(f"{_TAG_MAP[tag]}{text}\n")
            elif tag == "p":
                if text:
                    lines.append(f"{text}\n")
            elif tag == "li":
                if text:
                    lines.append(f"- {text}")
            elif tag == "blockquote":
                if text:
                    lines.append(f"> {text}")
            elif tag in ("strong", "b", "em", "i", "code"):
                if text:
                    marker = _TAG_MAP[tag]
                    lines.append(f"{marker}{text}{marker}")
            elif tag == "a" and not self.ignore_links:
                href = el.get("href", "")
                if text and href:
                    full = _fast_urljoin(base_url, href)
                    lines.append(f"[{text}]({full})")
            elif tag == "img":
                alt = el.get("alt", "")
                src = el.get("src", "")
                if src:
                    full = _fast_urljoin(base_url, src)
                    lines.append(f"![{alt}]({full})")
            elif tag == "br":
                lines.append("")
            elif tag == "hr":
                lines.append("\n---\n")

        raw = "\n".join(lines).strip()
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        with_cites, references = self.convert_links_to_citations(raw, base_url=base_url)

        return MarkdownResult(
            raw_markdown=raw,
            markdown_with_citations=with_cites,
            references_markdown=references,
        )
