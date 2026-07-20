"""
runtime/bridge/opencode_installer.py
Install the 13 division agents (not 264 individual agents) to .opencode/agents/

OpenCode's runtime currently registers only ~119 agents and silently drops
the rest. Installing all 264 agency-agents as individual subagent files
would exceed this limit. Instead, we install one file per DIVISION (13
files), each containing the division's activation prompt + skill_id list
in the body. Individual agency-agents are skills (invoked by skill_id
routing via SkillRegistry.select_skills()), executed by their division
agent.

Output format (OpenCode subagent):
    ---
    name: <PascalDivisionAgent>
    description: <division label> division agent for the 43mesh platform.
    color: <hex>
    mode: subagent
    ---

    # <Label> Division Agent

    <activation prompt from strategy/coordination/agent-activation-prompts.md>

    ## Capabilities (skill_ids)

    - <skill_id_1>
    - <skill_id_2>
    ...

CLI:
    python3 -m runtime.bridge.opencode_installer \\
        --source /tmp/opencode/agency-agents-clone \\
        --dest .opencode/agents
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from runtime.bridge.agency_catalog import AgencyCatalogReader
from runtime.bridge.division_filter import ImportPolicy
from runtime.bridge.embedder_client import EmbedderClient

logger = logging.getLogger("alien.bridge.installer")


_DIVISION_LABELS = {
    "academic": "Academic",
    "design": "Design",
    "engineering": "Engineering",
    "game-development": "Game Development",
    "marketing": "Marketing",
    "paid-media": "Paid Media",
    "product": "Product",
    "project-management": "Project Management",
    "security": "Security",
    "spatial-computing": "Spatial Computing",
    "specialized": "Specialized",
    "support": "Support",
    "testing": "Testing",
}


def _slugify_division(division: str) -> str:
    """game-development -> game-development (keep kebab for filename)."""
    return division


def _pascal_division(division: str, suffix: str = "DivisionAgent") -> str:
    parts = division.split("-")
    return "".join(p.capitalize() for p in parts if p) + suffix


def install(
    source: Path,
    dest: Path,
    policy_path: Optional[Path] = None,
) -> Dict[str, int]:
    """Install 13 division agent files to dest. Returns counts."""
    from runtime.bridge.division_filter import ImportPolicy
    policy = ImportPolicy.load(
        policy_path or Path(__file__).resolve().parent / "import_policy.yaml"
    )
    reader = AgencyCatalogReader(
        source_root=source,
        policy=policy,
        embedder=EmbedderClient(),
    )
    records = reader.collect()

    # Group skill_ids by division.
    by_division: Dict[str, List[str]] = {}
    for r in records:
        by_division.setdefault(r.division, []).append(r.skill_id)

    dest.mkdir(parents=True, exist_ok=True)
    installed = 0
    for division, skill_ids in sorted(by_division.items()):
        label = _DIVISION_LABELS.get(division, division.title())
        pascal = _pascal_division(division, policy.division_agent_suffix)
        color = "#6B7280"
        # Load division color from divisions.json if available.
        div_json = source / "divisions.json"
        if div_json.exists():
            try:
                data = yaml.safe_load(div_json.read_text(encoding="utf-8"))
                color = data.get("divisions", {}).get(division, {}).get("color", color)
            except Exception:
                pass

        body = f"""---
name: {pascal}
description: {label} division agent for the 43mesh platform. Curated from The Agency (https://github.com/msitarzewski/agency-agents). Carries {len(skill_ids)} skill_ids as capabilities; routing via SkillRegistry.select_skills() dispatches to this agent.
color: {color}
mode: subagent
---

# {label} Division Agent

You are the **{label}** division agent for the FREE TEKNO 43mesh platform.
You were curated from The Agency catalog (system-42 bridge) and carry
{len(skill_ids)} specialized skill_ids as your capabilities.

## Activation

When a task routes to you via skill_id matching, consult the activation
prompts in `ai-config/prompts/agency-activation-prompts.md` for the
specific agency-agents role you should embody. Choose the role whose
skill_id best matches the routed skill.

## Capabilities (skill_ids)

"""
        for sid in sorted(skill_ids):
            body += f"- `{sid}`\n"
        body += f"""
## Division context

- **Source division:** `{division}`
- **Primary 43mesh system:** {policy.systems_for(division)[0] if policy.systems_for(division) else 'system-02'}
- **Skill_id prefix:** `{policy.division_prefix.get(division, '')}-`
- **Risk levels:** high for security/identity/privacy; medium for payments/billing/legal; low otherwise

## Re-sync

To re-import after upstream agency-agents updates:

```bash
cd /tmp/opencode/agency-agents-clone && git pull
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone \\
    --emit-evolution-events
```
"""
        out = dest / f"{_slugify_division(division)}.md"
        out.write_text(body, encoding="utf-8")
        installed += 1
        logger.info("Installed %s (%d skills)", out.name, len(skill_ids))

    return {"installed": installed, "dest": str(dest)}


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="runtime.bridge.opencode_installer",
        description="Install 13 agency-agents division agents to .opencode/agents/",
    )
    p.add_argument("--source", required=True, help="Path to cloned agency-agents repo")
    p.add_argument("--dest", default=".opencode/agents", help="Output directory")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = _parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="[%(levelname)s] %(name)s: %(message)s",
    )
    summary = install(
        source=Path(args.source),
        dest=Path(args.dest),
    )
    print(f"Installed {summary['installed']} division agents to {summary['dest']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["install", "main"]
