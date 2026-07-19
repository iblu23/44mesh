import { ApprovalGate, type PendingWrite } from './ApprovalGate';
import { SkillIndex, type SkillIndexEntry } from '../core/SkillIndex';

// ── Types ─────────────────────────────────────────────────────────────

export interface CuratorConfig {
  enabled: boolean;
  interval_hours: number;
  min_idle_hours: number;
  stale_after_days: number;
  archive_after_days: number;
  write_approval: boolean;
  model?: string;
}

export interface CuratorSuggestion {
  type:
    | 'skill_create'
    | 'skill_patch'
    | 'skill_delete'
    | 'memory_add'
    | 'memory_consolidate';
  target: string;
  reason: string;
  content: string;
  confidence: number;
}

export interface TurnRecord {
  timestamp: string;
  toolCalls: number;
  errors: string[];
  corrections: string[];
  userFeedback?: string;
  completedSuccessfully: boolean;
  summary: string;
  workflowsDiscovered?: string[];
  contextSummary?: string;
}

export const DEFAULT_CURATOR_CONFIG: CuratorConfig = {
  enabled: true,
  interval_hours: 4,
  min_idle_hours: 1,
  stale_after_days: 30,
  archive_after_days: 90,
  write_approval: true,
  model: 'auxiliary-curator',
};

const COMPLEX_TASK_THRESHOLD = 5; // tool calls
const CONFIDENCE_HIGH = 0.85;
const CONFIDENCE_MEDIUM = 0.65;
const CONFIDENCE_LOW = 0.4;

// ── CuratorEngine ─────────────────────────────────────────────────────

export class CuratorEngine {
  private config: CuratorConfig;
  private approvalGate: ApprovalGate;
  private skillIndex: SkillIndex;
  private lastRunAt: number = 0;

  constructor(
    config: Partial<CuratorConfig> = {},
    approvalGate?: ApprovalGate,
    skillIndex?: SkillIndex,
  ) {
    this.config = { ...DEFAULT_CURATOR_CONFIG, ...config };
    this.approvalGate =
      approvalGate ?? new ApprovalGate();
    this.skillIndex = skillIndex ?? new SkillIndex();
  }

  // ── Public API ──────────────────────────────────────────────────────

  /**
   * Review a completed turn history and suggest skill or memory updates.
   * Only runs if the curator is enabled and enough idle time has passed.
   */
  async reviewTurn(
    turnHistory: TurnRecord[],
  ): Promise<CuratorSuggestion[]> {
    if (!this.config.enabled) return [];
    if (!this.isIdleTimeSufficient()) return [];

    const suggestions: CuratorSuggestion[] = [];

    for (const turn of turnHistory) {
      if (!this.isComplexTurn(turn)) continue;

      const turnSuggestions = await this.analyzeTurn(turn);
      suggestions.push(...turnSuggestions);
    }

    // Deduplicate suggestions
    const deduplicated = this.deduplicateSuggestions(suggestions);

    // Gate behind write_approval if configured
    if (this.config.write_approval) {
      await this.stageForApproval(deduplicated);
    }

    this.lastRunAt = Date.now();
    return deduplicated;
  }

  /**
   * Compact review using pre-digested context summary instead of full
   * turn history. Suitable for auxiliary/cheaper model invocation.
   */
  async reviewTurnDigest(
    turnHistory: TurnRecord[],
    contextSummary: string,
  ): Promise<CuratorSuggestion[]> {
    // Quick check: evaluate the digest without full history parsing
    const digestLower = contextSummary.toLowerCase();
    const suggestions: CuratorSuggestion[] = [];

    for (const turn of turnHistory) {
      if (!this.isComplexTurn(turn)) continue;

      // Extract signal words from digest
      const hasCorrection =
        digestLower.includes('corrected') ||
        digestLower.includes('feedback') ||
        turn.corrections.length > 0;
      const hasError =
        digestLower.includes('error') ||
        digestLower.includes('failure') ||
        turn.errors.length > 0;
      const hasWorkflow =
        digestLower.includes('workflow') ||
        digestLower.includes('pattern') ||
        (turn.workflowsDiscovered?.length ?? 0) > 0;

      if (hasCorrection && turn.completedSuccessfully) {
        suggestions.push({
          type: 'skill_patch',
          target: this.inferTargetSkillName(turn),
          reason: `User correction applied successfully in: ${turn.summary}`,
          content: this.extractCorrectionWorkflow(turn),
          confidence: CONFIDENCE_MEDIUM,
        });
      }

      if (hasWorkflow && turn.completedSuccessfully) {
        const workflows = turn.workflowsDiscovered ?? [];
        for (const wf of workflows) {
          suggestions.push({
            type: 'skill_create',
            target: this.sanitizeSkillName(wf),
            reason: `Discovered reusable workflow from digest: ${turn.summary}`,
            content: this.buildSkillTemplate(wf, contextSummary),
            confidence: CONFIDENCE_MEDIUM,
          });
        }
      }

      if (hasError && !turn.completedSuccessfully) {
        suggestions.push({
          type: 'skill_patch',
          target: this.inferTargetSkillName(turn),
          reason: `Errors encountered — consider adding guardrails: ${turn.summary}`,
          content: `## Guardrails\n\n- ${turn.errors.join('\n- ')}`,
          confidence: CONFIDENCE_LOW,
        });
      }
    }

    return this.deduplicateSuggestions(suggestions);
  }

