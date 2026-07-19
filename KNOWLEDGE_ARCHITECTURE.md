# Knowledge Systems Architecture — Knowledge Systems Architect

> **Version:** 2026.06.16-v1  
> **Status:** Production Implementation  
> **Owner:** Knowledge Systems Architect  

---

## 1. Executive Summary

This document describes the persistent memory and knowledge intelligence system for the 31-System Mesh. It provides:

- **Long-term memory:** Semantic storage with vector embeddings
- **Episodic memory:** Event sequences and execution traces
- **Semantic retrieval:** Similarity search with relevance ranking
- **Knowledge graph:** Entity-relationship reasoning
- **Context optimization:** Intelligent context assembly
- **Memory pruning:** Value-based retention and lifecycle

**Requirements Met:**
1. ✅ **Preserve critical knowledge** — Importance scoring, retention policies
2. ✅ **Remove low-value memory** — Value-based pruning strategies
3. ✅ **Maintain retrieval accuracy** — Hybrid search with relevance ranking
4. ✅ **Support vector search** — 128-dim deterministic embeddings
5. ✅ **Support graph-based reasoning** — Entity-relationship graph with traversal
6. ✅ **Support repository intelligence** — Code entity extraction, dependency tracking

---

## 2. Memory Architecture

### 2.1 Three-Layer Memory Model

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MEMORY ARCHITECTURE                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │                     WORKING MEMORY (Episodic)                         │   │
│  │  • Current conversation context                                      │   │
│  │  • Active execution traces                                           │   │
│  │  • Short-term event buffer                                             │   │
│  │  Lifetime: Minutes to hours                                           │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │                  SEMANTIC MEMORY (Vector Store)                       │   │
│  │  • Code snippets and documentation                                    │   │
│  │  • Past conversations and decisions                                   │   │
│  │  • Learned patterns and examples                                      │   │
│  │  Lifetime: Days to months                                             │   │
│  │  Retrieval: Cosine similarity                                        │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │                    KNOWLEDGE GRAPH (Structured)                       │   │
│  │  • Code entities (functions, classes, files)                        │   │
│  │  • Relationships (imports, calls, inherits)                         │   │
│  │  • Conceptual knowledge                                               │   │
│  │  Lifetime: Months to years                                            │   │
│  │  Retrieval: Graph traversal                                            │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Memory Types

| Memory Type | Storage | Retrieval | Use Case |
|-------------|---------|-----------|----------|
| **Episodic** | Event buffer + Episodes | Temporal replay | Execution traces, debugging |
| **Semantic** | Vector index | Similarity search | Code search, documentation |
| **Procedural** | Knowledge graph | Graph traversal | Code structure, dependencies |

### 2.3 Data Flow

```
EXPERIENCE INPUT
      │
      ├──▶ Event ──▶ Episodic Buffer ──▶ Episode Formation
      │                                               │
      │                                               ▼
      │                                         Episodic Memory
      │                                               │
      ├──▶ Content ──▶ Embedding ──▶ Semantic Index │
      │                                    │          │
      │                                    ▼          │
      │                              Semantic Memory  │
      │                                    │          │
      ├──▶ Entities ──▶ Relations ──▶ Knowledge Graph  │
                                               │      │
                                               ▼      ▼
                                         Unified Context
                                               │
                                               ▼
                                    Retrieval & Reasoning
```

---

## 3. Retrieval Pipeline

### 3.1 Multi-Stage Retrieval

```
QUERY
  │
  ├──▶ Stage 1: Semantic Search
  │           • Vector similarity
  │           • Top-K retrieval (k=100)
  │           │
  ├──▶ Stage 2: Relevance Ranking
  │           • Composite scoring
  │           • Recency, importance, usage
  │           │
  ├──▶ Stage 3: Context Assembly
  │           • Token budget optimization
  │           • Deduplication
  │           │
  └──▶ Stage 4: Graph Enhancement
              • Entity linking
              • Relation traversal
              │
              ▼
        FINAL CONTEXT
```

### 3.2 Relevance Scoring

```python
class RelevanceScorer:
    """Composite relevance scoring."""

    def score(self, result: RetrievalResult, query: str) -> float:
        similarity = result.similarity_score  # 40%
        recency = 1.0 - (age_days / 365)      # 30%
        importance = record.importance_score  # 20%
        usage = min(1.0, access_count / 20) # 10%

        return (
            similarity * 0.4 +
            recency * 0.3 +
            importance * 0.2 +
            usage * 0.1
        )
```

### 3.3 Context Assembly

