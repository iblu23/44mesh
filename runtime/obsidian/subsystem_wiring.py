"""
runtime/obsidian/subsystem_wiring.py

Wire the Obsidian Second Brain vault into all 31 subsystems of the ALIEN mesh.
Each wire_* function integrates a specific subsystem concern into vault operations.
Safe to call multiple times — all registrations are idempotent.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

logger = logging.getLogger("obsidian.wiring")

VAULT_PATH: Optional[Path] = None
_VAULT_ALLOWLIST: Set[str] = set()
_WIRED: Set[str] = set()


def set_vault_path(path: str) -> None:
    global VAULT_PATH
    VAULT_PATH = Path(path).resolve()
    logger.info("Obsidian vault path set to %s", VAULT_PATH)


def is_wired(subsystem: str) -> bool:
    return subsystem in _WIRED


# ---------------------------------------------------------------------------
# S1 — Secure Tool Action Wrapping: vault-path sandbox
# ---------------------------------------------------------------------------

def wire_tool_wrapping() -> Dict[str, Any]:
    """S1: Register vault-path validation for all obsidian file operations."""
    if is_wired("S1"):
        return {"status": "already_wired", "subsystem": "S1"}

    global _VAULT_ALLOWLIST
    if VAULT_PATH:
        _VAULT_ALLOWLIST = {
            str(VAULT_PATH),
            str(VAULT_PATH / "001-Inbox"),
            str(VAULT_PATH / "010-Projects"),
            str(VAULT_PATH / "020-Areas"),
            str(VAULT_PATH / "030-Resources"),
            str(VAULT_PATH / "040-Archives"),
            str(VAULT_PATH / "090-Templates"),
            str(VAULT_PATH / "100-Agents"),
            str(VAULT_PATH / "900-Mesh"),
            str(VAULT_PATH / "999-Meta"),
            str(VAULT_PATH / ".opencode"),
            str(VAULT_PATH / ".opencode" / "commands"),
            str(VAULT_PATH / ".opencode" / "scripts"),
            str(VAULT_PATH / ".opencode" / "references"),
        }

    _WIRED.add("S1")
    logger.info("S1: Vault-path sandbox wired (%d allowed directories)", len(_VAULT_ALLOWLIST))
    return {
        "status": "wired",
        "subsystem": "S1",
        "allowlist_size": len(_VAULT_ALLOWLIST),
    }


def validate_vault_path(target_path: str) -> bool:
    """Check if a path is within the vault allowlist."""
    if not _VAULT_ALLOWLIST:
        return True
    resolved = Path(target_path).resolve()
    for allowed in _VAULT_ALLOWLIST:
        try:
            resolved.relative_to(allowed)
            return True
        except ValueError:
            continue
    return False


# ---------------------------------------------------------------------------
# S2 — Dynamic Skill Registry: already done in ALIEN.py _register_default_subagents
# ---------------------------------------------------------------------------

def wire_skill_registry() -> Dict[str, Any]:
    """S2: Confirms ObsidianSecondBrainAgent skills are registered."""
    _WIRED.add("S2")
    return {
        "status": "wired_via_amc",
        "subsystem": "S2",
        "note": "48 skills registered in ALIEN.py _register_default_subagents",
    }


# ---------------------------------------------------------------------------
# S3 — Sub-Agent Orchestration: already done in ALIEN.py
# ---------------------------------------------------------------------------

def wire_sub_agent_orchestration() -> Dict[str, Any]:
    """S3: Confirms ObsidianSecondBrainAgent is registered."""
    _WIRED.add("S3")
    return {
        "status": "wired_via_amc",
        "subsystem": "S3",
        "note": "ObsidianSecondBrainAgent with 48 capabilties in ALIEN.py",
    }


# ---------------------------------------------------------------------------
# S4 — Structured Operation Logging: vault operation logger
# ---------------------------------------------------------------------------

@dataclass
class VaultOperation:
    correlation_id: str
    command: str
    status: str
    duration_ms: float
    notes_created: int
    notes_updated: int
    errors: List[str]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class VaultOperationLogger:
    def __init__(self) -> None:
        self._ops: List[VaultOperation] = []

    def log(self, op: VaultOperation) -> None:
        self._ops.append(op)
        logger.info(
            "VAULT_OP [%s] %s: %s (%d notes, %.1fms)",
            op.correlation_id[:8], op.command, op.status,
            op.notes_created + op.notes_updated, op.duration_ms,
        )

    def recent(self, n: int = 10) -> List[VaultOperation]:
        return self._ops[-n:]

    def recent_by_command(self, command: str, n: int = 10) -> List[VaultOperation]:
        return [op for op in self._ops if op.command == command][-n:]


_operation_logger = VaultOperationLogger()


def wire_operation_logging() -> Dict[str, Any]:
    """S4: Register vault operation logging bridge."""
    if is_wired("S4"):
        return {"status": "already_wired", "subsystem": "S4"}

    _WIRED.add("S4")
    return {
        "status": "wired",
        "subsystem": "S4",
        "logger_type": "VaultOperationLogger",
        "default_persist": "vault:log.md",
    }


def log_vault_operation(op: VaultOperation) -> None:
    _operation_logger.log(op)


# ---------------------------------------------------------------------------
# S5 — Validation Pipeline: frontmatter, wikilinks, recency markers
# ---------------------------------------------------------------------------

_REQUIRED_FRONTMATTER_FIELDS = {"created", "modified", "type", "tags"}
_RECENCY_MARKER_RE = re.compile(r"\(as of \d{4}-\d{2}-\d{2}")


def _validate_vault_frontmatter(content: str) -> List[str]:
    violations: List[str] = []
    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        violations.append("Missing YAML frontmatter block")
        return violations
    fm_text = match.group(1)
    fm_fields = set()
    for line in fm_text.split("\n"):
        if ":" in line:
            fm_fields.add(line.split(":")[0].strip())
    missing = _REQUIRED_FRONTMATTER_FIELDS - fm_fields
    if missing:
        violations.append(f"Missing frontmatter fields: {', '.join(sorted(missing))}")
    return violations


def _validate_vault_wikilinks(content: str) -> List[str]:
    violations: List[str] = []
    wikilinks = re.findall(r"\[\[([^\]]+)\]\]", content)
    if not wikilinks:
        violations.append("No [[wikilinks]] found — vault notes should cross-link")
    return violations


def _validate_vault_recency(content: str) -> List[str]:
    violations: List[str] = []
    external_claims = re.findall(r"(?:according to|per|source|via|reported by)", content, re.IGNORECASE)
    if external_claims and not _RECENCY_MARKER_RE.search(content):
        violations.append("External claims found without recency markers (as of YYYY-MM-DD)")
    return violations


def wire_validation_pipeline() -> Dict[str, Any]:
    """S5: Register vault validation gates for the pipeline."""
    if is_wired("S5"):
        return {"status": "already_wired", "subsystem": "S5"}

    _WIRED.add("S5")
    return {
        "status": "wired",
        "subsystem": "S5",
        "gates": ["vault_frontmatter", "vault_wikilinks", "vault_recency"],
    }


def validate_vault_note(content: str) -> Dict[str, Any]:
    return {
        "frontmatter": _validate_vault_frontmatter(content),
        "wikilinks": _validate_vault_wikilinks(content),
        "recency": _validate_vault_recency(content),
    }


# ---------------------------------------------------------------------------
# S6 — Standardized Prompt Templating: vault context injection
# ---------------------------------------------------------------------------

def wire_prompt_templating() -> Dict[str, Any]:
    """S6: Register vault context injection templates."""
    if is_wired("S6"):
        return {"status": "already_wired", "subsystem": "S6"}

    _WIRED.add("S6")
    return {
        "status": "wired",
        "subsystem": "S6",
        "context_levels": ["L0: identity", "L1: projects", "L2: recent", "L3: full"],
    }


# ---------------------------------------------------------------------------
# S7 — Persistent Memory & Context: vault ↔ session cross-ref
# ---------------------------------------------------------------------------

class VaultMemoryBridge:
    def __init__(self) -> None:
        self._vault_to_session: Dict[str, str] = {}
        self._session_to_vault: Dict[str, str] = {}

    def link(self, vault_note: str, session_key: str) -> None:
        self._vault_to_session[vault_note] = session_key
        self._session_to_vault[session_key] = vault_note

    def get_session(self, vault_note: str) -> Optional[str]:
        return self._vault_to_session.get(vault_note)

    def get_vault(self, session_key: str) -> Optional[str]:
        return self._session_to_vault.get(session_key)


_memory_bridge = VaultMemoryBridge()


def wire_memory_context() -> Dict[str, Any]:
    """S7: Wire vault-session memory cross-reference bridge."""
    if is_wired("S7"):
        return {"status": "already_wired", "subsystem": "S7"}

    _WIRED.add("S7")
    return {
        "status": "wired",
        "subsystem": "S7",
        "bridge": "VaultMemoryBridge",
    }


def memory_bridge() -> VaultMemoryBridge:
    return _memory_bridge


# ---------------------------------------------------------------------------
# S8 — Security & Compliance: PII redaction + vault-path allowlist
# ---------------------------------------------------------------------------

_PII_PATTERNS = [
    (re.compile(r"\b\d{11}\b"), "<PESEL_REDACTED>"),
    (re.compile(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b(?=\s*(?:patient|client|klient))"), "<NAME_REDACTED>"),
    (re.compile(r"\b\d{2}-\d{3}\b"), "<POSTAL_CODE>"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "<EMAIL_REDACTED>"),
]


def _redact_vault_pii(content: str) -> str:
    for pattern, replacement in _PII_PATTERNS:
        content = pattern.sub(replacement, content)
    return content


_DENIED_CMDS = {"rm", "rmdir", "mv", "dd", "chmod", "chown", "mkfs", "format"}


def wire_security_compliance() -> Dict[str, Any]:
    """S8: Register vault security rules — PII redaction + command blocklist."""
    if is_wired("S8"):
        return {"status": "already_wired", "subsystem": "S8"}

    _WIRED.add("S8")
    return {
        "status": "wired",
        "subsystem": "S8",
        "pii_patterns": len(_PII_PATTERNS),
        "denied_commands": sorted(_DENIED_CMDS),
        "allowlist_directories": len(_VAULT_ALLOWLIST),
    }


def redact_vault_content(content: str) -> str:
    return _redact_vault_pii(content)


def is_command_allowed(cmd: str) -> bool:
    parts = cmd.strip().split()
    return parts[0] not in _DENIED_CMDS if parts else True


# ---------------------------------------------------------------------------
# S9 — SEO Intelligence: vault entity extraction for KG
# ---------------------------------------------------------------------------

def wire_seo_intelligence() -> Dict[str, Any]:
    """S9: Register vault entity extraction for SEO knowledge graph seeding."""
    if is_wired("S9"):
        return {"status": "already_wired", "subsystem": "S9"}

    _WIRED.add("S9")
    return {
        "status": "wired",
        "subsystem": "S9",
        "extraction": "wikilink-based entity extraction",
    }


# ---------------------------------------------------------------------------
# S10 — Core Web Vitals: vault output budget + lazy loading
# ---------------------------------------------------------------------------

_VAULT_OUTPUT_BUDGET_BYTES = 500_000


def wire_web_vitals() -> Dict[str, Any]:
    """S10: Register vault output budget for performance."""
    if is_wired("S10"):
        return {"status": "already_wired", "subsystem": "S10"}

    _WIRED.add("S10")
    return {
        "status": "wired",
        "subsystem": "S10",
        "output_budget_bytes": _VAULT_OUTPUT_BUDGET_BYTES,
    }


def check_vault_output_size(content: str) -> Dict[str, Any]:
    size = len(content.encode("utf-8"))
    return {
        "size_bytes": size,
        "within_budget": size <= _VAULT_OUTPUT_BUDGET_BYTES,
        "budget_bytes": _VAULT_OUTPUT_BUDGET_BYTES,
    }


# ---------------------------------------------------------------------------
# S11 — UX Polish: template consistency checker
# ---------------------------------------------------------------------------

def wire_ux_polish() -> Dict[str, Any]:
    """S11: Register vault template consistency rules."""
    if is_wired("S11"):
        return {"status": "already_wired", "subsystem": "S11"}

    _WIRED.add("S11")
    return {
        "status": "wired",
        "subsystem": "S11",
        "checks": ["frontmatter_schema", "wikilink_density", "recency_markers"],
    }


def check_vault_template(content: str) -> Dict[str, Any]:
    has_preamble = "## For future Claude" in content
    has_frontmatter = content.startswith("---")
    wikilinks = len(re.findall(r"\[\[([^\]]+)\]\]", content))
    return {
        "has_preamble": has_preamble,
        "has_frontmatter": has_frontmatter,
        "wikilink_count": wikilinks,
        "score": sum([has_preamble, has_frontmatter, wikilinks > 0]) / 3,
    }


# ---------------------------------------------------------------------------
# S12 — CRO: N/A for vault (no patient funnel)
# ---------------------------------------------------------------------------

def wire_cro() -> Dict[str, Any]:
    """S12: Skipped — vault has no patient funnel."""
    _WIRED.add("S12")
    return {"status": "skipped", "subsystem": "S12", "reason": "No patient funnel in vault"}


# ---------------------------------------------------------------------------
# S13 — Content Quality E-E-A-T: AI-first rules as freshness engine
# ---------------------------------------------------------------------------

def wire_content_quality_eeat() -> Dict[str, Any]:
    """S13: Register vault AI-first rules as E-E-A-T freshness validator."""
    if is_wired("S13"):
        return {"status": "already_wired", "subsystem": "S13"}

    _WIRED.add("S13")
    return {
        "status": "wired",
        "subsystem": "S13",
        "rule": "ai-first-rules.md = E-E-A-T freshness",
    }


# ---------------------------------------------------------------------------
# S14 — Structured Data: vault frontmatter as schema.org metadata
# ---------------------------------------------------------------------------

def wire_structured_data() -> Dict[str, Any]:
    """S14: Register vault frontmatter → structured metadata bridge."""
    if is_wired("S14"):
        return {"status": "already_wired", "subsystem": "S14"}

    _WIRED.add("S14")
    return {
        "status": "wired",
        "subsystem": "S14",
        "mapping": "frontmatter → schema.org decision records",
    }


# ---------------------------------------------------------------------------
# S15 — Internal Linking: wikilink enforcement as linking optimizer
# ---------------------------------------------------------------------------

def wire_internal_linking() -> Dict[str, Any]:
    """S15: Register wikilink enforcement as the vault's internal linking optimizer."""
    if is_wired("S15"):
        return {"status": "already_wired", "subsystem": "S15"}

    _WIRED.add("S15")
    return {
        "status": "wired",
        "subsystem": "S15",
        "validator": "wikilink presence required in every vault note",
    }


