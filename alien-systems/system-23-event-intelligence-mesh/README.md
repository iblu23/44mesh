# System 23 — Event Intelligence Mesh

**Cluster:** Infrastructure
**Implementation:** `runtime/event_mesh/` (13 files) + `runtime/event_mesh/obsidian_bridge.py` (P10)
**Probe:** `_run_event_mesh_probe()` in `ALIEN.py`
**Status:** ✅ Implemented + P10 Obsidian bridge

## Purpose

Provides the full event-driven backbone for the 44-mesh: event taxonomy,
publishing, subscriptions, routing, persistence, replay, observability,
batch processing, serialization, and schema registry.

P10 adds the **Obsidian Second-Brain Bridge** — subscribes to mesh events
and maps them to obsidian-second-brain vault commands (capture / think /
research / meta flows), wiring the event mesh into the 44-command vault.

## Architecture

```
                    Event Taxonomy (34 canonical types, 12 categories)
                    │
    ┌───────────────┼───────────────┐
    ▼               ▼               ▼
  Publisher    Subscription     Event Router
  (TypedPublisher) (Registry)   (topology-aware)
    │               │               │
    │               │               ▼
    │               │          Event Store (append-only)
    │               │               │
    │               │               ▼
    │               │          Event Replay (cursor-based)
    │               │
    │               └───────────────┐
    │                               │
    ▼                               ▼
  Observability              ObsidianBridge (P10)
  (metrics, DLQ, health)     │
    │                         ├─ EventToCommandMapper (34 events → 7 commands)
    │                         ├─ VaultFlow (capture/think/research/meta)
    │                         └─ VaultCommand dispatch
    │                               │
    ▼                               ▼
  Batch Processor           obsidian-second-brain/commands/
  (priority dispatch)       (44 vault commands)
```

## P10 — Obsidian Second-Brain Bridge

### `runtime/event_mesh/obsidian_bridge.py` (247 LOC)

Wires mesh events into the obsidian-second-brain vault. Subscribes to
the `SubscriptionRegistry` for all events (`*` pattern), maps each event
to a vault command via `EventToCommandMapper`, and dispatches it to a
handler that writes to the vault.

### Event Category → Vault Flow Mapping

| Event Category | Vault Flow | Vault Commands |
| -------------- | ---------- | -------------- |
| EXECUTION | capture | `obsidian-log` |
| LIFECYCLE | meta | `obsidian-health` |
| VALIDATION | think | `obsidian-decide`, `obsidian-review` |
| SECURITY | meta | `obsidian-health` |
| PERFORMANCE | research | `obsidian-synthesize` |
| CONTENT | research | `obsidian-synthesize`, `obsidian-review` |
| DESIGN | think | `obsidian-decide`, `obsidian-review` |
| ORCHESTRATION | capture | `obsidian-log` |
| TELEMETRY | meta | `obsidian-health` |
| AUDIT | meta | `obsidian-health` |
| KERNEL | capture | `obsidian-log`, `obsidian-health` |
| MESH | meta | `obsidian-health` |

### Event Type → Vault Command Mapping (34 events → 7 commands)

| Event Type | Vault Command |
| ---------- | ------------- |
| `kernel.execution.*` (5 types) | `obsidian-log` |
| `kernel.quota.violated` / `kernel.policy.denied` / `kernel.supervisor.abort` | `obsidian-health` |
| `mesh.subscription.*` / `mesh.dlq.*` / `mesh.replay.*` | `obsidian-health` |
| `tool.action.*` / `agent.*` | `obsidian-log` / `obsidian-capture` |
| `skill.registered` | `obsidian-init` |
| `skill.selected` / `agent.assigned` | `obsidian-capture` |
| `validation.gate.passed` | `obsidian-review` |
| `validation.gate.failed` | `obsidian-decide` |
| `security.violation.detected` / `compliance.check.completed` | `obsidian-health` |
| `seo.analysis.completed` | `obsidian-synthesize` |
| `content.optimized` / `ux.polish.applied` / `accessibility.audit.completed` | `obsidian-review` |
| `brand.check.completed` | `obsidian-decide` |
| `orchestration.*` | `obsidian-log` |
| `completion.certified` | `obsidian-review` |