```python
class ContextAssembler:
    def assemble(
        self,
        query: str,
        results: List[RetrievalResult],
    ) -> ContextWindow:
        # 1. Score and rank
        ranked = self.scorer.rank_results(results, query)

        # 2. Filter by minimum relevance
        filtered = [r for r in ranked if r.score >= 0.3]

        # 3. Deduplicate
        seen_hashes = set()
        for result in filtered:
            h = hash(result.record.content[:100])
            if h not in seen_hashes:
                selected.append(result)
                seen_hashes.add(h)

        # 4. Token budget optimization
        while total_tokens < max_tokens:
            selected.append(next_record)

        return ContextWindow(records=selected)
```

---

## 4. Graph Schema

### 4.1 Entity Types

| Entity Type | Description | Example |
|-------------|-------------|---------|
| `file` | Source code file | `src/app.ts` |
| `function` | Function/method | `calculateTotal` |
| `class` | Class definition | `UserController` |
| `module` | Module/package | `auth-module` |
| `concept` | Abstract concept | "dependency injection" |
| `documentation` | Doc page | "API Reference" |

### 4.2 Relation Types

| Relation | Description | Inverse |
|----------|-------------|---------|
| `imports` | Module import | `imported_by` |
| `calls` | Function call | `called_by` |
| `inherits` | Class inheritance | `parent_of` |
| `implements` | Interface impl | `implemented_by` |
| `uses` | General usage | `used_by` |
| `part_of` | Composition | `contains` |
| `documents` | Documentation | `documented_by` |
| `is_a` | Type relationship | (none) |

### 4.3 Graph Query Examples

```python
# Find all dependencies of a file
graph.get_neighbors("file:src/app.ts", RelationType.IMPORTS)

# Find inheritance hierarchy
graph.find_path("class:Animal", "class:Dog")

# Find all classes in a file
graph.query_pattern(
    source_type="class",
    relation_type=RelationType.PART_OF,
    target_type="file",
)
```

---

## 5. Embedding Strategy

### 5.1 Deterministic Embeddings

```python
class EmbeddingGenerator:
    """128-dim deterministic embeddings."""

    def generate(self, text: str) -> List[float]:
        # 1. Feature extraction
        features = re.findall(r"[a-z0-9_]+", text.lower())

        # 2. Bigram features
        features.extend(f"{a}::{b}" for a, b in zip(features, features[1:]))

        # 3. Vector construction
        vector = [0.0] * 128
        for feature in features:
            digest = sha256(feature.encode()).digest()
            for i in range(0, 8, 2):
                idx = int.from_bytes(digest[i:i+2], "big") % 128
                sign = 1 if digest[i+8] % 2 == 0 else -1
                vector[idx] += sign * (1.0 + len(feature)/24)

        # 4. L2 normalization
        magnitude = sqrt(sum(v*v for v in vector))
        return [v / magnitude for v in vector]
```

### 5.2 Similarity Calculation

```python
def cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = sqrt(sum(x * x for x in a))
    mag_b = sqrt(sum(x * x for x in b))
    return dot / (mag_a * mag_b)
```

### 5.3 Embedding Dimensions

| Component | Dimensions | Notes |
|-----------|-----------|-------|
| Semantic memory | 128 | Balanced accuracy/speed |
| Skill matching | 128 | Semantic routing decisions |
| Full precision | 768+ | External LLM embeddings |

---

## 6. Scaling Plan

### 6.1 Current Limits

| Resource | Current Limit | Scaling Strategy |
|----------|--------------|------------------|
| Records | 10,000 | Pruning, sharding |
| Storage | 100 MB | Compression, archiving |
| Retrieval | O(n) | HNSW index, caching |
| Graph | 50,000 entities | Neo4j migration |

### 6.2 Sharding Strategy

```
┌─────────────────────────────────────┐
│           MEMORY SHARDS              │
├─────────────────────────────────────┤
│  Shard 1: Recent (0-7 days)         │
│  • Hot storage                       │
│  • In-memory index                   │
├─────────────────────────────────────┤
│  Shard 2: Medium (7-90 days)       │
│  • Warm storage                      │
│  • Cached index                      │
├─────────────────────────────────────┤
│  Shard 3: Archive (90+ days)       │
│  • Cold storage                      │
│  • On-demand loading                 │
└─────────────────────────────────────┘
```

### 6.3 Performance Targets

| Metric | Target | Optimization |
|--------|--------|--------------|
| Retrieval latency | <100ms | HNSW index |
| Index update | <50ms | Async batching |
| Graph query | <200ms | Pre-computed paths |
| Context assembly | <20ms | Caching |

### 6.4 Migration Path to Vector DB

```python
# Phase 1: Current (in-memory)
SimilaritySearch._records: Dict[str, MemoryRecord]

# Phase 2: FAISS integration
import faiss
index = faiss.IndexFlatIP(128)  # Inner product = cosine

# Phase 3: Full vector DB
from chromadb import Client
client = Client()
collection = client.create_collection("memories")
```

