"""
runtime/repository/ast_parser.py
AST parsing with semantic understanding.

Implements:
- Language-specific AST parsers
- Symbol extraction from AST
- Semantic relationship detection
- Language-agnostic AST representation
- Content-hash-based cache invalidation for incremental analysis
"""

from __future__ import annotations

import ast
import hashlib
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# AST Node Types
# =============================================================================

class ASTNodeType(str, Enum):
    """Canonical AST node types."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    PARAMETER = "parameter"
    IMPORT = "import"
    CALL = "call"
    EXPRESSION = "expression"
    STATEMENT = "statement"


# =============================================================================
# AST Node
# =============================================================================

@dataclass
class ASTNode:
    """Language-agnostic AST node representation."""

    node_id: str
    node_type: ASTNodeType
    name: str
    start_line: int
    end_line: int
    parent_id: Optional[str] = None
    children: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    source_file: str = ""

    def get_full_name(self, node_map: Dict[str, "ASTNode"]) -> str:
        """Get fully qualified name."""
        parts = [self.name]
        current = self

        while current.parent_id and current.parent_id in node_map:
            parent = node_map[current.parent_id]
            if parent.node_type in (ASTNodeType.CLASS, ASTNodeType.MODULE, ASTNodeType.FUNCTION):
                parts.insert(0, parent.name)
            current = parent

        return ".".join(parts)


# =============================================================================
# Parse Result
# =============================================================================

@dataclass
class ParseResult:
    """Result of parsing a source file."""

    file_path: str
    language: str
    nodes: Dict[str, ASTNode]
    symbols: List[str]  # Exported symbol names
    imports: List[str]  # Imported modules/symbols
    errors: List[str]
    root_node_id: str

    def get_node_by_name(self, name: str) -> Optional[ASTNode]:
        """Find node by name."""
        for node in self.nodes.values():
            if node.name == name:
                return node
        return None

    def get_children(self, node_id: str) -> List[ASTNode]:
        """Get child nodes."""
        parent = self.nodes.get(node_id)
        if not parent:
            return []
        return [self.nodes[cid] for cid in parent.children if cid in self.nodes]


# =============================================================================
# Language Parser Base
# =============================================================================

class LanguageParser(ABC):
    """Base class for language-specific parsers."""

    def __init__(self, language: str) -> None:
        self.language = language

    @abstractmethod
    def can_parse(self, file_path: Path) -> bool:
        """Check if this parser can handle the file."""
        raise NotImplementedError

    @abstractmethod
    def parse(self, content: str, file_path: str) -> ParseResult:
        """Parse file content into AST."""
        raise NotImplementedError

    @abstractmethod
    def extract_symbols(self, result: ParseResult) -> List[str]:
        """Extract exported symbols."""
        raise NotImplementedError


# =============================================================================
# Python Parser
# =============================================================================

class PythonParser(LanguageParser):
    """Python AST parser."""

    def __init__(self) -> None:
        super().__init__("python")

    def can_parse(self, file_path: Path) -> bool:
        return file_path.suffix == ".py"

    def parse(self, content: str, file_path: str) -> ParseResult:
        """Parse Python source using ast module."""
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            return ParseResult(
                file_path=file_path,
                language="python",
                nodes={},
                symbols=[],
                imports=[],
                errors=[str(e)],
                root_node_id="",
            )

        nodes: Dict[str, ASTNode] = {}
        imports: List[str] = []
        node_counter = 0

        def add_node(node: ast.AST, node_type: ASTNodeType, name: str, parent_id: Optional[str] = None) -> str:
            nonlocal node_counter
            node_id = f"py:{file_path}:{node_counter}"
            node_counter += 1

            ast_node = ASTNode(
                node_id=node_id,
                node_type=node_type,
                name=name,
                start_line=getattr(node, "lineno", 0),
                end_line=getattr(node, "end_lineno", 0),
                parent_id=parent_id,
                source_file=file_path,
            )
            nodes[node_id] = ast_node

            if parent_id and parent_id in nodes:
                nodes[parent_id].children.append(node_id)

            return node_id

        def process_node(node: ast.AST, parent_id: Optional[str] = None) -> None:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}")
            elif isinstance(node, ast.ClassDef):
                class_id = add_node(node, ASTNodeType.CLASS, node.name, parent_id)
                for item in node.body:
                    process_node(item, class_id)
            elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                func_type = ASTNodeType.METHOD if parent_id and nodes[parent_id].node_type == ASTNodeType.CLASS else ASTNodeType.FUNCTION
                func_id = add_node(node, func_type, node.name, parent_id)
                for item in node.body:
                    process_node(item, func_id)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        add_node(node, ASTNodeType.VARIABLE, target.id, parent_id)

        # Process module
        root_id = add_node(tree, ASTNodeType.MODULE, Path(file_path).stem)

        for node in ast.iter_child_nodes(tree):
            process_node(node, root_id)

        symbols = self.extract_symbols_from_nodes(nodes)

        return ParseResult(
            file_path=file_path,
            language="python",
            nodes=nodes,
            symbols=symbols,
            imports=imports,
            errors=[],
            root_node_id=root_id,
        )

    def extract_symbols(self, result: ParseResult) -> List[str]:
        return result.symbols

    def extract_symbols_from_nodes(self, nodes: Dict[str, ASTNode]) -> List[str]:
        """Extract public symbols from nodes."""
        symbols = []
        for node in nodes.values():
            if node.node_type in (ASTNodeType.CLASS, ASTNodeType.FUNCTION):
                if not node.name.startswith("_"):
                    symbols.append(node.name)
        return symbols


# =============================================================================
# TypeScript/JavaScript Parser
# =============================================================================

class TypeScriptParser(LanguageParser):
    """TypeScript/JavaScript AST parser (simplified regex-based)."""

    def __init__(self) -> None:
        super().__init__("typescript")

    def can_parse(self, file_path: Path) -> bool:
        return file_path.suffix in (".ts", ".tsx", ".js", ".jsx")

    def parse(self, content: str, file_path: str) -> ParseResult:
        """Parse TypeScript/JavaScript using regex (simplified)."""
        nodes: Dict[str, ASTNode] = {}
        imports: List[str] = []
        symbols: List[str] = []
        node_counter = 0

        # Extract imports
        import_pattern = r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]'
        imports = re.findall(import_pattern, content)

        # Extract classes
        class_pattern = r'(?:export\s+)?class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            node_id = f"ts:{file_path}:{node_counter}"
            node_counter += 1
            nodes[node_id] = ASTNode(
                node_id=node_id,
                node_type=ASTNodeType.CLASS,
                name=match.group(1),
                start_line=content[:match.start()].count('\n') + 1,
                end_line=0,
                source_file=file_path,
            )
            symbols.append(match.group(1))

        # Extract functions
        func_pattern = r'(?:export\s+)?(?:async\s+)?function\s+(\w+)'
        for match in re.finditer(func_pattern, content):
            node_id = f"ts:{file_path}:{node_counter}"
            node_counter += 1
            nodes[node_id] = ASTNode(
                node_id=node_id,
                node_type=ASTNodeType.FUNCTION,
                name=match.group(1),
                start_line=content[:match.start()].count('\n') + 1,
                end_line=0,
                source_file=file_path,
            )
            symbols.append(match.group(1))

        # Extract exports
        export_pattern = r'export\s+(?:const|let|var|function|class)\s+(\w+)'
        for match in re.finditer(export_pattern, content):
            name = match.group(1)
            if name not in symbols:
                symbols.append(name)

        root_id = f"ts:{file_path}:root"
        nodes[root_id] = ASTNode(
            node_id=root_id,
            node_type=ASTNodeType.MODULE,
            name=Path(file_path).stem,
            start_line=1,
            end_line=content.count('\n') + 1,
            children=list(nodes.keys()),
            source_file=file_path,
        )

        return ParseResult(
            file_path=file_path,
            language="typescript",
            nodes=nodes,
            symbols=symbols,
            imports=imports,
            errors=[],
            root_node_id=root_id,
        )

    def extract_symbols(self, result: ParseResult) -> List[str]:
        return result.symbols


# =============================================================================
# AST Parser
# =============================================================================

class ASTParser:
    """Multi-language AST parser with content-hash-based caching for incremental analysis."""

    def __init__(self) -> None:
        self.parsers: List[LanguageParser] = [
            PythonParser(),
            TypeScriptParser(),
        ]
        self._cache: Dict[str, ParseResult] = {}
        self._content_hashes: Dict[str, str] = {}  # file_path -> content hash

    def _compute_hash(self, content: str) -> str:
        """Compute SHA256 hash of content."""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

    def parse(self, file_path: Path, content: Optional[str] = None) -> Result[ParseResult, str]:
        """Parse a file with content-hash-based cache invalidation."""
        cache_key = str(file_path)

        # Read content if not provided
        if content is None:
            try:
                content = file_path.read_text(encoding="utf-8")
            except Exception as e:
                return Result.err(f"Failed to read file: {e}")

        # Check cache with content hash
        content_hash = self._compute_hash(content)
        if cache_key in self._cache and self._content_hashes.get(cache_key) == content_hash:
            return Result.ok(self._cache[cache_key])

        # Find appropriate parser
        parser = None
        for p in self.parsers:
            if p.can_parse(file_path):
                parser = p
                break

        if not parser:
            return Result.err(f"No parser available for {file_path.suffix}")

        # Parse
        result = parser.parse(content, str(file_path))

        if result.errors:
            return Result.err(f"Parse errors: {result.errors}")

        # Update cache
        self._cache[cache_key] = result
        self._content_hashes[cache_key] = content_hash
        return Result.ok(result)

    def parse_with_hash(self, file_path: Path, content: str) -> Result[Tuple[ParseResult, str], str]:
        """Parse file and return result with content hash."""
        result = self.parse(file_path, content)
        if result.error:
            return Result.err(result.error)
        return Result.ok((result.value, self._compute_hash(content)))

    def extract_symbols(self, file_path: Path) -> Result[List[str], str]:
        """Extract symbols from file."""
        result = self.parse(file_path)
        if result.error:
            return Result.err(result.error)
        return Result.ok(result.value.symbols)

    def get_node_at_line(self, file_path: Path, line: int) -> Result[Optional[ASTNode], str]:
        """Get AST node at specific line."""
        result = self.parse(file_path)
        if result.error:
            return Result.err(result.error)

        for node in result.value.nodes.values():
            if node.start_line <= line <= node.end_line:
                return Result.ok(node)

        return Result.ok(None)

    def invalidate_cache(self, file_path: Optional[Path] = None) -> None:
        """Invalidate parse cache."""
        if file_path:
            cache_key = str(file_path)
            self._cache.pop(cache_key, None)
            self._content_hashes.pop(cache_key, None)
        else:
            self._cache.clear()
            self._content_hashes.clear()

    def get_cached_hash(self, file_path: Path) -> Optional[str]:
        """Get cached content hash for a file."""
        return self._content_hashes.get(str(file_path))

    def set_cached_hash(self, file_path: Path, content_hash: str) -> None:
        """Manually set cached content hash."""
        self._content_hashes[str(file_path)] = content_hash
