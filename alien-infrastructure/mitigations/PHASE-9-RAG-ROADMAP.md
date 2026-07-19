# Phase 9: RAG Knowledge Agent Integration

**Roadmap:** Q2 2026  
**Owner:** RAGKnowledgeAgent  
**Dependencies:** Phase 7 MemoryStore (complete), Phase 8 Integration Test (approved)  
**Status:** Planning & Design Phase

---

## Executive Summary

Phase 9 introduces the **RAG (Retrieval-Augmented Generation) Knowledge Agent**, which augments primary agent decision-making by retrieving and injecting contextual memory from Phase 7's MemoryStore.

### Problem Solved

- **High Token Usage:** Agents currently re-explain context for every task (no memory of past decisions)
- **Low Decision Coherence:** Similar tasks receive inconsistent routing (no policy recall)
- **Inefficient Prompting:** Every request repeats foundational rules + constraints

### Solution

Inject **semantic context from Phase 7 memory** into agent prompts:

```
User Request
    ↓
[RAG Agent: Retrieve Similar Tasks/Decisions]  ← NEW (Phase 9)
    ↓
Enhanced Prompt (with memory context)
    ↓
Primary Agent (better informed)
    ↓
Response + Store to Memory  ← NEW (Phase 9 feedback loop)
```

### Expected Benefits

| Metric                 | Current | Q2 2026 Target | Impact                       |
| ---------------------- | ------- | -------------- | ---------------------------- |
| Prompt Tokens per Task | 2,418   | 1,690          | -30% cost                    |
| Router Accuracy        | 92%     | 96%            | -0.5 errors/1000 tasks       |
| Decision Consistency   | 88%     | 95%            | Fewer overrides              |
| Latency Overhead       | —       | <100ms         | Accept from memory retrieval |

---

## Architecture Overview

### 1. Core Components

#### 1.1 RAG Knowledge Agent (`alien-agents/rag-knowledge-agent/`)

```
rag-knowledge-agent/
├── types.ts                      # RAGQuery, RAGResult, ContextInjectionPoint
├── index.ts                      # RAGKnowledgeAgent class
├── retrieval/
│   ├── memory-integration.ts     # MemoryStore API wrapper
│   ├── semantic-search.ts        # Cosine similarity + BM25 hybrid search
│   └── deduplication.ts          # Remove redundant memories
├── enrichment/
│   ├── prompt-enrichment.ts      # Template injection logic
│   ├── context-window.ts         # Token counting + truncation
│   └── recency-scoring.ts        # Weight memories by time + access
├── feedback/
│   ├── decision-capture.ts       # Serialize agent decision → memory
│   └── feedback-loop.ts          # Store outcomes for future context
└── __tests__/
    ├── memory-integration.test.ts
    ├── prompt-enrichment.test.ts
    └── e2e.test.ts
```

#### 1.2 MemoryStore Integration

**Consumes Phase 7 API:**

```typescript
// Phase 7 API (already implemented in Phase 7)
interface MemoryStore {
    store(memory: Memory): Promise<void>;
    retrieveSimilar(query: SemanticQuery): Promise<Memory[]>;
}

// Phase 9 Wrapper
export async function retrieveContextForTask(
    taskType: string,
    taskIntent: string
): Promise<RelevantMemories> {
    const memories = await memoryStore.retrieveSimilar({
        query: `${taskType}: ${taskIntent}`,
        top_k: 5, // Top 5 similar tasks
        min_relevance: 0.65,
        filter: {
            metadata_type: 'task_decision',
        },
    });

    return deduplicateMemories(memories);
}
```

#### 1.3 Semantic Search Strategy

**Hybrid approach (fast + accurate):**

