# Evolution Engine (System 25) — End-to-End Mesh Wiring Implementation Plan

**Generated:** 2026-07-11 | **Status:** Ready for Implementation
**Total Effort:** 16.5 engineering days | **Phases:** 8

---

## Phase 1: Event Subscriptions in SelfEvolutionEngine (0.5 days)

### Files to Modify
- `runtime/self_evolution/engine.py` — Add `_subscribe_to_events()` in `initialize()`

### Implementation
```python
async def initialize(self) -> Result[None, Exception]:
    self._initialized = True
    # Subscribe to declared event streams
    await self._event_bus.subscribe("analytics.*", self._on_analytics_signal)
    await self._event_bus.subscribe("agent.completed", self._on_agent_completed)
    await self._event_bus.subscribe("agent.failed", self._on_agent_failed)
    await self._event_bus.subscribe("validation.gate.*", self._on_validation_gate)
    await self._train_learned_ranker()
    self._aggregation_task = asyncio.create_task(self._streaming_flush_loop())
    return Result.ok(None)

async def _on_agent_completed(self, event: DomainEvent) -> None:
    agent_id = event.payload.get("agent_id")
    task_id = event.payload.get("task_id")
    await self.create_and_ingest(
        signal_type=SignalType.AGENT_COMPLETED,
        source_system=SystemId(event.source_system),
        correlation_id=event.correlation_id,
        subject_id=agent_id,
        subject_type=SubjectType.AGENT,
        observed_value=1.0,
        unit="boolean",
        context={"task_id": task_id},
    )

async def _on_agent_failed(self, event: DomainEvent) -> None:
    agent_id = event.payload.get("agent_id")
    task_id = event.payload.get("task_id")
    error = event.payload.get("error_message", "")
    await self.create_and_ingest(
        signal_type=SignalType.AGENT_FAILED,
        source_system=SystemId(event.source_system),
        correlation_id=event.correlation_id,
        subject_id=agent_id,
        subject_type=SubjectType.AGENT,
        observed_value=1.0,
        unit="boolean",
        context={"task_id": task_id, "error": error},
    )

async def _on_validation_gate(self, event: DomainEvent) -> None:
    gate_id = event.payload.get("gate_id")
    passed = event.event_type.endswith(".passed")
    signal_type = SignalType.VALIDATION_PASSED if passed else SignalType.VALIDATION_FAILED
    await self.create_and_ingest(
        signal_type=signal_type,
        source_system=SystemId(event.source_system),
        correlation_id=event.correlation_id,
        subject_id=gate_id,
        subject_type=SubjectType.WORKFLOW,
        observed_value=1.0 if passed else 0.0,
        unit="boolean",
        context={"violations": event.payload.get("violations", [])},
    )

async def _on_analytics_signal(self, event: DomainEvent) -> None:
    # Map analytics events to learning signals
    signal_map = {
        "analytics.page_view": (SignalType.EXECUTION_OUTCOME, "page_view"),
        "analytics.click_event": (SignalType.EXECUTION_OUTCOME, "click"),
        "analytics.session_started": (SignalType.EXECUTION_OUTCOME, "session_start"),
        "analytics.session_ended": (SignalType.EXECUTION_OUTCOME, "session_end"),
        "analytics.friction_detected": (SignalType.QUALITY_SCORE, "friction"),
        "analytics.insight_ready": (SignalType.QUALITY_SCORE, "insight"),
    }
    if event.event_type in signal_map:
        signal_type, context_type = signal_map[event.event_type]
        await self.create_and_ingest(
            signal_type=signal_type,
            source_system=SystemId(event.source_system),
            correlation_id=event.correlation_id,
            subject_id=event.payload.get("page_id") or event.payload.get("session_id", "unknown"),
            subject_type=SubjectType.WORKFLOW,
            observed_value=event.payload.get("value", 1.0),
            unit="count",
            context={"analytics_type": context_type, **event.payload},
        )
```

---

## Phase 2: Validation Pipeline Event Emission (1 day)

### Files to Create/Modify
- `runtime/validation/pipeline.py` (new) — Validation gate execution with event emission
- `runtime/validation/__init__.py` (new) — Export ValidationPipeline

