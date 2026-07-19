import type { DagDefinition, DagNode, DagValidationResult } from './types';

function cloneNode(node: DagNode): DagNode {
    return {
        ...node,
        args: Array.isArray(node.args) ? [...node.args] : [],
        kwargs: { ...(node.kwargs ?? {}) },
        depends_on: Array.isArray(node.depends_on) ? [...node.depends_on] : [],
        resources: node.resources ? { ...node.resources } : {},
        deterministic: node.deterministic ?? true,
    };
}

function validateNodeShape(node: DagNode, errors: string[]): void {
    if (!node.id || typeof node.id !== 'string') {
        errors.push('Node id must be a non-empty string');
    }
    if (!node.action || typeof node.action !== 'string') {
        errors.push(`Node ${node.id || '<unknown>'} action must be a non-empty string`);
    }
    if (!Array.isArray(node.depends_on)) {
        errors.push(`Node ${node.id || '<unknown>'} depends_on must be an array`);
    }
}

function buildAdjacency(nodes: DagNode[]): {
    indegree: Map<string, number>;
    outgoing: Map<string, string[]>;
    errors: string[];
} {
    const indegree = new Map<string, number>();
    const outgoing = new Map<string, string[]>();
    const errors: string[] = [];
    const ids = new Set<string>();

    for (const node of nodes) {
        if (ids.has(node.id)) {
            errors.push(`Duplicate node id: ${node.id}`);
            continue;
        }
        ids.add(node.id);
        indegree.set(node.id, 0);
        outgoing.set(node.id, []);
    }

    for (const node of nodes) {
        for (const dep of node.depends_on) {
            if (!ids.has(dep)) {
                errors.push(`Node ${node.id} depends on unknown node ${dep}`);
                continue;
            }
            indegree.set(node.id, (indegree.get(node.id) ?? 0) + 1);
            const row = outgoing.get(dep) ?? [];
            row.push(node.id);
            outgoing.set(dep, row);
        }
    }

    return { indegree, outgoing, errors };
}

function topologicalSort(nodes: DagNode[]): { order: string[]; hasCycle: boolean } {
    const { indegree, outgoing } = buildAdjacency(nodes);
    const queue = [...nodes.map((n) => n.id).filter((id) => (indegree.get(id) ?? 0) === 0)].sort();
    const order: string[] = [];

    while (queue.length > 0) {
        const id = queue.shift() as string;
        order.push(id);
        for (const next of outgoing.get(id) ?? []) {
            const current = (indegree.get(next) ?? 1) - 1;
            indegree.set(next, current);
            if (current === 0) {
                queue.push(next);
                queue.sort();
            }
        }
    }

    return { order, hasCycle: order.length !== nodes.length };
}

export function validateDag(dag: DagDefinition): DagValidationResult {
    const errors: string[] = [];

    if (!dag || !Array.isArray(dag.nodes)) {
        return {
            valid: false,
            errors: ['DAG must include a nodes array'],
        };
    }

    const normalizedNodes = dag.nodes.map(cloneNode);
    for (const node of normalizedNodes) {
        validateNodeShape(node, errors);
    }

    const adjacency = buildAdjacency(normalizedNodes);
    errors.push(...adjacency.errors);

    const topo = topologicalSort(normalizedNodes);
    if (topo.hasCycle) {
        errors.push('DAG contains at least one cycle');
    }

    return {
        valid: errors.length === 0,
        errors,
        normalized: {
            nodes: normalizedNodes,
            metadata: { ...(dag.metadata ?? {}) },
        },
        topologicalOrder: topo.order,
    };
}

export function toCanonicalDagJson(dag: DagDefinition): string {
    const validation = validateDag(dag);
    if (!validation.valid || !validation.normalized) {
        throw new Error(`Cannot serialize invalid DAG: ${validation.errors.join('; ')}`);
    }

    const sortedNodes = [...validation.normalized.nodes].sort((a, b) => a.id.localeCompare(b.id));
    const canonical = {
        metadata: validation.normalized.metadata ?? {},
        nodes: sortedNodes.map((node) => ({
            ...node,
            depends_on: [...node.depends_on].sort(),
            resources: Object.fromEntries(
                Object.entries(node.resources ?? {}).sort(([a], [b]) => a.localeCompare(b))
            ),
        })),
    };

    return JSON.stringify(canonical);
}
