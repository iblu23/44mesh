# LLM-Enhanced Routing Guide (Phase 6 / P6)

**Status:** ✅ Implemented 2026-07-28 | **Mesh:** 44-system | **Default:** deterministic (zero-config)

---

## Overview

The ALIEN 44-mesh probe routes tasks to skills deterministically by default —
no external LLM API key is required. **Phase 6 (P6)** adds an opt-in
**LLM-enhanced re-ranking** layer: after the deterministic semantic router
selects the top-N candidate skills, an optional `MultiProviderLLM` call
re-ranks them for the task.

The final score blends deterministic and LLM signals:

```
final_score = 0.4 * deterministic_score + 0.6 * llm_score
```

The probe then re-sorts and truncates to the original candidate count. On any
failure (no env key, LLM error, unparseable JSON, unsupported provider) the
probe **gracefully falls back** to the pure deterministic ranking and reports
this in the `llm_enhanced_routing` output field.

---

## Usage

### Zero-config (deterministic, default)

```bash
python3 44mesh/ALIEN.py . --task "<task>"
```

Output includes:
```json
"llm_enhanced_routing": {
  "enabled": false,
  "model_spec": null,
  "reranked": false
}
```

### Opt-in (LLM-enhanced)

```bash
# Provider only (uses default model name "gpt-4o")
python3 44mesh/ALIEN.py . --task "<task>" --model "copilot"

# Provider + explicit model name
python3 44mesh/ALIEN.py . --task "<task>" --model "cursor/claude-3.5-sonnet"
```

The `--model` flag may appear before or after `--task`:
```bash
python3 44mesh/ALIEN.py . --model "windsurf" --task "<task>"
```

Output on success:
```json
"llm_enhanced_routing": {
  "enabled": true,
  "model_spec": "copilot",
  "provider": "copilot",
  "model_name": "gpt-4o",
  "reranked": true,
  "candidate_count": 12,
  "llm_scored_count": 12,
  "original_top_5": [{"id": "...", "score": 0.375}, ...],
  "reranked_top_5": [{"id": "...", "score": 0.62}, ...],
  "active_provider": "copilot"
}
```

Output on graceful fallback (no env key / LLM failure):
```json
"llm_enhanced_routing": {
  "enabled": true,
  "model_spec": "copilot",
  "provider": "copilot",
  "model_name": "gpt-4o",
  "reranked": false,
  "candidate_count": 12,
  "reason": "LLM invoke failed (falling back to deterministic): All LLM providers exhausted. Last error: None"
}
```

---

## Supported providers

| Provider | Env var(s) | Notes |
|----------|-----------|------|
| `copilot` | `GITHUB_TOKEN` or `COPILOT_API_KEY` | GitHub Copilot Chat API |
| `junie` | `JUNIE_API_KEY` | JetBrains Junie / AI Assistant API |
| `windsurf` | `WINDSURF_API_KEY` or `CODEIUM_API_KEY` | Windsurf / Codeium API |
| `kilocode` | `KILOCODE_API_KEY` | Kilocode orchestrator endpoint |
| `cursor` | `CURSOR_API_KEY` | Cursor AI API |

No OpenAI API key is used. Providers are tried in priority order by
`MultiProviderLLM`; when `--model` specifies a single provider, only that
provider is attempted.

---

## How the re-rank works

1. **Deterministic pass** — `SkillRegistry.select_skills(task, top_k=12)`
   produces the candidate list using 256D hash embeddings + keyword +
   description scoring (`semantic * 0.15 + description * 0.35 + keyword *
   0.50` for the stable embedder).
2. **LLM re-rank prompt** — for each candidate, the helper builds a line with
   `id`, `name`, `description` (truncated to 160 chars), and the
   `det_score`. The LLM is asked to return a JSON array of `{id, score}`
   pairs (0.0–1.0), most relevant first.
3. **Blend** — for each candidate: `final = 0.4 * det_score + 0.6 *
   llm_score`. Skills the LLM omitted keep their deterministic score.
4. **Re-sort + truncate** — sort by `final` descending, truncate to the
   original candidate count.
5. **Downstream** — the re-ranked list feeds `assign_sub_agents`,
   `subsystem_2_skills`, `mesh_capacity.skills_matched_this_task`, and
   `session_continuity`, so agent assignment reflects the LLM-enhanced
   ordering.

---

## Graceful fallback matrix

| Condition | `enabled` | `reranked` | `reason` |
|-----------|-----------|-----------|----------|
| No `--model` flag (default) | `false` | `false` | — |
| `--model "openai/..."` (unsupported provider) | `true` | `false` | `unsupported provider 'openai' — supported: [...]` |
| `--model "copilot"` but no `GITHUB_TOKEN`/`COPILOT_API_KEY` | `true` | `false` | `LLM invoke failed (falling back to deterministic): All LLM providers exhausted` |
| `--model "copilot"` but LLM returns non-JSON | `true` | `false` | `LLM response not valid JSON (falling back): ...` |
| `--model "copilot"` but LLM returns empty/no `{id, score}` pairs | `true` | `false` | `LLM response contained no usable {id, score} pairs` |
| `--model "copilot"` and LLM succeeds | `true` | `true` | — (see `original_top_5` vs `reranked_top_5`) |

In every fallback case the probe still returns a valid 44-system handshake
with the pure deterministic ranking — the `--model` opt-in never degrades
mesh integrity.

---

## Caching

The probe cache key (`_probe_cache_key`) includes `model_spec`, so
deterministic and LLM-enhanced results are cached separately:

```
sha256(user_prompt | workspace_path | model_spec)
```

Cache TTL: 60s in `/tmp/alien_probe_cache/`. Disable with
`ALIEN_PROBE_CACHE_TTL=0` (use this when testing re-rank behavior).

---

## Implementation references

| Component | Location |
|-----------|----------|
| CLI parsing (`--model`) | `ALIEN.py` `_parse_cli_args` |
| Re-rank helper | `ALIEN.py` `_llm_rerank_skills` |
| Probe entry point | `ALIEN.py` `run_cursor_mesh_probe` (`model_spec` param) |
| Multi-provider LLM | `ALIEN.py` `MultiProviderLLM` (provider adapters) |
| Output field | `llm_enhanced_routing` in probe JSON (full + compact) |
| Cache key | `ALIEN.py` `_probe_cache_key` (includes `model_spec`) |

---

## Design principles

1. **Zero-config default stays deterministic** — the probe never requires an
   external API key. This preserves the `<1s cold / <0.2s warm` performance
   and CI portability.
2. **Opt-in is explicit** — `--model` must be passed; env vars alone do not
   trigger LLM re-ranking (env vars only enable the provider adapter).
3. **Failure is invisible to mesh integrity** — every fallback path returns a
   valid 44-system handshake with the deterministic ranking. The
   `llm_enhanced_routing.reason` field explains what happened.
4. **No vendor lock-in** — 5 providers supported via env vars; the re-rank
   prompt is provider-agnostic JSON-in/JSON-out.
5. **Reproducible** — `temperature=0` for the re-rank call; cache includes
   `model_spec` so the same task+provider yields the same result within TTL.