### Implementation
```python
# runtime/validation/pipeline.py
from __future__ import annotations
import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.events import SystemEventTypes

@dataclass
class ValidationResult:
    gate_id: str
    passed: bool
    violations: List[str] = field(default_factory=list)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    duration_ms: float = 0.0

class ValidationGate:
    def __init__(self, gate_id: str, validator: Callable[[Any], asyncio.coroutine], event_bus: EventBus):
        self.gate_id = gate_id
        self._validator = validator
        self._event_bus = event_bus

    async def execute(self, artifact: Any) -> ValidationResult:
        start = datetime.now(timezone.utc)
        correlation_id = str(uuid.uuid4())
        try:
            result = await self._validator(artifact)
            passed = bool(result)
            violations = [] if passed else [str(result)] if isinstance(result, str) else ["Validation failed"]
        except Exception as e:
            passed = False
            violations = [str(e)]
        
        duration_ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000
        
        validation_result = ValidationResult(
            gate_id=self.gate_id,
            passed=passed,
            violations=violations,
            correlation_id=correlation_id,
            duration_ms=duration_ms,
        )
        
        # Emit event for Evolution Engine
        event_type = SystemEventTypes.VALIDATION_GATE_PASSED if passed else SystemEventTypes.VALIDATION_GATE_FAILED
        await self._event_bus.publish(DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.VALIDATION_PIPELINE,
            correlation_id=correlation_id,
            payload={"gate_id": self.gate_id, "violations": violations, "duration_ms": duration_ms},
        ))
        
        return validation_result

class ValidationPipeline:
    def __init__(self, event_bus: EventBus):
        self._gates: Dict[str, ValidationGate] = {}
        self._event_bus = event_bus

    def register_gate(self, gate_id: str, validator: Callable[[Any], asyncio.coroutine]) -> None:
        self._gates[gate_id] = ValidationGate(gate_id, validator, self._event_bus)

    async def run_gate(self, gate_id: str, artifact: Any) -> ValidationResult:
        gate = self._gates.get(gate_id)
        if not gate:
            return ValidationResult(gate_id=gate_id, passed=False, violations=[f"Gate {gate_id} not found"])
        return await gate.execute(artifact)

    async def run_all(self, artifact: Any) -> List[ValidationResult]:
        return await asyncio.gather(*[gate.execute(artifact) for gate in self._gates.values()])
```

---

## Phase 3: Analytics Intel Implementation (2 days)

### Files to Create
- `runtime/analytics/intel.py` (new) — Analytics intelligence with event emission
- `runtime/analytics/__init__.py` (new) — Export AnalyticsIntelEngine

### Implementation
```python
# runtime/analytics/intel.py
from __future__ import annotations
import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.events import SystemEventTypes

@dataclass
class AnalyticsEvent:
    event_type: str
    payload: Dict[str, Any]
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))

class AnalyticsIntelEngine:
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._session_data: Dict[str, Dict[str, Any]] = {}

    async def track_page_view(self, page_id: str, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        await self._emit(SystemEventTypes.SEO_ANALYSIS_COMPLETED, {
            "page_id": page_id,
            "session_id": session_id,
            "event_type": "page_view",
            "value": 1.0,
            **(metadata or {}),
        })

    async def track_click(self, element_id: str, page_id: str, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        await self._emit("analytics.click_event", {
            "element_id": element_id,
            "page_id": page_id,
            "session_id": session_id,
            "event_type": "click",
            "value": 1.0,
            **(metadata or {}),
        })

    async def start_session(self, session_id: str, user_id: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        self._session_data[session_id] = {
            "started_at": datetime.now(timezone.utc),
            "user_id": user_id,
            "page_views": 0,
            "clicks": 0,
        }
        await self._emit("analytics.session_started", {
            "session_id": session_id,
            "user_id": user_id,
            "event_type": "session_start",
            "value": 1.0,
            **(metadata or {}),
        })

    async def end_session(self, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        session = self._session_data.pop(session_id, {})
        await self._emit("analytics.session_ended", {
            "session_id": session_id,
            "duration_seconds": (datetime.now(timezone.utc) - session.get("started_at", datetime.now(timezone.utc))).total_seconds(),
            "page_views": session.get("page_views", 0),
            "clicks": session.get("clicks", 0),
            "event_type": "session_end",
            "value": 1.0,
            **(metadata or {}),
        })

    async def report_friction(self, page_id: str, friction_type: str, severity: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        await self._emit("analytics.friction_detected", {
            "page_id": page_id,
            "friction_type": friction_type,
            "severity": severity,
            "event_type": "friction",
            "value": severity,
            **(metadata or {}),
        })

    async def report_insight(self, insight_type: str, confidence: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        await self._emit("analytics.insight_ready", {
            "insight_type": insight_type,
            "confidence": confidence,
            "event_type": "insight",
            "value": confidence,
            **(metadata or {}),
        })

    async def _emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        await self._event_bus.publish(DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        ))
```

