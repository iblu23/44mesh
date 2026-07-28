"""
runtime/orchestration/skill_registry.py
Canonical SkillRegistry — single authoritative implementation.

Extracted from ALIEN.py (S2.4 — SkillRegistry Unification).
Imported by both ALIEN.py (production HotConfig mode) and
runtime/bootstrap.py (programmatic registration mode).

Provides:
- RiskLevel enum
- SkillEntry unified dataclass (reconciles SkillEntry + SkillDefinition)
- INTENT_CATEGORIES + classify_intent (S2.3 intent pre-filtering)
- SkillRegistry with select_skills(), register(), search(), get(), etc.
- HybridEmbedder integration (S2.1)
- RoutingContext + SessionContextStore (S2.2 session-aware routing)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import threading
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, TYPE_CHECKING

from core.utils import (
    logger,
    _get_correlation_id,
    stable_text_embedding,
    HybridEmbedder,
    _SKILL_EMBEDDING_DIMENSIONS,
    _SEMANTIC_MIN_SCORE,
    _MAX_SKILL_RESULTS,
)

if TYPE_CHECKING:
    pass


# =============================================================================
# Risk Levels
# =============================================================================

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def priority(self) -> int:
        return {"low": 0, "medium": 1, "high": 2}[self.value]


# =============================================================================
# Unified Skill Entry (reconciles production SkillEntry + runtime SkillDefinition)
# =============================================================================

@dataclass
class SkillEntry:
    """Unified skill entry supporting both production and runtime fields."""
    skill_id: str
    name: str
    description: str
    keywords: List[str] = field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    dependencies: List[str] = field(default_factory=list)
    embedding_vector: List[float] = field(default_factory=list)
    # Runtime fields (from SkillDefinition)
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    tags: Set[str] = field(default_factory=set)
    version: str = "1.0.0"
    deprecated: bool = False

    def to_embedding_text(self) -> str:
        parts = [self.name, self.description]
        if self.keywords:
            parts.append(" ".join(self.keywords))
        if self.tags:
            parts.append(" ".join(self.tags))
        if self.dependencies:
            parts.append(" ".join(self.dependencies))
        return "\n".join(p for p in parts if p).strip()

    @classmethod
    def from_skill_definition(cls, sd: "SkillDefinition") -> "SkillEntry":
        """Convert a legacy SkillDefinition to unified SkillEntry."""
        return cls(
            skill_id=sd.skill_id,
            name=sd.name,
            description=sd.description,
            keywords=list(sd.tags),
            dependencies=list(sd.required_capabilities),
            input_schema=sd.input_schema,
            output_schema=sd.output_schema,
            tags=set(sd.tags),
            version=sd.version,
            deprecated=sd.deprecated,
        )


# =============================================================================
# Intent Classification (S2.3)
# =============================================================================

INTENT_CATEGORIES: Dict[str, Set[str]] = {
    "bug_fix": {"fix", "bug", "error", "broken", "crash", "fail", "exception", "traceback"},
    "feature": {"add", "create", "implement", "build", "new", "generate", "introduce", "engineering", "database", "management", "backup", "restore", "dunning", "openapi", "plan", "lifecycle", "metering", "usage", "embedded", "firmware", "orgscript", "payments", "billing", "email", "strategist", "lead", "generation", "offer"},
    "design": {"design", "ui", "style", "theme", "glass", "animation", "tailwind", "css", "ux", "polish"},
    "security": {"security", "auth", "vulnerability", "compliance", "gdpr", "pii", "secret", "identity", "access", "incident", "responder", "rate", "limiting", "storage", "isolation"},
    "content": {"content", "seo", "copy", "medical", "text", "translation", "i18n", "email", "strategist", "lead", "generation", "offer"},
    "performance": {"performance", "speed", "optimize", "lighthouse", "bundle", "latency", "lcp"},
    "refactor": {"refactor", "clean", "simplify", "remove", "deduplicate", "dead", "consolidate"},
    "deployment": {"deploy", "release", "rollback", "canary", "cloudflare", "netlify", "ci", "cd", "pipeline", "backup", "restore", "dunning"},
    "testing": {"test", "e2e", "unit", "integration", "playwright", "vitest", "jest", "coverage", "regression"},
    "verification": {"verify", "check", "ensure", "validate", "working", "properly", "confirm", "probe", "health"},
    "orchestration": {"system", "mesh", "template", "templating", "prompt", "agent", "skill", "subsystem", "routing", "orchestrator", "alien", "task", "management", "thinking", "vault", "layer", "meta"},
    "analysis": {"understand", "read", "complex", "analyze", "investigate", "inspect", "examine", "diagnose", "trace", "thinking", "vault", "layer"},
}


class BM25Scorer:
    """BM25-based scorer for intent classification with better category discrimination."""

    def __init__(self, categories: Dict[str, Set[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.categories = categories
        self.category_terms: Dict[str, List[str]] = {}
        self.doc_freq: Dict[str, int] = {}
        self.avg_doc_len = 0.0
        self._build_index()

    def _build_index(self) -> None:
        total_len = 0
        for cat, keywords in self.categories.items():
            terms = list(keywords)
            self.category_terms[cat] = terms
            total_len += len(terms)
            for term in set(terms):
                self.doc_freq[term] = self.doc_freq.get(term, 0) + 1
        self.avg_doc_len = total_len / len(self.categories) if self.categories else 0

    def _idf(self, term: str) -> float:
        """Inverse document frequency for term."""
        n = self.doc_freq.get(term, 0)
        if n == 0:
            return 0.0
        return math.log((len(self.categories) - n + 0.5) / (n + 0.5) + 1.0)

    def score(self, query_terms: Set[str]) -> Dict[str, float]:
        """Score query against all categories using BM25."""
        scores = {}
        for cat, terms in self.category_terms.items():
            doc_len = len(terms)
            score = 0.0
            for term in query_terms:
                if term in terms:
                    tf = terms.count(term)
                    idf = self._idf(term)
                    numerator = tf * (self.k1 + 1)
                    denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_doc_len)
                    score += idf * (numerator / denominator)
            scores[cat] = score
        return scores


_BM25_SCORER: Optional[BM25Scorer] = None


def _get_bm25_scorer() -> BM25Scorer:
    global _BM25_SCORER
    if _BM25_SCORER is None:
        _BM25_SCORER = BM25Scorer(INTENT_CATEGORIES)
    return _BM25_SCORER


@dataclass
class IntentClassification:
    category: str
    confidence: float
    matched_terms: List[str]


def classify_intent(intent_text: str) -> Optional[IntentClassification]:
    intent_lower = intent_text.lower()
    intent_words = set(re.findall(r"[a-z0-9]+", intent_lower))

    if not intent_words:
        return None

    # BM25 scoring for better category discrimination
    scorer = _get_bm25_scorer()
    scores = scorer.score(intent_words)

    # Also compute simple overlap for confidence calibration
    best_category: Optional[str] = None
    best_bm25_score = -1.0
    best_overlap = 0
    best_terms: List[str] = []

    for category, keywords in INTENT_CATEGORIES.items():
        matched = intent_words & keywords
        overlap = len(matched)
        bm25_score = scores.get(category, 0.0)

        # Prefer BM25 score as primary, overlap as tiebreaker
        if bm25_score > best_bm25_score or (abs(bm25_score - best_bm25_score) < 1e-6 and overlap > best_overlap):
            best_bm25_score = bm25_score
            best_overlap = overlap
            best_category = category
            best_terms = sorted(matched)

    if best_category is None or best_bm25_score <= 0:
        return None

    # Confidence based on BM25 score normalized by query length
    confidence = min(best_bm25_score / (math.log(len(intent_words) + 1) + 1), 1.0)
    return IntentClassification(
        category=best_category,
        confidence=round(confidence, 4),
        matched_terms=best_terms,
    )


# =============================================================================
# Session-Aware Routing (S2.2)
# =============================================================================

@dataclass
class RoutingContext:
    """Accumulates routing decisions and outcomes across a session."""
    session_id: str
    recent_selections: List[Tuple[str, float, bool]] = field(default_factory=list)
    domain_hints: Set[str] = field(default_factory=set)
    user_corrections: List[Tuple[str, str]] = field(default_factory=list)
    _max_history: int = 20
    _max_corrections: int = 10
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def record_selection(self, skill_id: str, confidence: float, was_useful: bool) -> None:
        with self._lock:
            self.recent_selections.append((skill_id, confidence, was_useful))
            if len(self.recent_selections) > self._max_history:
                self.recent_selections.pop(0)

    def record_correction(self, rejected: str, preferred: str) -> None:
        with self._lock:
            self.user_corrections.append((rejected, preferred))
            if len(self.user_corrections) > self._max_corrections:
                self.user_corrections.pop(0)
            if "react" in preferred or "ui" in preferred:
                self.domain_hints.update({"ui", "react"})
            elif "security" in preferred:
                self.domain_hints.add("security")
            elif "performance" in preferred:
                self.domain_hints.add("performance")

    def adjust_scores(self, scored: List[Tuple[str, float]]) -> List[Tuple[str, float]]:
        with self._lock:
            hints = set(self.domain_hints)
            corrections = list(self.user_corrections)
            recent = list(self.recent_selections[-5:])

        adjusted = []
        for sid, score in scored:
            boost = 0.0
            penalty = 0.0
            if any(hint in sid for hint in hints):
                boost = 0.1
            for rejected, _ in corrections:
                if sid == rejected:
                    penalty = max(penalty, 0.15)
            for prev_sid, _, useful in recent:
                if sid == prev_sid and not useful:
                    penalty = max(penalty, 0.1)
            adjusted.append((sid, max(0.0, score + boost - penalty)))
        return adjusted


class SessionContextStore:
    """In-memory persistence for RoutingContext with optional file backup."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        self._base_dir = base_dir or Path("runtime/memory/sessions")
        self._base_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()  # Re-entrant lock for nested calls
        self._cache: Dict[str, RoutingContext] = {}
        self._dirty_flags: Set[str] = set()

    def load(self, session_id: str) -> Optional[RoutingContext]:
        with self._lock:
            if session_id in self._cache and session_id not in self._dirty_flags:
                return self._cache[session_id]
            path = self._base_dir / f"{session_id}.json"
            if not path.exists():
                return None
            try:
                data = json.loads(path.read_text())
                ctx = RoutingContext(
                    session_id=data["session_id"],
                    recent_selections=[tuple(s) for s in data.get("recent_selections", [])],
                    domain_hints=set(data.get("domain_hints", [])),
                    user_corrections=[tuple(c) for c in data.get("user_corrections", [])],
                )
                self._cache[session_id] = ctx
                self._dirty_flags.discard(session_id)
                return ctx
            except Exception:
                return None

    def save(self, ctx: RoutingContext) -> None:
        with self._lock:
            self._cache[ctx.session_id] = ctx
            self._dirty_flags.discard(ctx.session_id)
            if self._base_dir:
                path = self._base_dir / f"{ctx.session_id}.json"
                with ctx._lock:
                    path.write_text(json.dumps({
                        "session_id": ctx.session_id,
                        "recent_selections": ctx.recent_selections,
                        "domain_hints": list(ctx.domain_hints),
                        "user_corrections": ctx.user_corrections,
                    }, indent=2))

    def invalidate(self, pattern: str) -> None:
        with self._lock:
            import fnmatch
            for sid in list(self._cache.keys()):
                if fnmatch.fnmatch(sid, pattern):
                    self._dirty_flags.add(sid)

    def list_sessions(self) -> List[str]:
        with self._lock:
            return list(self._cache.keys())


