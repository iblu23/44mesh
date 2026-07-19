/**
 * ALIEN Plugin System — Discovery Sources
 *
 * Scans configured directories and package registries for plugin
 * manifests. Supports JSON (package.json / plugin.json) and YAML
 * (plugin.yaml) manifest formats.
 *
 * @module discovery/sources
 */

import type { PluginManifest, PluginDiscoverySource } from '../contracts/interfaces';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as os from 'node:os';

// ─── Logger shim (avoids circular dep with PluginManager) ──────────────────────

const log = {
  info: (msg: string, ...args: any[]) => console.log(`[plugin:discovery] ${msg}`, ...args),
  warn: (msg: string, ...args: any[]) => console.warn(`[plugin:discovery] ${msg}`, ...args),
  error: (msg: string, ...args: any[]) => console.error(`[plugin:discovery] ${msg}`, ...args),
};

// ─── Public API ────────────────────────────────────────────────────────────────

/**
 * Discover plugins from a single configured source.
 * Returns an array of valid PluginManifests. Invalid entries
 * are skipped with a logged warning rather than throwing.
 */
export async function discoverFromSource(
  source: PluginDiscoverySource,
): Promise<PluginManifest[]> {
  if (!source.enabled) {
    log.debug(`Source disabled: ${source.type}:${source.path}`);
    return [];
  }

  switch (source.type) {
    case 'user':
      return discoverFromDirectory(resolveUserPath(source.path));
    case 'project':
      return discoverFromDirectory(resolveProjectPath(source.path));
    case 'npm':
      return discoverFromNpm(source.path);
    case 'pip':
      return []; // Python-side discovery — handled by plugin_manager.py
    default:
      log.warn(`Unknown discovery source type: ${(source as any).type}`);
      return [];
  }
}

/**
 * Resolve a `~`-prefixed path to an absolute path under the user's home dir.
 */
function resolveUserPath(dir: string): string {
  if (dir.startsWith('~')) {
    return path.join(os.homedir(), dir.slice(1));
  }
  return path.resolve(dir);
}

/**
 * Resolve a project-relative path from the current working directory.
 */
function resolveProjectPath(dir: string): string {
  return path.resolve(process.cwd(), dir);
}

// ─── Directory Scanner ─────────────────────────────────────────────────────────

const MANIFEST_FILENAMES = ['package.json', 'plugin.json', 'plugin.yaml', 'plugin.yml'];

/**
 * Scan a directory for plugins. Each sub-directory is inspected for
 * manifest files. Returns all valid manifests found.
 */
async function discoverFromDirectory(dir: string): Promise<PluginManifest[]> {
  let entries: string[];

  try {
    entries = await fs.promises.readdir(dir, { withFileTypes: false });
  } catch (err: any) {
    if (err.code === 'ENOENT') {
      log.debug(`Directory does not exist, skipping: ${dir}`);
      return [];
    }
    log.warn(`Cannot read directory ${dir}: ${err.message}`);
    return [];
  }

  const results: PluginManifest[] = [];

  for (const entry of entries) {
    // Skip hidden files, node_modules, dot-directories
    if (entry.startsWith('.') || entry === 'node_modules') continue;

    const fullPath = path.join(dir, entry);
    let stat: fs.Stats;

    try {
      stat = await fs.promises.stat(fullPath);
    } catch {
      continue;
    }

    if (!stat.isDirectory()) continue;

    const manifest = await loadManifestFromDir(fullPath);
    if (manifest) {
      results.push(manifest);
    }
  }

  return results;
}

/**
 * Attempt to load a manifest from a plugin directory.
 * Tries each known filename in order. Returns null if none found
 * or if parsing fails.
 */