---

## Phase 4: Model Router Bridge (0.5 days)

### Files to Modify
- `runtime/model_router/router.py` — Add subscription to evolution routing weights

### Implementation
```python
# In ModelIntelligenceRouter.__init__ add:
self._routing_weights_subscription = None

# In ModelIntelligenceRouter.initialize() add:
async def initialize(self) -> Result[None, Exception]:
    # ... existing init ...
    if self._event_bus:
        self._routing_weights_subscription = await self._event_bus.subscribe(
            "evolution.routing.weights.*", 
            self._on_routing_weights_update
        )
    return Result.ok(None)

async def _on_routing_weights_update(self, event: DomainEvent) -> None:
    weights = event.payload.get("weights", {})
    if weights:
        from runtime.model_router.scorer import ScoringWeights
        self._scorer.update_weights(ScoringWeights(**weights))

# In ModelIntelligenceRouter.shutdown() add:
if self._routing_weights_subscription:
    await self._routing_weights_subscription.unsubscribe()
```

---

## Phase 5: Evolution Engine Emits Routing Weights (0.5 days)

### Files to Modify
- `runtime/self_evolution/optimizer.py` — RoutingOptimizer emits weights
- `runtime/self_evolution/engine.py` — Add routing weights emission

### Implementation
```python
# In RoutingOptimizer.analyze_routing() after generating actions:
async def _emit_routing_weights(self, route_id: str, weights: Dict[str, float]) -> None:
    if self._event_bus:
        await self._event_bus.publish(DomainEvent.create(
            event_type="evolution.routing.weights.updated",
            source_system=SystemId.SELF_EVOLUTION_ENGINE,
            correlation_id=str(uuid.uuid4()),
            payload={"route_id": route_id, "weights": weights},
        ))

# In SelfEvolutionEngine.run_optimization_cycle() after routing actions:
for action in routing_actions:
    if action.action_type == EvolutionActionType.PREFER_MODEL_FOR_TASK:
        weights = {"model_preference": action.subject_id}
        await self._emit_routing_weights(action.subject_id, weights)
```

---

## Phase 6: Public API Routes (2 days)

### Files to Create
```
src/app/api/admin/evolution/
├── rankings/route.ts      → GET agent rankings
├── actions/route.ts       → GET/POST evolution actions (approve/apply)
├── signals/route.ts       → GET learning signals
├── stats/route.ts         → GET engine stats
├── canary/route.ts        → GET/POST canary status
├── ranker/route.ts        → POST retrain learned ranker
└── route.ts               → Main evolution status
```

### Implementation (Next.js 16 App Router)
```typescript
// src/app/api/admin/evolution/route.ts
import { NextResponse } from "next/server";
import { getMeshContext } from "@/runtime/bootstrap";

export async function GET() {
  const ctx = await getMeshContext();
  if (!ctx.self_evolution) {
    return NextResponse.json({ error: "Evolution engine not initialized" }, { status: 503 });
  }
  const stats = ctx.self_evolution.get_stats();
  return NextResponse.json({
    total_signals: stats.total_signals,
    total_actions: stats.total_actions,
    pending_actions: stats.pending_actions,
    applied_actions: stats.applied_actions,
    agents_tracked: stats.agents_tracked,
    streaming_windows_completed: stats.streaming_windows_completed,
    action_outcomes_tracked: stats.action_outcomes_tracked,
    learned_ranker_trained: stats.learned_ranker_trained,
    learned_ranker_active: stats.learned_ranker_active,
  });
}
```

