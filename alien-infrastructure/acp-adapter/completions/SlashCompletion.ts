// ── Slash Completion Provider ─────────────────────────────────────────────────
// Provides slash command completions for IDE integration via ACP.
// Supports built-in commands (help, new, reset, etc.) and dynamic skill loading.
// Inspired by Hermes Agent's slash completion system.
// ──────────────────────────────────────────────────────────────────────────────

export interface SlashCompletionItem {
  label: string;
  description: string;
  type: 'builtin' | 'skill' | 'file' | 'path';
  detail?: string;
}

export interface SlashCompletionContext {
  prefix: string;
  skills: string[];
  recentCommands?: string[];
  cursorPosition?: { line: number; column: number };
  filePath?: string;
}

// ── Built-in Commands ─────────────────────────────────────────────────────────

const BUILTIN_COMMANDS: SlashCompletionItem[] = [
  { label: '/help', description: 'Show help information', type: 'builtin' },
  { label: '/new', description: 'Start a fresh conversation', type: 'builtin' },
  { label: '/reset', description: 'Reset the current session', type: 'builtin' },
  { label: '/retry', description: 'Retry the last assistant turn', type: 'builtin' },
  { label: '/undo', description: 'Undo the last assistant turn', type: 'builtin' },
  { label: '/compress', description: 'Compress and summarize the conversation context', type: 'builtin' },
  { label: '/skills', description: 'Browse and load available skills', type: 'builtin' },
  { label: '/models', description: 'Switch or view available AI models', type: 'builtin' },
  { label: '/clear', description: 'Clear the conversation history', type: 'builtin' },
  { label: '/save', description: 'Save the current conversation', type: 'builtin' },
  { label: '/export', description: 'Export the conversation as markdown or JSON', type: 'builtin' },
  { label: '/diff', description: 'Show the diff of recent file changes', type: 'builtin' },
  { label: '/status', description: 'Show current session and system status', type: 'builtin' },
  { label: '/plan', description: 'Create or review an implementation plan', type: 'builtin' },
  { label: '/review', description: 'Request a code review of current changes', type: 'builtin' },
  { label: '/test', description: 'Run tests for the current project', type: 'builtin' },
  { label: '/build', description: 'Build the current project', type: 'builtin' },
  { label: '/deploy', description: 'Trigger a deployment', type: 'builtin' },
  { label: '/logs', description: 'View recent logs and errors', type: 'builtin' },
  { label: '/context', description: 'Show current context information', type: 'builtin' },
  { label: '/memory', description: 'Query or update agent memory', type: 'builtin' },
  { label: '/feedback', description: 'Provide feedback on the last response', type: 'builtin' },
  { label: '/config', description: 'View or edit configuration', type: 'builtin' },
];

// ── Slash Completion Provider ─────────────────────────────────────────────────

export class SlashCompletionProvider {
  private customCommands: Map<string, SlashCompletionItem> = new Map();

  /**
   * Register a custom slash command.
   */
  registerCommand(command: SlashCompletionItem): void {
    if (!command.label.startsWith('/')) {
      command = { ...command, label: `/${command.label}` };
    }
    this.customCommands.set(command.label.toLowerCase(), command);
  }

  /**
   * Unregister a custom slash command.
   */
  unregisterCommand(label: string): boolean {
    const key = label.startsWith('/') ? label.toLowerCase() : `/${label}`.toLowerCase();
    return this.customCommands.delete(key);
  }

  /**
   * Get all available built-in commands.
   */
  getBuiltinCommands(): SlashCompletionItem[] {
    return [...BUILTIN_COMMANDS];
  }

  /**
   * Get all registered custom commands.
   */
  getCustomCommands(): SlashCompletionItem[] {
    return Array.from(this.customCommands.values());
  }

  /**
   * Get completions for a given prefix and context.
   * Returns up to 10 matches, sorted by relevance.
   */
  async getCompletions(context: SlashCompletionContext): Promise<SlashCompletionItem[]> {
    const prefixLower = context.prefix.toLowerCase();
    const results: SlashCompletionItem[] = [];
    const seen = new Set<string>();

    // Helper to deduplicate
    const addIfNew = (item: SlashCompletionItem) => {
      const key = item.label.toLowerCase();
      if (!seen.has(key) && item.label.startsWith(prefixLower)) {
        seen.add(key);
        results.push(item);
      }
    };

    // Check if this is a multi-segment command (e.g., /skill name)
    const isMultiSegment = prefixLower.includes(' ');

    if (!isMultiSegment) {
      // Match built-in commands
      for (const cmd of BUILTIN_COMMANDS) {
        addIfNew(cmd);
      }

      // Match custom commands
      for (const [, cmd] of this.customCommands) {
        addIfNew(cmd);
      }

      // Match skills as commands
      for (const skill of context.skills) {
        const label = `/${skill}`;
        if (label.startsWith(prefixLower)) {
          addIfNew({
            label,
            description: `Load the ${skill} skill`,
            type: 'skill',
            detail: `Activate the ${skill} capability module`,
          });
        }
      }
    } else {
      // Multi-segment — provide contextual completions
      const parts = prefixLower.split(' ');
      const baseCommand = parts[0];

      if (baseCommand === '/skill' || context.skills.some((s) => baseCommand === `/${s}`)) {
        // Suggest skill sub-commands or arguments
        for (const skill of context.skills) {
          const fullLabel = `${baseCommand} ${skill}`;
          if (fullLabel.startsWith(prefixLower) && !seen.has(fullLabel.toLowerCase())) {
            seen.add(fullLabel.toLowerCase());
            results.push({
              label: fullLabel,
              description: `Use ${skill} capabilities`,
              type: 'skill',
            });
          }
        }
      }
    }

    // Add recent commands if they match (for rediscovery)
    if (context.recentCommands && !isMultiSegment) {
      for (const recent of context.recentCommands) {
        if (recent.startsWith(prefixLower) && !seen.has(recent.toLowerCase())) {
          seen.add(recent.toLowerCase());
          results.push({
            label: recent,
            description: 'Recent command',
            type: 'builtin',
            detail: 'Previously used command',
          });
        }
      }
    }

    // Sort by exact prefix match first, then by label length
    results.sort((a, b) => {
      const aExact = a.label.toLowerCase() === prefixLower ? 0 : 1;
      const bExact = b.label.toLowerCase() === prefixLower ? 0 : 1;
      if (aExact !== bExact) return aExact - bExact;
      return a.label.length - b.label.length;
    });

    return results.slice(0, 10);
  }

  /**
   * Resolve a slash command to its full description and metadata.
   * Returns null if the command is not recognized.
   */
  resolveCommand(input: string): SlashCompletionItem | null {
    const normalized = input.toLowerCase().trim();

    // Check builtins
    for (const cmd of BUILTIN_COMMANDS) {
      if (cmd.label.toLowerCase() === normalized) return cmd;
    }

    // Check custom
    const custom = this.customCommands.get(normalized);
    if (custom) return custom;

    // Check if it might be a skill
    // (caller should validate against their skill list)
    if (normalized.startsWith('/')) {
      return {
        label: normalized,
        description: `Execute command: ${normalized}`,
        type: 'builtin',
      };
    }

    return null;
  }
}
