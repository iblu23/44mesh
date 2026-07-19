"""
runtime/repository/indexer.py
Symbol indexing with cross-references.

Implements:
- Symbol table management
- Cross-reference tracking
- Definition and usage lookup
- Symbol search by name and type
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import Result


# =============================================================================
# Symbol Types
# =============================================================================

class SymbolType(str, Enum):
    """Types of symbols in the codebase."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    CONSTANT = "constant"
    PARAMETER = "parameter"
    PROPERTY = "property"
    IMPORT = "import"
    TYPE_ALIAS = "type_alias"


# =============================================================================
# Reference Types
# =============================================================================

class ReferenceType(str, Enum):
    """Types of symbol references."""

    DEFINITION = "definition"
    DECLARATION = "declaration"
    USAGE = "usage"
    CALL = "call"
    IMPORT = "import"
    INHERITANCE = "inheritance"
    OVERRIDE = "override"


# =============================================================================
# Symbol Info
# =============================================================================

@dataclass
class SymbolInfo:
    """Information about a symbol."""

    symbol_id: str
    name: str
    full_name: str
    symbol_type: SymbolType
    file_path: str
    start_line: int
    end_line: int
    start_column: int = 0
    end_column: int = 0
    docstring: str = ""
    signature: str = ""  # For functions/methods
    parent_id: Optional[str] = None
    children: List[str] = field(default_factory=list)
    visibility: str = "public"  # public, private, protected
    is_exported: bool = False
    metadata: Dict[str, any] = field(default_factory=dict)

    def get_qualified_name(self) -> str:
        """Get fully qualified name."""
        return self.full_name


# =============================================================================
# Cross Reference
# =============================================================================

@dataclass
class CrossReference:
    """Reference from one symbol to another."""

    ref_id: str
    source_id: str  # Symbol making the reference
    target_id: str  # Symbol being referenced
    reference_type: ReferenceType
    file_path: str
    line: int
    column: int = 0
    context: str = ""  # Surrounding code context


# =============================================================================
# Symbol Index
# =============================================================================

