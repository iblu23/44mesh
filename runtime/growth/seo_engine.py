"""
runtime/growth/seo_engine.py
System 15 — Internal Linking Graph Optimizer (growth wrapper).

Provides InternalLinkGraph with page/link management, PageRank equity,
orphan detection, pillar identification, and link suggestion.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple


class SchemaType(Enum):
    ARTICLE = "Article"
    FAQ = "FAQPage"
    MEDICAL_WEBPAGE = "MedicalWebPage"
    LOCAL_BUSINESS = "LocalBusiness"
    PRODUCT = "Product"
    SERVICE = "Service"


@dataclass
class _PageNode:
    url: str
    title: str = ""
    is_pillar: bool = False
    keywords: List[str] = field(default_factory=list)
    inbound: int = 0
    outbound: int = 0


class InternalLinkGraph:
    """In-memory link graph with PageRank computation and link suggestions."""

    def __init__(self) -> None:
        self._nodes: Dict[str, _PageNode] = {}
        self._edges: Dict[str, Set[str]] = defaultdict(set)

    def add_page(self, url: str, title: str = "", is_pillar: bool = False, keywords: Optional[List[str]] = None) -> None:
        self._nodes[url] = _PageNode(url=url, title=title, is_pillar=is_pillar, keywords=keywords or [])

    def add_link(self, source: str, target: str) -> None:
        if source in self._nodes and target in self._nodes:
            self._edges[source].add(target)
            self._nodes[source].outbound += 1
            self._nodes[target].inbound += 1

    def compute_equity(self, iterations: int = 20, damping: float = 0.85) -> Dict[str, float]:
        """Simple PageRank iteration."""
        n = len(self._nodes)
        if n == 0:
            return {}
        equity: Dict[str, float] = {url: 1.0 / n for url in self._nodes}
        for _ in range(iterations):
            new_eq: Dict[str, float] = {}
            for url in self._nodes:
                incoming_sum = sum(equity[src] / max(1, len(self._edges[src])) for src in self._edges if url in self._edges[src])
                new_eq[url] = (1 - damping) / n + damping * incoming_sum
            equity = new_eq
        return equity

    def find_orphaned_pages(self) -> List[str]:
        return [url for url, node in self._nodes.items() if node.inbound == 0]

    def identify_pillars(self) -> List[str]:
        return [url for url, node in self._nodes.items() if node.is_pillar]

    def suggest_links(self, max_suggestions: int = 10) -> List[Dict[str, str]]:
        """Suggest links between pages that share keywords but aren't linked."""
        suggestions: List[Dict[str, str]] = []
        pages = list(self._nodes.values())
        for i, a in enumerate(pages):
            for b in pages[i + 1 :]:
                if b.url in self._edges.get(a.url, set()) or a.url in self._edges.get(b.url, set()):
                    continue
                shared = set(a.keywords) & set(b.keywords)
                if shared:
                    suggestions.append({"from": a.url, "to": b.url, "shared_keywords": ",".join(shared)})
                    if len(suggestions) >= max_suggestions:
                        return suggestions
        return suggestions


def detect_page_schemas(html: str) -> List[Dict[str, str]]:
    """Detect existing Schema.org JSON-LD in page HTML."""
    import json
    import re
    schemas: List[Dict[str, str]] = []
    for match in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.DOTALL):
        try:
            data = json.loads(match)
            if isinstance(data, dict) and "@type" in data:
                schemas.append({"type": data["@type"], "context": data.get("@context", "")})
        except Exception:
            pass
    return schemas


def build_faq_schema(questions: List[Dict[str, str]]) -> Dict[str, Any]:
    """Build a FAQPage JSON-LD schema."""
    main_entity = []
    for qa in questions:
        main_entity.append({
            "@type": "Question",
            "name": qa.get("question", ""),
            "acceptedAnswer": {
                "@type": "Answer",
                "text": qa.get("answer", ""),
            },
        })
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": main_entity,
    }


def validate_schema(schema: Dict[str, Any], schema_type: SchemaType) -> Tuple[bool, List[str]]:
    """Validate a JSON-LD schema against basic requirements."""
    errors: List[str] = []
    if "@context" not in schema:
        errors.append("Missing @context")
    if "@type" not in schema:
        errors.append("Missing @type")
    expected_type = schema_type.value
    if schema.get("@type") != expected_type:
        errors.append(f"Expected @type={expected_type}, got @type={schema.get('@type')}")
    return len(errors) == 0, errors
