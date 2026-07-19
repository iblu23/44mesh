import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

interface ValidationIssue {
    level: 'error' | 'warning';
    message: string;
    file?: string;
}

interface ValidationReport {
    pass: boolean;
    issues: ValidationIssue[];
    checkedAgents: number;
}

const DISALLOWED_TOKENS = [
    'ALIEN',
    'globalThis',
    'process.env',
    'fullContext',
    'RuntimeContext',
    'GlobalContext',
];

function isValidExecuteSignature(content: string): boolean {
    if (!content.includes('execute')) {
        return false;
    }
    return content.includes('InputContext') && content.includes('SystemsBinding');
}

function getImports(content: string): string[] {
    const imports = content.matchAll(/from\s+['"]([^'"]+)['"]/g);
    return [...imports].map((match) => match[1]);
}

async function validateAgentModule(path: string): Promise<ValidationIssue[]> {
    const issues: ValidationIssue[] = [];
    const content = await readFile(path, 'utf8');

    for (const token of DISALLOWED_TOKENS) {
        if (content.includes(token)) {
            issues.push({
                level: 'error',
                message: `Disallowed token detected: ${token}`,
                file: path,
            });
        }
    }

    if (!isValidExecuteSignature(content)) {
        issues.push({
            level: 'error',
            message: 'Missing required stateless execute(context, systems) signature',
            file: path,
        });
    }

    const imports = getImports(content);
    for (const specifier of imports) {
        const looksLikeOtherAgentImport =
            specifier.includes('/core/') ||
            specifier.includes('/specialists/') ||
            specifier.includes('/subagents/');

        if (specifier.startsWith('..') && looksLikeOtherAgentImport) {
            issues.push({
                level: 'error',
                message: `Cross-agent direct coupling import detected: ${specifier}`,
                file: path,
            });
        }
    }

    return issues;
}

export async function validateAgentDecoupling(): Promise<ValidationReport> {
    const base = join(process.cwd(), 'alien-agents');
    const groups = ['core', 'specialists', 'subagents'];
    const issues: ValidationIssue[] = [];
    let checked = 0;

    for (const group of groups) {
        const dirents = await (
            await import('node:fs/promises')
        ).readdir(join(base, group), { withFileTypes: true });
        for (const entry of dirents) {
            if (!entry.isDirectory()) {
                continue;
            }
            const modulePath = join(base, group, entry.name, 'index.ts');
            const contractPath = join(base, group, entry.name, 'contract.json');
            checked += 1;

            try {
                await readFile(contractPath, 'utf8');
            } catch {
                issues.push({
                    level: 'error',
                    message: 'Missing contract.json',
                    file: contractPath,
                });
            }

            issues.push(...(await validateAgentModule(modulePath)));
        }
    }

    return {
        pass: issues.every((issue) => issue.level !== 'error'),
        issues,
        checkedAgents: checked,
    };
}
