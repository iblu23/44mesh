"""
runtime/bridge/frontmatter_parser.py
Parse The Agency agent markdown files (YAML frontmatter + body).

Schema (verified across 8 divisions):
    ---
    name: <string>            # REQUIRED
    description: <string>     # REQUIRED (may be multi-line or quoted)
    color: <named|hex>        # REQUIRED — normalized to hex
    emoji: <string>           # REQUIRED — single emoji
    vibe: <string>            # REQUIRED — one-line personality tag
    tools: <csv>              # OPTIONAL — comma-separated tool list
    ---

Body is GitHub-flavored markdown; we extract a keyword set from
section headings and the first paragraph after each heading.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

# Named-color -> hex table (mirrors scripts/convert.sh in agency-agents).
_NAMED_COLORS: Dict[str, str] = {
    "black": "#000000",
    "white": "#FFFFFF",
    "red": "#EF4444",
    "orange": "#F97316",
    "amber": "#F59E0B",
    "yellow": "#EAB308",
    "lime": "#84CC16",
    "green": "#22C55E",
    "emerald": "#10B981",
    "teal": "#14B8A6",
    "cyan": "#06B6D4",
    "sky": "#0EA5E9",
    "blue": "#3B82F6",
    "indigo": "#6366F1",
    "violet": "#8B5CF6",
    "purple": "#A855F7",
    "fuchsia": "#D946EF",
    "pink": "#EC4899",
    "rose": "#F43F5E",
    "slate": "#64748B",
    "gray": "#6B7280",
    "grey": "#6B7280",
}


class ParseError(ValueError):
    """Raised when an agent file cannot be parsed."""


@dataclass
class AgencyAgentRecord:
    """Parsed agent record from a single .md file."""

    source_path: Path
    division: str
    slug: str               # bare slug, e.g. "frontend-developer"
    skill_id: str           # prefixed, e.g. "eng-frontend-developer"
    name: str
    description: str
    color_hex: str
    emoji: str
    vibe: str
    tools: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    body_markdown: str = ""

    def to_embedding_text(self) -> str:
        """Text fed to the embedder. Mirrors SkillEntry.to_embedding_text()."""
        parts = [self.name, self.description]
        if self.keywords:
            parts.append(" ".join(self.keywords))
        if self.tools:
            parts.append(" ".join(self.tools))
        parts.append(self.vibe)
        return "\n".join(p for p in parts if p).strip()


_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
_BULLET_RE = re.compile(r"^\s*[-*]\s+(.+)$", re.MULTILINE)
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{2,}")


class FrontmatterParser:
    """Parse a single agency-agents .md file into AgencyAgentRecord."""

    def __init__(self, division: str, slug: str, skill_id_prefix: str) -> None:
        self._division = division
        self._slug = slug
        self._skill_id_prefix = skill_id_prefix

    def parse(self, path: Path) -> AgencyAgentRecord:
        text = path.read_text(encoding="utf-8")
        match = _FRONTMATTER_RE.match(text)
        if not match:
            raise ParseError(f"{path}: no YAML frontmatter delimiters")
        raw_yaml, body = match.group(1), match.group(2)

        meta = self._load_meta(raw_yaml, path)

        if not isinstance(meta, dict):
            raise ParseError(f"{path}: frontmatter is not a mapping")

        name = str(meta.get("name", "")).strip()
        description = str(meta.get("description", "")).strip()
        if not name or not description:
            raise ParseError(f"{path}: missing required 'name' or 'description'")

        color_raw = str(meta.get("color", "")).strip()
        color_hex = self._normalize_color(color_raw)
        emoji = str(meta.get("emoji", "")).strip()
        vibe = str(meta.get("vibe", "")).strip()
        tools_raw = meta.get("tools", "")
        tools = (
            [t.strip() for t in str(tools_raw).split(",") if t.strip()]
            if tools_raw
            else []
        )

        keywords = self._extract_keywords(body, description, name)

        skill_id = (
            f"{self._skill_id_prefix}-{self._slug}"
            if self._skill_id_prefix
            else self._slug
        )

        return AgencyAgentRecord(
            source_path=path,
            division=self._division,
            slug=self._slug,
            skill_id=skill_id,
            name=name,
            description=description,
            color_hex=color_hex,
            emoji=emoji,
            vibe=vibe,
            tools=tools,
            keywords=keywords,
            body_markdown=body,
        )

    @staticmethod
    def _load_meta(raw_yaml: str, path: Path) -> Dict:
        """Parse YAML frontmatter with a tolerant fallback.

        agency-agents files occasionally have unquoted colons in the
        description value (e.g. "great DX: intuitive ...") which strict
        YAML reads as a nested mapping. Fall back to a line-oriented
        parser that extracts the known scalar keys.
        """
        try:
            meta = yaml.safe_load(raw_yaml) or {}
            if isinstance(meta, dict):
                # Detect nested-mapping corruption: if 'description' is a
                # dict instead of a string, the strict parser mis-read it.
                if isinstance(meta.get("description"), dict):
                    raise yaml.YAMLError("description parsed as mapping")
                return meta
        except yaml.YAMLError:
            pass
        return _FrontmatterLineParser.parse(raw_yaml, path)

    @staticmethod
    def _normalize_color(raw: str) -> str:
        if not raw:
            return "#6B7280"
        if raw.startswith("#"):
            return raw.upper()
        return _NAMED_COLORS.get(raw.lower(), "#6B7280")

    @staticmethod
    def _extract_keywords(body: str, description: str, name: str) -> List[str]:
        """Extract a de-duplicated keyword list from headings + bullets + name."""
        tokens: List[str] = []
        for m in _HEADING_RE.finditer(body):
            tokens.extend(_WORD_RE.findall(m.group(1)))
        for m in _BULLET_RE.finditer(body):
            tokens.extend(_WORD_RE.findall(m.group(1)))
        tokens.extend(_WORD_RE.findall(name))
        tokens.extend(_WORD_RE.findall(description))

        # De-dup preserving order, lowercase, drop generic stop-words.
        stop = {
            "the", "and", "for", "you", "your", "with", "that", "this",
            "from", "into", "are", "not", "but", "have", "will", "can",
            "must", "all", "any", "use", "using", "used", "they", "them",
            "their", "when", "what", "where", "which", "how", "why",
        }
        seen = set()
        out: List[str] = []
        for t in tokens:
            t_low = t.lower()
            if t_low in stop or len(t_low) < 3:
                continue
            if t_low in seen:
                continue
            seen.add(t_low)
            out.append(t_low)
        return out[:32]  # cap at 32 keywords


# =============================================================================
# Tolerant line-oriented frontmatter parser (fallback)
# =============================================================================

_KNOWN_KEYS = ("name", "description", "color", "emoji", "vibe", "tools")


class _FrontmatterLineParser:
    """Parse agency-agents YAML frontmatter line-by-line.

    Used as a fallback when PyYAML strict parsing fails because of
    unquoted colons inside a description value. Each known key is
    expected on its own line as ``key: value``.
    """

    @staticmethod
    def parse(raw_yaml: str, path: Path) -> Dict:
        meta: Dict = {}
        for line in raw_yaml.splitlines():
            # Strip leading whitespace but preserve interior spacing.
            stripped = line.lstrip()
            if not stripped or stripped.startswith("#"):
                continue
            # Find the first colon that separates key from value.
            colon = stripped.find(":")
            if colon <= 0:
                continue
            key = stripped[:colon].strip()
            value = stripped[colon + 1:].strip()
            if key not in _KNOWN_KEYS:
                continue
            # Strip surrounding quotes if present.
            if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
                value = value[1:-1]
            # Merge with existing value (continuation lines) for multi-line
            # descriptions: append with a space.
            if key in meta and isinstance(meta[key], str) and meta[key]:
                meta[key] = f"{meta[key]} {value}".strip()
            else:
                meta[key] = value
        if not meta:
            raise ParseError(f"{path}: frontmatter fallback parser found no known keys")
        return meta
