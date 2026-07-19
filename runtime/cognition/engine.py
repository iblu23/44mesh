"""
runtime/cognition/engine.py
System 27 — Repository Cognition Engine: Main Facade.

Deep repository awareness via AST analysis, symbol indexing,
multi-level dependency mapping, and impact-safe reasoning.

Wraps the existing runtime/repository/ module with cognitive snapshots,
architecture modeling, and knowledge graph export.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.cognition.dependency_graph import (
    CognitiveDependencyGraph,
    CycleReport,
    DependencyEdge,
)
from runtime.cognition.impact_engine import ImpactEngine, ImpactReport
from runtime.cognition.knowledge_export import RepoKnowledgeModel
from runtime.cognition.snapshot import (
    ArchitectureHealthScore,
    CognitiveSnapshot,
    SnapshotStore,
)
from runtime.cognition.symbol_registry import CognitiveSymbol, SymbolRegistry
from runtime.knowledge.schema import GraphEntity


@dataclass
class CognitionStats:
    total_snapshots: int = 0
    total_symbols: int = 0
    total_files: int = 0
    total_relations: int = 0
    total_cycles: int = 0
    last_snapshot: Optional[datetime] = None


class RepoCognitionEngine:
    """
    System 27 — Repository Cognition Engine.

    Produces immutable cognitive snapshots of repository state.
    Feeds System 24 (Knowledge Graph) via one-way entity export.
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._symbol_registry = SymbolRegistry()
        self._dependency_graph = CognitiveDependencyGraph()
        self._impact_engine = ImpactEngine(self._symbol_registry, self._dependency_graph)
        self._knowledge_export = RepoKnowledgeModel()
        self._snapshots = SnapshotStore()
        self._event_bus = event_bus
        self._lock = asyncio.Lock()
        self._initialized = False

    async def initialize(self) -> Result[None, Exception]:
        self._initialized = True
        return Result.ok(None)

    async def shutdown(self) -> Result[None, Exception]:
        self._initialized = False
        return Result.ok(None)

    async def analyze_repository(
        self,
        repository_root: str,
        triggered_by: str = "",
        file_extensions: Optional[Set[str]] = None,
    ) -> Result[CognitiveSnapshot, Exception]:
        if not os.path.isdir(repository_root):
            return Result.err(ValueError(f"Repository root not found: {repository_root}"))

        extensions = file_extensions or {".py", ".ts", ".tsx", ".js"}
        self._symbol_registry.clear()
        self._dependency_graph.clear()

        files_analyzed = 0
        root_path = Path(repository_root)

        for filepath in root_path.rglob("*"):
            if filepath.suffix not in extensions:
                continue
            if any(part in {".git", "__pycache__", "node_modules", ".next", "dist"} for part in filepath.parts):
                continue

            files_analyzed += 1
            rel_path = str(filepath.relative_to(root_path))
            self._analyze_file(filepath, rel_path)

        cross_refs = self._symbol_registry.cross_reference()
        for source_id, target_ids in cross_refs.items():
            source = self._symbol_registry.get(source_id)
            if source:
                for target_id in target_ids:
                    target = self._symbol_registry.get(target_id)
                    if target:
                        self._dependency_graph.add_edge(
                            source.qualified_name, target.qualified_name, "calls",
                        )

        cycle_report = self._dependency_graph.detect_cycles()
        health = self._compute_health()

        prior = self._snapshots.get_latest()
        snapshot = CognitiveSnapshot.create(
            repository_root=repository_root,
            triggered_by=triggered_by or str(uuid.uuid4()),
            version=(prior.snapshot_version + 1) if prior else 1,
            symbol_count=self._symbol_registry.total_symbols,
            file_count=files_analyzed,
            relation_count=self._dependency_graph.total_edges,
            cycle_count=cycle_report.total_cycles,
            architecture_health=health,
            dependency_graph_data=str(self._dependency_graph.total_edges),
            symbol_registry_data=str(self._symbol_registry.total_symbols),
            prior_snapshot_id=prior.snapshot_id if prior else None,
        )

        if prior:
            snapshot = CognitiveSnapshot(
                snapshot_id=snapshot.snapshot_id,
                repository_root=snapshot.repository_root,
                snapshot_version=snapshot.snapshot_version,
                created_at=snapshot.created_at,
                triggered_by=snapshot.triggered_by,
                symbol_count=snapshot.symbol_count,
                file_count=snapshot.file_count,
                relation_count=snapshot.relation_count,
                cycle_count=snapshot.cycle_count,
                architecture_health=snapshot.architecture_health,
                dependency_graph_hash=snapshot.dependency_graph_hash,
                symbol_registry_hash=snapshot.symbol_registry_hash,
                prior_snapshot_id=prior.snapshot_id,
                symbols_added=max(0, snapshot.symbol_count - prior.symbol_count),
                symbols_removed=max(0, prior.symbol_count - snapshot.symbol_count),
                relations_added=max(0, snapshot.relation_count - prior.relation_count),
                relations_removed=max(0, prior.relation_count - snapshot.relation_count),
            )

        self._snapshots.store(snapshot)

        if self._event_bus:
            await self._publish_event("repo.snapshot.created", {
                "snapshot_id": snapshot.snapshot_id,
                "version": snapshot.snapshot_version,
                "symbols": snapshot.symbol_count,
                "files": snapshot.file_count,
            })

        return Result.ok(snapshot)

    def _analyze_file(self, filepath: Path, rel_path: str) -> None:
        ext = filepath.suffix
        language = "python" if ext == ".py" else "typescript"

        try:
            content = filepath.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return

        if ext == ".py":
            self._analyze_python(content, rel_path, language)
        else:
            self._analyze_typescript(content, rel_path, language)

        file_symbols = self._symbol_registry.get_by_file(rel_path)
        file_entity = self._knowledge_export.export_file_entity(
            rel_path, language, len(file_symbols),
        )

    def _analyze_python(self, content: str, file_path: str, language: str) -> None:
        import ast
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualified = f"{file_path}::{node.name}"
                symbol = CognitiveSymbol(
                    symbol_id=str(uuid.uuid4()),
                    name=node.name,
                    qualified_name=qualified,
                    symbol_type="function",
                    source_file=file_path,
                    start_line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno),
                    language=language,
                    docstring=ast.get_docstring(node),
                    decorators=[self._decorator_name(d) for d in node.decorator_list],
                    is_public=not node.name.startswith("_"),
                    complexity=self._cyclomatic_complexity(node),
                )
                self._symbol_registry.register(symbol)

            elif isinstance(node, ast.ClassDef):
                qualified = f"{file_path}::{node.name}"
                symbol = CognitiveSymbol(
                    symbol_id=str(uuid.uuid4()),
                    name=node.name,
                    qualified_name=qualified,
                    symbol_type="class",
                    source_file=file_path,
                    start_line=node.lineno,
                    end_line=getattr(node, "end_lineno", node.lineno),
                    language=language,
                    docstring=ast.get_docstring(node),
                    decorators=[self._decorator_name(d) for d in node.decorator_list],
                    is_public=not node.name.startswith("_"),
                )
                self._symbol_registry.register(symbol)

    def _analyze_typescript(self, content: str, file_path: str, language: str) -> None:
        import re
        patterns = [
            (r"(?:export\s+)?(?:default\s+)?function\s+(\w+)", "function"),
            (r"(?:export\s+)?class\s+(\w+)", "class"),
            (r"(?:export\s+)?interface\s+(\w+)", "interface"),
            (r"(?:export\s+)?const\s+(\w+)\s*=", "variable"),
            (r"(?:export\s+)?type\s+(\w+)\s*=", "type_alias"),
        ]
        for pattern, sym_type in patterns:
            for match in re.finditer(pattern, content):
                name = match.group(1)
                line = content[:match.start()].count("\n") + 1
                qualified = f"{file_path}::{name}"
                symbol = CognitiveSymbol(
                    symbol_id=str(uuid.uuid4()),
                    name=name,
                    qualified_name=qualified,
                    symbol_type=sym_type,
                    source_file=file_path,
                    start_line=line,
                    end_line=line,
                    language=language,
                    is_public=True,
                    is_exported="export" in match.group(0),
                    confidence=0.85,
                )
                self._symbol_registry.register(symbol)

    def _decorator_name(self, decorator: Any) -> str:
        try:
            if hasattr(decorator, "id"):
                return decorator.id
            if hasattr(decorator, "attr"):
                return decorator.attr
            return str(decorator)
        except Exception:
            return "unknown"

    def _cyclomatic_complexity(self, node: Any) -> int:
        import ast
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity

    def _compute_health(self) -> ArchitectureHealthScore:
        cycles = self._dependency_graph.detect_cycles()
        total_nodes = len(self._dependency_graph.get_all_nodes())
        total_edges = self._dependency_graph.total_edges

        coupling = min(1.0, total_edges / max(total_nodes * 2, 1))
        cycle_penalty = min(1.0, cycles.total_cycles / 10.0)
        overall = max(0.0, 1.0 - coupling * 0.3 - cycle_penalty * 0.4)

        return ArchitectureHealthScore(
            overall=overall,
            coupling=1.0 - coupling,
            cohesion=0.7,
            complexity=min(1.0, self._symbol_registry.total_symbols / 500.0),
            testability=0.8,
        )

    def get_snapshot(self, snapshot_id: str) -> Optional[CognitiveSnapshot]:
        return self._snapshots.get(snapshot_id)

    def get_latest_snapshot(self) -> Optional[CognitiveSnapshot]:
        return self._snapshots.get_latest()

    def get_all_snapshots(self) -> List[CognitiveSnapshot]:
        return self._snapshots.get_all()

    def get_symbol(self, qualified_name: str) -> Optional[CognitiveSymbol]:
        return self._symbol_registry.get_by_qualified_name(qualified_name)

    def get_symbols_by_file(self, file_path: str) -> List[CognitiveSymbol]:
        return self._symbol_registry.get_by_file(file_path)

    def compute_impact(self, symbol_qualified_name: str) -> ImpactReport:
        return self._impact_engine.compute_impact(symbol_qualified_name)

    def export_to_graph_entities(self) -> List[GraphEntity]:
        return self._knowledge_export.export_symbols(self._symbol_registry.get_all())

    def get_stats(self) -> CognitionStats:
        latest = self._snapshots.get_latest()
        return CognitionStats(
            total_snapshots=len(self._snapshots.get_all()),
            total_symbols=self._symbol_registry.total_symbols,
            total_files=self._symbol_registry.total_files,
            total_relations=self._dependency_graph.total_edges,
            total_cycles=self._dependency_graph.detect_cycles().total_cycles,
            last_snapshot=latest.created_at if latest else None,
        )

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.REPOSITORY_COGNITION_ENGINE,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)
