"""
runtime/event_mesh/
System 23 — Event Intelligence Mesh

Provides the full event-driven backbone for the 31-System Mesh.

Capabilities:
- Event taxonomy (canonical types + schema registry)
- Event publishing (typed publishers per system)
- Event subscriptions (pattern-based, filtered)
- Event routing (topology-aware, cluster-boundary enforcing)
- Event persistence (append-only event store)
- Event replay (cursor-based, filtered replay from store)
- Event observability (per-type metrics, dead-letter queue, health)
- Batch event processing (optimized subscription dispatch)
- Serialization strategies (JSON, MsgPack, Protobuf)
- Schema registry (Avro/Protobuf with compatibility checks)
"""

from runtime.event_mesh.taxonomy import (
    EventCategory,
    EventTaxonomy,
    TaxonomyEntry,
)
from runtime.event_mesh.publisher import (
    EventPublisher,
    PublisherConfig,
    TypedPublisher,
)
from runtime.event_mesh.subscription import (
    EventSubscription,
    SubscriptionFilter,
    SubscriptionRegistry,
    SubscriptionHandle,
)
from runtime.event_mesh.router import (
    EventRouter,
    RouterConfig,
    RoutingDecision,
    RoutingRule,
    DeadLetterQueue,
    BackpressureController,
    BackpressureConfig,
    BackpressureState,
    PersistentDeadLetterQueue,
    DLQEntry,
    TokenBucket,
    SubscriberCircuitBreaker,
)
from runtime.event_mesh.store import (
    EventStore,
    EventStoreConfig,
    StoredEvent,
    EventCursor,
)
from runtime.event_mesh.replay import (
    EventReplayer,
    ReplayConfig,
    ReplayResult,
    ReplayCursor,
)
from runtime.event_mesh.observability import (
    EventObservability,
    EventTypeMetrics,
    MeshHealthReport,
    SubscriberLag,
    SubscriberLagReport,
)
from runtime.event_mesh.batch_processor import (
    BatchEventProcessor,
    PriorityBatchEventProcessor,
    BatchProcessorConfig,
    BatchProcessorStats,
    BatchEvent,
    create_batch_processor,
)
from runtime.event_mesh.serialization import (
    SerializationFormat,
    SerializationConfig,
    SerializationStrategy,
    JsonSerializationStrategy,
    MsgPackSerializationStrategy,
    ProtobufSerializationStrategy,
    SerializationStrategyFactory,
    serialize_event,
    deserialize_event,
)
from runtime.event_mesh.schema_registry import (
    SchemaFormat,
    CompatibilityLevel,
    SchemaVersion,
    SchemaSubject,
    SchemaRegistry,
    SchemaRegistryClient,
)

__all__ = [
    # Taxonomy
    "EventCategory",
    "EventTaxonomy",
    "TaxonomyEntry",
    # Publisher
    "EventPublisher",
    "PublisherConfig",
    "TypedPublisher",
    # Subscription
    "EventSubscription",
    "SubscriptionFilter",
    "SubscriptionRegistry",
    "SubscriptionHandle",
    # Router
    "EventRouter",
    "RouterConfig",
    "RoutingDecision",
    "RoutingRule",
    "DeadLetterQueue",
    "BackpressureController",
    "BackpressureConfig",
    "BackpressureState",
    "PersistentDeadLetterQueue",
    "DLQEntry",
    "TokenBucket",
    "SubscriberCircuitBreaker",
    # Store
    "EventStore",
    "EventStoreConfig",
    "StoredEvent",
    "EventCursor",
    # Replay
    "EventReplayer",
    "ReplayConfig",
    "ReplayResult",
    "ReplayCursor",
    # Observability
    "EventObservability",
    "EventTypeMetrics",
    "MeshHealthReport",
    "SubscriberLag",
    "SubscriberLagReport",
    # Batch Processing
    "BatchEventProcessor",
    "PriorityBatchEventProcessor",
    "BatchProcessorConfig",
    "BatchProcessorStats",
    "BatchEvent",
    "create_batch_processor",
    # Serialization
    "SerializationFormat",
    "SerializationConfig",
    "SerializationStrategy",
    "JsonSerializationStrategy",
    "MsgPackSerializationStrategy",
    "ProtobufSerializationStrategy",
    "SerializationStrategyFactory",
    "serialize_event",
    "deserialize_event",
    # Schema Registry
    "SchemaFormat",
    "CompatibilityLevel",
    "SchemaVersion",
    "SchemaSubject",
    "SchemaRegistry",
    "SchemaRegistryClient",
]

__version__ = "23.2.0"
__system_id__ = 23