---

## Phase 7: Merge SkillEvolutionTracker → SelfEvolutionEngine (1 day)

### Files to Modify
- `runtime/evolution/skills.py` — Emit events from SkillEvolutionTracker
- `runtime/self_evolution/engine.py` — Subscribe to skill metrics events

### Implementation
```python
# In SkillEvolutionTracker.record_metrics() add:
if self._event_bus:
    await self._event_bus.publish(DomainEvent.create(
        event_type="skill.metrics.recorded",
        source_system=SystemId.DYNAMIC_SKILL_REGISTRY,
        correlation_id=execution_data.get("correlation_id", str(uuid.uuid4())),
        payload={
            "skill_id": skill_id,
            "quality_score": execution_data.get("quality_score", 50.0),
            "latency_ms": execution_data.get("avg_latency_ms", 0),
            "success_rate": execution_data.get("success_rate", 100.0),
            "tokens": execution_data.get("avg_tokens", 0),
        }
    ))

# In SelfEvolutionEngine initialize() add subscription:
await self._event_bus.subscribe("skill.metrics.recorded", self._on_skill_metrics)

async def _on_skill_metrics(self, event: DomainEvent) -> None:
    skill_id = event.payload.get("skill_id")
    quality = event.payload.get("quality_score", 50.0)
    latency = event.payload.get("latency_ms", 0)
    success = event.payload.get("success_rate", 100.0)
    
    await self.create_and_ingest(
        signal_type=SignalType.QUALITY_SCORE,
        source_system=SystemId(event.source_system),
        correlation_id=event.correlation_id,
        subject_id=skill_id,
        subject_type=SubjectType.SKILL,
        observed_value=quality,
        unit="score_0_100",
        context={"latency_ms": latency, "success_rate": success},
    )
    
    # Also ingest latency and success as separate signals
    await self.create_and_ingest(
        signal_type=SignalType.LATENCY_MEASUREMENT,
        source_system=SystemId(event.source_system),
        correlation_id=event.correlation_id,
        subject_id=skill_id,
        subject_type=SubjectType.SKILL,
        observed_value=latency,
        unit="ms",
    )
```

---

## Phase 8: Drizzle Persistence Layer (1 day)

### Files to Create
- `drizzle/00XX_evolution_signals.sql` — Migration
- `src/db/schema/evolution.ts` — Schema definition
- `runtime/self_evolution/signal_store.py` — PostgreSQL backend option

### Implementation
```sql
-- drizzle/00XX_evolution_signals.sql
CREATE TABLE learning_signals (
    signal_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    signal_type VARCHAR(64) NOT NULL,
    signal_version INT NOT NULL DEFAULT 1,
    source_system INT NOT NULL,
    correlation_id UUID NOT NULL,
    subject_id VARCHAR(256) NOT NULL,
    subject_type VARCHAR(32) NOT NULL,
    observed_value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(32) NOT NULL,
    context JSONB NOT NULL DEFAULT '{}',
    observation_confidence DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    sample_weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    tenant_id UUID  -- for multi-tenant isolation
);

CREATE INDEX idx_signals_subject ON learning_signals(subject_id, signal_type);
CREATE INDEX idx_signals_correlation ON learning_signals(correlation_id);
CREATE INDEX idx_signals_collected ON learning_signals(collected_at DESC);
CREATE INDEX idx_signals_tenant ON learning_signals(tenant_id) WHERE tenant_id IS NOT NULL;
```

