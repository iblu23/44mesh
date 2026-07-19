// ─── Context Compressor ─────────────────────────────────────────────────
// Hermes Agent–inspired mid-conversation compression.
//
// When token usage exceeds the configured threshold, the compressor
// collapses the "middle" of the conversation (everything not covered by
// preserveFirstTurns / preserveLastTurns) into compact summarisation
// turns.  Boundaries are always kept verbatim so the model does not lose
// critical setup instructions or the most recent user input.
//
// If an auxiliary summary model is available it is used for abstractive
// summarisation; otherwise an extractive heuristic removes verbose
// explanatory text while preserving questions, intents, and tool results.

import type {
  CompressionConfig,
  CompressionResult,
  ConversationTurn,
} from '../contracts/interfaces';
import { TokenEstimator } from './TokenEstimator';

// ── Helpers ──────────────────────────────────────────────────────────────

/** Maximum chunk size (in raw chars) when grouping turns. */
const CHUNK_CHAR_LIMIT = 4000; // ≈1000 tokens per chunk

function formatTurnRange(first: number, last: number): string {
  return first === last ? `${first}` : `${first}–${last}`;
}

// ── Compressor ───────────────────────────────────────────────────────────

export class ContextCompressor {
  private readonly config: CompressionConfig;

  constructor(config: CompressionConfig) {
    this.config = config;
  }

  // ── Public API ───────────────────────────────────────────────────────

  /**
   * Decide whether compression SHOULD run based on:
   *  1. The feature is enabled.
   *  2. Current token usage exceeds `compressionThreshold`.
   *  3. Enough turns have passed since the last compression event (caller
   *     supplies `turnsSinceLastCompression`).
   */
  async shouldCompress(
    turns: ConversationTurn[],
    currentTokens: number,
    turnsSinceLastCompression: number = Infinity,
  ): Promise<boolean> {
    if (!this.config.enabled) {
      return false;
    }
    if (turns.length <= this.config.preserveFirstTurns + this.config.preserveLastTurns) {
      return false;
    }
    const ratio = currentTokens / this.config.maxContextTokens;
    if (ratio < this.config.compressionThreshold) {
      return false;
    }
    if (turnsSinceLastCompression < this.config.compressionInterval) {
      return false;
    }
    return true;
  }

  /**
   * Execute compression on `turns` belonging to `sessionId`.
   *
   * Steps:
   *  1. Identify the range of turns eligible for compression (everything
   *     outside the preserved boundary windows).
   *  2. Group the eligible turns into chunks of ≈1000 tokens.
   *  3. Summarise each chunk (abstractive via auxiliary model when
   *     configured, otherwise extractive).
   *  4. Rebuild the conversation: [preserved first] + [summary turns] +
   *     [preserved last].
   *  5. Compute token savings and return a `CompressionResult`.
   */
  async compress(
    turns: ConversationTurn[],
    sessionId: string,
  ): Promise<CompressionResult> {
    const originalTokens = TokenEstimator.estimateConversationTokens(turns);

    const preservedFirst = turns.slice(0, this.config.preserveFirstTurns);
    const preservedLast = turns.slice(-this.config.preserveLastTurns);
    const compressible = turns.slice(
      this.config.preserveFirstTurns,
      turns.length - this.config.preserveLastTurns,
    );

    const chunks = this.groupTurnsForSummary(compressible);
    const summaries: Array<{ turnRange: string; summary: string }> = [];

    for (const chunk of chunks) {
      const firstIdx = chunk[0]?.index ?? 0;
      const lastIdx = chunk[chunk.length - 1]?.index ?? 0;
      const summary = await this.summarizeChunk(
        chunk,
        this.config.summaryModel,
      );
      summaries.push({
        turnRange: formatTurnRange(firstIdx, lastIdx),
        summary,
      });
    }

    const compressedTurns = this.buildCompressedConversation(
      preservedFirst,
      summaries,
      preservedLast,
    );
    const compressedTokens =
      TokenEstimator.estimateConversationTokens(compressedTurns);

    const compressionRatio =
      originalTokens > 0
        ? Number((compressedTokens / originalTokens).toFixed(4))
        : 1;

    return {
      sessionId,
      originalTurns: turns.length,
      compressedTurns: compressedTurns.length,
      originalTokens,
      compressedTokens,
      compressionRatio,
      summaries,
    };
  }

  /**
   * Return the ratio of compressed-to-original tokens.
   * Lower is better; 0.3 means a 70 % reduction.
   */
  getCompressionRatio(
    _turns: ConversationTurn[],
    result: CompressionResult,
  ): number {
    return result.compressionRatio;
  }

