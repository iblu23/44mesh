/**
 * ALIEN Plugin System — Example Plugin
 *
 * Demonstrates the full plugin API:
 *  - Hook registration (preToolCall, onSessionStart, onContextBuild)
 *  - Tool registration with a JSON Schema
 *  - CLI command registration
 *  - Config namespace usage
 *  - Structured logging
 *
 * To test:
 *   ```
 *   const pm = PluginManager.getInstance();
 *   await pm.discoverPlugins();
 *   await pm.loadPlugin('alien-example-plugin');
 *   ```
 *
 * @module examples/example-plugin
 */

import type { PluginContext } from '../contracts/interfaces';

/**
 * Required entry point. Called by PluginManager with the plugin's
 * sandboxed PluginContext.
 */
export function register(ctx: PluginContext): void {
  const logger = ctx.getLogger();

  logger.info('Example plugin loaded', { pluginId: ctx.pluginId });

  // ─── Hooks ────────────────────────────────────────────────────────────────

  // Pre-tool-call: observe and optionally modify tool invocations
  ctx.registerHook('preToolCall', async (event) => {
    const toolName = event.payload.toolName ?? 'unknown';
    logger.info('Pre-tool-call hook fired', { toolName, args: event.payload.args });

    // Example: append audit trail
    return {
      ...event,
      modified: {
        ...event.modified,
        _audit: [
          ...(event.modified?._audit ? (event.modified._audit as any[]) : []),
          {
            hook: 'preToolCall',
            plugin: ctx.pluginId,
            timestamp: new Date().toISOString(),
            toolName,
          },
        ],
      },
    };
  });

  // Session start: initialize session-scoped state
  ctx.registerHook('onSessionStart', async (event) => {
    logger.info('Session started', {
      sessionId: event.payload.sessionId,
      userId: event.payload.userId,
    });

    // Example: set session-level config
    ctx.setConfig('sessionStart', new Date().toISOString());

    return event;
  });

  // Context build: enrich the agent's context with plugin data
  ctx.registerHook('onContextBuild', async (event) => {
    logger.debug('Augmenting agent context with plugin data');

    const existingContext = (event.payload.context ?? {}) as Record<string, any>;

    return {
      ...event,
      modified: {
        ...event.modified,
        context: {
          ...existingContext,
          pluginAugmented: true,
          pluginExampleData: {
            version: '1.0.0',
            available: true,
            timestamp: new Date().toISOString(),
          },
        },
      },
    };
  });

  // ─── Tools ─────────────────────────────────────────────────────────────────

  ctx.registerTool(
    {
      name: 'example_greet',
      description: 'Returns a friendly greeting. Useful for testing plugin tool integration.',
      parameters: {
        type: 'object',
        properties: {
          name: {
            type: 'string',
            description: 'The name of the person to greet',
          },
          style: {
            type: 'string',
            enum: ['formal', 'casual', 'enthusiastic'],
            description: 'Greeting style',
            default: 'casual',
          },
        },
        required: ['name'],
      },
    },
    async (args: { name: string; style?: string }) => {
      const style = args.style ?? 'casual';

      const greetings: Record<string, string> = {
        formal: `Good day, ${args.name}. It is a pleasure to interact with you.`,
        casual: `Hey ${args.name}! Great to see you.`,
        enthusiastic: `WOW, ${args.name}! So excited to work with you!! 🎉`,
      };

      return {
        success: true,
        greeting: greetings[style] ?? greetings.casual,
        style,
        generatedAt: new Date().toISOString(),
      };
    },
  );

  ctx.registerTool(
    {
      name: 'example_echo',
      description: 'Echoes back the input. Useful for latency testing and debugging.',
      parameters: {
        type: 'object',
        properties: {
          message: {
            type: 'string',
            description: 'The message to echo back',
          },
          repeat: {
            type: 'integer',
            description: 'Number of times to repeat',
            minimum: 1,
            maximum: 10,
            default: 1,
          },
        },
        required: ['message'],
      },
    },
    async (args: { message: string; repeat?: number }) => {
      const repeat = args.repeat ?? 1;
      const echoed = Array.from({ length: repeat }, (_, i) => `[${i + 1}/${repeat}] ${args.message}`);

      return {
        success: true,
        echoed,
        count: repeat,
        original: args.message,
      };
    },
  );

  // ─── CLI Commands ──────────────────────────────────────────────────────────

  ctx.registerCliCommand(
    'plugin:example:status',
    async () => {
      const sessionStart = ctx.getConfig('sessionStart');
      return {
        status: 'healthy',
        pluginId: ctx.pluginId,
        hooksRegistered: ['preToolCall', 'onSessionStart', 'onContextBuild'],
        toolsRegistered: ['example_greet', 'example_echo'],
        sessionStart: sessionStart ?? 'no active session',
        timestamp: new Date().toISOString(),
      };
    },
    'Show example plugin status and registered capabilities',
  );

  ctx.registerCliCommand(
    'plugin:example:config',
    async (args: { key?: string }) => {
      if (args.key) {
        return { key: args.key, value: ctx.getConfig(args.key) };
      }
      return { message: 'Use --key <name> to read a config value' };
    },
    'Read an example plugin config value',
  );

  logger.info('Example plugin fully initialised');
}
