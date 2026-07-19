import { readdir, readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { createHash } from 'node:crypto';

export interface SkillIndexEntry {
  name: string;
  description: string;
  category: string;
  version: string;
  builtin: boolean;
  path: string;
  tags: string[];
  contentHash: string;
  lastModified: string;
}

const YAML_FRONTMATTER_RE = /^---\n([\s\S]*?)\n---\n/;
const BUILTIN_CATEGORIES = new Set(['core', 'security', 'infrastructure']);
const BUILTIN_SKILL_NAMES = new Set([
  'alien-engineering',
  'alien-security',
  'alien-design',
  'alien-medical',
  'alien-performance',
]);
const CATEGORY_ORDER = ['core', 'intelligence', 'infrastructure', 'custom'];

export class SkillIndex {
  private index: Map<string, SkillIndexEntry> = new Map();
  private initialized = false;

  // ── Public API ──────────────────────────────────────────────────────

  async rebuild(skillsDir: string): Promise<void> {
    this.index.clear();
    const dir = resolve(skillsDir);
    const entries = await readdir(dir, { withFileTypes: true });

    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      const skillPath = join(dir, entry.name, 'SKILL.md');
      try {
        const raw = await readFile(skillPath, 'utf-8');
        const parsed = this.parseSkillFile(raw, skillPath);
        if (parsed) {
          this.index.set(parsed.name, parsed);
        }
      } catch {
        // SKILL.md missing or unreadable — skip this directory
        continue;
      }
    }

    this.initialized = true;
  }

  async getEntry(name: string): Promise<SkillIndexEntry | undefined> {
    await this.ensureInitialized();
    return this.index.get(name);
  }

  async search(query: string): Promise<SkillIndexEntry[]> {
    await this.ensureInitialized();
    const lower = query.toLowerCase();
    const results: SkillIndexEntry[] = [];

    for (const entry of this.index.values()) {
      if (
        entry.name.toLowerCase().includes(lower) ||
        entry.description.toLowerCase().includes(lower) ||
        entry.tags.some((t) => t.toLowerCase().includes(lower)) ||
        entry.category.toLowerCase().includes(lower)
      ) {
        results.push(entry);
      }
    }

    return results;
  }

  async getByCategory(category: string): Promise<SkillIndexEntry[]> {
    await this.ensureInitialized();
    return Array.from(this.index.values()).filter(
      (e) => e.category === category,
    );
  }

  async getProgressiveIndex(): Promise<
    { name: string; description: string; category: string }[]
  > {
    await this.ensureInitialized();
    return Array.from(this.index.values())
      .sort((a, b) => {
        const aOrder = CATEGORY_ORDER.indexOf(a.category);
        const bOrder = CATEGORY_ORDER.indexOf(b.category);
        if (aOrder !== bOrder) return aOrder - bOrder;
        return a.name.localeCompare(b.name);
      })
      .map(({ name, description, category }) => ({
        name,
        description,
        category,
      }));
  }

  async upsert(entry: SkillIndexEntry): Promise<void> {
    this.index.set(entry.name, entry);
  }

  async remove(name: string): Promise<boolean> {
    return this.index.delete(name);
  }

  async listAll(): Promise<SkillIndexEntry[]> {
    await this.ensureInitialized();
    return Array.from(this.index.values());
  }

  async clear(): Promise<void> {
    this.index.clear();
    this.initialized = false;
  }

  // ── Parsing Helpers ─────────────────────────────────────────────────

  private parseSkillFile(
    raw: string,
    path: string,
  ): SkillIndexEntry | null {
    const match = raw.match(YAML_FRONTMATTER_RE);
    if (!match) return null;

    const frontmatter = this.parseYaml(match[1]);
    const name = (frontmatter.name ?? '').trim();
    if (!name) return null;

    const description = (frontmatter.description ?? '').trim();
    const meta = frontmatter.metadata ?? {};
    const hermes = meta.hermes ?? {};
    const tags: string[] = Array.isArray(hermes.tags) ? hermes.tags : [];
    const category: string =
      (hermes.category as string) ??
      (frontmatter.category as string) ??
      this.inferCategory(name);
    const version: string =
      (frontmatter.version as string) ?? '1.0.0';
    const builtin: boolean =
      (frontmatter.builtin as boolean) ??
      BUILTIN_SKILL_NAMES.has(name) ||
      BUILTIN_CATEGORIES.has(category);

    return {
      name,
      description,
      category,
      version,
      builtin,
      path,
      tags,
      contentHash: this.hashContent(raw),
      lastModified: new Date().toISOString(),
    };
  }

  private inferCategory(name: string): string {
    if (name.startsWith('alien-')) return 'core';
    if (name.startsWith('skill-')) return 'intelligence';
    return 'custom';
  }

  private parseYaml(yaml: string): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    const lines = yaml.split('\n');

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;

      const colonIdx = trimmed.indexOf(':');
      if (colonIdx === -1) continue;

      const key = trimmed.slice(0, colonIdx).trim();
      let value: unknown = trimmed.slice(colonIdx + 1).trim();

      // Remove surrounding quotes
      if (
        typeof value === 'string' &&
        value.startsWith('"') &&
        value.endsWith('"')
      ) {
        value = value.slice(1, -1);
      }
      if (
        typeof value === 'string' &&
        value.startsWith("'") &&
        value.endsWith("'")
      ) {
        value = value.slice(1, -1);
      }

      // Parse nested metadata block
      if (key === 'metadata') {
        const nestedStart = lines.indexOf(line) + 1;
        result[key] = this.parseNestedYaml(lines.slice(nestedStart));
        continue;
      }

      // Parse array values like `tags: [skills, evolution]`
      if (
        typeof value === 'string' &&
        value.startsWith('[') &&
        value.endsWith(']')
      ) {
        value = value
          .slice(1, -1)
          .split(',')
          .map((s) => s.trim().replace(/^["']|["']$/g, ''))
          .filter(Boolean);
      }

      // Parse boolean
      if (value === 'true') value = true;
      if (value === 'false') value = false;

      // Skip empty values
      if (value === '' || value === null) continue;

      result[key] = value;
    }

    return result;
  }

  private parseNestedYaml(lines: string[]): Record<string, unknown> {
    const result: Record<string, unknown> = {};

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      const colonIdx = trimmed.indexOf(':');
      if (colonIdx === -1) continue;

      // Handle indented blocks (2+ spaces prefix means nested)
      const indentMatch = line.match(/^(\s+)/);
      if (!indentMatch) break; // back to top-level

      const key = trimmed.slice(0, colonIdx).trim();
      let value: unknown = trimmed.slice(colonIdx + 1).trim();

      if (value === 'true') value = true;
      if (value === 'false') value = false;

      if (
        typeof value === 'string' &&
        value.startsWith('[') &&
        value.endsWith(']')
      ) {
        value = value
          .slice(1, -1)
          .split(',')
          .map((s) => s.trim().replace(/^["']|["']$/g, ''))
          .filter(Boolean);
      }

      if (
        typeof value === 'string' &&
        value.startsWith('"') &&
        value.endsWith('"')
      ) {
        value = value.slice(1, -1);
      }

      result[key] = value;
    }

    return result;
  }

  private hashContent(content: string): string {
    return createHash('sha256').update(content, 'utf-8').digest('hex').slice(0, 16);
  }

  private async ensureInitialized(): Promise<void> {
    if (!this.initialized) {
      throw new Error(
        'SkillIndex not initialized. Call rebuild(skillsDir) first.',
      );
    }
  }
}