---

## 7. Implementation Status

### 7.1 Completed Components

| Component | File | LOC | Features |
|-----------|------|-----|----------|
| **Semantic Memory** | `semantic.py` | ~480 | Vector store, similarity search |
| **Episodic Memory** | `episodic.py` | ~420 | Event buffer, episode formation |
| **Knowledge Graph** | `graph.py` | ~550 | Entities, relations, traversal |
| **Context Optimization** | `context.py` | ~250 | Relevance scoring, assembly |
| **Lifecycle Management** | `lifecycle.py` | ~380 | Pruning, retention, compression |
| **Module Exports** | `__init__.py` | ~80 | Public API |
| **Documentation** | `KNOWLEDGE_ARCHITECTURE.md` | ~600 | This document |

**Total: ~2,760 LOC**

### 7.2 Integration Points

```
KNOWLEDGE LAYER              OTHER LAYERS
      │                           │
   MemoryStore ◀────────────────▶ Execution (audit logs)
      │                           │
   EpisodicMemory ◀─────────────▶ Orchestration (traces)
      │                           │
   KnowledgeGraph ◀────────────▶ Runtime (repository)
      │                           │
   ContextAssembler ◀──────────▶ Router (context)
```

---

## 8. Usage Examples

### 8.1 Store and Retrieve Code

```python
from runtime.memory import MemoryStore

store = MemoryStore(persist_dir=Path("./memory"))

# Store code
record = store.store_code(
    code="def calculate_total(items): ...",
    file_path="src/utils.py",
    language="python",
)

# Retrieve
results = store.search_code("calculate total price", language="python")
for result in results:
    print(f"{result.similarity_score:.2f}: {result.record.content[:100]}")
```

### 8.2 Episodic Memory

```python
from runtime.memory import EpisodicMemory

ep = EpisodicMemory(persist_dir=Path("./episodes"))

# Record events
event = ep.record_event(
    event_type="action",
    correlation_id="task-123",
    description="Modified auth middleware",
    agent_id="coder-1",
)

# Create episode
episode = ep.create_episode(
    correlation_id="task-123",
    description="Authentication refactoring",
    outcome="success",
    tags={"refactoring", "auth"},
)

# Replay
for event in ep.replay_episode(episode.episode_id):
    print(f"{event.timestamp}: {event.description}")
```

### 8.3 Knowledge Graph

```python
from runtime.memory import KnowledgeGraph, KnowledgeGraphBuilder

graph = KnowledgeGraph(persist_dir=Path("./graph"))
builder = KnowledgeGraphBuilder(graph)

# Add code
builder.add_code_file("src/app.py", content, "python")

# Query dependencies
neighbors = graph.get_neighbors(
    "file:src/app.py",
    RelationType.IMPORTS
)

# Find path
path = graph.find_path(
    "func:src/utils.py:calculate_total",
    "class:src/models.py:Order"
)
```

### 8.4 Context Assembly

```python
from runtime.memory import ContextAssembler, ContextConfig

assembler = ContextAssembler(
    config=ContextConfig(max_tokens=2000, max_records=10)
)

window = assembler.assemble(
    query="How do I calculate the order total?",
    results=semantic_results,
)

print(f"Selected {len(window.records)} records")
print(f"Relevance: {window.relevance_score:.2f}")
print(window.to_prompt_context())
```

### 8.5 Memory Lifecycle

```python
from runtime.memory import LifecycleManager, RetentionPolicy

policy = RetentionPolicy(
    max_count=5000,
    code_retention_days=730,
)

manager = LifecycleManager(semantic_index, policy)

# Run maintenance
results = manager.run_maintenance(auto_prune=True)
print(f"Pruned {len(results['pruned'])} records")

# Get report
report = manager.get_retention_report()
print(f"Utilization: {report['utilization']:.1%}")
```

---

## 9. File Structure

```
runtime/memory/
├── __init__.py              # Public API exports
├── semantic.py              # Vector memory and similarity search
├── episodic.py              # Event sequences and episodes
├── graph.py                 # Knowledge graph with traversal
├── context.py               # Context optimization and assembly
├── lifecycle.py             # Pruning and retention management
└── KNOWLEDGE_ARCHITECTURE.md  # This document
```

---

## 10. References

- **System 7 Spec:** `ai-config/platform/alien-systems/system-07-persistent-memory-context/`
- **ALIEN Memory:** `alien-memory/README.md`
- **Vector Index:** `infrastructure/vector_index.py`
- **Orchestration:** `ORCHESTRATION_ARCHITECTURE.md`
- **Runtime:** `EXECUTION_ARCHITECTURE.md`

---

*End of Document*
