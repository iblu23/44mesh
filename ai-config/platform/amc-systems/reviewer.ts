import { readFile } from 'node:fs/promises';
import { join, relative } from 'node:path';

import { getRegisteredSystemIds, resolveDependencyOrder } from './loader';
import { isSystemId } from './shared/systemIds';

export interface ReviewerIssue {
    level: 'error' | 'warning';
    message: string;
    file?: string;
}

export interface ReviewerReport {
    pass: boolean;
    issues: ReviewerIssue[];
    details: {
        checkedSystems: number;
        maxLinesObserved: number;
    };
}

export function detectCycleInMetadataMap(graph: Record<string, string[]>): string[] | null {
    const visited = new Set<string>();
    const inStack = new Set<string>();
    const trail: string[] = [];

    const walk = (node: string): string[] | null => {
        if (inStack.has(node)) {
            const cycleStart = trail.indexOf(node);
            return [...trail.slice(cycleStart), node];
        }
        if (visited.has(node)) {
            return null;
        }

        visited.add(node);
        inStack.add(node);
        trail.push(node);

        for (const dep of graph[node] ?? []) {
            const cycle = walk(dep);
            if (cycle) {
                return cycle;
            }
        }

        trail.pop();
        inStack.delete(node);
        return null;
    };

    for (const node of Object.keys(graph)) {
        const cycle = walk(node);
        if (cycle) {
            return cycle;
        }
    }

    return null;
}

function countLines(text: string): number {
    if (text.length === 0) {
        return 0;
    }
    return text.split(/\r?\n/).length;
}

function collectImports(source: string): string[] {
    const matches = source.matchAll(/from\s+['"]([^'"]+)['"]/g);
    return [...matches].map((m) => m[1]);
}

function isAllowedImport(specifier: string): boolean {
    if (specifier.startsWith('../shared/')) {
        return true;
    }
    if (specifier === './validators' || specifier === './rules') {
        return true;
    }
    return false;
}

async function validateSystemFiles(systemId: string): Promise<ReviewerIssue[]> {
    const issues: ReviewerIssue[] = [];
    const base = join(process.cwd(), 'alien-systems', systemId);

    for (const file of ['rules.ts', 'validators.ts', 'index.ts']) {
        const path = join(base, file);
        const source = await readFile(path, 'utf8');

        const lines = countLines(source);
        if (lines > 300) {
            issues.push({
                level: 'error',
                file: relative(process.cwd(), path),
                message: `File exceeds 300 lines (${lines})`,
            });
        }

        if (file === 'rules.ts') {
            for (const token of [
                'export function enforce(',
                'export function validate(',
                'export const metadata',
            ]) {
                if (!source.includes(token)) {
                    issues.push({
                        level: 'error',
                        file: relative(process.cwd(), path),
                        message: `Missing required export token: ${token}`,
                    });
                }
            }
        }

        const imports = collectImports(source);
        for (const specifier of imports) {
            if (!specifier.startsWith('.')) {
                continue;
            }
            if (!isAllowedImport(specifier)) {
                issues.push({
                    level: 'error',
                    file: relative(process.cwd(), path),
                    message: `Cross-system leakage import detected: ${specifier}`,
                });
            }
        }
    }

    return issues;
}

export async function runReviewerValidation(): Promise<ReviewerReport> {
    const issues: ReviewerIssue[] = [];
    const systemIds = [...getRegisteredSystemIds()];

    try {
        await resolveDependencyOrder(systemIds);
    } catch (error) {
        issues.push({
            level: 'error',
            message: error instanceof Error ? error.message : 'Unknown dependency graph error',
        });
    }

    let maxLinesObserved = 0;

    for (const systemId of systemIds) {
        if (!isSystemId(systemId)) {
            issues.push({ level: 'error', message: `Unregistered system id: ${systemId}` });
            continue;
        }

        const systemIssues = await validateSystemFiles(systemId);
        issues.push(...systemIssues);

        const rulesPath = join(process.cwd(), 'alien-systems', systemId, 'rules.ts');
        const rulesSource = await readFile(rulesPath, 'utf8');
        maxLinesObserved = Math.max(maxLinesObserved, countLines(rulesSource));
    }

    const metadataGraph: Record<string, string[]> = {};
    for (const systemId of systemIds) {
        const rulesPath = join(process.cwd(), 'alien-systems', systemId, 'rules.ts');
        const rulesSource = await readFile(rulesPath, 'utf8');
        const match = rulesSource.match(/dependencies:\s*\[([^\]]*)\]/);
        const deps = match
            ? match[1]
                  .split(',')
                  .map((entry) => entry.trim().replace(/^['"]|['"]$/g, ''))
                  .filter((entry) => entry.length > 0)
            : [];
        metadataGraph[systemId] = deps;
    }

    const cycle = detectCycleInMetadataMap(metadataGraph);
    if (cycle) {
        issues.push({
            level: 'error',
            message: `Dependency graph has a cycle: ${cycle.join(' -> ')}`,
        });
    }

    return {
        pass: issues.every((issue) => issue.level !== 'error'),
        issues,
        details: {
            checkedSystems: systemIds.length,
            maxLinesObserved,
        },
    };
}
