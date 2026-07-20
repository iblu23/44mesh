---
name: obsidian-min
description: >
  Minimal 4-command Obsidian vault operator for fast dev work. A lightweight
  subset of obsidian-second-brain exposing only capture, log, save, task.
  Use when the user wants to quickly capture an idea, log a dev session, save
  a note from conversation, or record a task without loading the full 44-command
  skill. Delegates all vault writes to obsidian-second-brain so the AI-first
  rule is preserved. Triggers on "obsidian min", "quick note to vault",
  "log this session", "save to vault", "vault task".
  Vault path defaults to the project's `Obsidian Vault/` directory; override
  with OBSIDIAN_VAULT_PATH env var or pass an explicit path.
trigger: /obsidian-min
---

# Obsidian Min

> Lightweight 4-command vault operator. A thin shell over `obsidian-second-brain`
> that exposes only the commands a developer needs mid-coding-session:
> capture an idea, log the session, save a note, record a task. Every write
> still goes through the AI-first rule so future-Claude can reason over it.

## When to use obsidian-min vs obsidian-second-brain

| Use obsidian-min when...                          | Use obsidian-second-brain when...                      |
|---------------------------------------------------|--------------------------------------------------------|
| You are mid-coding-session and need fast capture  | You are doing vault hygiene, daily review, synthesis   |
| The user says "quick note", "log this", "save it" | The user says "review vault", "distill", "reconcile"   |
| You only need capture / log / save / task         | You need any of the other 40 commands                  |

Both skills write to the **same vault**. obsidian-min is a subset, not a
separate vault. Running `/obsidian-capture` from either skill produces the
same file with the same AI-first frontmatter.

## Vault resolution

Resolve the vault path in this order:

1. `OBSIDIAN_VAULT_PATH` env var if set.
2. `Obsidian Vault/` in the current working directory (project-local vault).
3. `~/Obsidian Vault` if present.
4. Ask the user once, then persist to `OBSIDIAN_VAULT_PATH` for the session.

If no vault is found, do **not** bootstrap one silently. Point the user at
`obsidian-second-brain/scripts/bootstrap_vault.py` or the `/obsidian-init`
command from the full skill.

## The 4 commands

All four delegate to the matching command in `obsidian-second-brain/commands/`.
Read the full command file from there for the authoritative steps. The
summaries below are a quick reference; the full file is the source of truth.

### /obsidian-capture [idea text]
Quick idea capture to the vault's `Ideas/` folder. Zero friction. Appends to
an existing idea note if related, otherwise creates a new one with the capture
schema (`type: idea`, `status: captured`). Mentions the capture in today's
daily note.

### /obsidian-log
Log the current dev session to `Dev Logs/YYYY-MM-DD - Project Name.md`.
Infers the project from conversation context. Fills: Context, What changed,
Decisions, Next steps. Injects a link into the project note's Recent Activity
and today's daily note Work section.

### /obsidian-save [topic]
Save a note from the current conversation to `Knowledge/` (or the folder
matching the topic). Distills the conversation into a self-contained note
with `## For future Claude` preamble, rich frontmatter, `[[wikilinks]]`,
recency markers, sources verbatim.

### /obsidian-task [task description]
Record a standalone task note in `Tasks/`. Links to the project it belongs
to (inferred from context) and injects into the project's task list and the
Engineering board if present.

## How to execute a command

When the user's request matches one of the 4 commands above:

1. Resolve the vault path per the resolution order above.
2. Read `<vault>/_CLAUDE.md` if it exists - it overrides the defaults here.
3. Read the matching full command file from the obsidian-second-brain skill:
   `obsidian-second-brain/commands/<command-name>.md` (resolve via the
   symlink at `~/.config/opencode/skills/obsidian-second-brain/commands/`
   or `~/.claude/skills/obsidian-second-brain/commands/`).
4. Follow that file's instructions step by step. The AI-first rule
   (`references/ai-first-rules.md`) is non-negotiable for every vault write.
5. After the write, if `graphify-out/graph.json` exists in the project root,
   mention in the saved note's frontmatter that the knowledge graph is
   available for cross-reference (see "Graphify bridge" below).

## Graphify bridge

If the project has a `graphify-out/graph.json` (produced by `/graphify .`),
obsidian-min treats it as a cross-reference layer:

- When saving a `Knowledge/` note about a code module, add a frontmatter
  field `graphify_node: <node-id-or-name>` if a matching node exists in
  `graphify-out/graph.json`. Search the JSON for a node whose `label` or
  `file_path` matches the note's subject.
- When logging a dev session (`/obsidian-log`), add `graphify_communities:
  [<community-ids>]` listing any communities touched by files changed in
  the session (inferred from `git diff --name-only` against the graph).
- Never block a vault write on graphify availability. The bridge is
  best-effort; if `graph.json` is missing or unparseable, skip the
  cross-reference fields and proceed.

This bridge is what connects obsidian-min to graphify. The auto-update hook
(see `scripts/update-knowledge-graph.sh`) keeps `graph.json` current after
every commit, so the cross-reference fields stay accurate without manual
intervention.

## Anti-fabrication

Same as the full skill: search exhaustively before claiming any note, person,
or file is absent. Never invent facts, entities, or dates - mark unknowns as
`TBD`. See `references/ai-first-rules.md` in obsidian-second-brain for the
canonical spec.
