"""
runtime/repository/incremental.py
Incremental repository analysis with change detection.

Implements:
- Git diff-based file change detection
- AST diff for semantic change detection
- Persistent cache with file content hashing
- Incremental analysis orchestration
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import subprocess
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.repository.ast_parser import ASTNode, ASTNodeType, ASTParser, ParseResult
from runtime.repository.indexer import SymbolIndex, SymbolInfo, SymbolType
from runtime.repository.mapper import DependencyGraph, DependencyMapper, DependencyType, ModuleInfo


# =============================================================================
# Change Types
# =============================================================================

class ChangeType(str, Enum):
    """Types of file changes."""

    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"
    UNCHANGED = "unchanged"


@dataclass
class FileChange:
    """Represents a single file change."""

    file_path: str
    change_type: ChangeType
    old_path: Optional[str] = None  # For renames
    content_hash_before: Optional[str] = None
    content_hash_after: Optional[str] = None
    git_status: str = ""
    lines_added: int = 0
    lines_removed: int = 0


@dataclass
class ASTDiff:
    """Represents semantic differences between two ASTs."""

    file_path: str
    nodes_added: List[ASTNode] = field(default_factory=list)
    nodes_removed: List[ASTNode] = field(default_factory=list)
    nodes_modified: List[Tuple[ASTNode, ASTNode]] = field(default_factory=list)  # (old, new)
    symbols_added: List[str] = field(default_factory=list)
    symbols_removed: List[str] = field(default_factory=list)
    symbols_modified: List[str] = field(default_factory=list)


# =============================================================================
# File Change Detector
# =============================================================================

class FileChangeDetector:
    """Detects file changes using git diff and content hashing."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self._file_hashes: Dict[str, str] = {}
        self._lock = threading.Lock()

    def compute_hash(self, file_path: Path) -> str:
        """Compute SHA256 hash of file content."""
        try:
            content = file_path.read_bytes()
            return hashlib.sha256(content).hexdigest()[:16]
        except Exception:
            return ""

    def get_git_status(self) -> Dict[str, str]:
        """Get git status for all tracked files."""
        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            status_map = {}
            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue
                status = line[:2].strip()
                path = line[3:].strip()
                status_map[path] = status
            return status_map
        except Exception:
            return {}

    def get_git_diff(self, file_path: str) -> Tuple[int, int]:
        """Get lines added/removed from git diff."""
        try:
            result = subprocess.run(
                ["git", "diff", "--numstat", "HEAD", "--", file_path],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                timeout=10,
            )
            parts = result.stdout.strip().split("\t")
            if len(parts) >= 2:
                added = int(parts[0]) if parts[0] != "-" else 0
                removed = int(parts[1]) if parts[1] != "-" else 0
                return added, removed
        except Exception:
            pass
        return 0, 0

    def detect_changes(self, file_paths: List[Path]) -> List[FileChange]:
        """Detect changes in the given files."""
        changes: List[FileChange] = []
        git_status = self.get_git_status()

        with self._lock:
            for file_path in file_paths:
                rel_path = file_path.relative_to(self.repo_root).as_posix()
                current_hash = self.compute_hash(file_path)
                previous_hash = self._file_hashes.get(rel_path)

                if rel_path not in git_status:
                    # Untracked or unchanged
                    if previous_hash is None:
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.ADDED,
                            content_hash_after=current_hash,
                        ))
                    elif current_hash != previous_hash:
                        added, removed = self.get_git_diff(rel_path)
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.MODIFIED,
                            content_hash_before=previous_hash,
                            content_hash_after=current_hash,
                            lines_added=added,
                            lines_removed=removed,
                        ))
                    else:
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.UNCHANGED,
                            content_hash_after=current_hash,
                        ))
                else:
                    status = git_status[rel_path]
                    if status == "??":
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.ADDED,
                            content_hash_after=current_hash,
                            git_status=status,
                        ))
                    elif status.startswith("D"):
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.DELETED,
                            content_hash_before=previous_hash,
                            git_status=status,
                        ))
                    elif status.startswith("R"):
                        # Rename - parse old and new paths
                        parts = rel_path.split(" -> ")
                        old_path = parts[0] if len(parts) > 1 else rel_path
                        new_path = parts[1] if len(parts) > 1 else rel_path
                        changes.append(FileChange(
                            file_path=new_path,
                            change_type=ChangeType.RENAMED,
                            old_path=old_path,
                            content_hash_after=current_hash,
                            git_status=status,
                        ))
                    else:  # M, A, etc.
                        added, removed = self.get_git_diff(rel_path)
                        changes.append(FileChange(
                            file_path=rel_path,
                            change_type=ChangeType.MODIFIED,
                            content_hash_before=previous_hash,
                            content_hash_after=current_hash,
                            git_status=status,
                            lines_added=added,
                            lines_removed=removed,
                        ))

                # Update hash cache
                if current_hash:
                    self._file_hashes[rel_path] = current_hash
                elif rel_path in self._file_hashes:
                    del self._file_hashes[rel_path]

        return changes

    def load_hashes(self, cache_path: Path) -> None:
        """Load file hashes from cache."""
        try:
            if cache_path.exists():
                with open(cache_path, "r") as f:
                    self._file_hashes = json.load(f)
        except Exception:
            self._file_hashes = {}

    def save_hashes(self, cache_path: Path) -> None:
        """Save file hashes to cache."""
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_path, "w") as f:
                json.dump(self._file_hashes, f)
        except Exception:
            pass


