import type { ActionCallable } from './types';

export class ActionResolutionError extends Error {
    constructor(message: string) {
        super(message);
        this.name = 'ActionResolutionError';
    }
}

const registry = new Map<string, ActionCallable>();

export function registerAction(actionId: string, callable: ActionCallable): void {
    registry.set(actionId, callable);
}

export function registerActions(actions: Record<string, ActionCallable>): void {
    for (const [actionId, callable] of Object.entries(actions)) {
        registerAction(actionId, callable);
    }
}

export function resolveAction(actionDescriptor: string): ActionCallable {
    const callable = registry.get(actionDescriptor);
    if (!callable) {
        throw new ActionResolutionError(`Action not registered: ${actionDescriptor}`);
    }
    return callable;
}

export function clearActionRegistry(): void {
    registry.clear();
}
