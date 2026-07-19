/**
 * ALIEN Plugin System — Hook Execution Engine
 *
 * Orchestrates priority-based hook execution across all loaded plugins.
 * Supports abort short-circuiting, payload modification chaining,
 * timing instrumentation, and error isolation so one faulty handler
 * never crashes the chain.
 *
 * @module hooks/hookEngine
 */

import type {
  PluginHookType,
  HookEvent,
  PriorityHandler,
} from '../contracts/interfaces';

// ─── Logger ────────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: any[]) => console.log(`[plugin:hook] ${msg}`, ...args),
  warn: (msg: string, ...args: any[]) => console.warn(`[plugin:hook] ${msg}`, ...args),
  error: (msg: string, ...args: any[]) => console.error(`[plugin:hook] ${msg}`, ...args),
  debug: (msg: string, ...args: any[]) => {
    if (process.env.DEBUG?.includes('plugin:hook')) {
      console.debug(`[plugin:hook] ${msg}`, ...args);
    }
  },
};

// ─── HookEngine ────────────────────────────────────────────────────────────────

export class HookEngine {
  /**
   * Execute all handlers registered for a given hook type.
   *
   * Handlers run in ascending priority order (lower number first).
   *
   * @param handlers  Sorted array of PriorityHandler tuples
   * @param event     The initial HookEvent
   * @returns         The (possibly modified) HookEvent after all handlers
   */
  static async execute(
    handlers: PriorityHandler[],
    event: HookEvent,
  ): Promise<HookEvent> {
    let currentEvent = { ...event };

    for (const entry of handlers) {
      // If a previous handler signalled abort, stop the chain
      if (currentEvent.abort) {
        log.debug(
          `Abort signalled after ${entry.pluginId} — skipping remaining ${handlers.length} handlers`,
        );
        break;
      }

      const start = performance.now();

      try {
        const result = await entry.handler(currentEvent);

        // Handler returned a modified event — use it
        if (result !== undefined) {
          currentEvent = {
            ...currentEvent,
            ...result,
            // Ensure type/correlationId/correlationId are not overwritten
            type: event.type,
            correlationId: event.correlationId,
          };
        }

        const elapsed = (performance.now() - start).toFixed(2);
        log.debug(
          `[${entry.pluginId}] ${event.type} — ${elapsed}ms` +
            (currentEvent.abort ? ' (aborted)' : ''),
        );
      } catch (err: any) {
        const elapsed = (performance.now() - start).toFixed(2);
        log.error(
          `[${entry.pluginId}] ${event.type} handler threw after ${elapsed}ms: ${err.message}`,
        );

        // Error isolation — wrap and continue chain
        currentEvent = {
          ...currentEvent,
          payload: {
            ...currentEvent.payload,
            _errors: [
              ...(currentEvent.payload._errors || []),
              {
                pluginId: entry.pluginId,
                hookType: event.type,
                message: err.message,
                elapsedMs: elapsed,
              },
            ],
          },
        };
      }
    }

    return currentEvent;
  }

  /**
   * Create a new HookEvent with the current timestamp and a correlation ID.
   */
  static createEvent(
    type: PluginHookType,
    payload: Record<string, any>,
    correlationId?: string,
  ): HookEvent {
    return {
      type,
      timestamp: new Date().toISOString(),
      correlationId: correlationId ?? crypto.randomUUID(),
      payload,
    };
  }

  /**
   * Sort an array of PriorityHandlers in-place by ascending priority.
   */
  static sortHandlers(handlers: PriorityHandler[]): PriorityHandler[] {
    return handlers.sort((a, b) => a.priority - b.priority);
  }

  /**
   * Merge a new handler into a sorted list, maintaining sort order.
   */
  static insertHandler(
    handlers: PriorityHandler[],
    newHandler: PriorityHandler,
  ): PriorityHandler[] {
    handlers.push(newHandler);
    return HookEngine.sortHandlers(handlers);
  }

  /**
   * Remove all handlers registered by a given plugin.
   */
  static removePluginHandlers(
    handlers: PriorityHandler[],
    pluginId: string,
  ): PriorityHandler[] {
    return handlers.filter((h) => h.pluginId !== pluginId);
  }
}
