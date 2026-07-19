---
trigger: always_on
description: Agent orchestration rules for the 31-system mesh — 6 parallel agents mandatory every prompt
---

# Agent Orchestration

## Available Agents

The 31-system mesh auto-discovers agents from `runtime/agents/{core,specialists,subagents}/`.

| Agent | Purpose | When to Use |
|-------|---------|-------------|
| ALIEN | Principal full-stack engineering | Cross-cutting changes |
| Explore | Fast read-only codebase discovery | Codebase questions |
| EngineeringAgent | Architecture, SSR/ISR, DB, testing | Backend work |
| DesignAgent | Glassmorphism, UI, theme, animations | UI work |
| MedicalAgent | YMYL, compliance, patient content | Medical content |
| SecurityAgent | Auth, PII, threat modelling | Security work |
| PerformanceAgent | LCP, INP, bundle, caching | Performance work |
| I18nAgent | next-intl, locales (pl, en, de) | Translation work |
| UIFigmaAgent | Figma sync, token normalization | Design sync |
| AntigravityOrchestrator | Multi-step, visual validation | Complex tasks |
| PlannerAgent | Implementation planning | Feature planning |
| ResearcherAgent | Deep codebase research | Investigation |
| ReviewerAgent | Code review, security audit | Quality gates |
| MemoryAgent | Persistent context | Session memory |
| MonitorAgent | Performance monitoring | Observability |

## Immediate Agent Usage

No user prompt needed:
1. Complex feature requests → Use PlannerAgent
2. Code just written/modified → Use ReviewerAgent
3. Bug fix or new feature → Use TDD workflow
4. Architectural decision → Use EngineeringAgent

## 6 Parallel Agents — ALWAYS-ON (MANDATORY EVERY PROMPT)

**Every prompt MUST engage 6 parallel agents.** This is not conditional — it is
a mandatory always-on rule that applies to every user request, trivial or
complex.

1. **Always assign at least 6 sub-agents per prompt** — even for simple tasks,
   assign 6 agents to cover different perspectives.
2. **Run agents in parallel** — batch independent tool calls and agent
   delegations simultaneously. Never serialize agent calls that can run
   concurrently.
3. **Max 6 concurrent agents** — do not exceed 6 simultaneous agent
   delegations. If more than 4 are needed, queue them in waves of 6.
4. **No single-agent turns** — every prompt must show at least 6 agents
   assigned in the task summary. If fewer than 6 agents are relevant, assign
   the remaining slots to ReviewerAgent, SecurityAgent, PerformanceAgent, and
   DesignAgent as default multi-perspective reviewers.

**Default 6-agent assignment when domain-specific agents are not obvious:**

| Slot | Default Agent | Role |
|------|---------------|------|
| 1 | ALIEN or EngineeringAgent | Primary task execution |
| 2 | SecurityAgent | Security and compliance review |
| 3 | PerformanceAgent | Performance and CWV review |
| 4 | DesignAgent | UI/design and glassmorphism review |
| 5 | MedicalAgent | YMYL/medical compliance review |
| 6 | I18nAgent | i18n and locale parity review |
| 7 | ReviewerAgent | Code quality and consistency review |
| 8 | ContentWriter or PlannerAgent | Content quality or planning review |

Enforced by `.AMCrules` `DELEGATION_MANDATE.max_concurrent: 8` and
`routing: always_on_semantic`.

## Multi-Perspective Analysis

For complex problems, use split role sub-agents:
- Factual reviewer
- Senior engineer
- Security expert
- Consistency reviewer
- Redundancy checker

## Notes

- The mesh is always-on via `.windsurfrules` and `.github/copilot-instructions.md`
- Use `/use-alien` for explicit mesh engagement verification
- Skills live in `skills/skills.json`; sub-agents registered in `ALIEN.py`
