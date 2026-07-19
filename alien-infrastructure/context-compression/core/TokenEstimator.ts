// ─── Token Estimator ────────────────────────────────────────────────────
// Rough tokenisation for planning purposes.  Uses the ~4-char-per-token
// heuristic common across the LLM ecosystem.  Not a substitute for
// tiktoken / tokenisers, but fast and dependency-free.

import type { ConversationTurn } from '../contracts/interfaces';

export class TokenEstimator {
  /**
   * Estimate the number of tokens a single text string consumes.
   *
   * Heuristic: 1 token ≈ 4 characters for English text.
   * For mixed content (code + prose) this is a reasonable lower bound;
   * actual token counts may be 10–20 % higher depending on the model.
   */
  static estimateTokens(text: string): number {
    if (!text) {
      return 0;
    }
    return Math.ceil(text.length / 4);
  }

  /**
   * Estimate the total tokens across an array of conversation turns.
   * Respects pre-computed `tokenCount` on each turn when available,
   * otherwise falls back to `estimateTokens`.
   */
  static estimateConversationTokens(turns: ConversationTurn[]): number {
    return turns.reduce((sum, turn) => {
      const turnTokens =
        turn.tokenCount ?? this.estimateTokens(turn.content);
      const toolTokens = turn.toolCalls
        ? this.estimateToolTokens(turn.toolCalls)
        : 0;
      return sum + turnTokens + toolTokens;
    }, 0);
  }

  /**
   * Estimate tokens consumed by structured tool-call JSON.
   */
  static estimateToolTokens(toolCalls: unknown[]): number {
    return toolCalls.reduce((sum, tc) => {
      return sum + this.estimateTokens(JSON.stringify(tc));
    }, 0);
  }

  /**
   * Return a human-readable token-usage string, e.g.
   * `"12,340 / 200,000  (6.2 %)"`
   */
  static formatTokenUsage(current: number, limit: number): string {
    const pct = limit > 0 ? ((current / limit) * 100).toFixed(1) : '0.0';
    return `${current.toLocaleString()}/${limit.toLocaleString()} (${pct}%)`;
  }
}
