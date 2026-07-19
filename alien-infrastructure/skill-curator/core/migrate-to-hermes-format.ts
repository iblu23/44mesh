/**
 * Migration helper: Convert existing SKILL.md files to the Hermes SKILL.md
 * standard with metadata.hermes.* fields and ≤60-char descriptions.
 *
 * Usage:
 *   npx tsx alien-infrastructure/skill-curator/core/migrate-to-hermes-format.ts
 *
 * This script is idempotent — safe to run multiple times.
 */

import { readdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

// ── Types ─────────────────────────────────────────────────────────────

interface HermesMetadata {
  tags: string[];
  category: string;
  related_skills: string[];
}

interface SkillFrontmatter {
  name: string;
  description: string;
  version?: string;
  builtin?: boolean;
  metadata?: {
    hermes?: HermesMetadata;
  };
  [key: string]: unknown;
}

// ── Configuration ─────────────────────────────────────────────────────

interface MigrationRule {
  /** If no description is set or if the current one exceeds 60 chars,
   *  replace with this concise version. */
  overrideDescription?: string;
  hermes: HermesMetadata;
  builtin?: boolean;
}

const MIGRATION_RULES: Record<string, MigrationRule> = {
  'alien-design': {
    overrideDescription: 'Glassmorphism UI design with DESIGN.md tokens and 3D.',
    builtin: true,
    hermes: {
      tags: ['design', 'ui', 'glassmorphism', '3d', 'tailwindcss'],
      category: 'core',
      related_skills: ['alien-engineering', 'alien-performance'],
    },
  },
  'alien-engineering': {
    overrideDescription: 'Full-stack SSR/ISR with Drizzle ORM and Next.js App Router.',
    builtin: true,
    hermes: {
      tags: ['engineering', 'backend', 'drizzle', 'nextjs', 'ssr'],
      category: 'core',
      related_skills: ['alien-design', 'alien-performance', 'alien-security'],
    },
  },
  'alien-medical': {
    overrideDescription: 'Medical UX, YMYL E-E-A-T, and patient content for ALIEN.',
    builtin: true,
    hermes: {
      tags: ['medical', 'compliance', 'gdpr', 'hipaa', 'ymyl'],
      category: 'core',
      related_skills: ['alien-security', 'alien-design'],
    },
  },
  'alien-performance': {
    overrideDescription: 'Core Web Vitals, WebGL modes, and Lighthouse optimization.',
    builtin: true,
    hermes: {
      tags: ['performance', 'web-vitals', 'lighthouse', 'webgl', 'caching'],
      category: 'core',
      related_skills: ['alien-engineering', 'alien-design'],
    },
  },
  'alien-security': {
    overrideDescription: 'WAF, JWT/Argon2, RBAC, PII redaction, and GDPR/HIPAA.',
    builtin: true,
    hermes: {
      tags: ['security', 'waf', 'authentication', 'gdpr', 'hipaa'],
      category: 'core',
      related_skills: ['alien-engineering', 'alien-medical'],
    },
  },
  'antigravity-orchestrator': {
    overrideDescription: 'Multi-step task coordination with sub-agent orchestration.',
    hermes: {
      tags: ['orchestration', 'multi-step', 'validation', 'browser'],
      category: 'core',
      related_skills: ['alien-engineering', 'alien-design'],
    },
  },
  'obsidian-second-brain': {
    overrideDescription: '44-command vault for thinking, research, and capture.',
    hermes: {
      tags: ['obsidian', 'vault', 'knowledge', 'research', 'pkm'],
      category: 'intelligence',
      related_skills: ['memory-manage', 'alien-engineering'],
    },
  },
  'ui-figma-pipeline': {
    overrideDescription: 'Figma sync, token normalization, and design snapshots.',
    hermes: {
      tags: ['figma', 'design-tokens', 'pipeline', 'stitch-mcp'],
      category: 'infrastructure',
      related_skills: ['alien-design', 'alien-engineering'],
    },
  },
  'skill-manage': {
    overrideDescription: 'Create, update, and delete skills autonomously.',
    hermes: {
      tags: ['skills', 'evolution', 'self-improvement'],
      category: 'core',
      related_skills: ['alien-engineering', 'memory-manage'],
    },
  },
  'memory-manage': {
    overrideDescription: 'Manage persistent memory and context across turns.',
    hermes: {
      tags: ['memory', 'context', 'persistence'],
      category: 'core',
      related_skills: ['skill-manage'],
    },
  },
  'plugin-dev': {
    overrideDescription: 'Develop and integrate ALIEN plugins and extensions.',
    hermes: {
      tags: ['plugins', 'extensions', 'development'],
      category: 'custom',
      related_skills: ['alien-engineering'],
    },
  },
  'mcp-catalog': {
    overrideDescription: 'Catalog and manage MCP tools and integrations.',
    hermes: {
      tags: ['mcp', 'catalog', 'tools', 'integrations'],
      category: 'infrastructure',
      related_skills: ['alien-engineering'],
    },
  },
};

const DESCRIPTION_MAX_LENGTH = 60;
const YAML_FRONTMATTER_RE = /^---\n([\s\S]*?)\n---\n/;
const SKILL_DIRECTORY_RE = /^[a-z0-9-]+$/;

// ── Parser ────────────────────────────────────────────────────────────

function parseFrontmatter(yamlBlock: string): SkillFrontmatter {
  const result: SkillFrontmatter = { name: '', description: '' };

  for (const line of yamlBlock.split('\n')) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;

    const colonIdx = trimmed.indexOf(':');
    if (colonIdx === -1) continue;

    const key = trimmed.slice(0, colonIdx).trim();
    let value: unknown = trimmed.slice(colonIdx + 1).trim();

    // Remove quotes
    if (typeof value === 'string') {
      if ((value.startsWith('"') && value.endsWith('"')) ||
          (value.startsWith("'") && value.endsWith("'"))) {
        value = value.slice(1, -1);
      }
    }

    if (value === 'true') value = true;
    if (value === 'false') value = false;

    // Parse array
    if (typeof value === 'string' && value.startsWith('[') && value.endsWith(']')) {
      value = value.slice(1, -1).split(',').map((s) =>
        s.trim().replace(/^["']|["']$/g, ''),
      ).filter(Boolean);
    }

    // Parse nested metadata
    if (key === 'metadata') {
      // Metadata is complex — skip for now; we replace it fully
      continue;
    }

    (result as Record<string, unknown>)[key] = value;
  }

  return result;
}

function buildFrontmatter(parsed: SkillFrontmatter, rule: MigrationRule): string {
  const lines: string[] = ['---'];
  lines.push(`name: ${parsed.name}`);
  lines.push(`description: ${rule.overrideDescription ?? parsed.description}`);
  lines.push(`version: ${parsed.version ?? '1.0.0'}`);

  if (rule.builtin) {
    lines.push('builtin: true');
  }

  // Hermes metadata block
  lines.push('metadata:');
  lines.push('  hermes:');
  lines.push(`    tags: [${rule.hermes.tags.join(', ')}]`);
  lines.push(`    category: ${rule.hermes.category}`);
  lines.push(`    related_skills: [${rule.hermes.related_skills.join(', ')}]`);

  lines.push('---');
  return lines.join('\n');
}

// ── Migration ─────────────────────────────────────────────────────────

async function migrateSkill(skillsDir: string, name: string): Promise<boolean> {
  const mdPath = join(skillsDir, name, 'SKILL.md');
  let raw: string;

  try {
    raw = await readFile(mdPath, 'utf-8');
  } catch {
    return false; // No SKILL.md found
  }

  const rule = MIGRATION_RULES[name];
  if (!rule) {
    console.log(`  ⏭️  No migration rule for "${name}" — skipping.`);
    return false;
  }

  // Parse existing frontmatter
  const match = raw.match(YAML_FRONTMATTER_RE);
  if (!match) {
    console.log(`  ⚠️  No valid frontmatter in "${name}" — skipping.`);
    return false;
  }

  const parsed = parseFrontmatter(match[1]);
  const newFrontmatter = buildFrontmatter(parsed, rule);

  // Replace frontmatter
  const body = raw.slice(match[0].length);
  const migrated = newFrontmatter + '\n' + body;

  if (migrated === raw) {
    console.log(`  ✅ "${name}" — already up to date.`);
    return false;
  }

  await writeFile(mdPath, migrated, 'utf-8');
  console.log(`  ✨ "${name}" — migrated successfully.`);
  return true;
}

// ── Main ──────────────────────────────────────────────────────────────

async function main(): Promise<void> {
  const skillsDir = resolve(process.cwd(), '.agents', 'skills');
  console.log(`\n🔍 Scanning skills in: ${skillsDir}\n`);

  const entries = await readdir(skillsDir, { withFileTypes: true });
  let migrated = 0;
  let skipped = 0;

  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    if (!SKILL_DIRECTORY_RE.test(entry.name)) {
      console.log(`  ⚠️  Skipping non-standard directory: "${entry.name}"`);
      skipped++;
      continue;
    }

    const changed = await migrateSkill(skillsDir, entry.name);
    if (changed) migrated++;
  }

  console.log(`\n📊 Summary: ${migrated} migrated, ${skipped} skipped\n`);

  // Validation summary
  console.log('📋 Description length check:');
  for (const [name, rule] of Object.entries(MIGRATION_RULES)) {
    const desc = rule.overrideDescription ?? '(no override)';
    const len = desc.length;
    const status = len <= DESCRIPTION_MAX_LENGTH ? '✅' : '❌ OVER LIMIT';
    console.log(`  ${status} "${name}": ${len} chars — "${desc}"`);
  }
}

main().catch((err) => {
  console.error('Migration failed:', err);
  process.exit(1);
});
