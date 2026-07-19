import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

export type ContextShardId =
    | 'S1:core:governance-routing'
    | 'S2:core:pipeline-and-contract'
    | 'S3:compliance:security-accessibility'
    | 'S4:platform:performance-seo'
    | 'S5:platform:delivery-priorities';

export interface ContextQueryOptions {
    maxShards?: number;
    includeDependencies?: boolean;
    includeSummaries?: boolean;
    systems?: string[];
    domains?: string[];
    maxTokens?: number;
}

export interface LoadedArtifact {
    id: string;
    path: string;
    tokenCount: number;
    content: string;
}

export interface ContextResult {
    query: string;
    selectedShardIds: ContextShardId[];
    shards: LoadedArtifact[];
    summaries: LoadedArtifact[];
    totalTokens: number;
    generatedAt: string;
}

interface ShardMeta {
    id: ContextShardId;
    file: string;
    priority: number;
    systemTags: string[];
    domainTags: string[];
    dependencies: ContextShardId[];
}

const SHARD_REGISTRY: Record<ContextShardId, ShardMeta> = {
    'S1:core:governance-routing': {
        id: 'S1:core:governance-routing',
        file: 'system-core-governance.md',
        priority: 1,
        systemTags: ['S1', 'S2', 'S7'],
        domainTags: ['core', 'orchestration', 'routing'],
        dependencies: ['S2:core:pipeline-and-contract'],
    },
    'S2:core:pipeline-and-contract': {
        id: 'S2:core:pipeline-and-contract',
        file: 'system-pipeline-contract.md',
        priority: 2,
        systemTags: ['S2', 'S5', 'S21'],
        domainTags: ['pipeline', 'validation', 'delivery'],
        dependencies: ['S1:core:governance-routing', 'S5:platform:delivery-priorities'],
    },
    'S3:compliance:security-accessibility': {
        id: 'S3:compliance:security-accessibility',
        file: 'system-security-accessibility.md',
        priority: 3,
        systemTags: ['S8', 'S17'],
        domainTags: ['security', 'privacy', 'accessibility'],
        dependencies: ['S1:core:governance-routing'],
    },
    'S4:platform:performance-seo': {
        id: 'S4:platform:performance-seo',
        file: 'system-performance-seo.md',
        priority: 4,
        systemTags: ['S9', 'S10', 'S14', 'S15', 'S20'],
        domainTags: ['performance', 'seo', 'schema', 'linking', 'trust'],
        dependencies: ['S2:core:pipeline-and-contract'],
    },
    'S5:platform:delivery-priorities': {
        id: 'S5:platform:delivery-priorities',
        file: 'system-delivery-priorities.md',
        priority: 5,
        systemTags: ['S4', 'S5', 'S18', 'S19'],
        domainTags: ['priorities', 'dependencies', 'release', 'monitoring'],
        dependencies: ['S2:core:pipeline-and-contract'],
    },
};

const SORTED_IDS: ContextShardId[] = (Object.keys(SHARD_REGISTRY) as ContextShardId[]).sort();

const SYSTEM_INDEX: Record<string, ContextShardId[]> = {};
const DOMAIN_INDEX: Record<string, ContextShardId[]> = {};

for (const id of Object.keys(SHARD_REGISTRY) as ContextShardId[]) {
    const meta = SHARD_REGISTRY[id];
    for (const systemTag of meta.systemTags) {
        const current = SYSTEM_INDEX[systemTag] ?? [];
        SYSTEM_INDEX[systemTag] = [...current, id];
    }
    for (const domainTag of meta.domainTags) {
        const current = DOMAIN_INDEX[domainTag] ?? [];
        DOMAIN_INDEX[domainTag] = [...current, id];
    }
}

const SUMMARY_FILES: Record<ContextShardId, string[]> = {
    'S1:core:governance-routing': ['file-map.summary.md'],
    'S2:core:pipeline-and-contract': ['architecture.summary.md', 'roadmap.summary.md'],
    'S3:compliance:security-accessibility': ['architecture.summary.md'],
    'S4:platform:performance-seo': ['architecture.summary.md', 'roadmap.summary.md'],
    'S5:platform:delivery-priorities': ['next-steps.summary.md', 'roadmap.summary.md'],
};

const KEYWORD_INDEX: Record<string, ContextShardId[]> = {
    pipeline: ['S2:core:pipeline-and-contract'],
    validation: ['S2:core:pipeline-and-contract', 'S5:platform:delivery-priorities'],
    governance: ['S1:core:governance-routing'],
    routing: ['S1:core:governance-routing'],
    security: ['S3:compliance:security-accessibility'],
    privacy: ['S3:compliance:security-accessibility'],
    pii: ['S3:compliance:security-accessibility'],
    accessibility: ['S3:compliance:security-accessibility'],
    wcag: ['S3:compliance:security-accessibility'],
    performance: ['S4:platform:performance-seo'],
    lcp: ['S4:platform:performance-seo'],
    inp: ['S4:platform:performance-seo'],
    seo: ['S4:platform:performance-seo'],
    schema: ['S4:platform:performance-seo'],
    trust: ['S4:platform:performance-seo'],
    roadmap: ['S5:platform:delivery-priorities'],
    priority: ['S5:platform:delivery-priorities'],
    priorities: ['S5:platform:delivery-priorities'],
    blockers: ['S5:platform:delivery-priorities'],
    release: ['S5:platform:delivery-priorities'],
};

