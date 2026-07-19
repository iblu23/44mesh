"""
runtime/event_mesh/serialization.py
System 23 — Event Intelligence Mesh: Serialization Strategy.

Provides pluggable serialization for internal event transport:
- JSON (default, human-readable, schema-less)
- MessagePack (compact binary, schema-less)
- Protocol Buffers (schema-based, backward/forward compatible)

Design for Rust/WASM migration:
- SerializationStrategy is a protocol for easy reimplementation
- All implementations are pure Python with optional C extensions
- Schema registry integration for Protobuf/Avro
"""

from __future__ import annotations

import json
import zlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Type, TypeVar

try:
    import msgpack
    MSGPACK_AVAILABLE = True
except ImportError:
    MSGPACK_AVAILABLE = False

try:
    import google.protobuf.message
    PROTOBUF_AVAILABLE = True
except ImportError:
    PROTOBUF_AVAILABLE = False


class SerializationFormat(str, Enum):
    """Supported serialization formats."""
    JSON = "json"
    MSGPACK = "msgpack"
    PROTOBUF = "protobuf"


@dataclass(frozen=True)
class SerializationConfig:
    """Configuration for serialization."""
    format: SerializationFormat = SerializationFormat.JSON
    compress: bool = False
    compression_level: int = 6
    # Protobuf-specific
    protobuf_message_type: Optional[Type] = None
    # Schema registry
    schema_registry_url: Optional[str] = None
    auto_register_schema: bool = False


class SerializationStrategy(ABC):
    """Abstract base for serialization strategies."""
    
    @property
    @abstractmethod
    def format(self) -> SerializationFormat:
        """Return the serialization format identifier."""
        pass
    
    @abstractmethod
    def serialize(self, data: Dict[str, Any]) -> bytes:
        """Serialize a dictionary to bytes."""
        pass
    
    @abstractmethod
    def deserialize(self, data: bytes) -> Dict[str, Any]:
        """Deserialize bytes to a dictionary."""
        pass
    
    @abstractmethod
    def get_content_type(self) -> str:
        """Return MIME content type for this format."""
        pass


class JsonSerializationStrategy(SerializationStrategy):
    """JSON serialization - default, human-readable, schema-less."""
    
    def __init__(self, compress: bool = False, compression_level: int = 6) -> None:
        self._compress = compress
        self._compression_level = compression_level
    
    @property
    def format(self) -> SerializationFormat:
        return SerializationFormat.JSON
    
    def serialize(self, data: Dict[str, Any]) -> bytes:
        json_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if self._compress:
            return zlib.compress(json_bytes, level=self._compression_level)
        return json_bytes
    
    def deserialize(self, data: bytes) -> Dict[str, Any]:
        if self._compress:
            data = zlib.decompress(data)
        return json.loads(data.decode("utf-8"))
    
    def get_content_type(self) -> str:
        return "application/json"


class MsgPackSerializationStrategy(SerializationStrategy):
    """MessagePack serialization - compact binary, schema-less, fast."""
    
    def __init__(self, compress: bool = False, compression_level: int = 6) -> None:
        if not MSGPACK_AVAILABLE:
            raise RuntimeError("msgpack not installed. Install with: pip install msgpack")
        self._compress = compress
        self._compression_level = compression_level
    
    @property
    def format(self) -> SerializationFormat:
        return SerializationFormat.MSGPACK
    
    def serialize(self, data: Dict[str, Any]) -> bytes:
        packed = msgpack.packb(data, use_bin_type=True)
        if self._compress:
            return zlib.compress(packed, level=self._compression_level)
        return packed
    
    def deserialize(self, data: bytes) -> Dict[str, Any]:
        if self._compress:
            data = zlib.decompress(data)
        return msgpack.unpackb(data, raw=False)
    
    def get_content_type(self) -> str:
        return "application/msgpack"