```typescript
// src/db/schema/evolution.ts
import { pgTable, uuid, varchar, integer, doublePrecision, jsonb, timestamp, index } from "drizzle-orm/pg-core";

export const learningSignals = pgTable("learning_signals", {
  signalId: uuid("signal_id").primaryKey().defaultRandom(),
  signalType: varchar("signal_type", { length: 64 }).notNull(),
  signalVersion: integer("signal_version").notNull().default(1),
  sourceSystem: integer("source_system").notNull(),
  correlationId: uuid("correlation_id").notNull(),
  subjectId: varchar("subject_id", { length: 256 }).notNull(),
  subjectType: varchar("subject_type", { length: 32 }).notNull(),
  observedValue: doublePrecision("observed_value").notNull(),
  unit: varchar("unit", { length: 32 }).notNull(),
  context: jsonb("context").notNull().default({}),
  observationConfidence: doublePrecision("observation_confidence").notNull().default(1.0),
  sampleWeight: doublePrecision("sample_weight").notNull().default(1.0),
  collectedAt: timestamp("collected_at", { withTimezone: true }).notNull().defaultNow(),
  expiresAt: timestamp("expires_at", { withTimezone: true }),
  tenantId: uuid("tenant_id"),
}, (table) => ({
  subjectIdx: index("idx_signals_subject").on(table.subjectId, table.signalType),
  correlationIdx: index("idx_signals_correlation").on(table.correlationId),
  collectedIdx: index("idx_signals_collected").on(table.collectedAt),
  tenantIdx: index("idx_signals_tenant").on(table.tenantId),
}));
```

---

## Phase 9: ALIEN.py Probe Fix (0.5 days)

### Files to Modify
- `ALIEN.py` — Use bootstrapped engine with event bus

### Implementation
```python
# In _run_self_evolution_probe():
# Get or create MeshContext with real event bus
from runtime.bootstrap import bootstrap_mesh

async def _exercise() -> Dict[str, Any]:
    # Use the SAME event bus as the mesh
    mesh_ctx = await bootstrap_mesh()
    engine = mesh_ctx.self_evolution
    
    # ... rest of probe uses mesh_ctx.self_evolution ...
    # No need to create new engine!
```

---

## Phase 10: Security Hardening (1 day)

### Files to Modify
- `runtime/self_evolution/signal_store.py` — Add tenant_id, PII redaction
- `runtime/self_evolution/engine.py` — Add source validation, rate limiting

### Implementation
```python
# In LearningSignal add:
tenant_id: Optional[str] = None

# In ingest() add validation:
ALLOWED_SOURCE_SYSTEMS = {s.value for s in SystemId}
if signal.source_system not in ALLOWED_SOURCE_SYSTEMS:
    return Result.err(ValueError(f"Invalid source_system: {signal.source_system}"))

# Rate limiting per source_system:
self._rate_limits: Dict[int, List[datetime]] = {}
now = datetime.now(timezone.utc)
window_start = now - timedelta(minute=1)
recent = [t for t in self._rate_limits.get(signal.source_system, []) if t > window_start]
if len(recent) > 1000:  # 1000 signals/minute per source
    return Result.err(RuntimeError("Rate limit exceeded"))
self._rate_limits.setdefault(signal.source_system, []).append(now)

# PII redaction in context:
PII_FIELDS = {"patient_name", "date_of_birth", "pesel", "diagnosis", "prescription", "insurance_id", "email", "phone", "address"}
redacted_context = {k: "[REDACTED]" if k.lower() in PII_FIELDS else v for k, v in signal.context.items()}
```

---

## Phase 11: Background Optimization Job (1 day)

### Files to Create
- `runtime/self_evolution/scheduler.py` (new) — Periodic optimization cycle

### Implementation
```python
# runtime/self_evolution/scheduler.py
from __future__ import annotations
import asyncio
import logging
from typing import Optional

from runtime.interfaces import Result
from runtime.self_evolution.engine import SelfEvolutionEngine

logger = logging.getLogger(__name__)

class EvolutionScheduler:
    def __init__(self, engine: SelfEvolutionEngine, interval_seconds: int = 300):
        self._engine = engine
        self._interval = interval_seconds
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self) -> Result[None, Exception]:
        if self._running:
            return Result.ok(None)
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        return Result.ok(None)

    async def stop(self) -> Result[None, Exception]:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        return Result.ok(None)

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self._interval)
                if not self._running:
                    break
                logger.info("Running evolution optimization cycle")
                actions = await self._engine.run_optimization_cycle()
                logger.info(f"Generated {len(actions)} optimization actions")
                
                # Auto-apply non-human-approval actions
                for action in actions:
                    if not action.requires_human_approval and action.is_actionable:
                        await self._engine.apply_action(action.action_id)
                        logger.info(f"Auto-applied action: {action.action_id} ({action.action_type.value})")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Optimization cycle failed: {e}")
                await asyncio.sleep(60)  # Back off on error
```