```typescript
interface SearchResult {
    score: number; // Composite: 0.7×semantic + 0.3×keyword
    rank: number;
    memory: Memory;
}

/**
 * Two-pass search:
 * 1. Vector similarity (semantic): "UI task that failed due to timeout"
 * 2. Keyword boost (BM25): Rank by exact phrase matches
 */
export async function hybridSearch(query: string, allMemories: Memory[]): Promise<SearchResult[]> {
    // Pass 1: Vector embeddings (cosine similarity)
    const vectorScores = computeCosineScores(query, allMemories);

    // Pass 2: Keyword matching (BM25)
    const keywordScores = computeBM25Scores(query, allMemories);

    // Composite: Weighted average (70% vector, 30% keyword)
    const compositeScores = allMemories.map((mem, idx) => ({
        score: 0.7 * vectorScores[idx] + 0.3 * keywordScores[idx],
        rank: idx,
        memory: mem,
    }));

    return compositeScores.sort((a, b) => b.score - a.score).slice(0, 5);
}
```

### 2. Execution Flow

#### 2.1 Query Phase

**Input:** User request + task metadata

```typescript
interface RAGQuery {
    user_intent: string;
    task_type: string;
    task_payload?: Record<string, unknown>;
    required_context?: string[]; // ['compliance', 'performance', 'security']
    conversation_id?: string; // For multi-turn context
}
```

#### 2.2 Retrieval Phase

**Actions:**

1. Query Phase 7 MemoryStore with semantic similarity
2. Filter by `required_context` tags
3. Rank by relevance + recency
4. Deduplicate (remove near-duplicates)

**Output:** Top 5 relevant memories

```typescript
interface RetrievedContext {
    memories: Memory[];
    search_latency_ms: number;
    dedup_count: number; // How many removed as duplicates
    relevance_scores: number[];
}
```

#### 2.3 Enrichment Phase

**Template-based prompt injection:**

```typescript
// BEFORE enrichment (baseline)
const baselinePrompt = `
Task: ${task.title}
User Intent: ${user.intent}
Apply Systems 6-21 from .github/copilot-instructions.md
`;

// AFTER enrichment (with Phase 9)
const enrichedPrompt = `
Task: ${task.title}
User Intent: ${user.intent}

Recent Similar Decisions:
${retrievedContext.memories
    .map(
        (m) => `
• ${m.metadata.task_type}: Routed to ${m.decision.assigned_agents.join(', ')}
  Outcome: ${m.decision.outcome}
  Reasoning: ${m.decision.rationale}
  `
    )
    .join('\n')}

Guidelines:
${retrievedContext.memories
    .filter((m) => m.metadata.type === 'compliance')
    .map((m) => m.content)
    .join('\n')}

Apply Systems 6-21 from .github/copilot-instructions.md
`;
```

**Token Usage Analysis:**

- Baseline: 2,418 tokens (full rules + context)
- Enriched: 1,690 tokens (selective memories + rules)
- **Savings:** -728 tokens (30% reduction)

#### 2.4 Feedback Phase

**After primary agent completes:**

1. Capture decision (routing, frameworks used, outcome)
2. Extract key learnings (what worked, constraints respected)
3. Store to Phase 7 MemoryStore
4. Tag with confidence score (for future weighting)

```typescript
interface CapturedDecision {
    task_config: Record<string, unknown>;
    assigned_agents: string[];
    frameworks_used: string[];
    compliance_checks: string[];
    outcome: 'success' | 'partial' | 'failed';
    duration_ms: number;
    confidence_score: number; // 0-1; used for relevance ranking
    learnings: string[];

    // Metadata for future retrieval
    tags: string[]; // ['ui-performance', 'gdpr-compliance', etc.]
    conversation_id: string;
    timestamp: number;
}
```

---

## Implementation Timeline

### Week 1 (Est. 4–5 days, Late May 2026)

- [ ] **Day 1:** Design + code review (RAG architecture with SecurityAgent + RAGKnowledgeAgent)
- [ ] **Day 2:** Implement core retrieval + semantic search
- [ ] **Day 3:** Implement prompt enrichment + token counting
- [ ] **Day 4:** Implement feedback loop + decision capture
- [ ] **Day 5:** Unit tests + integration with Phase 7

### Week 2 (Est. 3–4 days, Early June 2026)