  // ── Private helpers ──────────────────────────────────────────────────

  /**
   * Partition **compressible** turns into groups of ~1000 tokens each.
   * Consecutive turns from the same role are kept together when possible.
   */
  private groupTurnsForSummary(turns: ConversationTurn[]): ConversationTurn[][] {
    const groups: ConversationTurn[][] = [];
    let current: ConversationTurn[] = [];
    let currentChars = 0;

    for (const turn of turns) {
      const turnChars = turn.content.length + 50; // +50 for role/metadata overhead
      if (currentChars + turnChars > CHUNK_CHAR_LIMIT && current.length > 0) {
        groups.push(current);
        current = [];
        currentChars = 0;
      }
      current.push(turn);
      currentChars += turnChars;
    }

    if (current.length > 0) {
      groups.push(current);
    }

    return groups;
  }

  /**
   * Summarise a single chunk of turns.
   *
   * When `model` is set, this would call the auxiliary LLM (e.g. Haiku)
   * for abstractive summarisation.  The actual API call is left to the
   * caller/agent layer — here we fall back to the extractive strategy.
   */
  private async summarizeChunk(
    chunk: ConversationTurn[],
    _model?: string,
  ): Promise<string> {
    // TODO: When a summarization model is configured, delegate to the
    // provider router (system S5) for abstractive summarisation.
    // For now we use the deterministic extractive strategy.
    return this.extractiveSummary(chunk);
  }

  /**
   * Extractive summarisation — deterministic, zero-cost.
   *
   * Rules:
   *  - Keep all tool results that appear to contain non-error content.
   *  - Keep user questions and explicit intents.
   *  - Remove verbose assistant explanations (keep concise statements).
   *  - Concatenate into a compact, lossy-but-useful block.
   */
  private extractiveSummary(chunk: ConversationTurn[]): string {
    const lines: string[] = [];

    for (const turn of chunk) {
      switch (turn.role) {
        case 'user': {
          // Keep user input — it represents the user's intent.
          lines.push(`[USER] ${turn.content}`);
          break;
        }
        case 'tool': {
          // Keep tool results that are not pure errors / empty.
          const trimmed = turn.content.trim();
          if (
            trimmed &&
            !trimmed.startsWith('{') &&
            !trimmed.startsWith('[')
          ) {
            // Free-form tool output → keep
            lines.push(`[TOOL] ${trimmed.slice(0, 500)}`);
          } else if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
            // Structured JSON — keep but abbreviate
            const abbreviated = trimmed.length > 300
              ? trimmed.slice(0, 300) + '…'
              : trimmed;
            lines.push(`[TOOL] ${abbreviated}`);
          }
          break;
        }
        case 'assistant': {
          // Extract the first sentence or a compact version.
          // Remove verbose markdown, code blocks, and long lists.
          const compact = turn.content
            .replace(/```[\s\S]*?```/g, '[code block]')
            .replace(/\n{3,}/g, '\n')
            .trim();
          if (compact.length > 0) {
            const firstLine = compact.split('\n')[0] ?? '';
            if (compact.length > 200) {
              lines.push(`[ASST] ${firstLine.slice(0, 120)}…`);
            } else {
              lines.push(`[ASST] ${compact}`);
            }
          }
          break;
        }
        case 'system': {
          // System messages are typically preserved via the boundary
          // mechanism.  If one slips into the compressible range it
          // is safe to drop.
          break;
        }
      }
    }

    return lines.join('\n') || '[empty segment]';
  }

  /**
   * Reassemble the conversation from preserved boundaries and summaries.
   *
   * Each summary is encoded as a **system**-role turn with special
   * metadata markers so the downstream model understands it is reading
   * compressed history rather than verbatim dialogue.
   */
  private buildCompressedConversation(
    preservedFirst: ConversationTurn[],
    summaries: Array<{ turnRange: string; summary: string }>,
    preservedLast: ConversationTurn[],
  ): ConversationTurn[] {
    const now = new Date().toISOString();
    const summaryTurns: ConversationTurn[] = summaries.map((s, i) => ({
      index: preservedFirst.length + i,
      role: 'system',
      content: [
        `[COMPRESSED SEGMENT ${i + 1}/${summaries.length}]`,
        `Original turns: ${s.turnRange}`,
        `Summary: ${s.summary}`,
        '[/COMPRESSED SEGMENT]',
      ].join('\n'),
      timestamp: now,
    }));

    return [...preservedFirst, ...summaryTurns, ...preservedLast];
  }
}