async function loadManifestFromDir(pluginDir: string): Promise<PluginManifest | null> {
  for (const filename of MANIFEST_FILENAMES) {
    const filePath = path.join(pluginDir, filename);

    try {
      await fs.promises.access(filePath, fs.constants.R_OK);
    } catch {
      continue;
    }

    try {
      if (filename.endsWith('.yaml') || filename.endsWith('.yml')) {
        return await parseYamlManifest(filePath, pluginDir);
      }
      return await parseJsonManifest(filePath, pluginDir);
    } catch (err: any) {
      log.warn(`Failed to parse manifest ${filePath}: ${err.message}`);
      return null;
    }
  }

  log.debug(`No manifest found in ${pluginDir}`);
  return null;
}

// ─── JSON Manifest Parser ──────────────────────────────────────────────────────

async function parseJsonManifest(filePath: string, pluginDir: string): Promise<PluginManifest | null> {
  const raw = await fs.promises.readFile(filePath, 'utf-8');
  let json: Record<string, any>;

  try {
    json = JSON.parse(raw);
  } catch {
    log.warn(`Invalid JSON in ${filePath}`);
    return null;
  }

  // Support both package.json (with "amcPlugin" nested key) and plugin.json
  const pkg = json.amcPlugin ? json.amcPlugin : json;

  return validateManifest(pkg, pluginDir, filePath);
}

// ─── YAML Manifest Parser ──────────────────────────────────────────────────────

/**
 * Minimal YAML parser for plugin manifests.
 * Avoids a runtime dependency on js-yaml; supports the subset of YAML
 * that plugin manifests typically use.
 *
 * Falls back to a line-by-line key-value parser for simple manifests.
 */
async function parseYamlManifest(filePath: string, pluginDir: string): Promise<PluginManifest | null> {
  const raw = await fs.promises.readFile(filePath, 'utf-8');

  let parsed: Record<string, any>;

  try {
    // Try dynamic import of js-yaml (optional peer dep)
    const yaml = await import('js-yaml');
    parsed = yaml.load(raw) as Record<string, any>;
  } catch {
    // Fallback: naive YAML key-value parser for simple manifests
    parsed = parseSimpleYaml(raw);
  }

  return validateManifest(parsed, pluginDir, filePath);
}

/**
 * Simple line-by-line YAML parser for manifests that don't use nested structures.
 * Supports scalar keys, arrays (with `- ` prefix), and inline strings.
 */
function parseSimpleYaml(raw: string): Record<string, any> {
  const result: Record<string, any> = {};
  const lines = raw.split('\n');

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;

    // Array item under a key
    if (trimmed.startsWith('- ')) {
      const val = trimmed.slice(2).trim();
      if (val) {
        if (!result._arrayItems) result._arrayItems = [];
        result._arrayItems.push(stripQuotes(val));
      }
      continue;
    }

    const colonIndex = trimmed.indexOf(':');
    if (colonIndex === -1) continue;

    const key = trimmed.slice(0, colonIndex).trim();
    let value: any = trimmed.slice(colonIndex + 1).trim();

    if (value === '') {
      // Could be a parent of following array items
      result[key] = [];
      continue;
    }

    value = stripQuotes(value);

    // Try boolean conversion
    if (value === 'true') value = true;
    else if (value === 'false') value = false;
    // Try number conversion
    else {
      const num = Number(value);
      if (!Number.isNaN(num) && value !== '') value = num;
    }

    // If we had collected array items, attach them
    if (result._arrayItems) {
      result[key] = result._arrayItems;
      delete result._arrayItems;
    } else {
      result[key] = value;
    }
  }

  return result;
}

function stripQuotes(s: string): string {
  if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
    return s.slice(1, -1);
  }
  return s;
}

// ─── NPM Discovery ─────────────────────────────────────────────────────────────

/**
 * Discover plugins installed as npm packages.
 * Scans node_modules for packages with an "amcPlugin" field in their package.json.
 *
 * NOTE: This is intentionally scoped. In a full implementation you would
 * also check the npm registry for packages tagged with "alien-plugin".
 */