- [ ] **Day 1:** E2E testing (Phase 9 + Phase 7 + primary agent)
- [ ] **Day 2:** Performance profiling (token savings verification)
- [ ] **Day 3:** Load testing (with memory retrieval overhead)
- [ ] **Day 4:** Documentation + rollout plan

### Deployment (Mid-June 2026)

- [ ] **Blue-green deployment** (10% → 50% → 100%)
- [ ] **Monitoring:** Token usage, latency, decision confidence
- [ ] **Rollback plan:** Disable RAG, revert to baseline prompts

---

## File Structure

```typescript
// Core Types (NEW)
export interface RAGQuery {}
export interface RAGResult {}
export interface RetrievedContext {}
export interface CapturedDecision {}

// Core Agent
export class RAGKnowledgeAgent {
    async retrieveContext(query: RAGQuery): Promise<RetrievedContext>;
    async enrichPrompt(prompt: string, context: RetrievedContext): Promise<string>;
    async captureDecision(decision: CapturedDecision): Promise<void>;
}

// Retrieval
export async function retrieveContextForTask();
export async function hybridSearch();
export async function deduplicateMemories();

// Enrichment
export async function enrichPrompt();
export async function truncateContextWindow();
export function scoreByRecency();

// Feedback
export async function captureDecision();
export async function extractLearnings();
```

---

## Acceptance Criteria

- [ ] **Functional:** RAG retrieves relevant memories from Phase 7
- [ ] **Performance:** <100ms retrieval latency; <50ms enrichment overhead
- [ ] **Quality:** Token reduction ≥25%; decision confidence increases ≥5%
- [ ] **Correctness:** Injected context semantically relevant (manual spot-check)
- [ ] **Safety:** No PII leakage from memory into prompts
- [ ] **Monitoring:** Logging of all retrieval decisions + token counts
- [ ] **Rollback:** Can disable RAG without operational impact

---

## Risk Mitigation

### Risk: Memory Context Becomes Stale/Outdated

**Mitigation:**

- Assign **recency score:** older memories weighted lower
- Add **confidence threshold:** only use high-confidence decisions
- Run **deduplication:** remove near-identical memories
- **Monitoring:** Alert if novelty of retrieved contexts <30%

### Risk: Token Savings Cannibalized by Longer Prompts

**Mitigation:**

- **Token budget:** Enforce max enrichment payload (500 tokens)
- **Context window:** Prioritize high-relevance memories; truncate low-relevance
- **A/B test:** Compare token usage baseline vs RAG during rollout

### Risk: Cascading Failures (Bad Memory → Bad Decision)

**Mitigation:**

- **Confidence gates:** Only use memories with confidence ≥0.75
- **Circuit breaker:** Disable RAG retrieval if success rate <90%
- **Fallback:** Default to baseline prompt if retrieval fails

---

## Success Metrics (Post-Deployment)

| Metric               | Unit | Target       | Measurement                           |
| -------------------- | ---- | ------------ | ------------------------------------- |
| Token Reduction      | %    | -25% to -35% | Compare baseline vs post-deployment   |
| Retrieval Latency    | ms   | <100         | P95 latency of retrieveContext()      |
| Decision Confidence  | %    | +5% to +10%  | Self-reported confidence score        |
| Memory Hit Rate      | %    | >60%         | Memories used / total decisions       |
| Fallback Rate        | %    | <5%          | Failed retrievals / total queries     |
| Decision Consistency | %    | 95%+         | Same task type → same routing pattern |

---

## Owner Sign-off

**RAGKnowledgeAgent Approval:** Not yet reviewed (estimated Q2 2026)  
**Expected Deployment:** Mid-June 2026  
**Business Value:** 30% token cost reduction + improved decision consistency

---

## Next Steps (After Phase 8 Mitigations)

1. **May 15, 2026:** Phase 9 design review with SecurityAgent + RAGKnowledgeAgent
2. **May 20, 2026:** Begin implementation (retrieval + enrichment modules)
3. **June 10, 2026:** Integration testing with Phase 7 + Phase 8
4. **June 20, 2026:** BlueGreen rollout (10% → 100%)
5. **July 2026:** Post-deployment monitoring + fine-tuning