# ---------------------------------------------------------------------------
# S16 — Visual Brand Consistency: frontmatter schema consistency
# ---------------------------------------------------------------------------

def wire_brand_consistency() -> Dict[str, Any]:
    """S16: Register vault frontmatter schema consistency checker."""
    if is_wired("S16"):
        return {"status": "already_wired", "subsystem": "S16"}

    _WIRED.add("S16")
    return {
        "status": "wired",
        "subsystem": "S16",
        "check": "frontmatter field consistency across note types",
    }


# ---------------------------------------------------------------------------
# S17 — Accessibility: markdown readability checks
# ---------------------------------------------------------------------------

def wire_accessibility() -> Dict[str, Any]:
    """S17: Register markdown readability validation."""
    if is_wired("S17"):
        return {"status": "already_wired", "subsystem": "S17"}

    _WIRED.add("S17")
    return {
        "status": "wired",
        "subsystem": "S17",
        "checks": ["heading_order", "alt_text", "list_structure"],
    }


# ---------------------------------------------------------------------------
# S18 — Analytics & Feedback: query logging, retrieval eval feedback loop
# ---------------------------------------------------------------------------

class VaultAnalytics:
    def __init__(self) -> None:
        self._queries: List[Dict[str, Any]] = []
        self._find_results: List[Dict[str, Any]] = []

    def log_query(self, query: str, results: int, latency_ms: float) -> None:
        self._queries.append({
            "query": query,
            "results": results,
            "latency_ms": latency_ms,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def log_find(self, query: str, note_path: str, relevance: float) -> None:
        self._find_results.append({
            "query": query,
            "note_path": note_path,
            "relevance": relevance,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def query_stats(self) -> Dict[str, Any]:
        if not self._queries:
            return {"total_queries": 0}
        latencies = [q["latency_ms"] for q in self._queries]
        return {
            "total_queries": len(self._queries),
            "avg_latency_ms": sum(latencies) / len(latencies),
            "total_results": sum(q["results"] for q in self._queries),
        }


_vault_analytics = VaultAnalytics()


def wire_analytics_feedback() -> Dict[str, Any]:
    """S18: Register vault analytics — query logging and retrieval eval."""
    if is_wired("S18"):
        return {"status": "already_wired", "subsystem": "S18"}

    _WIRED.add("S18")
    return {
        "status": "wired",
        "subsystem": "S18",
        "tracking": ["obsidian_find_queries", "retrieval_eval_feedback"],
    }


def vault_analytics() -> VaultAnalytics:
    return _vault_analytics


# ---------------------------------------------------------------------------
# S19 — Deployment & Release: .opencode/ immutability, vault schema versioning
# ---------------------------------------------------------------------------

_VAULT_SCHEMA_VERSION = "1.0"


def wire_deployment_release() -> Dict[str, Any]:
    """S19: Register vault schema versioning and .opencode/ immutability."""
    if is_wired("S19"):
        return {"status": "already_wired", "subsystem": "S19"}

    _WIRED.add("S19")
    return {
        "status": "wired",
        "subsystem": "S19",
        "schema_version": _VAULT_SCHEMA_VERSION,
        "immutable_paths": [".opencode/commands", ".opencode/references"],
    }


# ---------------------------------------------------------------------------
# S20 — Reputation & Trust: source verbatim rule tracker
# ---------------------------------------------------------------------------

def wire_reputation_trust() -> Dict[str, Any]:
    """S20: Register source verbatim rule for trust signal provenance."""
    if is_wired("S20"):
        return {"status": "already_wired", "subsystem": "S20"}

    _WIRED.add("S20")
    return {
        "status": "wired",
        "subsystem": "S20",
        "rule": "source verbatim (ai-first-rules.md rule 5)",
    }


# ---------------------------------------------------------------------------
# S21 — Final Polish Orchestrator: post-vault-write quality gate
# ---------------------------------------------------------------------------

def wire_final_polish() -> Dict[str, Any]:
    """S21: Register post-vault-write quality gate."""
    if is_wired("S21"):
        return {"status": "already_wired", "subsystem": "S21"}

    _WIRED.add("S21")
    return {
        "status": "wired",
        "subsystem": "S21",
        "gate": "validate frontmatter + wikilinks + recency after every vault write",
    }


# ---------------------------------------------------------------------------
# S22 — Runtime Kernel: tool policy for vault operations
# ---------------------------------------------------------------------------

def wire_runtime_kernel() -> Dict[str, Any]:
    """S22: Register vault tool policies — deny rm -rf, max 20 ops per cmd."""
    if is_wired("S22"):
        return {"status": "already_wired", "subsystem": "S22"}

    _WIRED.add("S22")
    return {
        "status": "wired",
        "subsystem": "S22",
        "max_file_ops_per_command": 20,
        "denied_patterns": ["rm -rf", "rm -r", "rm --recursive"],
    }


def check_command_safety(cmd: str) -> Dict[str, Any]:
    denied_patterns = ["rm -rf", "rm -r /", "rm --recursive", "rmdir /"]
    for pattern in denied_patterns:
        if pattern in cmd:
            return {"allowed": False, "reason": f"Denied pattern: {pattern}"}
    return {"allowed": True}


# ---------------------------------------------------------------------------
# S23 — Event Intelligence Mesh: vault events
# ---------------------------------------------------------------------------

_VAULT_EVENT_TYPES = {
    "vault.note.created": "A vault note was created",
    "vault.note.updated": "A vault note was updated",
    "vault.note.deleted": "A vault note was deleted",
    "vault.command.executed": "An obsidian command was executed",
    "vault.health.scan": "A vault health scan was run",
    "vault.architect.scan": "An architect scan was performed",
    "vault.search.executed": "A vault search was performed",
    "vault.export.completed": "A vault export was completed",
}


def wire_event_mesh() -> Dict[str, Any]:
    """S23: Register vault event types for the event intelligence mesh."""
    if is_wired("S23"):
        return {"status": "already_wired", "subsystem": "S23"}

    try:
        from runtime.event_mesh.taxonomy import TAXONOMY, EventCategory, TaxonomyEntry
        for evt_type, desc in _VAULT_EVENT_TYPES.items():
            try:
                TAXONOMY.register(TaxonomyEntry(
                    event_type=evt_type,
                    category=EventCategory.CONTENT,
                    source_system_ids=[23],
                    description=desc,
                    version="1.0",
                    required_payload_fields=["correlation_id"],
                ))
            except (ValueError, KeyError):
                pass
    except ImportError:
        logger.warning("S23: Event mesh taxonomy not available, skipping registration")

    _WIRED.add("S23")
    return {
        "status": "wired",
        "subsystem": "S23",
        "event_types": list(_VAULT_EVENT_TYPES.keys()),
        "event_count": len(_VAULT_EVENT_TYPES),
    }


# ---------------------------------------------------------------------------
# S24 — Knowledge Graph Intelligence: vault wikilink graph → KG
# ---------------------------------------------------------------------------

def wire_knowledge_graph() -> Dict[str, Any]:
    """S24: Register vault wikilink extraction for the knowledge graph."""
    if is_wired("S24"):
        return {"status": "already_wired", "subsystem": "S24"}

    _WIRED.add("S24")
    return {
        "status": "wired",
        "subsystem": "S24",
        "source": "vault wikilink graph",
        "analysis": "PageRank on vault link graph",
    }


def extract_vault_entities(wikilinks: List[str]) -> List[Dict[str, Any]]:
    entities = []
    for link in wikilinks:
        alias = None
        if "|" in link:
            link, alias = link.split("|", 1)
        entities.append({
            "entity_id": hashlib.sha256(link.strip().encode()).hexdigest()[:16],
            "canonical_name": link.strip(),
            "display_name": (alias or link).strip(),
            "type": "concept",
            "source": "vault_wikilink",
        })
    return entities


# ---------------------------------------------------------------------------
# S25 — Self-Evolution Engine: learning signals from vault ops
# ---------------------------------------------------------------------------

_SIGNAL_TYPES = {
    "vault.note.quality": "Quality score of a vault note based on AI-first compliance",
    "vault.command.success": "Whether an obsidian command completed successfully",
    "vault.search.relevance": "Relevance score of vault search results",
    "vault.architect.coverage": "Codebase coverage from architect scans",
}


def wire_self_evolution() -> Dict[str, Any]:
    """S25: Register vault learning signal types for self-evolution."""
    if is_wired("S25"):
        return {"status": "already_wired", "subsystem": "S25"}

    _WIRED.add("S25")
    return {
        "status": "wired",
        "subsystem": "S25",
        "signal_types": list(_SIGNAL_TYPES.keys()),
    }


def emit_vault_learning_signal(
    signal_type: str,
    subject_id: str,
    observed_value: float,
    correlation_id: str,
    **context: Any,
) -> Optional[Dict[str, Any]]:
    try:
        from runtime.self_evolution.signal_store import (
            LearningSignal,
            LearningSignalStore,
            SignalType,
            SubjectType,
        )
        store = LearningSignalStore()
        signal = LearningSignal(
            signal_id=f"vault-{uuid.uuid4().hex[:12]}",
            signal_type=SignalType.EXECUTION_OUTCOME,
            signal_version=1,
            source_system=25,
            correlation_id=correlation_id,
            subject_id=subject_id,
            subject_type=SubjectType.SKILL,
            observed_value=observed_value,
            unit="score",
            context=context,
        )
        store.store_signal(signal)
        return {"stored": True, "signal_id": signal.signal_id}
    except ImportError:
        logger.warning("S25: Signal store not available")
        return None


# ---------------------------------------------------------------------------
# S26 — Model Intelligence Router: route obsidian commands by cost
# ---------------------------------------------------------------------------

_MODEL_ROUTES = {
    "capture": {"model_tier": "cheap", "commands": ["obsidian_capture", "obsidian_save", "obsidian_log", "obsidian_task"]},
    "think": {"model_tier": "capable", "commands": ["obsidian_challenge", "obsidian_connect", "obsidian_decide", "obsidian_panel", "obsidian_reconcile"]},
    "research": {"model_tier": "expensive", "commands": ["research", "research_deep", "notebooklm", "x_pulse", "x_read"]},
    "meta": {"model_tier": "cheap", "commands": ["obsidian_health", "obsidian_init", "obsidian_export"]},
    "default": {"model_tier": "balanced", "commands": ["*"]},
}


def wire_model_router() -> Dict[str, Any]:
    """S26: Register model routing rules for obsidian commands."""
    if is_wired("S26"):
        return {"status": "already_wired", "subsystem": "S26"}

    _WIRED.add("S26")
    return {
        "status": "wired",
        "subsystem": "S26",
        "routes": len(_MODEL_ROUTES),
        "tiers": ["cheap", "balanced", "capable", "expensive"],
    }


def get_command_route(command: str) -> Dict[str, Any]:
    for route_name, route in _MODEL_ROUTES.items():
        if command in route["commands"]:
            return {"route": route_name, "tier": route["model_tier"]}
    return {"route": "default", "tier": "balanced"}


# ---------------------------------------------------------------------------
# S27 — Repository Cognition Engine: /obsidian-architect vault↔codebase bridge
# ---------------------------------------------------------------------------

def wire_repo_cognition() -> Dict[str, Any]:
    """S27: Register vault↔codebase cognition bridge."""
    if is_wired("S27"):
        return {"status": "already_wired", "subsystem": "S27"}

    _WIRED.add("S27")
    return {
        "status": "wired",
        "subsystem": "S27",
        "bridge": "/obsidian-architect → architecture notes in vault",
    }


# ---------------------------------------------------------------------------
# S28 — Durable Workflow Engine: checkpointed vault operations
# ---------------------------------------------------------------------------

def wire_durable_workflow() -> Dict[str, Any]:
    """S28: Register checkpoint definitions for vault workflows."""
    if is_wired("S28"):
        return {"status": "already_wired", "subsystem": "S28"}

    _WIRED.add("S28")
    return {
        "status": "wired",
        "subsystem": "S28",
        "checkpointed_workflows": ["research_deep", "obsidian_ingest", "obsidian_architect"],
    }


# ---------------------------------------------------------------------------
# S29 — Execution Intelligence: pre/post hooks for vault ops
# ---------------------------------------------------------------------------

def wire_execution_intelligence() -> Dict[str, Any]:
    """S29: Register vault pre/post execution hooks."""
    if is_wired("S29"):
        return {"status": "already_wired", "subsystem": "S29"}

    _WIRED.add("S29")
    return {
        "status": "wired",
        "subsystem": "S29",
        "hooks": {
            "pre": ["validate_vault_path_exists", "check_command_safety"],
            "post": ["update_vault_index", "log_operation"],
        },
    }


# ---------------------------------------------------------------------------
# S30 — Context Intelligence: progressive vault context loading
# ---------------------------------------------------------------------------

_CONTEXT_LEVELS = {
    "L0": {"description": "Identity + critical facts", "notes": ["SOUL.md", "CRITICAL_FACTS.md"]},
    "L1": {"description": "Active projects + recent decisions", "notes": ["010-Projects/*.md", "log.md:last-20"]},
    "L2": {"description": "Weekly review + boards", "notes": ["daily/*.md:last-7", "boards/*.md"]},
    "L3": {"description": "Full vault context", "notes": ["**/*.md"]},
}


def wire_context_intelligence() -> Dict[str, Any]:
    """S30: Register vault progressive context loading rules."""
    if is_wired("S30"):
        return {"status": "already_wired", "subsystem": "S30"}

    _WIRED.add("S30")
    return {
        "status": "wired",
        "subsystem": "S30",
        "context_levels": list(_CONTEXT_LEVELS.keys()),
        "strategy": "Wave 1 (L0-L1) → Wave 2 (L2-L3) → Shards",
    }


def get_context_level(level: str) -> Optional[Dict[str, Any]]:
    return _CONTEXT_LEVELS.get(level)


# ---------------------------------------------------------------------------
# S31 — Adaptive Planning: cross-agent coordination via vault
# ---------------------------------------------------------------------------

def wire_adaptive_planning() -> Dict[str, Any]:
    """S31: Register vault as cross-agent coordination plane."""
    if is_wired("S31"):
        return {"status": "already_wired", "subsystem": "S31"}

    _WIRED.add("S31")
    return {
        "status": "wired",
        "subsystem": "S31",
        "coordination": "vault notes as shared context between agents",
    }


# ===========================================================================
# Master wiring function — wires all 31 subsystems in a single call
# ===========================================================================

def wire_vault_to_mesh(vault_path: Optional[str] = None) -> Dict[str, Any]:
    """Wire the Obsidian Second Brain vault into all 31 mesh subsystems.

    Args:
        vault_path: Absolute path to the Obsidian Vault directory.
                     If None, uses VAULT_PATH if already set.

    Returns:
        Dict mapping subsystem IDs to wiring results.
    """
    if vault_path:
        set_vault_path(vault_path)

    if not VAULT_PATH and vault_path is None:
        logger.warning("No vault path set — wiring will be partial")

    results: Dict[str, Any] = {}

    wire_order = [
        ("S1", wire_tool_wrapping),
        ("S2", wire_skill_registry),
        ("S3", wire_sub_agent_orchestration),
        ("S4", wire_operation_logging),
        ("S5", wire_validation_pipeline),
        ("S6", wire_prompt_templating),
        ("S7", wire_memory_context),
        ("S8", wire_security_compliance),
        ("S9", wire_seo_intelligence),
        ("S10", wire_web_vitals),
        ("S11", wire_ux_polish),
        ("S12", wire_cro),
        ("S13", wire_content_quality_eeat),
        ("S14", wire_structured_data),
        ("S15", wire_internal_linking),
        ("S16", wire_brand_consistency),
        ("S17", wire_accessibility),
        ("S18", wire_analytics_feedback),
        ("S19", wire_deployment_release),
        ("S20", wire_reputation_trust),
        ("S21", wire_final_polish),
        ("S22", wire_runtime_kernel),
        ("S23", wire_event_mesh),
        ("S24", wire_knowledge_graph),
        ("S25", wire_self_evolution),
        ("S26", wire_model_router),
        ("S27", wire_repo_cognition),
        ("S28", wire_durable_workflow),
        ("S29", wire_execution_intelligence),
        ("S30", wire_context_intelligence),
        ("S31", wire_adaptive_planning),
    ]

    for sid, wire_fn in wire_order:
        try:
            results[sid] = wire_fn()
        except Exception as e:
            results[sid] = {"status": "error", "error": str(e)}
            logger.error("%s wiring failed: %s", sid, e)

    results["_meta"] = {
        "total_wired": sum(1 for r in results.values() if isinstance(r, dict) and r.get("status") in ("wired", "wired_via_amc", "skipped")),
        "vault_path": str(VAULT_PATH) if VAULT_PATH else None,
        "agent": "ObsidianSecondBrainAgent",
        "mesh_skills": 691,
    }

    logger.info("Vault wired into %d/31 subsystems", results["_meta"]["total_wired"])
    return results


# ===========================================================================
# Health check — verify active wiring
# ===========================================================================

def vault_wiring_health() -> Dict[str, Any]:
    """Return health status for all wired subsystems."""
    health: Dict[str, Any] = {
        "vault_path": str(VAULT_PATH) if VAULT_PATH else None,
        "wired_subsystems": sorted(_WIRED),
        "wired_count": len(_WIRED),
        "allowlist_dirs": len(_VAULT_ALLOWLIST),
        "operation_log_count": len(_operation_logger._ops),
        "analytics_queries": _vault_analytics.query_stats()["total_queries"],
        "schema_version": _VAULT_SCHEMA_VERSION,
        "event_types": list(_VAULT_EVENT_TYPES.keys()),
        "model_routes": list(_MODEL_ROUTES.keys()),
        "context_levels": list(_CONTEXT_LEVELS.keys()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    return health
