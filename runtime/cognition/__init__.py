"""
runtime/cognition/
System 27 — Repository Cognition Engine

Deep repository awareness via full-fidelity AST analysis, symbol indexing,
multi-level dependency mapping, and impact-safe reasoning.

Produces immutable cognitive snapshots. Feeds System 24 (Knowledge Graph)
via one-way entity export.
"""

from runtime.cognition.engine import (
    CognitionStats,
    RepoCognitionEngine,
)
from runtime.cognition.snapshot import (
    ArchitectureHealthScore,
    CognitiveSnapshot,
    SnapshotStore,
)
from runtime.cognition.symbol_registry import (
    CognitiveSymbol,
    SymbolRegistry,
)
from runtime.cognition.dependency_graph import (
    CognitiveDependencyGraph,
    CycleReport,
    DependencyEdge,
)
from runtime.cognition.impact_engine import (
    ImpactEngine,
    ImpactReport,
)
from runtime.cognition.knowledge_export import RepoKnowledgeModel

__all__ = [
    "RepoCognitionEngine",
    "CognitionStats",
    "ArchitectureHealthScore",
    "CognitiveSnapshot",
    "SnapshotStore",
    "CognitiveSymbol",
    "SymbolRegistry",
    "CognitiveDependencyGraph",
    "CycleReport",
    "DependencyEdge",
    "ImpactEngine",
    "ImpactReport",
    "RepoKnowledgeModel",
]

__version__ = "27.0.0"
__system_id__ = 27