class ProtobufSerializationStrategy(SerializationStrategy):
    """Protocol Buffers serialization - schema-based, versioned, efficient."""
    
    def __init__(
        self,
        message_type: Type,
        schema_registry_url: Optional[str] = None,
        auto_register: bool = False,
        compress: bool = False,
        compression_level: int = 6,
    ) -> None:
        if not PROTOBUF_AVAILABLE:
            raise RuntimeError("protobuf not installed. Install with: pip install protobuf")
        if not hasattr(message_type, 'SerializeToString'):
            raise ValueError("message_type must be a protobuf message class")
        
        self._message_type = message_type
        self._schema_registry_url = schema_registry_url
        self._auto_register = auto_register
        self._compress = compress
        self._compression_level = compression_level
        self._schema_id: Optional[int] = None
    
    @property
    def format(self) -> SerializationFormat:
        return SerializationFormat.PROTOBUF
    
    def serialize(self, data: Dict[str, Any]) -> bytes:
        # Convert dict to protobuf message
        message = self._dict_to_message(data)
        serialized = message.SerializeToString()
        
        if self._compress:
            serialized = zlib.compress(serialized, level=self._compression_level)
        
        # Prepend schema ID if available (4 bytes big-endian)
        if self._schema_id is not None:
            return self._schema_id.to_bytes(4, "big") + serialized
        
        return serialized
    
    def deserialize(self, data: bytes) -> Dict[str, Any]:
        # Check for schema ID prefix
        offset = 0
        if len(data) >= 4:
            # Peek at first 4 bytes - if it looks like a schema ID, skip it
            potential_schema_id = int.from_bytes(data[:4], "big")
            if potential_schema_id > 0 and potential_schema_id < 1000000:
                # Likely a schema ID, skip it
                offset = 4
        
        if self._compress and offset < len(data):
            data = zlib.decompress(data[offset:])
        else:
            data = data[offset:]
        
        message = self._message_type()
        message.ParseFromString(data)
        return self._message_to_dict(message)
    
    def get_content_type(self) -> str:
        return "application/x-protobuf"
    
    def _dict_to_message(self, data: Dict[str, Any]) -> Any:
        """Convert dictionary to protobuf message."""
        message = self._message_type()
        for key, value in data.items():
            if hasattr(message, key):
                field = getattr(message, key)
                if hasattr(field, 'append'):  # Repeated field
                    field.extend(value)
                elif hasattr(field, 'CopyFrom'):  # Nested message
                    field.CopyFrom(value)
                else:
                    setattr(message, key, value)
        return message
    
    def _message_to_dict(self, message: Any) -> Dict[str, Any]:
        """Convert protobuf message to dictionary."""
        result = {}
        for field_descriptor, value in message.ListFields():
            if field_descriptor.label == field_descriptor.LABEL_REPEATED:
                result[field_descriptor.name] = list(value)
            elif field_descriptor.type == field_descriptor.TYPE_MESSAGE:
                result[field_descriptor.name] = self._message_to_dict(value)
            else:
                result[field_descriptor.name] = value
        return result
    
    async def register_schema(self) -> Optional[int]:
        """Register schema with schema registry if configured."""
        if not self._schema_registry_url or not self._auto_register:
            return None
        
        # In production, would register with Confluent Schema Registry
        # For now, generate a deterministic ID from the descriptor
        descriptor = self._message_type.DESCRIPTOR
        import hashlib
        schema_bytes = descriptor.serialized_pb
        self._schema_id = int.from_bytes(hashlib.sha256(schema_bytes).digest()[:4], "big")
        return self._schema_id


# =============================================================================
# Strategy Factory
# =============================================================================

class SerializationStrategyFactory:
    """Factory for creating serialization strategies."""
    
    _strategies: Dict[SerializationFormat, Type[SerializationStrategy]] = {
        SerializationFormat.JSON: JsonSerializationStrategy,
        SerializationFormat.MSGPACK: MsgPackSerializationStrategy,
        SerializationFormat.PROTOBUF: ProtobufSerializationStrategy,
    }
    
    @classmethod
    def create(cls, config: SerializationConfig) -> SerializationStrategy:
        """Create a serialization strategy from config."""
        strategy_class = cls._strategies.get(config.format)
        if not strategy_class:
            raise ValueError(f"Unknown serialization format: {config.format}")
        
        if config.format == SerializationFormat.PROTOBUF:
            if not config.protobuf_message_type:
                raise ValueError("protobuf_message_type required for PROTOBUF format")
            return strategy_class(
                message_type=config.protobuf_message_type,
                schema_registry_url=config.schema_registry_url,
                auto_register=config.auto_register_schema,
                compress=config.compress,
                compression_level=config.compression_level,
            )
        
        return strategy_class(
            compress=config.compress,
            compression_level=config.compression_level,
        )
    
    @classmethod
    def register(cls, format: SerializationFormat, strategy_class: Type[SerializationStrategy]) -> None:
        """Register a custom serialization strategy."""
        cls._strategies[format] = strategy_class


# =============================================================================
# Event Serialization Helpers
# =============================================================================

from runtime.interfaces import DomainEvent

def serialize_event(event: DomainEvent, strategy: SerializationStrategy) -> bytes:
    """Serialize a DomainEvent using the given strategy."""
    data = {
        "event_id": event.event_id,
        "event_type": event.event_type,
        "timestamp": event.timestamp.isoformat(),
        "source_system": event.source_system.value,
        "source_cluster": event.source_cluster.value,
        "correlation_id": event.correlation_id,
        "payload": event.payload,
        "priority": event.priority.value,
    }
    return strategy.serialize(data)


def deserialize_event(data: bytes, strategy: SerializationStrategy) -> DomainEvent:
    """Deserialize a DomainEvent using the given strategy."""
    parsed = strategy.deserialize(data)
    from runtime.interfaces import DomainEvent, EventPriority, SystemId, Cluster
    return DomainEvent(
        event_id=parsed["event_id"],
        event_type=parsed["event_type"],
        timestamp=parsed["timestamp"],
        source_system=SystemId(parsed["source_system"]),
        source_cluster=Cluster(parsed["source_cluster"]),
        correlation_id=parsed["correlation_id"],
        payload=parsed["payload"],
        priority=EventPriority(parsed["priority"]),
    )


__all__ = [
    "SerializationFormat",
    "SerializationConfig",
    "SerializationStrategy",
    "JsonSerializationStrategy",
    "MsgPackSerializationStrategy",
    "ProtobufSerializationStrategy",
    "SerializationStrategyFactory",
    "serialize_event",
    "deserialize_event",
]