  /**
   * Scan existing skills for consolidation opportunities.
   */
  async detectConsolidationOpportunities(
    existingSkills: SkillIndexEntry[],
  ): Promise<CuratorSuggestion[]> {
    const suggestions: CuratorSuggestion[] = [];
    const byCategory = new Map<string, SkillIndexEntry[]>();

    for (const skill of existingSkills) {
      const cat = skill.category;
      if (!byCategory.has(cat)) byCategory.set(cat, []);
      byCategory.get(cat)!.push(skill);
    }

    for (const [, skills] of byCategory) {
      if (skills.length < 2) continue;

      // Check for overlapping descriptions / tags
      for (let i = 0; i < skills.length; i++) {
        for (let j = i + 1; j < skills.length; j++) {
          const overlap = this.calculateOverlap(skills[i], skills[j]);
          if (overlap > 0.6) {
            suggestions.push({
              type: 'memory_consolidate',
              target: `${skills[i].name} ↔ ${skills[j].name}`,
              reason: `High overlap (${Math.round(overlap * 100)}%) between '${skills[i].name}' and '${skills[j].name}'`,
              content: 'Consider merging descriptions or splitting concerns more clearly.\n' +
                `- ${skills[i].name}: ${skills[i].description}\n` +
                `- ${skills[j].name}: ${skills[j].description}`,
              confidence: CONFIDENCE_LOW,
            });
          }
        }
      }
    }

    return suggestions;
  }

  // ── Turn Analysis ───────────────────────────────────────────────────

  private isComplexTurn(turn: TurnRecord): boolean {
    return (
      turn.toolCalls >= COMPLEX_TASK_THRESHOLD &&
      turn.completedSuccessfully
    );
  }

  private async analyzeTurn(
    turn: TurnRecord,
  ): Promise<CuratorSuggestion[]> {
    const suggestions: CuratorSuggestion[] = [];

    // 1. Successful complex task — suggest skill creation/patch
    if (turn.completedSuccessfully && turn.toolCalls >= COMPLEX_TASK_THRESHOLD) {
      if (turn.workflowsDiscovered && turn.workflowsDiscovered.length > 0) {
        for (const wf of turn.workflowsDiscovered) {
          suggestions.push({
            type: 'skill_create',
            target: this.sanitizeSkillName(wf),
            reason: `Complex task completed successfully: ${turn.summary}`,
            content: this.buildSkillTemplate(wf, turn.summary),
            confidence: CONFIDENCE_HIGH,
          });
        }
      } else {
        // Check if existing skill could be patched
        const existing = await this.findRelevantExistingSkill(turn);
        if (existing) {
          suggestions.push({
            type: 'skill_patch',
            target: existing.name,
            reason: `Complex task revealed workflow worth documenting in "${existing.name}": ${turn.summary}`,
            content: this.buildPatchContent(turn),
            confidence: CONFIDENCE_MEDIUM,
          });
        }
      }
    }

    // 2. User corrections — suggest patches
    if (turn.corrections.length > 0 && turn.completedSuccessfully) {
      const existing = await this.findRelevantExistingSkill(turn);
      if (existing) {
        suggestions.push({
          type: 'skill_patch',
          target: existing.name,
          reason: `User correction applied to "${existing.name}": ${turn.corrections.join('; ')}`,
          content: this.buildPatchFromCorrection(turn),
          confidence: CONFIDENCE_HIGH,
        });
      }
    }

    // 3. Errors encountered but resolved — guardrail suggestions
    if (turn.errors.length > 0 && turn.completedSuccessfully) {
      const existing = await this.findRelevantExistingSkill(turn);
      if (existing) {
        suggestions.push({
          type: 'skill_patch',
          target: existing.name,
          reason: `Recoverable errors encountered — consider adding guardrails to "${existing.name}"`,
          content: `## Guardrails\n\n- ${turn.errors.join('\n- ')}`,
          confidence: CONFIDENCE_MEDIUM,
        });
      }
    }

    return suggestions;
  }

  // ── Helper Methods ──────────────────────────────────────────────────

  private async findRelevantExistingSkill(
    turn: TurnRecord,
  ): Promise<SkillIndexEntry | null> {
    try {
      const skills = await this.skillIndex.listAll();
      if (skills.length === 0) return null;

      const lowerSummary = turn.summary.toLowerCase();
      let bestMatch: SkillIndexEntry | null = null;
      let bestScore = 0;

      for (const skill of skills) {
        let score = 0;
        const desc = skill.description.toLowerCase();
        const name = skill.name.toLowerCase().replace(/-/g, ' ');

        // Check for keyword overlap
        const summaryWords = new Set(lowerSummary.split(/\s+/));
        for (const word of summaryWords) {
          if (word.length < 3) continue;
          if (desc.includes(word)) score += 2;
          if (name.includes(word)) score += 3;
        }

        // Boost exact matches
        if (lowerSummary.includes(name)) score += 5;
        if (lowerSummary.includes(skill.name.replace(/-/g, ''))) score += 3;

        if (score > bestScore) {
          bestScore = score;
          bestMatch = skill;
        }
      }

      return bestScore >= 3 ? bestMatch : null;
    } catch {
      return null;
    }
  }

