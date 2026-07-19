/**
 * MessageRouter — Command detection, skill dispatch, and agent routing
 *
 * Inspects every incoming `MessageEvent` to determine whether it is a
 * built-in command (/help, /reset, /stop), a skill invocation
 * (@skill-name …), or a free-form message that should be forwarded to
 * the configured AI agent for processing.
 *
 * The router is stateless by design — session state lives in the
 * `SessionStore`, and conversational context lives in the AI agent's
 * memory layer.
 *
 * @module messaging-gateway/routing/MessageRouter
 */

import type {
  MessageEvent,
  OutgoingMessage,
} from '../contracts/interfaces';

// ──────────────────────── Types ────────────────────────

export interface RouterConfig {
  /** Prefix character for built-in commands (default "/") */
  commandPrefix: string;
  /** Prefix character for skill invocations (default "@") */
  skillPrefix: string;
  /** Help text shown for the /help command */
  helpText: string;
  /** If true, pass unrecognised commands to the AI agent */
  fallthroughToAgent: boolean;
  /** Map of agent IDs or names available for routing */
  availableAgents: string[];
}

export type MessageHandler = (event: MessageEvent) => Promise<OutgoingMessage>;

export interface CommandDescriptor {
  name: string;
  description: string;
  usage: string;
  adminOnly: boolean;
}

// ──────────────────────── Router ────────────────────────

export class MessageRouter {
  private config: RouterConfig;
  private customHandlers: Map<string, MessageHandler> = new Map();
  private skillHandlers: Map<string, MessageHandler> = new Map();
  private agentHandler: MessageHandler | null = null;

  /** Built-in command registry */
  private static readonly BUILT_IN_COMMANDS: CommandDescriptor[] = [
    { name: 'help', description: 'Show available commands and usage', usage: '/help', adminOnly: false },
    { name: 'new', description: 'Start a fresh conversation (clear context)', usage: '/new', adminOnly: false },
    { name: 'reset', description: 'Alias for /new', usage: '/reset', adminOnly: false },
    { name: 'stop', description: 'Interrupt the current response', usage: '/stop', adminOnly: false },
    { name: 'status', description: 'Show gateway health metrics', usage: '/status', adminOnly: true },
    { name: 'broadcast', description: 'Send a message to all platforms', usage: '/broadcast <message>', adminOnly: true },
  ];

  constructor(config?: Partial<RouterConfig>) {
    this.config = {
      commandPrefix: '/',
      skillPrefix: '@',
      helpText: 'ALIEN Messaging Gateway — available commands:\n',
      fallthroughToAgent: true,
      availableAgents: ['default'],
      ...config,
    };
  }

  // ── Handler registration ──

  /**
   * Register a handler for a custom (non-built-in) command.
   * The `name` should NOT include the command prefix.
   */
  registerCommand(name: string, handler: MessageHandler): void {
    this.customHandlers.set(name.toLowerCase(), handler);
  }

  /**
   * Remove a previously registered custom command.
   */
  unregisterCommand(name: string): boolean {
    return this.customHandlers.delete(name.toLowerCase());
  }

  /**
   * Register a handler for skill invocations (`@skill-name …`).
   * The `skillName` should NOT include the skill prefix.
   */
  registerSkill(skillName: string, handler: MessageHandler): void {
    this.skillHandlers.set(skillName.toLowerCase(), handler);
  }

  /**
   * Remove a previously registered skill handler.
   */
  unregisterSkill(skillName: string): boolean {
    return this.skillHandlers.delete(skillName.toLowerCase());
  }

  /**
   * Set the default AI agent handler that receives all non-command
   * messages (and optionally, unrecognised commands).
   */
  setAgentHandler(handler: MessageHandler): void {
    this.agentHandler = handler;
  }

  /** Get the list of available built-in commands. */
  getBuiltInCommands(): CommandDescriptor[] {
    return MessageRouter.BUILT_IN_COMMANDS;
  }

  /** Get the list of registered custom commands. */
  getCustomCommands(): CommandDescriptor[] {
    const cmds: CommandDescriptor[] = [];
    for (const [name] of this.customHandlers) {
      cmds.push({ name, description: 'Custom command', usage: `/${name}`, adminOnly: false });
    }
    return cmds;
  }

  /** Get the list of registered skills. */
  getRegisteredSkills(): string[] {
    return Array.from(this.skillHandlers.keys());
  }

  // ── Core routing ──

  /**
   * Route an incoming `MessageEvent` to the appropriate handler and
   * return an `OutgoingMessage` response.
   *
   * Processing order:
   *   1. Built-in commands (/help, /new, etc.)
   *   2. Skill invocations (@skill-name …)
   *   3. Custom registered commands
   *   4. Fall through to the default AI agent handler
   */
  async route(event: MessageEvent): Promise<OutgoingMessage> {
    const trimmed = event.text.trim();

    // ── Empty message ──
    if (!trimmed) {
      return this.buildResponse(event, 'Send a command or message to get started. Use /help for available commands.', 'text');
    }

    // ── Built-in commands ──
    if (trimmed.startsWith(this.config.commandPrefix)) {
      return this.handleCommand(event, trimmed);
    }

    // ── Skill invocations ──
    if (trimmed.startsWith(this.config.skillPrefix)) {
      return this.handleSkillInvocation(event, trimmed);
    }

    // ── Default: forward to AI agent ──
    return this.forwardToAgent(event);
  }

  // ── Private routing logic ──

