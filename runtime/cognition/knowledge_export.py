"""
runtime/cognition/knowledge_export.py
System 27 — Repository Cognition Engine: Knowledge Export.

Converts cognitive snapshots and symbol registries into graph-ready
entities for System 24 (Knowledge Graph Intelligence).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.knowledge.schema import EntityType, GraphEntity, Provenance
from runtime.cognition.symbol_registry import CognitiveSymbol


class RepoKnowledgeModel:
    """Exports repository cognition data to knowledge graph entities."""

    _TYPE_MAP: Dict[str, EntityType] = {
        "class": EntityType.CLASS,
        "function": EntityType.FUNCTION,
        "method": EntityType.METHOD,
        "variable": EntityType.VARIABLE,
        "module": EntityType.MODULE,
        "interface": EntityType.INTERFACE,
        "type_alias": EntityType.TYPE_ALIAS,
        "component": EntityType.COMPONENT,
        "service": EntityType.SERVICE,
        "api_route": EntityType.API_ROUTE,
        "middleware": EntityType.MIDDLEWARE,
    }

    def export_symbol(self, symbol: CognitiveSymbol) -> GraphEntity:
        entity_type = self._TYPE_MAP.get(symbol.symbol_type, EntityType.FUNCTION)

        return GraphEntity(
            entity_id=str(uuid.uuid4()),
            canonical_name=symbol.qualified_name,
            entity_type=entity_type,
            display_name=symbol.name,
            source_file=symbol.source_file,
            source_lines=(symbol.start_line, symbol.end_line),
            language=symbol.language,
            attributes={
                "complexity": symbol.complexity,
                "is_public": symbol.is_public,
                "is_exported": symbol.is_exported,
                "decorators": symbol.decorators,
                "call_sites": symbol.call_sites,
            },
            tags={symbol.symbol_type, symbol.language},
            confidence=symbol.confidence,
            provenance=Provenance(
                source_system=27,
                source_type="ast_parse",
                correlation_id=symbol.symbol_id,
                assertion_confidence=symbol.confidence,
            ),
        )

    def export_symbols(self, symbols: List[CognitiveSymbol]) -> List[GraphEntity]:
        return [self.export_symbol(s) for s in symbols]

    def export_file_entity(self, file_path: str, language: str, symbol_count: int) -> GraphEntity:
        return GraphEntity(
            entity_id=str(uuid.uuid4()),
            canonical_name=f"file:{file_path}",
            entity_type=EntityType.FILE,
            display_name=file_path.split("/")[-1],
            source_file=file_path,
            language=language,
            attributes={"symbol_count": symbol_count},
            tags={language, "file"},
            confidence=1.0,
            provenance=Provenance(
                source_system=27,
                source_type="ast_parse",
                correlation_id="",
                assertion_confidence=1.0,
            ),
        )

    def export_repository_entity(self, repo_root: str, file_count: int, symbol_count: int) -> GraphEntity:
        return GraphEntity(
            entity_id=str(uuid.uuid4()),
            canonical_name=f"repository:{repo_root}",
            entity_type=EntityType.REPOSITORY,
            display_name=repo_root.split("/")[-1],
            attributes={"file_count": file_count, "symbol_count": symbol_count},
            tags={"repository"},
            confidence=1.0,
            provenance=Provenance(
                source_system=27,
                source_type="ast_parse",
                correlation_id="",
                assertion_confidence=1.0,
            ),
        )