  private inferTargetSkillName(turn: TurnRecord): string {
    // Extract a skill-like name from the task
    const summary = turn.summary;
    const words = summary.toLowerCase().split(/\s+/);
    const keyWords = words
      .filter((w) => w.length >= 3 && !['the', 'and', 'for', 'with', 'that'].includes(w))
      .slice(0, 3);
    return keyWords.join('-').replace(/[^a-z0-9-]/g, '');
  }

  private sanitizeSkillName(name: string): string {
    return name
      .toLowerCase()
      .trim()
      .replace(/\s+/g, '-')
      .replace(/[^a-z0-9-]/g, '')
      .replace(/^-+|-+$/g, '')
      .slice(0, 48);
  }

  private buildSkillTemplate(
    workflowName: string,
    summary: string,
  ): string {
    const safeName = this.sanitizeSkillName(workflowName);
    return `---
name: ${safeName}
description: ${summary.length > 60 ? summary.slice(0, 57) + '...' : summary}
version: 1.0.0
metadata:
  hermes:
    tags: [generated]
    category: custom
---

# ${workflowName}

## Description

${summary}

## Workflow

1. Discover — understand the context
2. Plan — define the minimal safe change
3. Implement — execute in dependency order
4. Validate — typecheck, lint, build
5. Polish — UX, brand, accessibility

## Guardrails

- Verify preconditions before starting
- Validate output meets requirements
- Document any discovered edge cases
`;
  }

  private buildPatchContent(turn: TurnRecord): string {
    const workflowSteps = turn.workflowsDiscovered
      ? turn.workflowsDiscovered.map((wf, i) => `${i + 1}. ${wf}`).join('\n')
      : '';

    return `## Discovered Workflow\n\n${workflowSteps || turn.summary}`;
  }

  private buildPatchFromCorrection(turn: TurnRecord): string {
    return `## Corrected Approach\n\n${
      turn.corrections.map((c, i) => `${i + 1}. ${c}`).join('\n')
    }`;
  }

  private extractCorrectionWorkflow(turn: TurnRecord): string {
    return (
      turn.workflowsDiscovered?.join('\n') ??
      turn.corrections.join('\n')
    );
  }

  private calculateOverlap(a: SkillIndexEntry, b: SkillIndexEntry): number {
    const aWords = new Set(this.tokenize(a.description));
    const bWords = new Set(this.tokenize(b.description));
    const aTags = new Set(a.tags);
    const bTags = new Set(b.tags);

    const descIntersection = [...aWords].filter((w) => bWords.has(w)).length;
    const descUnion = new Set([...aWords, ...bWords]).size;
    const tagIntersection = [...aTags].filter((t) => bTags.has(t)).length;
    const tagUnion = new Set([...aTags, ...bTags]).size;

    const descOverlap = descUnion > 0 ? descIntersection / descUnion : 0;
    const tagOverlap = tagUnion > 0 ? tagIntersection / tagUnion : 0;

    // Weighted: 60% description overlap, 40% tag overlap
    return descOverlap * 0.6 + tagOverlap * 0.4;
  }

  private tokenize(text: string): string[] {
    return text
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, '')
      .split(/\s+/)
      .filter((w) => w.length > 2);
  }

  private deduplicateSuggestions(
    suggestions: CuratorSuggestion[],
  ): CuratorSuggestion[] {
    const seen = new Set<string>();
    return suggestions.filter((s) => {
      const key = `${s.type}:${s.target}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }

  private async stageForApproval(
    suggestions: CuratorSuggestion[],
  ): Promise<void> {
    for (const suggestion of suggestions) {
      const pendingWrite: Omit<PendingWrite, 'id'> = {
        type: suggestion.type.startsWith('skill')
          ? 'skill'
          : 'memory',
        action: suggestion.type.replace('skill_', ''),
        target: suggestion.target,
        content: suggestion.content,
        gist: suggestion.reason,
        timestamp: new Date().toISOString(),
        origin: 'background',
      };

      await this.approvalGate.stage(pendingWrite);
    }
  }

  private isIdleTimeSufficient(): boolean {
    if (this.lastRunAt === 0) return true;
    const elapsedHours =
      (Date.now() - this.lastRunAt) / (1000 * 60 * 60);
    return elapsedHours >= this.config.min_idle_hours;
  }

  // ── Configuration Management ────────────────────────────────────────

  getConfig(): CuratorConfig {
    return { ...this.config };
  }

  updateConfig(partial: Partial<CuratorConfig>): void {
    this.config = { ...this.config, ...partial };
  }
}