# =============================================================================
# Canonical SkillRegistry
# =============================================================================

class SkillRegistry:
    """Unified skill registry supporting HotConfig and programmatic modes.

    Production mode (ALIEN.py): pass a HotConfig instance that watches
    skills/skills.json for hot-reload.

    Runtime mode (bootstrap.py): pass persistence_path or use in-memory
    with register()/register_defaults().
    """

    def __init__(
        self,
        config: Optional[Any] = None,
        embeddings_fn: Optional[Callable[[str], List[float]]] = None,
        evolution_tracker: Optional[Any] = None,
        persistence_path: Optional[Path] = None,
        hybrid: bool = False,
    ) -> None:
        self._config = config
        self._embeddings_fn = embeddings_fn or stable_text_embedding
        self._embedding_source = "stable" if self._embeddings_fn is stable_text_embedding else "external"
        self._embedding_cache: Dict[str, List[float]] = {}
        self._embedding_text_cache: Dict[str, str] = {}
        self._cache_lock = threading.Lock()
        self._entries_cache: Optional[Dict[str, SkillEntry]] = None
        self._entries_generation: int = -1
        self._entries_lock = threading.Lock()
        self._evolution_tracker = evolution_tracker
        self._persistence_path = persistence_path
        self._lock = threading.Lock()
        self._hybrid = hybrid
        self._hybrid_embedder: Optional[HybridEmbedder] = None
        self._dependency_index: Optional[Dict[str, Set[str]]] = None
        self._dependency_index_generation: int = -1
        self._hybrid_rebuild_pending: bool = False
        self._hybrid_rebuild_timer: Optional[threading.Timer] = None

        if hybrid and config is not None:
            self._schedule_hybrid_rebuild()

        if persistence_path and Path(persistence_path).exists():
            self._load_persisted()

    def _schedule_hybrid_rebuild(self) -> None:
        """Schedule hybrid embedder rebuild with 500ms debounce."""
        if self._hybrid_rebuild_timer is not None:
            self._hybrid_rebuild_timer.cancel()
        self._hybrid_rebuild_pending = True
        self._hybrid_rebuild_timer = threading.Timer(0.5, self._execute_hybrid_rebuild)
        self._hybrid_rebuild_timer.daemon = True
        self._hybrid_rebuild_timer.start()

    def _execute_hybrid_rebuild(self) -> None:
        """Execute the pending hybrid embedder rebuild."""
        self._hybrid_rebuild_pending = False
        self._hybrid_rebuild_timer = None
        if self._hybrid and self._config is not None:
            self._rebuild_hybrid_embedder()
            # Clear embedding cache since embedder changed
            with self._cache_lock:
                self._embedding_cache.clear()
                self._embedding_text_cache.clear()

    def _rebuild_hybrid_embedder(self) -> None:
        if self._config is None:
            return
        raw = self._config.data if hasattr(self._config, "data") else {}
        self._hybrid_embedder = HybridEmbedder(raw)
        self._embeddings_fn = self._hybrid_embedder.embed
        self._embedding_source = "hybrid"
        self._hybrid_rebuild_pending = False

    def _entries(self) -> Dict[str, SkillEntry]:
        if self._config is not None:
            gen = self._config.generation
            if gen == self._entries_generation and self._entries_cache is not None:
                return self._entries_cache
            if self._hybrid and gen != self._entries_generation:
                self._schedule_hybrid_rebuild()
            raw = self._config.data
            out: Dict[str, SkillEntry] = {}
            for sid, blob in raw.items():
                if sid.startswith("_"):
                    continue
                if not isinstance(blob, dict):
                    continue
                out[sid] = SkillEntry(
                    skill_id=sid,
                    name=blob.get("name", sid),
                    description=blob.get("description", ""),
                    keywords=[k.lower() for k in blob.get("keywords", [])],
                    risk_level=RiskLevel(blob.get("risk_level", "low")),
                    dependencies=blob.get("dependencies", []),
                    embedding_vector=blob.get("embedding_vector", []),
                )
            with self._entries_lock:
                self._entries_cache = out
                self._entries_generation = gen
            # Invalidate dependency index on generation change
            if gen != self._dependency_index_generation:
                self._dependency_index = None
                self._dependency_index_generation = gen
            return out
        else:
            with self._entries_lock:
                if self._entries_cache is None:
                    self._entries_cache = {}
                # Check if dependency index needs rebuild
                if self._dependency_index is None:
                    self._dependency_index = self._build_dependency_index(self._entries_cache)
                    self._dependency_index_generation = self._entries_generation
                return self._entries_cache

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def _keyword_score(self, intent_words: List[str], skill: SkillEntry) -> float:
        if not skill.keywords:
            return 0.0
        matches = sum(1 for w in intent_words if w in skill.keywords)
        return matches / len(skill.keywords)

    def _skill_text(self, skill: SkillEntry) -> str:
        return self._cached_embed_text(skill)

    def _cached_embed_text(self, skill: SkillEntry) -> str:
        """Get cached embedding text for a skill to avoid redundant extraction.

        Cache key uses skill_id:content_hash since embedding text is immutable per content.
        """
        content_hash = hashlib.sha256(skill.to_embedding_text().encode()).hexdigest()[:16]
        cache_key = f"{skill.skill_id}:{content_hash}"
        with self._cache_lock:
            if cache_key in self._embedding_text_cache:
                return self._embedding_text_cache[cache_key]
            text = skill.to_embedding_text()
            self._embedding_text_cache[cache_key] = text
            return text

    def _skill_embedding(self, skill: SkillEntry) -> List[float]:
        if skill.embedding_vector:
            return skill.embedding_vector
        if self._embeddings_fn is None:
            return []
        with self._cache_lock:
            cached = self._embedding_cache.get(skill.skill_id)
        if cached:
            return cached
        embedding = self._embeddings_fn(self._skill_text(skill))
        with self._cache_lock:
            self._embedding_cache[skill.skill_id] = embedding
        return embedding

    def _description_score(self, intent_words: List[str], skill: SkillEntry) -> float:
        desc_words = set(re.findall(r"[a-z0-9]+", self._skill_text(skill).lower()))
        overlap = sum(1 for w in intent_words if w in desc_words)
        return overlap / max(len(desc_words), 1)

    def _build_dependency_index(self, entries: Dict[str, SkillEntry]) -> Dict[str, Set[str]]:
        """Build transitive closure of dependencies once for efficient reuse."""
        index: Dict[str, Set[str]] = {}
        for sid, entry in entries.items():
            visited: Set[str] = set()
            stack = list(entry.dependencies)
            while stack:
                dep = stack.pop()
                if dep in visited:
                    continue
                visited.add(dep)
                if dep in entries:
                    stack.extend(entries[dep].dependencies)
            index[sid] = visited
        return index

    def _invalidate_dependency_index(self) -> None:
        """Invalidate the dependency index - call on register/unregister.

        Must be called while holding self._lock.
        """
        self._dependency_index = None
        self._dependency_index_generation = -1

    def _expand_dependencies(
        self,
        scored_skills: List[Tuple[str, float]],
        entries: Dict[str, SkillEntry],
        max_risk: RiskLevel = RiskLevel.HIGH,
    ) -> List[Tuple[str, float]]:
        expanded: List[Tuple[str, float]] = []
        seen: set[str] = set()
        _MAX_DEPTH = 32

        # Use precomputed transitive dependencies if available
        dep_index = self._dependency_index
        if dep_index is None:
            dep_index = self._build_dependency_index(entries)
            self._dependency_index = dep_index
            self._dependency_index_generation = self._entries_generation

        def add_skill(skill_id: str, confidence: float, depth: int = 0) -> None:
            if skill_id in seen or skill_id not in entries or depth > _MAX_DEPTH:
                return
            entry = entries[skill_id]
            if entry.risk_level.priority > max_risk.priority:
                return
            if entry.deprecated:
                return
            seen.add(skill_id)
            expanded.append((skill_id, confidence))
            for dep in entry.dependencies:
                add_skill(dep, max(confidence - 0.05, 0.0), depth + 1)

        for skill_id, confidence in scored_skills:
            add_skill(skill_id, confidence)
        expanded.sort(key=lambda t: t[1], reverse=True)
        return expanded

    def select_skills(
        self,
        intent_text: str,
        *,
        max_risk: RiskLevel = RiskLevel.HIGH,
        top_k: int = _MAX_SKILL_RESULTS,
        context: Optional[RoutingContext] = None,
    ) -> List[Tuple[str, float]]:
        """Select best-matching skills for *intent_text* using semantic routing."""
        cid = _get_correlation_id()
        logger.info("[%s] select_skills: '%s'", cid, intent_text[:80])

        entries = self._entries()
        intent_lower = intent_text.lower()
        intent_words = re.findall(r"[a-z0-9]+", intent_lower)

        classification = classify_intent(intent_text)
        filtered_entries = entries
        if classification is not None and classification.confidence >= 0.15:
            category_keywords = INTENT_CATEGORIES[classification.category]
            filtered = {
                sid: skill for sid, skill in entries.items()
                if skill.risk_level.priority <= max_risk.priority
                and (
                    set(skill.keywords) & category_keywords
                    or any(
                        kw in skill.name.lower() or kw in skill.description.lower()
                        for kw in category_keywords
                    )
                )
            }
            if filtered:
                filtered_entries = filtered
                logger.info(
                    "[%s] Intent classified as '%s' (confidence=%.2f) — filtered to %d/%d skills",
                    cid, classification.category, classification.confidence,
                    len(filtered_entries), len(entries),
                )
            else:
                logger.info(
                    "[%s] Intent classified as '%s' but no skills matched filter — using full pool",
                    cid, classification.category,
                )
        elif classification is not None:
            logger.info(
                "[%s] Intent classified as '%s' (confidence=%.2f below 0.15 threshold) — using full pool",
                cid, classification.category, classification.confidence,
            )

        intent_embedding: Optional[List[float]] = None
        use_embeddings = False

        if self._embeddings_fn is not None:
            try:
                intent_embedding = self._embeddings_fn(intent_text)
                use_embeddings = bool(intent_embedding)
            except Exception as exc:
                logger.warning("[%s] Embedding generation failed, semantic fallback: %s", cid, exc)

        scored: List[Tuple[str, float]] = []
        for sid, skill in filtered_entries.items():
            if skill.risk_level.priority > max_risk.priority:
                continue
            if skill.deprecated:
                continue

            keyword_hint = self._keyword_score(intent_words, skill)
            description_score = self._description_score(intent_words, skill)

            if use_embeddings and intent_embedding:
                try:
                    skill_embedding = self._skill_embedding(skill)
                except Exception:
                    skill_embedding = []

                if skill_embedding:
                    semantic_score = max(self._cosine_similarity(intent_embedding, skill_embedding), 0.0)
                    if self._embedding_source in ("stable", "hybrid"):
                        if self._embedding_source == "hybrid":
                            combined = (
                                semantic_score * 0.35
                                + description_score * 0.30
                                + keyword_hint * 0.35
                            )
                        else:
                            combined = (
                                semantic_score * 0.15
                                + description_score * 0.35
                                + keyword_hint * 0.50
                            )
                    else:
                        combined = (
                            semantic_score * 0.75
                            + description_score * 0.20
                            + keyword_hint * 0.05
                        )
                else:
                    combined = description_score * 0.85 + keyword_hint * 0.15
            else:
                combined = description_score * 0.85 + keyword_hint * 0.15

            if combined >= _SEMANTIC_MIN_SCORE:
                scored.append((sid, round(combined, 4)))

        # Session-aware routing (S2.2): adjust scores based on context
        if context is not None and scored:
            scored = context.adjust_scores(scored)

        # Evolution tracker feedback (S4.3)
        if self._evolution_tracker is not None and scored:
            for i, (sid, score) in enumerate(scored):
                try:
                    status = self._evolution_tracker.get_skill_status(sid)
                    if status.get("is_degrading"):
                        scored[i] = (sid, round(score * 0.7, 4))
                    elif status.get("is_improving"):
                        scored[i] = (sid, round(score * 1.15, 4))
                except Exception as exc:
                    logger.warning(
                        "Evolution boost failed for skill %s: %s", sid, exc
                    )

        scored.sort(key=lambda t: t[1], reverse=True)
        if not scored:
            fallback_ids = ["task_management", "code_analysis"]
            result = [
                (skill_id, 0.2)
                for skill_id in fallback_ids
                if skill_id in entries and entries[skill_id].risk_level.priority <= max_risk.priority
            ]
            logger.info("[%s] Semantic routing fallback selected: %s", cid, result)
            return result[:top_k]

        result = self._expand_dependencies(scored[:top_k], entries, max_risk)[:top_k]
        logger.info("[%s] Selected %d skills: %s", cid, len(result), result)

        if context is not None and result:
            context.record_selection(
                result[0][0] if result else "",
                result[0][1] if result else 0.0,
                was_useful=True,
            )

        return result

    # --- Runtime/programmatic registration methods ---

    def register(self, skill: Any) -> None:
        """Register a skill (accepts SkillEntry or legacy SkillDefinition)."""
        if isinstance(skill, SkillEntry):
            entry = skill
        else:
            entry = SkillEntry.from_skill_definition(skill)
        with self._lock:
            if self._entries_cache is None:
                self._entries_cache = {}
            self._entries_cache[entry.skill_id] = entry
            if self._embeddings_fn is not None:
                self._embedding_cache[entry.skill_id] = self._embeddings_fn(
                    entry.to_embedding_text()
                )
            # Invalidate dependency index
            self._invalidate_dependency_index()
        self._persist()

    def unregister(self, skill_id: str) -> None:
        with self._lock:
            if self._entries_cache is not None:
                self._entries_cache.pop(skill_id, None)
            self._embedding_cache.pop(skill_id, None)
            # Invalidate dependency index
            self._invalidate_dependency_index()
        self._persist()

    def get(self, skill_id: str) -> Optional[SkillEntry]:
        entries = self._entries()
        return entries.get(skill_id)

    def find_by_capability(self, capability: str) -> List[SkillEntry]:
        entries = self._entries()
        return [s for s in entries.values() if capability in s.dependencies]

    def find_by_tag(self, tag: str) -> List[SkillEntry]:
        entries = self._entries()
        return [s for s in entries.values() if tag in s.tags or tag in s.keywords]

    def get_all(self) -> List[SkillEntry]:
        return list(self._entries().values())

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_similarity: float = 0.5,
    ) -> List[Tuple[SkillEntry, float]]:
        """Search skills by semantic similarity (runtime mode)."""
        if self._embeddings_fn is None:
            return []
        query_embedding = self._embeddings_fn(query)
        scores: List[Tuple[SkillEntry, float]] = []
        entries = self._entries()
        for skill_id, skill in entries.items():
            if skill.deprecated:
                continue
            skill_embedding = self._skill_embedding(skill)
            if skill_embedding:
                sim = self._cosine_similarity(query_embedding, skill_embedding)
                if sim >= min_similarity:
                    scores.append((skill, sim))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]

    def health(self) -> Dict[str, Any]:
        entries = self._entries()
        return {
            "total_skills": len(entries),
            "embeddings_populated": sum(1 for e in entries.values() if e.embedding_vector),
            "embedding_source": self._embedding_source,
            "hybrid": self._hybrid,
        }

    def _persist(self) -> None:
        if not self._persistence_path:
            return
        entries = self._entries()
        data = {
            "skills": {
                sid: {
                    "skill_id": s.skill_id,
                    "name": s.name,
                    "description": s.description,
                    "keywords": s.keywords,
                    "tags": list(s.tags),
                    "dependencies": s.dependencies,
                    "version": s.version,
                    "deprecated": s.deprecated,
                }
                for sid, s in entries.items()
            }
        }
        self._persistence_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._persistence_path, "w") as f:
            json.dump(data, f, indent=2)

    def _load_persisted(self) -> None:
        if not self._persistence_path or not self._persistence_path.exists():
            return
        try:
            with open(self._persistence_path, "r") as f:
                data = json.load(f)
            out: Dict[str, SkillEntry] = {}
            for sid, sd in data.get("skills", {}).items():
                out[sid] = SkillEntry(
                    skill_id=sid,
                    name=sd.get("name", sid),
                    description=sd.get("description", ""),
                    keywords=sd.get("keywords", []),
                    dependencies=sd.get("dependencies", []),
                    tags=set(sd.get("tags", [])),
                    version=sd.get("version", "1.0.0"),
                    deprecated=sd.get("deprecated", False),
                )
            with self._entries_lock:
                self._entries_cache = out
        except Exception:
            pass

    def register_defaults(self) -> None:
        """Pre-populate registry with canonical Mesh agent skills."""
        _STR = {"type": "string"}
        _OBJ = {"type": "object"}
        defaults = [
            SkillEntry(
                skill_id="code-generation", name="Code Generation",
                description="Generate source code in Python, TypeScript, JavaScript, Rust, or Go from a specification",
                keywords=["engineering", "code", "generation"],
                tags={"engineering", "code", "generation"},
                dependencies=["code_generation"],
            ),
            SkillEntry(
                skill_id="code-review", name="Code Review",
                description="Review code for quality, security vulnerabilities, and style issues",
                keywords=["engineering", "review", "quality"],
                tags={"engineering", "review", "quality"},
                dependencies=["code_review"],
            ),
            SkillEntry(
                skill_id="code-refactoring", name="Code Refactoring",
                description="Suggest and apply code refactoring to improve readability and performance",
                keywords=["engineering", "refactoring", "quality"],
                tags={"engineering", "refactoring", "quality"},
                dependencies=["code_generation"],
            ),
            SkillEntry(
                skill_id="performance-analysis", name="Performance Analysis",
                description="Identify performance bottlenecks and suggest optimizations",
                keywords=["performance", "analytics", "optimization"],
                tags={"performance", "analytics", "optimization"},
                dependencies=["performance"],
            ),
            SkillEntry(
                skill_id="task-planning", name="Task Planning",
                description="Decompose complex objectives into ordered subtasks with dependencies",
                keywords=["planning", "orchestration", "decomposition"],
                tags={"planning", "orchestration", "decomposition"},
                dependencies=["planning"],
            ),
            SkillEntry(
                skill_id="knowledge-retrieval", name="Knowledge Retrieval (RAG)",
                description="Retrieve relevant documents and context from the knowledge base using semantic search",
                keywords=["rag", "knowledge", "retrieval", "memory"],
                tags={"rag", "knowledge", "retrieval", "memory"},
                dependencies=["rag"],
            ),
            SkillEntry(
                skill_id="parallel-execution", name="Parallel Execution",
                description="Coordinate and execute multiple agent tasks concurrently",
                keywords=["orchestration", "parallel", "coordination"],
                tags={"orchestration", "parallel", "coordination"},
                dependencies=["parallel"],
            ),
            SkillEntry(
                skill_id="content-writing", name="Content Writing",
                description="Write medical-safe, SEO-optimized web content following E-E-A-T guidelines",
                keywords=["content", "writing", "seo", "medical"],
                tags={"content", "writing", "seo", "medical"},
                dependencies=["writing"],
            ),
            SkillEntry(
                skill_id="design-system", name="Design System Application",
                description="Apply design system tokens, components, and patterns to UI implementations",
                keywords=["design", "ui", "brand", "tokens"],
                tags={"design", "ui", "brand", "tokens"},
                dependencies=["design"],
            ),
            SkillEntry(
                skill_id="i18n-localisation", name="Internationalisation",
                description="Translate and localise content for pl, en, de locales using next-intl",
                keywords=["i18n", "localisation", "translation"],
                tags={"i18n", "localisation", "translation"},
                dependencies=["i18n"],
            ),
            SkillEntry(
                skill_id="medical-content-review", name="Medical Content Review",
                description="Review content for medical accuracy, YMYL safety, and patient-appropriate language",
                keywords=["medical", "safety", "ymyl", "content"],
                tags={"medical", "safety", "ymyl", "content"},
                dependencies=["medical"],
            ),
            SkillEntry(
                skill_id="security-audit", name="Security Audit",
                description="Audit code and configurations for security vulnerabilities and compliance issues",
                keywords=["security", "audit", "compliance", "vulnerability"],
                tags={"security", "audit", "compliance", "vulnerability"},
                dependencies=["security"],
            ),
            SkillEntry(
                skill_id="figma-to-code", name="Figma to Code",
                description="Convert Figma designs into production-ready React + Tailwind CSS components",
                keywords=["figma", "ui", "design", "react", "tailwind"],
                tags={"figma", "ui", "design", "react", "tailwind"},
                dependencies=["design"],
            ),
            SkillEntry(
                skill_id="repository-exploration", name="Repository Exploration",
                description="Explore and map an unknown codebase to understand structure and entry points",
                keywords=["exploration", "repository", "analysis"],
                tags={"exploration", "repository", "analysis"},
                dependencies=["exploration"],
            ),
            SkillEntry(
                skill_id="system-monitoring", name="System Monitoring",
                description="Monitor system health, detect anomalies, and report on operational status",
                keywords=["monitoring", "health", "observability", "alerting"],
                tags={"monitoring", "health", "observability", "alerting"},
                dependencies=["monitoring"],
            ),
            SkillEntry(
                skill_id="code-review-quality", name="Quality Review",
                description="Review outputs for correctness, completeness, and quality standards",
                keywords=["review", "quality", "validation"],
                tags={"review", "quality", "validation"},
                dependencies=["code_review"],
            ),
        ]
        for skill in defaults:
            self.register(skill)

    def register_eec_skills(self, skills_json_path: Optional[Path] = None) -> int:
        """Load all EEC skills from skills/skills.json into the registry."""
        if skills_json_path is None:
            skills_json_path = Path(__file__).parent.parent.parent / "skills" / "skills.json"
        if not skills_json_path.exists():
            return 0
        with open(skills_json_path, "r") as f:
            data = json.load(f)
        count = 0
        for skill_id, entry in data.items():
            if skill_id.startswith("_") or not isinstance(entry, dict):
                continue
            embedding = entry.get("embedding_vector")
            keywords = entry.get("keywords", [])
            dependencies = entry.get("dependencies", [])
            risk = entry.get("risk_level", "low")
            se = SkillEntry(
                skill_id=skill_id,
                name=entry.get("name", skill_id),
                description=entry.get("description", ""),
                keywords=keywords,
                risk_level=RiskLevel(risk),
                dependencies=dependencies,
                embedding_vector=embedding or [],
                tags=set(keywords),
            )
            with self._lock:
                if self._entries_cache is None:
                    self._entries_cache = {}
                self._entries_cache[skill_id] = se
                if embedding and len(embedding) == _SKILL_EMBEDDING_DIMENSIONS:
                    self._embedding_cache[skill_id] = embedding
            count += 1
        # Invalidate dependency index after bulk load
        with self._lock:
            self._dependency_index = None
        self._persist()
        return count


# =============================================================================
# Legacy compatibility — SkillDefinition alias
# =============================================================================

@dataclass(frozen=True)
class SkillDefinition:
    """Legacy compatibility dataclass — use SkillEntry instead."""
    skill_id: str
    name: str
    description: str
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    example_inputs: List[Dict[str, Any]] = field(default_factory=list)
    example_outputs: List[Dict[str, Any]] = field(default_factory=list)
    tags: Set[str] = field(default_factory=set)
    required_capabilities: List[str] = field(default_factory=list)
    estimated_tokens_in: int = 500
    estimated_tokens_out: int = 500
    version: str = "1.0.0"
    deprecated: bool = False

    def to_embedding_text(self) -> str:
        return f"{self.name} {self.description} {' '.join(self.tags)}"