  private async handleCommand(event: MessageEvent, text: string): Promise<OutgoingMessage> {
    const parts = text.slice(this.config.commandPrefix.length).split(/\s+/);
    const command = parts[0].toLowerCase();
    const args = parts.slice(1).join(' ').trim();

    // Check built-in commands first
    const builtIn = await this.handleBuiltInCommand(event, command, args);
    if (builtIn) return builtIn;

    // Check custom registered commands
    const customHandler = this.customHandlers.get(command);
    if (customHandler) {
      try {
        return await customHandler(event);
      } catch (err) {
        return this.buildErrorResponse(event, `Command "${command}" failed: ${(err as Error).message}`);
      }
    }

    // Unknown command — either fall through or return usage
    if (this.config.fallthroughToAgent && this.agentHandler) {
      return this.forwardToAgent(event);
    }

    return this.buildResponse(
      event,
      `Unknown command "${command}". Type ${this.config.commandPrefix}help to see available commands.`,
      'text',
    );
  }

  private async handleBuiltInCommand(
    event: MessageEvent,
    command: string,
    args: string,
  ): Promise<OutgoingMessage | null> {
    switch (command) {
      case 'help':
      case 'start':
        return this.buildResponse(event, this.buildHelpText(event), 'markdown');

      case 'new':
      case 'reset':
        return this.buildResponse(
          event,
          '🔄 Conversation reset. Starting fresh context.',
          'text',
        );

      case 'stop':
        return this.buildResponse(event, '⏹️ Interrupted.', 'text');

      case 'status': {
        // Admin-only check is done by the caller (GatewayRunner)
        return this.buildResponse(
          event,
          'Gateway is running. Use gateway agent `get_status` action for detailed metrics.',
          'text',
        );
      }

      case 'broadcast': {
        if (!args) {
          return this.buildResponse(
            event,
            'Usage: /broadcast <message>\nSends a message to all connected platforms.',
            'text',
          );
        }
        // Actual broadcast logic is handled by GatewayRunner
        return this.buildResponse(
          event,
          `Broadcast queued: "${args}"`,
          'text',
        );
      }

      default:
        return null;
    }
  }

  private async handleSkillInvocation(event: MessageEvent, text: string): Promise<OutgoingMessage> {
    const rest = text.slice(this.config.skillPrefix.length).trim();
    const parts = rest.split(/\s+/);
    const skillName = parts[0].toLowerCase();
    const args = parts.slice(1).join(' ');

    const handler = this.skillHandlers.get(skillName);
    if (!handler) {
      const known = Array.from(this.skillHandlers.keys()).join(', ');
return this.buildResponse(
        event,
        known
          ? `Unknown skill "@${skillName}". Available skills: ${known}`
          : 'No skills are currently registered.',
        'text',
      );
    }

    // Create a modified event with the skill prefix stripped
    const skillEvent: MessageEvent = {
      ...event,
      text: args,
      isCommand: false,
    };

    try {
      return await handler(skillEvent);
    } catch (err) {
      return this.buildErrorResponse(
        event,
        `Skill "@${skillName}" error: ${(err as Error).message}`,
      );
    }
  }

  private async forwardToAgent(event: MessageEvent): Promise<OutgoingMessage> {
    if (!this.agentHandler) {
      return this.buildResponse(
        event,
        'No AI agent is configured. Please set an agent handler via `setAgentHandler()`.',
        'text',
      );
    }

    try {
      return await this.agentHandler(event);
    } catch (err) {
      return this.buildErrorResponse(
        event,
        `Agent processing error: ${(err as Error).message}`,
      );
    }
  }

  // ── Response builders ──

  private buildResponse(event: MessageEvent, text: string, format: OutgoingMessage['format'] = 'text'): OutgoingMessage {
    return {
      platform: event.platform,
      target: event.channelId,
      text,
      format: format ?? 'text',
      replyTo: event.id,
    };
  }

  private buildErrorResponse(event: MessageEvent, errorText: string): OutgoingMessage {
    return {
      platform: event.platform,
      target: event.channelId,
      text: `⚠️ ${errorText}`,
      format: 'text',
      replyTo: event.id,
    };
  }

  private buildHelpText(event: MessageEvent): string {
    const lines: string[] = [
      '## 🤖 ALIEN Messaging Gateway — Help',
      '',
      'I bridge messages between platforms and the ALIEN mesh AI. Here is what I understand:',
      '',
      '### Built-in Commands',
      '',
    ];

    for (const cmd of MessageRouter.BUILT_IN_COMMANDS) {
      const adminTag = cmd.adminOnly ? ' *(admin only)*' : '';
      lines.push(`- **${cmd.usage}** — ${cmd.description}${adminTag}`);
    }

    if (this.customHandlers.size > 0) {
      lines.push('', '### Custom Commands', '');
      for (const [name] of this.customHandlers) {
        lines.push(`- **/${name}** — Custom command`);
      }
    }

    if (this.skillHandlers.size > 0) {
      lines.push('', '### Skills', '');
      for (const name of this.skillHandlers.keys()) {
        lines.push(`- **@${name}** — Invoke a skill`);
      }
    }

    lines.push(
      '',
      '### Just talk',
      '',
      'Send any message that is not a command or skill invocation, and I will forward it to the AI agent for processing.',
      '',
      `*Platform: ${event.platform} | User: ${event.username || event.userId}*`,
    );

    return lines.join('\n');
  }
}
