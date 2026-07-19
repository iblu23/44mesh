"""
runtime/cognition/symbol_registry.py
System 27 — Repository Cognition Engine: Symbol Registry.

Enriched, cross-referenced symbol store built from AST analysis.
Extends the existing runtime/repository/ analyzer output.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple


@dataclass
class CognitiveSymbol:
    symbol_id: str
    name: str
    qualified_name: str
    symbol_type: str
    source_file: str
    start_line: int
    end_line: int
    language: str
    docstring: Optional[str] = None
    decorators: List[str] = field(default_factory=list)
    type_annotations: Dict[str, str] = field(default_factory=dict)
    complexity: int = 1
    is_public: bool = True
    is_exported: bool = False
    call_sites: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class SymbolRegistry:
    """Cross-referenced symbol store with name and file indices."""

    def __init__(self) -> None:
        self._symbols: Dict[str, CognitiveSymbol] = {}
        self._by_name: Dict[str, Set[str]] = {}
        self._by_file: Dict[str, Set[str]] = {}
        self._by_qualified_name: Dict[str, str] = {}

    def register(self, symbol: CognitiveSymbol) -> None:
        self._symbols[symbol.symbol_id] = symbol
        self._by_name.setdefault(symbol.name, set()).add(symbol.symbol_id)
        self._by_file.setdefault(symbol.source_file, set()).add(symbol.symbol_id)
        self._by_qualified_name[symbol.qualified_name] = symbol.symbol_id

    def get(self, symbol_id: str) -> Optional[CognitiveSymbol]:
        return self._symbols.get(symbol_id)

    def get_by_qualified_name(self, qualified_name: str) -> Optional[CognitiveSymbol]:
        sid = self._by_qualified_name.get(qualified_name)
        return self._symbols.get(sid) if sid else None

    def get_by_name(self, name: str) -> List[CognitiveSymbol]:
        ids = self._by_name.get(name, set())
        return [self._symbols[sid] for sid in ids if sid in self._symbols]

    def get_by_file(self, source_file: str) -> List[CognitiveSymbol]:
        ids = self._by_file.get(source_file, set())
        return [self._symbols[sid] for sid in ids if sid in self._symbols]

    def get_all(self) -> List[CognitiveSymbol]:
        return list(self._symbols.values())

    @property
    def total_symbols(self) -> int:
        return len(self._symbols)

    @property
    def total_files(self) -> int:
        return len(self._by_file)

    def cross_reference(self) -> Dict[str, List[str]]:
        refs: Dict[str, List[str]] = {}
        for symbol in self._symbols.values():
            for call_target in symbol.call_sites:
                target = self._by_qualified_name.get(call_target)
                if target:
                    refs.setdefault(symbol.symbol_id, []).append(target)
        return refs

    def clear(self) -> None:
        self._symbols.clear()
        self._by_name.clear()
        self._by_file.clear()
        self._by_qualified_name.clear()