async function discoverFromNpm(_scope: string): Promise<PluginManifest[]> {
  const results: PluginManifest[] = [];
  const nodeModulesPath = path.resolve(process.cwd(), 'node_modules');

  let entries: string[];
  try {
    entries = await fs.promises.readdir(nodeModulesPath, { withFileTypes: false });
  } catch {
    log.debug('No node_modules found, skipping npm discovery');
    return [];
  }

  // Check scoped packages (@scope/name) and unscoped packages
  for (const entry of entries) {
    if (entry.startsWith('@')) {
      const scopedPath = path.join(nodeModulesPath, entry);
      try {
        const scopedEntries = await fs.promises.readdir(scopedPath);
        for (const sub of scopedEntries) {
          const manifest = await tryLoadNpmManifest(path.join(scopedPath, sub));
          if (manifest) results.push(manifest);
        }
      } catch {
        continue;
      }
    } else {
      const manifest = await tryLoadNpmManifest(path.join(nodeModulesPath, entry));
      if (manifest) results.push(manifest);
    }
  }

  return results;
}

async function tryLoadNpmManifest(pkgDir: string): Promise<PluginManifest | null> {
  const pkgJsonPath = path.join(pkgDir, 'package.json');

  try {
    await fs.promises.access(pkgJsonPath, fs.constants.R_OK);
  } catch {
    return null;
  }

  try {
    const raw = await fs.promises.readFile(pkgJsonPath, 'utf-8');
    const json = JSON.parse(raw);

    if (!json.amcPlugin) return null;

    return validateManifest(json.amcPlugin, pkgDir, pkgJsonPath);
  } catch {
    return null;
  }
}

// ─── Validation ────────────────────────────────────────────────────────────────

/**
 * Validates a raw manifest object and returns a typed PluginManifest,
 * or null if the object fails validation.
 *
 * Required fields: id, name, version, description, entryPoint
 */
function validateManifest(
  raw: Record<string, any>,
  pluginDir: string,
  sourceFile: string,
): PluginManifest | null {
  if (!raw || typeof raw !== 'object') {
    log.warn(`Invalid manifest object in ${sourceFile}`);
    return null;
  }

  const id = raw.id;
  if (!id || typeof id !== 'string') {
    log.warn(`Manifest in ${sourceFile} missing required string field: id`);
    return null;
  }

  if (!raw.name || typeof raw.name !== 'string') {
    log.warn(`Manifest ${id} missing required string field: name`);
    return null;
  }

  if (!raw.version || typeof raw.version !== 'string') {
    log.warn(`Manifest ${id} missing required string field: version`);
    return null;
  }

  if (!raw.description || typeof raw.description !== 'string') {
    log.warn(`Manifest ${id} missing required string field: description`);
    return null;
  }

  if (!raw.entryPoint || typeof raw.entryPoint !== 'string') {
    log.warn(`Manifest ${id} missing required string field: entryPoint`);
    return null;
  }

  // Resolve relative entry points
  let entryPoint = raw.entryPoint;
  if (!path.isAbsolute(entryPoint)) {
    entryPoint = path.resolve(pluginDir, entryPoint);
  }

  const manifest: PluginManifest = {
    id,
    name: raw.name,
    version: raw.version,
    description: raw.description,
    entryPoint,
    author: typeof raw.author === 'string' ? raw.author : undefined,
    license: typeof raw.license === 'string' ? raw.license : undefined,
    hooks: Array.isArray(raw.hooks) ? raw.hooks.filter((h: any) => typeof h === 'string') : undefined,
    tools: Array.isArray(raw.tools) ? raw.tools.filter((t: any) => typeof t === 'string') : undefined,
    requires: Array.isArray(raw.requires) ? raw.requires.filter((r: any) => typeof r === 'string') : undefined,
    priority: typeof raw.priority === 'number' ? raw.priority : undefined,
  };

  return manifest;
}
