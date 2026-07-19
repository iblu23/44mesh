// ─── Prompt Caching Manager ────────────────────────────────────────────
// Anthropic Messages API cache_control injection.
//
// Two levels are supported:
//   1. **Ephemeral** — `{"type": "ephemeral"}` on the system prompt.
//      The cache lives for 5 minutes in Anthropic's infrastructure.
//   2. **Breakpoint** — placed between semantic sections so that
//      everything *before* the breakpoint is cached and reused across
//      turns that share the same prefix.
//
// The configuration drives the strategy:
//   - `turn-interval`: insert a breakpoint every N turns.
//   - `section`: annotated sections (used by agents with explicit
//     section boundaries).
//   - `manual`: caller provides explicit breakpoint markers.

import type {
  CacheBreakpointConfig,
  ConversationTurn,
} from '../contracts/interfaces';

// ── Anthropic cache_control marker helpers ────────────────────────────

/** Cache-control marker for content blocks. */
const EPHEMERAL = { type: 'ephemeral' as const };

/** Breakpoint marker — everything before this point is cached. */
const BREAKPOINT = { type: 'ephemeral' as const }; // same value in API

// ── Manager ──────────────────────────────────────────────────────────────

export class PromptCachingManager {
  constructor(private readonly config: CacheBreakpointConfig) {}

  // ── Public API ─────────────────────────────────────────────────────────

  /**
   * Inject `cache_control` markers into a system prompt.
   *
   * The system prompt is split on the provided `breakpoints` (strings
   * like `=== SECTION ===` or comment markers).  Each section except
   * the last receives an ephemeral cache marker.
   *
   * Returns the system prompt annotated with cache control markers
   * suitable for the Anthropic Messages API `content` array.
   */
  addCacheBreakpoints(
    systemPrompt: string,
    breakpoints: string[],
  ): string {
    if (!this.config.enabled) {
      return systemPrompt;
    }

    let result = systemPrompt;

    for (const bp of breakpoints) {
      // Replace each breakpoint marker with itself + a cache_control hint.
      // The rendering agent (ContextAgent or tool caller) will parse this
      // into the proper Anthropic content-block format.
      const marker = `${bp}\n<!-- cache_control: ephemeral -->`;
      result = result.replace(bp, marker);
    }

    return result;
  }

  /**
   * Build a prompt array (Anthropic-compatible content blocks) from a
   * list of conversation turns.
   *
   * Cache breakpoints are placed according to the strategy:
   *
   * **turn-interval strategy**:
   *   - System prompt (first turn, role=system) → ephemeral cache.
   *   - Every `turnInterval` additional turns → ephemeral cache.
   *   - The last few turns (≤ `turnInterval`) have NO breakpoint so
   *     that new content is always sent fresh.
   *
   * **section strategy**:
   *   - Caller provides named sections via `config.sections`.  When a
   *     turn's content matches a section header the corresponding
   *     breakpoint is honoured.
   *
   * **manual strategy**:
   *   - Caller is responsible for setting breakpoints via
   *     `addCacheBreakpoints`.
   */
  buildCachedPrompt(
    turns: ConversationTurn[],
    config?: CacheBreakpointConfig,
  ): Array<{
    role: string;
    content:
      | string
      | Array<{ type: string; text?: string; cache_control?: unknown }>;
  }> {
    const cfg = config ?? this.config;
    const result: Array<{
      role: string;
      content:
        | string
        | Array<{ type: string; text?: string; cache_control?: unknown }>;
    }> = [];

    const interval = cfg.turnInterval ?? 5;

    for (let i = 0; i < turns.length; i++) {
      const turn = turns[i];
      // Determine if this turn gets a cache_control marker
      const isSystemTurn = turn.role === 'system';
      const isIntervalBreakpoint =
        cfg.breakpointStrategy === 'turn-interval' &&
        i > 0 &&
        i % interval === 0 &&
        i < turns.length - interval;

      const isSectionBreakpoint =
        cfg.breakpointStrategy === 'section' &&
        cfg.sections?.some(
          (s) =>
            turn.content.startsWith(s.name) && s.breakpoint,
        );

      const useCacheControl =
        cfg.enabled &&
        (isSystemTurn || isIntervalBreakpoint || isSectionBreakpoint);

      if (useCacheControl && typeof turn.content === 'string') {
        // System turns use ephemeral cache; breakpoints use BREAKPOINT
        // (both map to { type: 'ephemeral' } in the Anthropic API, but
        // semantically they differ — system is for instruction caching,
        // breakpoints delimit message history segments).
        const marker = isSystemTurn ? EPHEMERAL : BREAKPOINT;
        result.push({
          role: turn.role,
          content: [
            { type: 'text', text: turn.content, cache_control: marker },
          ],
        });
      } else {
        result.push({
          role: turn.role,
          content: turn.content,
        });
      }
    }

    return result;
  }

  /**
   * Estimate the theoretical token savings from prompt caching.
   *
   * Anthropic caches the system prompt + all messages up to the last
   * breakpoint.  Subsequent turns that share the same prefix therefore
   * only pay for the *delta*.
   *
   * @returns Cached tokens (first request) and the per-turn savings
   * (subsequent requests sharing the same prefix).
   */
  calculatePotentialSavings(
    systemPromptTokens: number,
    historyTokens: number,
  ): { cachedTokens: number; savingsPerTurn: number } {
    if (!this.config.enabled) {
      return { cachedTokens: 0, savingsPerTurn: 0 };
    }

    // Conservative: 50 % of history is cached on average.
    const cachedRatio = this.config.breakpointStrategy === 'turn-interval'
      ? 0.6
      : 0.45;

    const cachedTokens = Math.round(
      systemPromptTokens + historyTokens * cachedRatio,
    );

    // Once cached, each subsequent turn that reuses the prefix saves
    // the cached portion (i.e. does not re-send it).
    const savingsPerTurn = cachedTokens;

    return { cachedTokens, savingsPerTurn };
  }
}