# =============================================================================
# AST Differ
# =============================================================================

class ASTDiffer:
    """Computes semantic differences between ASTs."""

    def __init__(self, parser: ASTParser) -> None:
        self.parser = parser

    def diff(self, old_content: str, new_content: str, file_path: str) -> ASTDiff:
        """Compute AST diff between two versions of a file."""
        diff = ASTDiff(file_path=file_path)

        # Parse both versions
        old_result = self._parse_content(old_content, file_path)
        new_result = self._parse_content(new_content, file_path)

        if old_result.error or new_result.error:
            return diff

        old_nodes = old_result.value.nodes
        new_nodes = new_result.value.nodes

        # Compare nodes by ID (stable IDs based on position)
        old_by_id = {nid: node for nid, node in old_nodes.items()}
        new_by_id = {nid: node for nid, node in new_nodes.items()}

        # Find added/removed/modified nodes
        for nid, node in new_by_id.items():
            if nid not in old_by_id:
                diff.nodes_added.append(node)
                if node.node_type in (ASTNodeType.CLASS, ASTNodeType.FUNCTION, ASTNodeType.METHOD):
                    diff.symbols_added.append(node.name)
            else:
                old_node = old_by_id[nid]
                if self._node_changed(old_node, node):
                    diff.nodes_modified.append((old_node, node))
                    if node.node_type in (ASTNodeType.CLASS, ASTNodeType.FUNCTION, ASTNodeType.METHOD):
                        diff.symbols_modified.append(node.name)

        for nid, node in old_by_id.items():
            if nid not in new_by_id:
                diff.nodes_removed.append(node)
                if node.node_type in (ASTNodeType.CLASS, ASTNodeType.FUNCTION, ASTNodeType.METHOD):
                    diff.symbols_removed.append(node.name)

        return diff

    def _parse_content(self, content: str, file_path: str) -> Result[ParseResult, str]:
        """Parse content using appropriate parser."""
        from pathlib import Path
        path = Path(file_path)
        for parser in self.parser.parsers:
            if parser.can_parse(path):
                return Result.ok(parser.parse(content, file_path))
        return Result.err(f"No parser for {path.suffix}")

    def _node_changed(self, old: ASTNode, new: ASTNode) -> bool:
        """Check if a node has semantically changed."""
        return (
            old.name != new.name
            or old.start_line != new.start_line
            or old.end_line != new.end_line
            or old.metadata != new.metadata
        )


