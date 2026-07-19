---
trigger: model_decision
description: Hooks system configuration for the ALIEN 31 Mesh
---

# Hooks System

## Hook Types

- **PreToolUse**: Before tool execution (validation, parameter modification)
- **PostToolUse**: After tool execution (auto-format, checks)
- **PreCompact**: Before context compaction (save state)
- **SessionStart**: New session (load context, detect environment)
- **SessionEnd**: Session end (persist state, evaluate patterns)
- **Stop**: When response ends (final verification)

## Recommended Hooks for ALIEN

### PreToolUse
- **tmux reminder**: Suggest tmux for long-running commands (npm, build, test)
- **git push review**: Review changes before push
- **doc blocker**: Block creation of unnecessary .md/.txt files (except README, AGENTS, etc.)

### PostToolUse
- **Prettier**: Auto-format JS/TS files after edit
- **TypeScript check**: Run tsc after editing .ts/.tsx files
- **console.log warning**: Warn about console.log in edited files

### Stop
- **console.log audit**: Check all modified files for console.log before session ends

### SessionStart
- **Load context**: Detect package manager, load previous session state

### SessionEnd
- **Persist state**: Save session state for continuity
- **Evaluate patterns**: Extract reusable patterns (continuous learning)

## TodoWrite Best Practices

Use todo list to:
- Track progress on multi-step tasks
- Verify understanding of instructions
- Enable real-time steering
- Show granular implementation steps

Todo list reveals:
- Out of order steps
- Missing items
- Extra unnecessary items
- Wrong granularity
- Misinterpreted requirements

## Notes

- Configure hooks in `hooks/hooks.json` at workspace root
- Use `allowedTools` in settings for auto-accept configuration
- Never use dangerously-skip-permissions flag