### API

```python
from runtime.event_mesh.obsidian_bridge import (
    ObsidianBridge, EventToCommandMapper, VaultFlow, VaultCommand,
    CATEGORY_TO_FLOW, EVENT_TO_COMMAND, create_test_bridge,
)
```

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `ObsidianBridge` | class | Subscribes to mesh events, maps to vault commands, dispatches to handler |
| `EventToCommandMapper` | class | Maps event_type → vault command, category → flow |
| `VaultFlow` | enum | 4 flows: CAPTURE, THINK, RESEARCH, META |
| `VaultCommand` | dataclass | Mapped command (command, flow, event_type, source_system, correlation_id, payload) |
| `CATEGORY_TO_FLOW` | const | 13 EventCategory → VaultFlow mappings |
| `EVENT_TO_COMMAND` | const | 34 event_type → vault command mappings |
| `create_test_bridge()` | fn | No-op handler bridge for probe testing |

### Usage

```python
from runtime.event_mesh.obsidian_bridge import ObsidianBridge
from runtime.event_mesh.subscription import SubscriptionRegistry

registry = SubscriptionRegistry()
bridge = ObsidianBridge(registry, handler=my_vault_writer)
await bridge.start()  # subscribes to all mesh events

# When a mesh event fires (e.g. kernel.execution.completed),
# the bridge maps it to obsidian-log (capture flow) and calls:
#   my_vault_writer(VaultCommand(command="obsidian-log", flow=VaultFlow.CAPTURE, ...))

stats = bridge.get_stats()
# {"active": true, "total_dispatched": 5, "flow_distribution": {"capture": 3, "meta": 2},
#  "command_distribution": {"obsidian-log": 3, "obsidian-health": 2},
#  "mapped_event_types": 34, "mapped_commands": 7}

bridge.stop()
```

## Core Event Mesh Modules

| Module | LOC | Purpose |
| ------ | --: | ------- |
| `taxonomy.py` | 345 | 34 canonical event types, 12 categories, required/optional payload fields |
| `publisher.py` | 147 | EventPublisher + TypedPublisher (system-scoped, taxonomy-validated) |
| `subscription.py` | 178 | SubscriptionFilter (pattern + system + cluster + priority + payload), async dispatch |
| `router.py` | ~800 | Topology-aware routing, DLQ, backpressure, circuit breaker, token bucket |
| `store.py` | 220 | Append-only event store with cursor-based seek |
| `replay.py` | 200 | Filtered replay from store with replay cursor |
| `observability.py` | 260 | Per-type metrics, DLQ depth, subscriber lag, health reports |
| `batch_processor.py` | 500 | Priority batch processing with configurable batch size/timeout |
| `serialization.py` | 350 | JSON, MsgPack, Protobuf serialization strategies |
| `schema_registry.py` | 400 | Avro/Protobuf schema registry with compatibility checks |
| `obsidian_bridge.py` | 247 | P10: event → vault command bridge (34 events → 7 commands) |

## Probe Output (P10)

```json
{
  "available": true,
  "events_published": 14,
  "events_dispatched": 14,
  "events_failed": 0,
  "dlq_depth": 0,
  "active_subscriptions": 1,
  "healthy": true,
  "error_rate": 0.0,
  "obsidian_bridge": {
    "active": true,
    "vault_commands_dispatched": 14,
    "flow_distribution": {"capture": 14},
    "command_distribution": {"obsidian-capture": 7, "obsidian-log": 7},
    "mapped_event_types": 34,
    "mapped_commands": 7
  }
}
```

## Provenance

- Core event mesh (taxonomy through schema_registry) — System 23
  infrastructure, ported and expanded for the 44-mesh
- `obsidian_bridge.py` — P10 new: event → vault command bridge wiring
  the mesh into the 44-command obsidian-second-brain vault