function tokenize(input: string): string[] {
    return input
        .toLowerCase()
        .split(/[^a-z0-9:-]+/)
        .filter((value) => value.length > 0);
}

function lowerBound(values: string[], target: string): number {
    let lo = 0;
    let hi = values.length;
    while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (values[mid] < target) {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    return lo;
}

function getPrefixMatches(prefix: string): ContextShardId[] {
    const start = lowerBound(SORTED_IDS, prefix);
    const matches: ContextShardId[] = [];
    for (let i = start; i < SORTED_IDS.length; i += 1) {
        const id = SORTED_IDS[i];
        if (!id.startsWith(prefix)) {
            break;
        }
        matches.push(id);
    }
    return matches;
}

function estimateTokens(content: string): number {
    const words = content.trim().split(/\s+/).filter(Boolean).length;
    return Math.ceil(words * 1.3);
}

function rankShardIds(shardIds: Set<ContextShardId>): ContextShardId[] {
    return [...shardIds].sort((a, b) => {
        const pa = SHARD_REGISTRY[a].priority;
        const pb = SHARD_REGISTRY[b].priority;
        if (pa !== pb) {
            return pa - pb;
        }
        return a.localeCompare(b);
    });
}

async function loadArtifacts(
    baseDir: string,
    files: Array<{ id: string; file: string }>
): Promise<LoadedArtifact[]> {
    const results = await Promise.all(
        files.map(async (entry) => {
            const artifactPath = join(baseDir, entry.file);
            const content = await readFile(artifactPath, 'utf8');
            return {
                id: entry.id,
                path: artifactPath,
                tokenCount: estimateTokens(content),
                content,
            } satisfies LoadedArtifact;
        })
    );
    return results;
}

export async function getContext(
    query: string,
    options: ContextQueryOptions = {}
): Promise<ContextResult> {
    const maxShards = options.maxShards ?? 3;
    const includeDependencies = options.includeDependencies ?? true;
    const includeSummaries = options.includeSummaries ?? true;
    const maxTokens = options.maxTokens ?? 3000;

    const selected = new Set<ContextShardId>();

    if ((SHARD_REGISTRY as Record<string, ShardMeta>)[query]) {
        selected.add(query as ContextShardId);
    }

    const queryTokens = tokenize(query);
    for (const token of queryTokens) {
        const ids = KEYWORD_INDEX[token];
        if (ids) {
            ids.forEach((id) => selected.add(id));
        }
        if (token.startsWith('s') && token.includes(':')) {
            getPrefixMatches(token).forEach((id) => selected.add(id));
        }
    }

    for (const system of options.systems ?? []) {
        for (const id of SYSTEM_INDEX[system] ?? []) {
            selected.add(id);
        }
    }

    for (const domain of options.domains ?? []) {
        for (const id of DOMAIN_INDEX[domain] ?? []) {
            selected.add(id);
        }
    }

    if (selected.size === 0) {
        selected.add('S2:core:pipeline-and-contract');
    }

    if (includeDependencies) {
        const snapshot = [...selected];
        for (const id of snapshot) {
            SHARD_REGISTRY[id].dependencies.forEach((depId) => selected.add(depId));
        }
    }

    const ranked = rankShardIds(selected).slice(0, maxShards);
    const shardFiles = ranked.map((id) => ({ id, file: SHARD_REGISTRY[id].file }));
    const shardBase = join(process.cwd(), 'alien-context', 'shards');
    const loadedShards = await loadArtifacts(shardBase, shardFiles);

    let summaries: LoadedArtifact[] = [];
    if (includeSummaries) {
        const summarySet = new Set<string>();
        for (const shardId of ranked) {
            (SUMMARY_FILES[shardId] ?? []).forEach((summaryFile) => summarySet.add(summaryFile));
        }
        const summaryFiles = [...summarySet].map((file) => ({ id: file, file }));
        const summaryBase = join(process.cwd(), 'alien-context', 'summaries');
        summaries = await loadArtifacts(summaryBase, summaryFiles);
    }

    const combined = [...loadedShards, ...summaries];
    const boundedArtifacts: LoadedArtifact[] = [];
    let runningTokens = 0;
    for (const artifact of combined) {
        if (runningTokens + artifact.tokenCount > maxTokens) {
            break;
        }
        boundedArtifacts.push(artifact);
        runningTokens += artifact.tokenCount;
    }

    const shardIds = new Set(ranked);
    const boundedShards = boundedArtifacts.filter((artifact) =>
        shardIds.has(artifact.id as ContextShardId)
    );
    const boundedSummaries = boundedArtifacts.filter(
        (artifact) => !shardIds.has(artifact.id as ContextShardId)
    );

    return {
        query,
        selectedShardIds: boundedShards.map((shard) => shard.id as ContextShardId),
        shards: boundedShards,
        summaries: boundedSummaries,
        totalTokens: runningTokens,
        generatedAt: new Date().toISOString(),
    };
}
