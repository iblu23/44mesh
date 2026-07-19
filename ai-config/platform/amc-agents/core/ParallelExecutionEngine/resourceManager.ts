import type { DagNode, ResourceAccessMode } from './types';

interface ResourceState {
    readers: Set<string>;
    writer: string | null;
}

export class ResourceManager {
    private readonly states = new Map<string, ResourceState>();

    constructor(resourceNames: string[]) {
        for (const name of resourceNames) {
            this.states.set(name, { readers: new Set<string>(), writer: null });
        }
    }

    public tryAcquire(node: DagNode): { acquired: boolean; blocked: string[] } {
        const resources = node.resources ?? {};
        const blocked: string[] = [];

        for (const [name, mode] of Object.entries(resources)) {
            const state = this.states.get(name);
            if (!state) {
                blocked.push(name);
                continue;
            }

            if (mode === 'read') {
                if (state.writer !== null && state.writer !== node.id) {
                    blocked.push(name);
                }
                continue;
            }

            if (mode === 'write') {
                const activeReaders = [...state.readers].filter((reader) => reader !== node.id);
                const hasOtherWriter = state.writer !== null && state.writer !== node.id;
                if (hasOtherWriter || activeReaders.length > 0) {
                    blocked.push(name);
                }
            }
        }

        if (blocked.length > 0) {
            return { acquired: false, blocked };
        }

        for (const [name, mode] of Object.entries(resources)) {
            const state = this.states.get(name);
            if (!state) {
                continue;
            }
            this.acquireWithMode(state, node.id, mode);
        }

        return { acquired: true, blocked: [] };
    }

    public release(node: DagNode): void {
        const resources = node.resources ?? {};
        for (const [name, mode] of Object.entries(resources)) {
            const state = this.states.get(name);
            if (!state) {
                continue;
            }

            if (mode === 'read') {
                state.readers.delete(node.id);
            } else if (state.writer === node.id) {
                state.writer = null;
            }
        }
    }

    private acquireWithMode(state: ResourceState, nodeId: string, mode: ResourceAccessMode): void {
        if (mode === 'read') {
            state.readers.add(nodeId);
            return;
        }

        state.writer = nodeId;
        state.readers.delete(nodeId);
    }
}