class SymbolIndex:
    """Index of all symbols in the repository."""

    def __init__(self) -> None:
        self._symbols: Dict[str, SymbolInfo] = {}
        self._references: Dict[str, List[CrossReference]] = {}  # symbol_id -> references
        self._reverse_refs: Dict[str, List[CrossReference]] = {}  # symbol_id -> reverse references
        self._name_index: Dict[str, Set[str]] = {}  # name -> symbol_ids
        self._file_index: Dict[str, Set[str]] = {}  # file_path -> symbol_ids
        self._lock = threading.Lock()

    def add_symbol(self, symbol: SymbolInfo) -> None:
        """Add a symbol to the index."""
        with self._lock:
            self._symbols[symbol.symbol_id] = symbol

            # Index by name
            if symbol.name not in self._name_index:
                self._name_index[symbol.name] = set()
            self._name_index[symbol.name].add(symbol.symbol_id)

            # Index by file
            if symbol.file_path not in self._file_index:
                self._file_index[symbol.file_path] = set()
            self._file_index[symbol.file_path].add(symbol.symbol_id)

            # Initialize reference lists
            if symbol.symbol_id not in self._references:
                self._references[symbol.symbol_id] = []
            if symbol.symbol_id not in self._reverse_refs:
                self._reverse_refs[symbol.symbol_id] = []

    def get_symbol(self, symbol_id: str) -> Optional[SymbolInfo]:
        """Get symbol by ID."""
        return self._symbols.get(symbol_id)

    def find_by_name(self, name: str) -> List[SymbolInfo]:
        """Find symbols by name."""
        with self._lock:
            symbol_ids = self._name_index.get(name, set())
            return [self._symbols[sid] for sid in symbol_ids if sid in self._symbols]

    def find_by_file(self, file_path: str) -> List[SymbolInfo]:
        """Find symbols in a file."""
        with self._lock:
            symbol_ids = self._file_index.get(file_path, set())
            return [self._symbols[sid] for sid in symbol_ids if sid in self._symbols]

    def search(self, pattern: str, symbol_type: Optional[SymbolType] = None) -> List[SymbolInfo]:
        """Search symbols by pattern."""
        results = []
        pattern_lower = pattern.lower()

        with self._lock:
            for symbol in self._symbols.values():
                if pattern_lower in symbol.name.lower():
                    if symbol_type is None or symbol.symbol_type == symbol_type:
                        results.append(symbol)

        return results

    def add_reference(self, ref: CrossReference) -> None:
        """Add a cross-reference."""
        with self._lock:
            # Forward reference (source -> target)
            if ref.source_id not in self._references:
                self._references[ref.source_id] = []
            self._references[ref.source_id].append(ref)

            # Reverse reference (target <- source)
            if ref.target_id not in self._reverse_refs:
                self._reverse_refs[ref.target_id] = []
            self._reverse_refs[ref.target_id].append(ref)

    def get_references(self, symbol_id: str) -> List[CrossReference]:
        """Get all references from a symbol."""
        return self._references.get(symbol_id, [])

    def get_reverse_references(self, symbol_id: str) -> List[CrossReference]:
        """Get all references to a symbol (usages)."""
        return self._reverse_refs.get(symbol_id, [])

    def get_usages(self, symbol_id: str) -> List[CrossReference]:
        """Get all usages of a symbol."""
        refs = self.get_reverse_references(symbol_id)
        return [r for r in refs if r.reference_type == ReferenceType.USAGE]

    def get_definitions(self, symbol_id: str) -> List[CrossReference]:
        """Get all definitions of a symbol."""
        refs = self.get_references(symbol_id)
        return [r for r in refs if r.reference_type == ReferenceType.DEFINITION]

    def remove_symbol(self, symbol_id: str) -> bool:
        """Remove a symbol and its references."""
        with self._lock:
            symbol = self._symbols.pop(symbol_id, None)
            if not symbol:
                return False

            # Remove from indices
            self._name_index.get(symbol.name, set()).discard(symbol_id)
            self._file_index.get(symbol.file_path, set()).discard(symbol_id)

            # Remove references
            self._references.pop(symbol_id, None)
            self._reverse_refs.pop(symbol_id, None)

            # Remove references to this symbol
            for refs in self._references.values():
                refs[:] = [r for r in refs if r.target_id != symbol_id]
            for refs in self._reverse_refs.values():
                refs[:] = [r for r in refs if r.source_id != symbol_id]

            return True

    def get_exports(self, file_path: str) -> List[SymbolInfo]:
        """Get exported symbols from a file."""
        symbols = self.find_by_file(file_path)
        return [s for s in symbols if s.is_exported]

    def get_children(self, parent_id: str) -> List[SymbolInfo]:
        """Get child symbols."""
        parent = self._symbols.get(parent_id)
        if not parent:
            return []

        return [self._symbols[sid] for sid in parent.children if sid in self._symbols]

    def get_stats(self) -> Dict[str, any]:
        """Get index statistics."""
        with self._lock:
            symbol_types: Dict[str, int] = {}
            for symbol in self._symbols.values():
                t = symbol.symbol_type.value
                symbol_types[t] = symbol_types.get(t, 0) + 1

            return {
                "total_symbols": len(self._symbols),
                "total_references": sum(len(refs) for refs in self._references.values()),
                "symbol_types": symbol_types,
                "files_indexed": len(self._file_index),
            }

    def index_file(self, file_path: Path, parse_result: Any) -> None:
        """Index symbols from a parsed file.

        Raises NotImplementedError — callers must integrate with an AST parser
        before invoking this method.
        """
        raise NotImplementedError(
            "index_file requires AST parser integration. "
            "Use build_from_code() for regex-based indexing instead."
        )

    # =============================================================================
    # Incremental Indexing Support
    # =============================================================================

    def remove_file_symbols(self, file_path: str) -> int:
        """Remove all symbols from a specific file.

        Returns the number of symbols removed.
        """
        with self._lock:
            symbol_ids = self._file_index.get(file_path, set()).copy()
            count = 0

            for symbol_id in symbol_ids:
                if self.remove_symbol(symbol_id):
                    count += 1

            # Clean up file index
            self._file_index.pop(file_path, None)
            return count

    def reindex_file(self, file_path: str, parse_result: Any, parser) -> int:
        """
        Re-index a file by removing old symbols and adding new ones.

        Args:
            file_path: Path to the file
            parse_result: ParseResult from AST parser
            parser: LanguageParser instance for symbol extraction

        Returns:
            Number of symbols indexed
        """
        # Remove old symbols
        self.remove_file_symbols(file_path)

        # Extract and add new symbols
        symbols = parser.extract_symbols(parse_result)
        for symbol in symbols:
            self.add_symbol(symbol)

        return len(symbols)

    def get_file_symbol_count(self, file_path: str) -> int:
        """Get number of symbols in a file."""
        with self._lock:
            return len(self._file_index.get(file_path, set()))

    def get_symbols_by_type(self, symbol_type: SymbolType) -> List[SymbolInfo]:
        """Get all symbols of a specific type."""
        with self._lock:
            return [s for s in self._symbols.values() if s.symbol_type == symbol_type]

    def clear(self) -> None:
        """Clear the entire index."""
        with self._lock:
            self._symbols.clear()
            self._references.clear()
            self._reverse_refs.clear()
            self._name_index.clear()
            self._file_index.clear()
