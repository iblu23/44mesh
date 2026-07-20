"""runtime/design_dna/extraction.py

System 43 -- Design DNA Extraction.

Given references (screenshots, images, or URLs), produce a complete,
schema-governed Design DNA JSON profile covering all three dimensions:
design_system (measurable tokens), design_style (qualitative feel),
and visual_effects (special rendering).

This is the runtime/implementation counterpart to Phase 2 of the
`zanwei/design-dna` agent skill. The runtime side handles schema
validation, field-completeness checking, vocabulary normalization, and
default/unknown value tagging. Visual analysis of pixels is delegated to
the host agent (which has vision) -- this module structures whatever
observations the agent supplies into a valid DNA profile.

Public API:
    DesignDNAExtractor            -- stateful extractor (accumulates refs)
    extract_dna_from_reference()  -- one-shot convenience function
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from runtime.design_dna.schema import (
    DESIGN_DNA_DIMENSIONS,
    DESIGN_DNA_SCHEMA,
    FIELD_GUIDANCE,
    _flatten_schema,
)


@dataclass
class DesignDNAExtractor:
    """Accumulates reference observations and emits a Design DNA JSON.

    The host agent calls :meth:`observe` once per reference with a dict
    of dotted-path -> value entries (only the paths it could determine).
    The extractor merges across references, tags conflicts, normalizes
    vocabulary against :data:`FIELD_GUIDANCE`, and fills any remaining
    required field with a typed ``"__unspecified__"`` sentinel so the
    final JSON has no empty strings (per the schema contract).
    """

    name: str = "Design DNA"
    description: str = (
        "Three-dimensional design profile extracted from references."
    )
    source_references: List[str] = field(default_factory=list)
    _observations: List[Dict[str, Any]] = field(default_factory=list)
    _conflicts: List[Dict[str, Any]] = field(default_factory=list)

    def observe(self, reference: str, values: Dict[str, Any]) -> None:
        """Record one reference's observations. ``reference`` is an id
        (URL, filename, or label). ``values`` maps dotted schema paths
        (e.g. ``"design_system.color.primary.hex"``) to extracted values.
        """
        self.source_references.append(reference)
        self._observations.append({"reference": reference, "values": values})

    def _resolve_field(self, path: str) -> Tuple[Any, bool]:
        """Merge values for a path across all observations.

        Returns ``(value, conflict)``. Dominant pattern = first non-empty
        observation; variants are recorded in ``self._conflicts``.
        """
        dominant: Any = None
        variants: List[Any] = []
        for obs in self._observations:
            v = obs["values"].get(path)
            if v in (None, "", [], {}):
                continue
            if dominant is None:
                dominant = v
            elif v != dominant and v not in variants:
                variants.append(v)
                self._conflicts.append({
                    "path": path, "dominant": dominant,
                    "variant": v, "reference": obs["reference"],
                })
        return dominant, bool(variants)

    def _normalize(self, path: str, value: Any) -> Any:
        """If the field has a guidance vocabulary and the value is not
        in it, append ``" (custom)"`` so downstream consumers know the
        value is off-vocabulary rather than mistyped.
        """
        vocab = FIELD_GUIDANCE.get(path)
        if not vocab or not isinstance(value, str):
            return value
        return value if value in vocab else f"{value} (custom)"

    def _empty_value(self, path: str) -> Any:
        """Typed sentinel for unspecified required fields (never '')."""
        if path.endswith(".enabled"):
            return False
        if any(tok in path for tok in (".count", ".layers", ".size")):
            return 0
        return "__unspecified__"

    def extract(self) -> Dict[str, Any]:
        """Build the complete Design DNA JSON from accumulated observations."""
        dna: Dict[str, Any] = {
            "meta": {
                "name": self.name,
                "description": self.description,
                "source_references": list(self.source_references),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        }
        for dim in DESIGN_DNA_DIMENSIONS:
            dna[dim] = self._build_dim(dim)
        dna["conflicts"] = list(self._conflicts)
        return dna

    def _build_dim(self, dim: str) -> Dict[str, Any]:
        """Walk the schema for one dimension and build a nested dict."""
        flat = _flatten_schema(DESIGN_DNA_SCHEMA[dim], dim)
        node: Dict[str, Any] = {}
        for full_path in flat:
            rel = full_path[len(dim) + 1:]  # strip "dim."
            value, _conflict = self._resolve_field(full_path)
            if value in (None, "", [], {}):
                value = self._empty_value(full_path)
            else:
                value = self._normalize(full_path, value)
            self._set_nested(node, rel, value)
        return node

    @staticmethod
    def _set_nested(node: Dict[str, Any], dotted: str, value: Any) -> None:
        """Set ``node[a][b][c] = value`` for dotted path ``"a.b.c"``."""
        parts = dotted.split(".")
        cursor = node
        for p in parts[:-1]:
            cursor = cursor.setdefault(p, {})
        cursor[parts[-1]] = value

    def completeness(self, dna: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Report per-dimension field completeness vs the schema."""
        target = dna or self.extract()
        report: Dict[str, Any] = {"per_dimension": {}, "total_specified": 0, "total_fields": 0}
        for dim in DESIGN_DNA_DIMENSIONS:
            flat = _flatten_schema(DESIGN_DNA_SCHEMA[dim], dim)
            specified = 0
            missing: List[str] = []
            for full_path in flat:
                rel = full_path[len(dim) + 1:]
                v = self._get_nested(target.get(dim, {}), rel)
                if v not in (None, "", "__unspecified__", []):
                    specified += 1
                else:
                    missing.append(full_path)
            report["per_dimension"][dim] = {
                "specified": specified,
                "total": len(flat),
                "missing": missing,
            }
            report["total_specified"] += specified
            report["total_fields"] += len(flat)
        report["overall_pct"] = round(
            100.0 * report["total_specified"] / max(1, report["total_fields"]), 1
        )
        return report

    @staticmethod
    def _get_nested(node: Dict[str, Any], dotted: str) -> Any:
        parts = dotted.split(".")
        cursor: Any = node
        for p in parts:
            if not isinstance(cursor, dict):
                return None
            cursor = cursor.get(p)
        return cursor


def extract_dna_from_reference(
    reference: str,
    values: Dict[str, Any],
    name: str = "Design DNA",
    description: str = "Three-dimensional design profile extracted from references.",
) -> Dict[str, Any]:
    """One-shot helper: extract DNA from a single reference's observations."""
    ex = DesignDNAExtractor(name=name, description=description)
    ex.observe(reference, values)
    return ex.extract()


def validate_dna(dna: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a DNA JSON against the schema. Returns a report dict."""
    errors: List[str] = []
    for dim in DESIGN_DNA_DIMENSIONS:
        if dim not in dna:
            errors.append(f"missing dimension: {dim}")
            continue
        flat = _flatten_schema(DESIGN_DNA_SCHEMA[dim], dim)
        for full_path in flat:
            rel = full_path[len(dim) + 1:]
            v = DesignDNAExtractor._get_nested(dna[dim], rel)
            if v is None:
                errors.append(f"missing required field: {full_path}")
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "dimensions_present": [d for d in DESIGN_DNA_DIMENSIONS if d in dna],
    }


__all__ = [
    "DesignDNAExtractor",
    "extract_dna_from_reference",
    "validate_dna",
]
