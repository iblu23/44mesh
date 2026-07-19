"""
runtime/memory/
Persistent Memory and Knowledge Intelligence for the 31-System Mesh

Provides:
- Long-term memory storage with lifecycle management
- Episodic memory for event sequences and traces
- Semantic retrieval with vector similarity search
- Knowledge graph construction and traversal
- Context optimization and relevance ranking
- Memory pruning with value-based retention

Architecture:
- MemoryStore: Unified interface for all memory types
- VectorIndex: Semantic similarity retrieval
- KnowledgeGraph: Entity-relationship reasoning
- EpisodicBuffer: Event sequence storage
- ContextOptimizer: Relevance-based context assembly
"""

from runtime.memory.semantic import (
    MemoryRecord,
    MemoryStore,
    RetrievalResult,
    SemanticIndex,
    SimilaritySearch,
)
from runtime.memory.context import (
    ContextAssembler,
    ContextConfig,
    ContextOptimizer,
    ContextWindow,
    RelevanceScorer,
)
from runtime.memory.embeddings import (
    EmbeddingManager,
    GPUEmbeddingBackend,
    CPUEmbeddingBackend,
    embed_text,
    embed_texts,
    get_embedding_manager,
    is_gpu_available,
    get_device,
)
from runtime.memory.episodic import (
    EpisodicBuffer,
    EpisodicMemory,
    Episode,
    EventRecord,
)
from runtime.memory.graph import (
    Entity,
    KnowledgeGraph,
    KnowledgeGraphBuilder,
    Relation,
    RelationType,
)
from runtime.memory.lifecycle import (
    LifecycleManager,
    MemoryLifecycle,
    PruningStrategy,
    RetentionPolicy,
    ValueScorer,
)
from runtime.memory.manager import (
    MemoryManager,
)
from runtime.memory.pii_scrubber import (
    PIIScrubber,
    MedicalPIIScrubber,
    FinancialPIIScrubber,
    PIIType,
    PIIMatch,
    PIIDetectionResult,
    get_default_scrubber,
    get_medical_scrubber,
    get_financial_scrubber,
    scrub_text,
    detect_pii,
)
from runtime.memory.compaction_trigger import (
    BudgetCompactionTrigger,
    CompactionConfig,
    AccessPatternTracker,
    create_budget_compaction_system,
)
from runtime.memory.shared_semantic import (
    SharedSemanticIndex,
    SharedSemanticMemoryManager,
    TenantSemanticRegistry,
    TenantConfig,
    create_shared_semantic_registry,
)
from runtime.memory.session import (
    AgentStateSnapshot,
    PendingDecision,
    ShortTermSession,
)
from runtime.memory.templates import (
    TemplateStore,
    TemplateStep,
    WorkflowTemplate,
)
from runtime.memory.working import (
    LRURegistry,
    WorkingMemory,
    WorkingMemoryEntry,
)
from runtime.memory.distributed import (
    DistributedMemoryManager,
    DistributedMemoryConfig,
    DistributedMemoryAdapter,
    LRUCache,
    create_distributed_memory_manager,
)
from runtime.memory.session_manager import (
    SessionManager,
)

__all__ = [
    # Semantic Memory
    "MemoryStore",
    "MemoryRecord",
    "SemanticIndex",
    "SimilaritySearch",
    "RetrievalResult",
    # Episodic Memory
    "EpisodicMemory",
    "EpisodicBuffer",
    "Episode",
    "EventRecord",
    # Knowledge Graph
    "KnowledgeGraph",
    "KnowledgeGraphBuilder",
    "Entity",
    "Relation",
    "RelationType",
    # Context
    "ContextOptimizer",
    "ContextAssembler",
    "ContextWindow",
    "ContextConfig",
    "RelevanceScorer",
    # Lifecycle
    "LifecycleManager",
    "MemoryLifecycle",
    "RetentionPolicy",
    "PruningStrategy",
    "ValueScorer",
    # Embeddings (GPU-accelerated)
    "EmbeddingManager",
    "GPUEmbeddingBackend",
    "CPUEmbeddingBackend",
    "embed_text",
    "embed_texts",
    "get_embedding_manager",
    "is_gpu_available",
    "get_device",
    # PII Scrubbing
    "PIIScrubber",
    "MedicalPIIScrubber",
    "FinancialPIIScrubber",
    "PIIType",
    "PIIMatch",
    "PIIDetectionResult",
    "get_default_scrubber",
    "get_medical_scrubber",
    "get_financial_scrubber",
    "scrub_text",
    "detect_pii",
    # Compaction Trigger
    "BudgetCompactionTrigger",
    "CompactionConfig",
    "AccessPatternTracker",
    "create_budget_compaction_system",
    # Cross-Session Semantic Sharing
    "SharedSemanticIndex",
    "SharedSemanticMemoryManager",
    "TenantSemanticRegistry",
    "TenantConfig",
    "create_shared_semantic_registry",
    # Phase 3 — Working Memory
    "WorkingMemory",
    "WorkingMemoryEntry",
    "LRURegistry",
    # Phase 3 — Short-Term Memory
    "ShortTermSession",
    "AgentStateSnapshot",
    "PendingDecision",
    # Phase 3 — Templates
    "WorkflowTemplate",
    "TemplateStep",
    "TemplateStore",
    # Phase 3 — Manager
    "MemoryManager",
    # Phase 3 — Distributed Memory (System 5.2)
    "DistributedMemoryManager",
    "DistributedMemoryConfig",
    "DistributedMemoryAdapter",
    "LRUCache",
    "create_distributed_memory_manager",
    # HacxGPT — Session Persistence (System 7)
    "SessionManager",
]

__version__ = "2026.07.13"