# =============================================================================
# Persistent Cache
# =============================================================================

class IncrementalCache:
    """Persistent cache for incremental analysis results."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

        # Cache files
        self.symbol_cache = cache_dir / "symbols.pkl"
        self.dependency_cache = cache_dir / "dependencies.pkl"
        self.analysis_cache = cache_dir / "analysis.pkl"
        self.ast_cache = cache_dir / "ast.pkl"
        self.metadata_cache = cache_dir / "metadata.json"

    def _load_pickle(self, path: Path) -> Any:
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except Exception:
            return None

    def _save_pickle(self, path: Path, data: Any) -> None:
        try:
            with open(path, "wb") as f:
                pickle.dump(data, f)
        except Exception:
            pass

    def _load_json(self, path: Path) -> Dict[str, Any]:
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_json(self, path: Path, data: Dict[str, Any]) -> None:
        try:
            with open(path, "w") as f:
                json.dump(data, f)
        except Exception:
            pass

    # Symbol cache
    def get_symbols(self, file_path: str) -> Optional[List[SymbolInfo]]:
        cache = self._load_pickle(self.symbol_cache)
        if cache and file_path in cache:
            return cache[file_path]
        return None

    def set_symbols(self, file_path: str, symbols: List[SymbolInfo]) -> None:
        with self._lock:
            cache = self._load_pickle(self.symbol_cache) or {}
            cache[file_path] = symbols
            self._save_pickle(self.symbol_cache, cache)

    def invalidate_symbols(self, file_path: str) -> None:
        with self._lock:
            cache = self._load_pickle(self.symbol_cache) or {}
            cache.pop(file_path, None)
            self._save_pickle(self.symbol_cache, cache)

    # Dependency cache
    def get_dependencies(self, file_path: str) -> Optional[ModuleInfo]:
        cache = self._load_pickle(self.dependency_cache)
        if cache and file_path in cache:
            return cache[file_path]
        return None

    def set_dependencies(self, file_path: str, module: ModuleInfo) -> None:
        with self._lock:
            cache = self._load_pickle(self.dependency_cache) or {}
            cache[file_path] = module
            self._save_pickle(self.dependency_cache, cache)

    def invalidate_dependencies(self, file_path: str) -> None:
        with self._lock:
            cache = self._load_pickle(self.dependency_cache) or {}
            cache.pop(file_path, None)
            self._save_pickle(self.dependency_cache, cache)

    # Analysis cache
    def get_analysis(self) -> Optional[Dict[str, Any]]:
        return self._load_pickle(self.analysis_cache)

    def set_analysis(self, analysis: Dict[str, Any]) -> None:
        self._save_pickle(self.analysis_cache, analysis)

    # AST cache
    def get_ast(self, file_path: str) -> Optional[ParseResult]:
        cache = self._load_pickle(self.ast_cache)
        if cache and file_path in cache:
            return cache[file_path]
        return None

    def set_ast(self, file_path: str, result: ParseResult) -> None:
        with self._lock:
            cache = self._load_pickle(self.ast_cache) or {}
            cache[file_path] = result
            self._save_pickle(self.ast_cache, cache)

    def invalidate_ast(self, file_path: str) -> None:
        with self._lock:
            cache = self._load_pickle(self.ast_cache) or {}
            cache.pop(file_path, None)
            self._save_pickle(self.ast_cache, cache)

    # Metadata
    def get_metadata(self) -> Dict[str, Any]:
        return self._load_json(self.metadata_cache)

    def set_metadata(self, key: str, value: Any) -> None:
        metadata = self.get_metadata()
        metadata[key] = value
        metadata["updated_at"] = datetime.now().isoformat()
        self._save_json(self.metadata_cache, metadata)

    def clear(self) -> None:
        """Clear all caches."""
        for cache_file in [self.symbol_cache, self.dependency_cache, self.analysis_cache, self.ast_cache]:
            try:
                cache_file.unlink()
            except Exception:
                pass


# =============================================================================
# Incremental Analyzer (Orchestrator)
# =============================================================================

class IncrementalAnalyzer:
    """
    Orchestrates incremental repository analysis.

    Flow:
    1. Detect file changes (git diff + content hash)
    2. For changed files: re-parse AST, re-index symbols, re-map dependencies
    3. For deleted files: remove from indexes
    4. Run incremental architectural analysis on affected modules
    5. Sync changes to memory store
    """

    def __init__(
        self,
        repo_root: Path,
        parser: ASTParser,
        index: SymbolIndex,
        mapper: DependencyMapper,
        analyzer,  # ArchitecturalAnalyzer
        memory_sync,  # RepositoryMemorySync
        cache_dir: Optional[Path] = None,
    ) -> None:
        self.repo_root = repo_root
        self.parser = parser
        self.index = index
        self.mapper = mapper
        self.analyzer = analyzer
        self.memory_sync = memory_sync

        self.change_detector = FileChangeDetector(repo_root)
        self.ast_differ = ASTDiffer(parser)
        self.cache = IncrementalCache(cache_dir or (repo_root / ".alien_cache"))

        # Load cached file hashes
        self.change_detector.load_hashes(self.cache.metadata_cache)

    def analyze_incremental(self, file_paths: Optional[List[Path]] = None) -> Result[Dict[str, Any], str]:
        """
        Run incremental analysis.

        Args:
            file_paths: Specific files to analyze. If None, scans entire repo.
        """
        start_time = time.time()

        try:
            # 1. Discover files
            if file_paths is None:
                file_paths = self._discover_files()

            # 2. Detect changes
            changes = self.change_detector.detect_changes(file_paths)

            # 3. Process changes
            stats = self._process_changes(changes)

            # 4. Run incremental architectural analysis
            analysis_result = self._run_incremental_analysis(changes)
            if analysis_result.error:
                return Result.err(analysis_result.error)

            # 5. Sync to memory
            sync_result = self._sync_changes(changes)
            if sync_result.error:
                return Result.err(sync_result.error)

            # 6. Save cache
            self.change_detector.save_hashes(self.cache.metadata_cache)

            duration = time.time() - start_time

            return Result.ok({
                "duration_seconds": duration,
                "files_processed": len(file_paths),
                "changes_detected": len([c for c in changes if c.change_type != ChangeType.UNCHANGED]),
                "stats": stats,
                "analysis": analysis_result.value,
            })

        except Exception as e:
            return Result.err(f"Incremental analysis failed: {e}")

    def _discover_files(self) -> List[Path]:
        """Discover all analyzable files in the repository."""
        files: List[Path] = []
        for parser in self.parser.parsers:
            # Find files matching parser extensions
            for ext in self._get_parser_extensions(parser):
                files.extend(self.repo_root.rglob(f"*{ext}"))
        return files

    def _get_parser_extensions(self, parser) -> List[str]:
        """Get file extensions a parser can handle."""
        # Check can_parse method
        if hasattr(parser, "can_parse"):
            # Try to infer from common patterns
            if "python" in parser.language.lower():
                return [".py"]
            elif "typescript" in parser.language.lower() or "javascript" in parser.language.lower():
                return [".ts", ".tsx", ".js", ".jsx"]
        return []

    def _process_changes(self, changes: List[FileChange]) -> Dict[str, int]:
        """Process detected changes."""
        stats = {
            "parsed": 0,
            "indexed": 0,
            "dependencies_mapped": 0,
            "deleted": 0,
        }

        for change in changes:
            if change.change_type == ChangeType.DELETED:
                self._handle_deletion(change)
                stats["deleted"] += 1
            elif change.change_type in (ChangeType.ADDED, ChangeType.MODIFIED, ChangeType.RENAMED):
                self._handle_modification(change)
                stats["parsed"] += 1
                stats["indexed"] += 1
                stats["dependencies_mapped"] += 1

        return stats

    def _handle_deletion(self, change: FileChange) -> None:
        """Handle file deletion."""
        file_path = change.file_path

        # Remove from symbol index
        symbols = self.index.find_by_file(file_path)
        for symbol in symbols:
            self.index.remove_symbol(symbol.symbol_id)

        # Remove from dependency graph
        module_id = f"file:{file_path}"
        # Note: DependencyGraph doesn't have remove_module, but we can clear edges
        # For now, invalidate cache
        self.cache.invalidate_symbols(file_path)
        self.cache.invalidate_dependencies(file_path)
        self.cache.invalidate_ast(file_path)

        # Remove from memory sync
        self.memory_sync.remove_file_symbols(file_path)

    def _handle_modification(self, change: FileChange) -> None:
        """Handle file addition/modification/rename."""
        file_path = self.repo_root / change.file_path

        # Read new content
        try:
            new_content = file_path.read_text(encoding="utf-8")
        except Exception:
            return

        # Get old content for AST diff (if modified)
        old_content = ""
        if change.change_type == ChangeType.MODIFIED and change.content_hash_before:
            # Try to get from git
            try:
                result = subprocess.run(
                    ["git", "show", f"HEAD:{change.file_path}"],
                    cwd=self.repo_root,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                old_content = result.stdout
            except Exception:
                pass

        # Compute AST diff if we have old content
        if old_content:
            ast_diff = self.ast_differ.diff(old_content, new_content, change.file_path)
            # Use AST diff for more precise incremental updates
            self._apply_ast_diff(change.file_path, ast_diff)
        else:
            # Full re-parse for new files
            self._full_reparse(change.file_path, new_content)

    def _apply_ast_diff(self, file_path: str, diff: ASTDiff) -> None:
        """Apply incremental updates based on AST diff."""
        # Remove deleted symbols
        for symbol_name in diff.symbols_removed:
            symbols = self.index.find_by_name(symbol_name)
            for symbol in symbols:
                if symbol.file_path == file_path:
                    self.index.remove_symbol(symbol.symbol_id)

        # Re-parse the file for added/modified symbols
        file_path_obj = self.repo_root / file_path
        parse_result = self.parser.parse(file_path_obj)
        if parse_result.error:
            return

        # Update index with new symbols
        self._index_parse_result(file_path, parse_result.value)

        # Update dependencies
        self._map_file_dependencies(file_path, parse_result.value)

        # Update cache
        self.cache.set_ast(file_path, parse_result.value)

    def _full_reparse(self, file_path: str, content: str) -> None:
        """Full re-parse of a file."""
        file_path_obj = self.repo_root / file_path
        parse_result = self.parser.parse(file_path_obj, content)
        if parse_result.error:
            return

        self._index_parse_result(file_path, parse_result.value)
        self._map_file_dependencies(file_path, parse_result.value)
        self.cache.set_ast(file_path, parse_result.value)

    def _index_parse_result(self, file_path: str, result: ParseResult) -> None:
        """Index symbols from parse result."""
        # Clear old symbols for this file
        old_symbols = self.index.find_by_file(file_path)
        for symbol in old_symbols:
            self.index.remove_symbol(symbol.symbol_id)

        # Add new symbols
        for node in result.nodes.values():
            if node.node_type in (ASTNodeType.CLASS, ASTNodeType.FUNCTION, ASTNodeType.METHOD, ASTNodeType.VARIABLE):
                symbol = SymbolInfo(
                    symbol_id=node.node_id,
                    name=node.name,
                    full_name=node.get_full_name(result.nodes),
                    symbol_type=self._ast_to_symbol_type(node.node_type),
                    file_path=file_path,
                    start_line=node.start_line,
                    end_line=node.end_line,
                    metadata=node.metadata,
                )
                self.index.add_symbol(symbol)

        # Add cross-references
        # (Would need reference extraction from AST - simplified here)

        # Update cache
        self.cache.set_symbols(file_path, self.index.find_by_file(file_path))

    def _map_file_dependencies(self, file_path: str, result: ParseResult) -> None:
        """Map file dependencies from parse result."""
        module_id = f"file:{file_path}"
        imports = result.imports

        # Update dependency graph
        self.mapper.map_file_dependencies(self.repo_root / file_path, imports)

        # Update module info in cache
        module = ModuleInfo(
            module_id=module_id,
            name=Path(file_path).stem,
            file_path=file_path,
            language=result.language,
            imports=imports,
        )
        self.cache.set_dependencies(file_path, module)

    def _run_incremental_analysis(self, changes: List[FileChange]) -> Result[Dict[str, Any], str]:
        """Run architectural analysis on affected modules."""
        # Get affected module IDs
        affected_modules = set()
        for change in changes:
            if change.change_type != ChangeType.UNCHANGED:
                module_id = f"file:{change.file_path}"
                affected_modules.add(module_id)
                # Add dependents (impact radius)
                dependents = self.mapper.graph.get_dependents(module_id)
                affected_modules.update(dependents)

        # Run analysis on affected modules only
        # For now, run full analysis but could be optimized
        analysis_result = self.analyzer.analyze()
        if analysis_result.error:
            return Result.err(analysis_result.error)

        # Cache analysis
        self.cache.set_analysis({
            "metrics": analysis_result.value.__dict__,
            "patterns": [p.__dict__ for p in self.analyzer.pattern_detector.detect_all()],
            "smells": [s.__dict__ for s in self.analyzer.detect_smells()],
            "recommendations": self.analyzer.get_recommendations(),
            "affected_modules": list(affected_modules),
        })

        return Result.ok({
            "affected_modules": list(affected_modules),
            "metrics": analysis_result.value.__dict__,
        })

    def _sync_changes(self, changes: List[FileChange]) -> Result[Any, str]:
        """Sync changes to memory store."""
        changed_files = [
            change.file_path for change in changes
            if change.change_type != ChangeType.UNCHANGED
        ]

        if not changed_files:
            return Result.ok(None)

        return self.memory_sync.sync_batch(changed_files)

    def _ast_to_symbol_type(self, ast_type: ASTNodeType):
        """Convert AST node type to symbol type."""
        from runtime.repository.indexer import SymbolType
        mapping = {
            ASTNodeType.MODULE: SymbolType.MODULE,
            ASTNodeType.CLASS: SymbolType.CLASS,
            ASTNodeType.FUNCTION: SymbolType.FUNCTION,
            ASTNodeType.METHOD: SymbolType.METHOD,
            ASTNodeType.VARIABLE: SymbolType.VARIABLE,
            ASTNodeType.PARAMETER: SymbolType.PARAMETER,
            ASTNodeType.IMPORT: SymbolType.IMPORT,
        }
        return mapping.get(ast_type, SymbolType.VARIABLE)

    def get_stats(self) -> Dict[str, Any]:
        """Get incremental analyzer statistics."""
        return {
            "cache_stats": {
                "symbol_cache_size": len(self.cache._load_pickle(self.cache.symbol_cache) or {}),
                "dependency_cache_size": len(self.cache._load_pickle(self.cache.dependency_cache) or {}),
                "ast_cache_size": len(self.cache._load_pickle(self.cache.ast_cache) or {}),
            },
            "index_stats": self.index.get_stats(),
            "dependency_stats": self.mapper.analyze_architecture(),
        }


# =============================================================================
# Convenience Function
# =============================================================================

def create_incremental_analyzer(
    repo_root: Path,
    parser: ASTParser,
    index: SymbolIndex,
    mapper: DependencyMapper,
    analyzer,
    memory_sync,
    cache_dir: Optional[Path] = None,
) -> IncrementalAnalyzer:
    """Factory function to create incremental analyzer."""
    return IncrementalAnalyzer(
        repo_root=repo_root,
        parser=parser,
        index=index,
        mapper=mapper,
        analyzer=analyzer,
        memory_sync=memory_sync,
        cache_dir=cache_dir,
    )