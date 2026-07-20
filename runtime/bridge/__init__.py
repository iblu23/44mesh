"""
runtime/bridge — System 42: Agency Catalog Bridge.

Imports The Agency (https://github.com/msitarzewski/agency-agents) agent
catalog into the 43mesh runtime:

  - Parses YAML frontmatter + markdown body from each agent .md file
  - Emits SkillEntry records into skills/skills.json with 256D embeddings
    computed via core.utils.stable_text_embedding (same embedder as the
    existing 691 skills — cosine comparability preserved).
  - Emits skill_id -> [system_id] mappings into skills/skill-to-system-map.json.
  - Emits skill_id -> DivisionAgent mappings into runtime/bridge/skill_agent_map.json
    (loaded by ALIEN.py in place of the inline _EXTRA_SKILL_AGENT_MAP).
  - Emits SkillVersion records to runtime/evolution/skills.py on import.
  - Idempotent: content-hash dedup skips unchanged agents on re-sync.

Public API:
    from runtime.bridge import (
        AgencyAgentRecord,
        FrontmatterParser,
        DivisionFilter,
        AgencyCatalogReader,
        SyncRunner,
        load_skill_agent_map,
        sync_if_stale,
    )
"""

from __future__ import annotations

from runtime.bridge.frontmatter_parser import (
    AgencyAgentRecord,
    FrontmatterParser,
    ParseError,
)
from runtime.bridge.division_filter import DivisionFilter, ImportPolicy
from runtime.bridge.embedder_client import EmbedderClient
from runtime.bridge.agency_catalog import AgencyCatalogReader
from runtime.bridge.sync_runner import SyncRunner, sync_if_stale
from runtime.bridge.skill_agent_map import load_skill_agent_map

__all__ = [
    "AgencyAgentRecord",
    "FrontmatterParser",
    "ParseError",
    "DivisionFilter",
    "ImportPolicy",
    "EmbedderClient",
    "AgencyCatalogReader",
    "SyncRunner",
    "sync_if_stale",
    "load_skill_agent_map",
]
