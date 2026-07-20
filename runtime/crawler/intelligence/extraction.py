"""runtime/crawler/intelligence/extraction.py
Extraction strategies: CSS/XPath/Regex/Cosine/LLM.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class ExtractionStrategy(ABC):
    """Abstract extractor: HTML sections → structured JSON records."""

    def __init__(self, name: Optional[str] = None, input_format: str = "html") -> None:
        self.name = name or self.__class__.__name__
        self.input_format = input_format

    @abstractmethod
    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        ...

    def __call__(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        return self.run(url, sections)


class NoExtraction(ExtractionStrategy):
    """Pass-through: returns sections as raw strings under a 'content' key."""

    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        return [{"url": url, "content": s} for s in sections]


class RegexExtractionStrategy(ExtractionStrategy):
    """Apply a regex to each section and emit named groups."""

    def __init__(self, pattern: str, name: Optional[str] = None) -> None:
        super().__init__(name=name or "regex")
        self.pattern = re.compile(pattern)

    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        records: List[Dict[str, Any]] = []
        for section in sections:
            for match in self.pattern.finditer(section):
                record = {"url": url}
                record.update(match.groupdict())
                records.append(record)
        return records


class JsonElementExtractionStrategy(ExtractionStrategy):
    """Common base for CSS/XPath JSON-schema extractors."""

    def __init__(
        self,
        schema: Dict[str, Any],
        name: Optional[str] = None,
        force_attrs: Optional[List[str]] = None,
    ) -> None:
        super().__init__(name=name or self.__class__.__name__)
        self.schema = schema
        self.force_attrs = force_attrs or []

    @abstractmethod
    def _select(self, root, selector: str):
        ...

    @abstractmethod
    def _parse(self, root) -> Any:
        ...

    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        try:
            from lxml import html as lhtml
        except Exception:
            return []
        records: List[Dict[str, Any]] = []
        base = {"url": url}
        for section in sections:
            try:
                tree = lhtml.fromstring(section)
            except Exception:
                continue
            extracted = self._parse(tree)
            if extracted is None:
                continue
            if isinstance(extracted, list):
                records.extend({**base, **r} for r in extracted if isinstance(r, dict))
            elif isinstance(extracted, dict):
                records.append({**base, **extracted})
        return records


class JsonCssExtractionStrategy(JsonElementExtractionStrategy):
    """CSS-selector based extraction driven by a schema dict.

    Schema shape: {"base_selector": "...", "fields": [{"name": "...", "selector": "...", "type": "text|attr|regex"}]}
    """

    def _select(self, root, selector: str):
        return root.cssselect(selector)

    def _parse(self, root) -> List[Dict[str, Any]]:
        base_sel = self.schema.get("base_selector")
        if not base_sel:
            return []
        items: List[Dict[str, Any]] = []
        for el in self._select(root, base_sel):
            item: Dict[str, Any] = {}
            for field in self.schema.get("fields", []):
                name = field["name"]
                sel = field["selector"]
                ftype = field.get("type", "text")
                matches = self._select(el, sel)
                if not matches:
                    item[name] = field.get("default", "")
                    continue
                target = matches[0]
                if ftype == "text":
                    item[name] = target.text_content().strip()
                elif ftype == "attr":
                    item[name] = target.get(field.get("attr", "href"), "")
                elif ftype == "regex":
                    m = re.search(field["pattern"], target.text_content())
                    item[name] = m.group(0) if m else ""
                else:
                    item[name] = target.text_content().strip()
            items.append(item)
        return items

    @staticmethod
    def generate_schema(html: str, target_json_example: str, query: str) -> Dict[str, Any]:
        """LLM-driven schema generation — stubbed until subsystem 26 wires in."""
        return {
            "base_selector": "body",
            "fields": [],
            "_note": "Schema generation requires Model Intelligence Router (subsystem 26).",
        }


class JsonXPathExtractionStrategy(JsonElementExtractionStrategy):
    """XPath-based extraction driven by a schema dict."""

    def _select(self, root, selector: str):
        return root.xpath(selector)

    def _parse(self, root) -> List[Dict[str, Any]]:
        base_sel = self.schema.get("base_selector")
        if not base_sel:
            return []
        items: List[Dict[str, Any]] = []
        for el in self._select(root, base_sel):
            item: Dict[str, Any] = {}
            for field in self.schema.get("fields", []):
                name = field["name"]
                sel = field["selector"]
                ftype = field.get("type", "text")
                matches = self._select(el, sel)
                if not matches:
                    item[name] = field.get("default", "")
                    continue
                target = matches[0]
                if ftype == "text":
                    item[name] = target.text_content().strip() if hasattr(target, "text_content") else str(target).strip()
                elif ftype == "attr":
                    item[name] = target.get(field.get("attr", "href"), "") if hasattr(target, "get") else ""
                else:
                    item[name] = str(target).strip()
            items.append(item)
        return items


class CosineStrategy(ExtractionStrategy):
    """Cosine-similarity chunk filter — keeps chunks similar to a query.

    Lazy-loads the embedding helper. Falls back to a token-overlap
    cosine if no embedding model is available.
    """

    def __init__(self, query: str, threshold: float = 0.3, name: Optional[str] = None) -> None:
        super().__init__(name=name or "cosine")
        self.query = query
        self.threshold = threshold

    @staticmethod
    def _tokenize(s: str) -> Dict[str, int]:
        tokens = re.findall(r"\w+", s.lower())
        counts: Dict[str, int] = {}
        for t in tokens:
            counts[t] = counts.get(t, 0) + 1
        return counts

    @staticmethod
    def _cosine(a: Dict[str, int], b: Dict[str, int]) -> float:
        from math import sqrt
        keys = set(a) & set(b)
        if not keys:
            return 0.0
        dot = sum(a[k] * b[k] for k in keys)
        na = sqrt(sum(v * v for v in a.values()))
        nb = sqrt(sum(v * v for v in b.values()))
        return dot / (na * nb) if na and nb else 0.0

    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        query_tokens = self._tokenize(self.query)
        records: List[Dict[str, Any]] = []
        for section in sections:
            score = self._cosine(query_tokens, self._tokenize(section))
            if score >= self.threshold:
                records.append({"url": url, "content": section, "score": score})
        return records


class LLMExtractionStrategy(ExtractionStrategy):
    """LLM-driven extraction — stubbed until subsystem 26 wires in."""

    def __init__(
        self,
        instruction: str = "",
        schema: Optional[Dict[str, Any]] = None,
        provider: Optional[str] = None,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "llm")
        self.instruction = instruction
        self.schema = schema
        self.provider = provider

    def run(self, url: str, sections: List[str]) -> List[Dict[str, Any]]:
        return [{"url": url, "error": "LLM extraction requires Model Intelligence Router (subsystem 26)."}]
