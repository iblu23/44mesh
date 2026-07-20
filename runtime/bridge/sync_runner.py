"""
runtime/bridge/sync_runner.py
Idempotent CLI + programmatic sync runner.

Reads the cloned agency-agents repo, applies the import policy, and
writes four output artifacts:

  1. skills/skills.json                          (append ~140 new SkillEntry records)
  2. skills/skill-to-system-map.json             (append ~140 new mappings)
  3. runtime/bridge/skill_agent_map.json         (legacy 46 + new ~140 entries)
  4. runtime/bridge/sync_state.json              (content-hash dedup state)

Optionally emits SkillVersion records to runtime/evolution/skills.py
for each new or updated skill (system-32 wiring).

Idempotent: re-running with an unchanged source repo is a no-op.
Re-running after upstream changes only updates the changed agents.

Usage (CLI):
    python3 -m runtime.bridge.sync_runner \\
        --source /tmp/opencode/agency-agents-clone \\
        --workspace /home/iblu/43mesh \\
        [--filter-division engineering,security] \\
        [--dry-run] \\
        [--recompute-embeddings] \\
        [--emit-evolution-events]

Usage (programmatic):
    from runtime.bridge import sync_if_stale
    sync_if_stale(workspace="/home/iblu/43mesh", source="/tmp/opencode/agency-agents-clone")
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from runtime.bridge.agency_catalog import AgencyCatalogReader
from runtime.bridge.division_filter import ImportPolicy
from runtime.bridge.embedder_client import EmbedderClient
from runtime.bridge.skill_agent_map import _LEGACY_MAP

logger = logging.getLogger("alien.bridge.sync")

_POLICY_PATH = Path(__file__).resolve().parent / "import_policy.yaml"
_SYNC_STATE_PATH = Path(__file__).resolve().parent / "sync_state.json"


# =============================================================================
# Atomic JSON writers (temp file + rename for crash safety)
# =============================================================================

def _atomic_write_json(path: Path, data: Any, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    payload = json.dumps(data, indent=indent, ensure_ascii=False)
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)


def _backup(path: Path) -> Optional[Path]:
    if not path.exists():
        return None
    ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bak = path.with_name(path.name + f".bak.{ts}")
    shutil.copy2(path, bak)
    return bak


# =============================================================================
# Sync state (content-hash dedup)
# =============================================================================

def _load_sync_state() -> Dict[str, str]:
    """Return { skill_id: content_hash } from the previous sync."""
    try:
        return dict(json.loads(_SYNC_STATE_PATH.read_text(encoding="utf-8")))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _save_sync_state(state: Dict[str, str]) -> None:
    _atomic_write_json(_SYNC_STATE_PATH, state, indent=0)


# =============================================================================
# skills.json merge
# =============================================================================

def _load_skills_json(workspace: Path) -> Dict[str, Any]:
    path = workspace / "skills" / "skills.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _entry_from_record(
    record, embedding: List[float], risk_level: str, dependencies: List[str]
) -> Dict[str, Any]:
    return {
        "name": record.name,
        "description": record.description,
        "keywords": record.keywords,
        "risk_level": risk_level,
        "dependencies": dependencies,
        "embedding_vector": [round(float(x), 6) for x in embedding],
        "source": "agency-agents",
        "source_path": str(record.source_path),
        "division": record.division,
        "slug": record.slug,
        "color_hex": record.color_hex,
        "emoji": record.emoji,
        "vibe": record.vibe,
        "tools": record.tools,
        "version": "1.0.0",
    }


# =============================================================================
# skill-to-system-map.json merge
# =============================================================================

def _load_system_map(workspace: Path) -> Dict[str, Any]:
    path = workspace / "skills" / "skill-to-system-map.json"
    return json.loads(path.read_text(encoding="utf-8"))


# =============================================================================
# skill_agent_map.json writer (replaces inline _EXTRA_SKILL_AGENT_MAP)
# =============================================================================

def _write_skill_agent_map(
    path: Path,
    legacy: Dict[str, str],
    new_entries: Dict[str, str],
) -> None:
    payload = {
        "schema": "skill_agent_map/v1",
        "description": (
            "skill_id -> agent_name map loaded by ALIEN.py in place of the "
            "inline _EXTRA_SKILL_AGENT_MAP dict. Legacy entries preserved "
            "verbatim; agency-agents entries appended by runtime.bridge.sync_runner."
        ),
        "entries": {**legacy, **new_entries},
    }
    _atomic_write_json(path, payload, indent=2)


# =============================================================================
# Skill evolution wiring (system-32)
# =============================================================================

def _emit_skill_versions(
    records: List, agent_name_for: Dict[str, str]
) -> int:
    """Register SkillVersion records for each new/updated skill.

    Returns the number of records emitted. Silently no-ops if the
    evolution tracker is unavailable.
    """
    try:
        from runtime.evolution.skills import SkillEvolutionTracker  # type: ignore
    except Exception as exc:
        logger.info("SkillEvolutionTracker unavailable; skipping version emit: %s", exc)
        return 0
    try:
        tracker = SkillEvolutionTracker()
        emitted = 0
        for r in records:
            tracker.register_skill(
                skill_id=r.skill_id,
                name=r.name,
                description=r.description,
                initial_version="1.0.0",
            )
            emitted += 1
        logger.info("Emitted %d SkillVersion records to system-32", emitted)
        return emitted
    except Exception as exc:
        logger.warning("SkillVersion emission failed: %s", exc)
        return 0


# =============================================================================
# SyncRunner
# =============================================================================

class SyncRunner:
    """Idempotent sync of an agency-agents clone into the 43mesh workspace."""

    def __init__(
        self,
        workspace: Path,
        source: Path,
        policy_path: Path = _POLICY_PATH,
        embedder: Optional[EmbedderClient] = None,
    ) -> None:
        self._workspace = Path(workspace)
        self._source = Path(source)
        self._policy = ImportPolicy.load(policy_path)
        self._embedder = embedder or EmbedderClient()
        self._reader = AgencyCatalogReader(
            source_root=self._source,
            policy=self._policy,
            embedder=self._embedder,
        )

    def run(
        self,
        divisions_filter: Optional[List[str]] = None,
        dry_run: bool = False,
        recompute_embeddings: bool = False,
        emit_evolution_events: bool = False,
    ) -> Dict[str, Any]:
        """Execute the sync. Returns a summary dict."""
        all_records = self._reader.collect()
        if divisions_filter:
            allowed = set(divisions_filter)
            all_records = [r for r in all_records if r.division in allowed]

        prev_state = _load_sync_state()
        new_state: Dict[str, str] = {}

        to_upsert: List = []
        unchanged = 0
        for r in all_records:
            chash = self._reader.content_hash(r)
            new_state[r.skill_id] = chash
            if (not recompute_embeddings) and prev_state.get(r.skill_id) == chash:
                unchanged += 1
                continue
            to_upsert.append(r)

        summary: Dict[str, Any] = {
            "source": str(self._source),
            "workspace": str(self._workspace),
            "total_candidates": len(all_records),
            "to_upsert": len(to_upsert),
            "unchanged": unchanged,
            "dry_run": dry_run,
            "divisions_filter": divisions_filter,
            "imported_divisions": self._policy.imported_divisions(),
        }

        if dry_run:
            return summary

        # --- 1. skills.json -----------------------------------------------
        # Always run the merge/purge pass (even if to_upsert is empty) so
        # that agents dropped from the source repo are purged from the
        # registry on re-sync. Idempotent: unchanged entries are rewritten
        # with identical content.
        skills_path = self._workspace / "skills" / "skills.json"
        skills_data = _load_skills_json(self._workspace)
        _backup(skills_path)

        # Detect and purge previously-imported agency-agents entries that
        # are no longer in the source (handled by content-hash drift).
        existing_agency_ids = {
            k for k, v in skills_data.items()
            if isinstance(v, dict) and v.get("source") == "agency-agents"
        }
        keep_agency_ids = set(new_state.keys())  # all candidates this run
        purged = existing_agency_ids - keep_agency_ids
        for k in purged:
            skills_data.pop(k, None)

        # Embed + upsert changed records. When recompute_embeddings is off
        # and content-hash matches, the record is already in skills_data
        # from a prior sync, so we skip the re-embed cost.
        for r in to_upsert:
            emb = self._embedder.embed(r.to_embedding_text())
            risk = self._policy.risk_level_for(r.division, r.slug)
            dep = [self._policy.division_agent_name(r.division)]
            skills_data[r.skill_id] = _entry_from_record(r, emb, risk, dep)

        _atomic_write_json(skills_path, skills_data, indent=2)
        summary["skills_json"] = {
            "added_or_updated": len(to_upsert),
            "purged": len(purged),
            "total_skills": len(skills_data),
        }

        # --- 2. skill-to-system-map.json ----------------------------------
        map_path = self._workspace / "skills" / "skill-to-system-map.json"
        map_data = _load_system_map(self._workspace)
        _backup(map_path)
        mappings = map_data.setdefault("mappings", {})
        # Purge dropped agency-agents mappings too.
        for k in purged:
            mappings.pop(k, None)
        for r in to_upsert:
            systems = self._policy.systems_for(r.division)
            if not systems:
                continue
            # Preserve existing mapping; do not overwrite if already present.
            if r.skill_id not in mappings:
                mappings[r.skill_id] = list(systems)
        # Update generatedAt timestamp.
        map_data["generatedAt"] = (
            _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        _atomic_write_json(map_path, map_data, indent=2)
        summary["system_map"] = {
            "mappings_added": len(to_upsert),
            "mappings_purged": len(purged),
            "total_mappings": len(mappings) - (1 if "_meta" in mappings else 0),
        }

        # --- 3. skill_agent_map.json --------------------------------------
        # Rebuild from the full candidate set (not just to_upsert) so
        # dropped agents are removed from the map too.
        sam_path = Path(__file__).resolve().parent / "skill_agent_map.json"
        new_entries: Dict[str, str] = {}
        for r in all_records:
            new_entries[r.skill_id] = self._policy.division_agent_name(r.division)
        _write_skill_agent_map(sam_path, _LEGACY_MAP, new_entries)
        summary["skill_agent_map"] = {
            "total_entries": len(_LEGACY_MAP) + len(new_entries),
            "legacy_entries": len(_LEGACY_MAP),
            "agency_entries": len(new_entries),
        }

        # --- 4. sync_state.json -------------------------------------------
        _save_sync_state(new_state)

        # --- 5. evolution events (optional) -------------------------------
        if emit_evolution_events and to_upsert:
            agent_name_for = {
                r.skill_id: self._policy.division_agent_name(r.division)
                for r in to_upsert
            }
            emitted = _emit_skill_versions(to_upsert, agent_name_for)
            summary["evolution_events_emitted"] = emitted

        return summary


# =============================================================================
# Programmatic entry point (used by runtime.bootstrap if configured)
# =============================================================================

def sync_if_stale(
    workspace: str = "/home/iblu/43mesh",
    source: str = "/tmp/opencode/agency-agents-clone",
) -> Optional[Dict[str, Any]]:
    """Run a sync if the source repo is present and content-hashes drifted.

    Returns the SyncRunner summary, or None if no sync was performed.
    Never raises — sync failures are logged and swallowed so bootstrap
    never breaks.
    """
    src_path = Path(source)
    if not src_path.is_dir():
        return None
    try:
        runner = SyncRunner(workspace=Path(workspace), source=src_path)
        return runner.run()
    except Exception as exc:
        logger.warning("agency-agents sync_if_stale failed: %s", exc)
        return None


# =============================================================================
# CLI
# =============================================================================

def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="runtime.bridge.sync_runner",
        description="Sync The Agency agent catalog into the 43mesh runtime.",
    )
    p.add_argument("--source", required=True, help="Path to cloned agency-agents repo")
    p.add_argument("--workspace", default="/home/iblu/43mesh", help="43mesh workspace root")
    p.add_argument(
        "--filter-division",
        default=None,
        help="Comma-separated list of divisions to sync (default: all imported)",
    )
    p.add_argument("--dry-run", action="store_true", help="Print summary; write nothing")
    p.add_argument(
        "--recompute-embeddings",
        action="store_true",
        help="Re-embed all agents even if content-hash unchanged",
    )
    p.add_argument(
        "--emit-evolution-events",
        action="store_true",
        help="Register SkillVersion records with runtime.evolution.skills",
    )
    p.add_argument("-v", "--verbose", action="store_true", help="Debug logging")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="[%(levelname)s] %(name)s: %(message)s",
    )
    div_filter = None
    if args.filter_division:
        div_filter = [d.strip() for d in args.filter_division.split(",") if d.strip()]
    runner = SyncRunner(
        workspace=Path(args.workspace),
        source=Path(args.source),
    )
    summary = runner.run(
        divisions_filter=div_filter,
        dry_run=args.dry_run,
        recompute_embeddings=args.recompute_embeddings,
        emit_evolution_events=args.emit_evolution_events,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["SyncRunner", "sync_if_stale", "main"]