---

## Phase 12: Admin Dashboard Components (3 days)

### Files to Create
```
src/components/admin/evolution/
├── EvolutionDashboard.tsx           → Main dashboard
├── AgentRankingsTable.tsx           → Rankings with ELO/learned scores
├── ActionReviewQueue.tsx            → Pending actions with approve/reject
├── CanaryMonitor.tsx                → Active canary deployments
├── LearnedRankerInsights.tsx        → Feature importance, training stats
├── SignalExplorer.tsx               → Query/filter signals
└── EvolutionStatsCards.tsx          → Key metrics cards
```

### Design Requirements
- Glassmorphism panels per DESIGN.md
- Frequency spectrum palette (brand-plum-deep, brand-champagne)
- `duration-200 ease-in-out` transitions
- WCAG AAA contrast
- Responsive, i18n-ready (pl/en/de)

---

## Phase 13: Integration Tests (2 days)

### Files to Create
- `__tests__/evolution_integration.test.py` — Full event flow tests
- `__tests__/evolution_api.test.ts` — API route tests

### Test Coverage
1. Event subscription → signal ingestion → ranking update
2. Validation gate pass/fail → signal → agent ranking change
3. Analytics events → signal ingestion
4. Skill metrics → signal ingestion → learned ranker training
5. Optimization cycle → actions → canary deployment
6. API routes return correct data
7. Multi-tenant isolation
8. PII redaction in signals

---

## Implementation Order (Dependencies)

```
Phase 1 (Event Subscriptions) 
    ↓
Phase 2 (Validation Events) + Phase 3 (Analytics Intel)  [parallel]
    ↓
Phase 4 (Model Router Bridge) + Phase 5 (Emit Routing Weights)  [parallel]
    ↓
Phase 7 (Skill Tracker Bridge)  [depends on Phase 1]
    ↓
Phase 8 (Persistence)  [can start anytime after Phase 1]
    ↓
Phase 9 (Probe Fix)  [depends on Phase 1]
    ↓
Phase 10 (Security)  [depends on Phase 1, 8]
    ↓
Phase 11 (Background Scheduler)  [depends on Phase 1]
    ↓
Phase 6 (Public APIs)  [depends on Phase 1, 8]
    ↓
Phase 12 (Dashboard)  [depends on Phase 6]
    ↓
Phase 13 (Tests)  [depends on all above]
```

---

## Validation Commands

```bash
# After each phase:
npm run typecheck && npm run lint && npm run test

# Full validation:
npm run db:migrate && npm run db:generate
npm run integration-test
npm run build  # Requires NODE_OPTIONS='--max-old-space-size=6144'

# Mesh probe validation:
python3 ALIEN.py "/home/iblu/31 Mesh" --task "Verify Evolution Engine mesh wiring"
```

---

## Success Criteria

- [ ] Evolution Engine subscribes to all 4 declared event streams
- [ ] Validation Pipeline emits `validation.gate.passed/failed` events
- [ ] Analytics Intel emits all 6 analytics event types
- [ ] Model Router subscribes to and acts on `evolution.routing.weights.*`
- [ ] Evolution Engine emits routing weight updates after optimization
- [ ] SkillEvolutionTracker feeds signals into SelfEvolutionEngine
- [ ] Learning signals persisted to PostgreSQL with tenant isolation
- [ ] ALIEN probe uses bootstrapped mesh context (not ephemeral engine)
- [ ] PII redacted from all signal contexts
- [ ] Rate limiting per source system enforced
- [ ] Background optimization cycle runs every 5 minutes
- [ ] Public APIs return live engine data
- [ ] Admin dashboard displays rankings, actions, canaries, ranker insights
- [ ] All integration tests pass
- [ ] Mesh probe reports evolution engine fully wired
