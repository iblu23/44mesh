"""
runtime/bridge/agency_catalog.py
Read The Agency cloned repo and yield AgencyAgentRecord objects for
every importable agent .md file.

Walks each division directory, pairs each .md file with its (division, slug),
applies the DivisionFilter, parses frontmatter, and yields records.

Slug derivation:
    engineering/engineering-frontend-developer.md  -> slug="frontend-developer"
    game-development/game-designer.md              -> slug="game-designer"
    game-development/unity/unity-x.md              -> slug="unity-x"  (blocked by policy)

The agency-agents convention is "<division>-<rest>.md"; we strip the
division prefix from the filename to get the slug.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from runtime.bridge.division_filter import DivisionFilter, ImportPolicy
from runtime.bridge.frontmatter_parser import AgencyAgentRecord, FrontmatterParser, ParseError
from runtime.bridge.embedder_client import EmbedderClient

logger = logging.getLogger("alien.bridge.catalog")


def _slug_from_filename(division: str, filename: str) -> Optional[str]:
    """Strip the division prefix from the filename.

    agency-agents filenames follow "<division-prefix>-<rest>.md".
    Some files (e.g. specialized/zk-steward.md) do not have the division
    prefix — in that case the whole stem is the slug.
    """
    stem = filename
    if stem.endswith(".md"):
        stem = stem[:-3]
    prefix = division + "-"
    if stem.startswith(prefix):
        return stem[len(prefix):]
    return stem


class AgencyCatalogReader:
    """Walk a cloned agency-agents repo and yield AgencyAgentRecord objects."""

    def __init__(
        self,
        source_root: Path,
        policy: ImportPolicy,
        embedder: Optional[EmbedderClient] = None,
    ) -> None:
        self._source_root = Path(source_root)
        self._policy = policy
        self._filter = DivisionFilter(policy)
        self._embedder = embedder or EmbedderClient()

    def list_division_files(self, division: str) -> List[Path]:
        """Return all .md files in a division's top-level directory only.

        Subdirectories (e.g. game-development/unity/) are skipped at this
        layer; their files are enumerated but typically blocked by the
        slug_blocklist_regex policy.
        """
        div_dir = self._source_root / division
        if not div_dir.is_dir():
            return []
        # Include subdirectory .md files (so engine-specific agents are
        # visible to the filter), but derive slugs from the file stem only.
        files: List[Path] = []
        for p in div_dir.rglob("*.md"):
            if p.is_file():
                files.append(p)
        return sorted(files)

    def iter_records(self) -> Iterator[AgencyAgentRecord]:
        """Yield AgencyAgentRecord for every importable agent file."""
        for division in sorted(self._policy.imported_divisions()):
            for path in self.list_division_files(division):
                slug = _slug_from_filename(division, path.name)
                if not slug:
                    continue
                if not self._filter.keep(division, slug):
                    continue
                prefix = self._policy.division_prefix.get(division, "")
                parser = FrontmatterParser(
                    division=division,
                    slug=slug,
                    skill_id_prefix=prefix,
                )
                try:
                    record = parser.parse(path)
                except ParseError as exc:
                    logger.warning("Skipping %s: %s", path, exc)
                    continue
                yield record

    def collect(self) -> List[AgencyAgentRecord]:
        return list(self.iter_records())

    def content_hash(self, record: AgencyAgentRecord) -> str:
        """Stable hash of the parsed record content for dedup."""
        import hashlib
        h = hashlib.sha256()
        h.update(record.skill_id.encode("utf-8"))
        h.update(b"\x00")
        h.update(record.name.encode("utf-8"))
        h.update(b"\x00")
        h.update(record.description.encode("utf-8"))
        h.update(b"\x00")
        h.update(record.body_markdown.encode("utf-8"))
        return h.hexdigest()


__all__ = ["AgencyCatalogReader"]
