import { isSystemId, SYSTEM_IDS, type SystemId } from './shared/systemIds';
import type { SystemMetadata, SystemModule } from './shared/types';

export class SystemLoaderError extends Error {
    constructor(message: string) {
        super(message);
        this.name = 'SystemLoaderError';
    }
}

type Importer = () => Promise<SystemModule>;

type LoaderCache = Map<SystemId, Promise<SystemModule>>;

const importers: Record<SystemId, Importer> = {
    'system-01-secure-tool-action-wrapping': () =>
        import('./system-01-secure-tool-action-wrapping/rules'),
    'system-02-dynamic-skill-registry': () => import('./system-02-dynamic-skill-registry/rules'),
    'system-03-sub-agent-orchestration-engine': () =>
        import('./system-03-sub-agent-orchestration-engine/rules'),
    'system-04-structured-operation-logging': () =>
        import('./system-04-structured-operation-logging/rules'),
    'system-05-validation-pipeline': () => import('./system-05-validation-pipeline/rules'),
    'system-06-standardized-prompt-templating': () =>
        import('./system-06-standardized-prompt-templating/rules'),
    'system-07-persistent-memory-context': () =>
        import('./system-07-persistent-memory-context/rules'),
    'system-08-security-compliance-enforcement': () =>
        import('./system-08-security-compliance-enforcement/rules'),
    'system-09-seo-intelligence-engine': () => import('./system-09-seo-intelligence-engine/rules'),
    'system-10-core-web-vitals-performance-optimizer': () =>
        import('./system-10-core-web-vitals-performance-optimizer/rules'),
    'system-11-ux-polish-microinteraction-engine': () =>
        import('./system-11-ux-polish-microinteraction-engine/rules'),
    'system-12-conversion-rate-optimization-system': () =>
        import('./system-12-conversion-rate-optimization-system/rules'),
    'system-13-content-quality-eeat-engine': () =>
        import('./system-13-content-quality-eeat-engine/rules'),
    'system-14-structured-data-rich-snippet-engine': () =>
        import('./system-14-structured-data-rich-snippet-engine/rules'),
    'system-15-internal-linking-graph-optimizer': () =>
        import('./system-15-internal-linking-graph-optimizer/rules'),
    'system-16-visual-brand-consistency-engine': () =>
        import('./system-16-visual-brand-consistency-engine/rules'),
    'system-17-accessibility-enforcement-engine': () =>
        import('./system-17-accessibility-enforcement-engine/rules'),
    'system-18-analytics-feedback-intelligence-layer': () =>
        import('./system-18-analytics-feedback-intelligence-layer/rules'),
    'system-19-deployment-release-intelligence-system': () =>
        import('./system-19-deployment-release-intelligence-system/rules'),
    'system-20-reputation-trust-signal-engine': () =>
        import('./system-20-reputation-trust-signal-engine/rules'),
    'system-21-final-polish-orchestrator': () =>
        import('./system-21-final-polish-orchestrator/rules'),
};

const cache: LoaderCache = new Map();

async function loadMetadata(systemId: SystemId): Promise<SystemMetadata> {
    const systemModule = await getSystemModule(systemId);
    return systemModule.metadata;
}

export async function getSystemModule(systemId: string): Promise<SystemModule> {
    if (!isSystemId(systemId)) {
        throw new SystemLoaderError(`Unknown system id: ${systemId}`);
    }

    if (!cache.has(systemId)) {
        cache.set(systemId, importers[systemId]());
    }

    return cache.get(systemId) as Promise<SystemModule>;
}

export async function resolveDependencyOrder(systemIds: string[]): Promise<SystemId[]> {
    const targetIds = systemIds.map((id) => {
        if (!isSystemId(id)) {
            throw new SystemLoaderError(`Unknown system id in plan: ${id}`);
        }
        return id;
    });

    const ordered: SystemId[] = [];
    const visited = new Set<SystemId>();
    const stack = new Set<SystemId>();

    const walk = async (id: SystemId): Promise<void> => {
        if (stack.has(id)) {
            const chain = [...stack, id].join(' -> ');
            throw new SystemLoaderError(`Circular dependency detected: ${chain}`);
        }
        if (visited.has(id)) {
            return;
        }

        stack.add(id);
        const metadata = await loadMetadata(id);

        for (const dep of metadata.dependencies) {
            if (!isSystemId(dep)) {
                throw new SystemLoaderError(`Invalid dependency "${dep}" declared by ${id}`);
            }
            await walk(dep);
        }

        stack.delete(id);
        visited.add(id);
        ordered.push(id);
    };

    for (const id of targetIds) {
        await walk(id);
    }

    return ordered;
}

export async function loadExecutionPlan(
    systemIds: string[]
): Promise<Record<SystemId, SystemModule>> {
    const order = await resolveDependencyOrder(systemIds);
    const result = {} as Record<SystemId, SystemModule>;

    for (const id of order) {
        result[id] = await getSystemModule(id);
    }

    return result;
}

export function getRegisteredSystemIds(): readonly SystemId[] {
    return SYSTEM_IDS;
}

export function clearSystemLoaderCache(): void {
    cache.clear();
}
