// ── MCP Catalog Manager ──────────────────────────────────────────────────────
// Curated catalog of MCP servers for one-click installation with medical-safe
// tool filtering. Supports manifest-based discovery, bootstrap commands,
// trust-level evaluation, and tool selection workflows.
// ──────────────────────────────────────────────────────────────────────────────

import * as fs from 'node:fs';
import * as path from 'node:path';
import * as util from 'node:util';
import { exec } from 'node:child_process';
import {
  type MCPCatalogEntry,
  type MCPServerConfig,
  type MCPTrustLevel,
} from '../contracts/interfaces';

const execAsync = util.promisify(exec);

// ── Logger ───────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-catalog] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-catalog] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-catalog] ERROR: ${msg}`, ...args),
};

// ── Catalog Manager ──────────────────────────────────────────────────────────

export class CatalogManager {
  private catalog: Map<string, MCPCatalogEntry> = new Map();
  private ready = false;

  /**
   * @param catalogDir - Directory containing catalog YAML/JSON manifest files
   * @param installedDir - Directory where installed MCP server configs are stored
   * @param toolsDir - Directory where MCP server source code is bootstrapped
   */
  constructor(
    private catalogDir: string = '',
    private installedDir: string = path.join(
      process.env.HOME || '/tmp',
      '.alien',
      'mcp-installed'
    ),
    private toolsDir: string = path.join(
      process.env.HOME || '/tmp',
      '.alien',
      'mcp-servers'
    )
  ) {
    // Ensure directories exist
    fs.mkdirSync(this.catalogDir, { recursive: true });
    fs.mkdirSync(this.installedDir, { recursive: true });
    fs.mkdirSync(this.toolsDir, { recursive: true });
  }

  // ── Catalog Loading ───────────────────────────────────────────────────────

  /**
   * Load catalog from the configured directory.
   * Supports:
   *   - catalog.yaml / catalog.yml
   *   - Individual .yaml/.json manifest files
   *   - optional-mcps/ subdirectory (community-contributed entries)
   */
  async loadCatalog(): Promise<void> {
    this.catalog.clear();
    log.info(`Loading MCP catalog from "${this.catalogDir}"...`);

    // First, try loading a unified catalog.yaml
    const yamlPaths = [
      path.join(this.catalogDir, 'catalog.yaml'),
      path.join(this.catalogDir, 'catalog.yml'),
    ];

    for (const yamlPath of yamlPaths) {
      if (fs.existsSync(yamlPath)) {
        await this.loadYamlCatalog(yamlPath);
      }
    }

    // Load individual manifest files (*.yaml, *.yml, *.json)
    if (fs.existsSync(this.catalogDir)) {
      const files = fs.readdirSync(this.catalogDir);
      for (const file of files) {
        const filePath = path.join(this.catalogDir, file);
        if (!fs.statSync(filePath).isFile()) continue;

        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          if (file === 'catalog.yaml' || file === 'catalog.yml') continue; // Already loaded
          await this.loadYamlCatalog(filePath);
        } else if (file.endsWith('.json')) {
          await this.loadJsonCatalog(filePath);
        }
      }
    }

    // Load from optional-mcps/ subdirectory
    const optionalDir = path.join(this.catalogDir, 'optional-mcps');
    if (fs.existsSync(optionalDir)) {
      const optionalFiles = fs.readdirSync(optionalDir);
      for (const file of optionalFiles) {
        const filePath = path.join(optionalDir, file);
        if (!fs.statSync(filePath).isFile()) continue;
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          await this.loadYamlCatalog(filePath);
        } else if (file.endsWith('.json')) {
          await this.loadJsonCatalog(filePath);
        }
      }
    }

    this.ready = true;
    log.info(`Loaded ${this.catalog.size} MCP catalog entries`);
  }

  /**
   * Load entries from a YAML file (parsed via simple JS or schema-aware).
   */
  private async loadYamlCatalog(filePath: string): Promise<void> {
    try {
      const content = fs.readFileSync(filePath, 'utf-8');

      // Use a basic YAML parser for the catalog format.
      // In production, replace with js-yaml or similar.
      const parsed = this.parseSimpleYaml(content);

      // Handle both single-entry and multi-entry formats
      const entries: MCPCatalogEntry[] = [];
      if (parsed.entries && Array.isArray(parsed.entries)) {
        entries.push(...parsed.entries);
      } else if (parsed.id) {
        entries.push(parsed as unknown as MCPCatalogEntry);
      }

      for (const entry of entries) {
        this.validateEntry(entry, filePath);
        this.catalog.set(entry.id, entry);
      }
    } catch (err) {
      log.error(`Failed to load catalog YAML "${filePath}": ${(err as Error).message}`);
    }
  }

  /**
   * Load entries from a JSON file.
   */
  private async loadJsonCatalog(filePath: string): Promise<void> {
    try {
      const content = fs.readFileSync(filePath, 'utf-8');
      const parsed = JSON.parse(content);

      const entries: MCPCatalogEntry[] = [];
      if (parsed.entries && Array.isArray(parsed.entries)) {
        entries.push(...parsed.entries);
      } else if (parsed.id) {
        entries.push(parsed as MCPCatalogEntry);
      }

      for (const entry of entries) {
        this.validateEntry(entry, filePath);
        this.catalog.set(entry.id, entry);
      }
    } catch (err) {
      log.error(`Failed to load catalog JSON "${filePath}": ${(err as Error).message}`);
    }
  }

  // ── Entry Installation ─────────────────────────────────────────────────────

  /**
   * Install a catalog entry: bootstrap dependencies, configure credentials,
   * probe available tools, and generate an MCPServerConfig.
   *
   * @param entryId - The catalog entry ID to install
   * @param toolFilter - Optional list of tools to enable (defaults to defaultEnabled)
   * @param credentials - Optional credentials (API keys, etc.)
   * @returns A fully-configured MCPServerConfig ready for MCPClientManager
   */
  async installEntry(
    entryId: string,
    toolFilter?: string[],
    credentials?: Record<string, string>
  ): Promise<MCPServerConfig> {
    const entry = this.catalog.get(entryId);
    if (!entry) throw new Error(`Catalog entry "${entryId}" not found`);

    log.info(`Installing MCP catalog entry "${entry.name}" (${entry.id})...`);

    // 1. Run bootstrap commands if specified
    if (entry.install?.bootstrap && entry.install.bootstrap.length > 0) {
      await this.runBootstrap(entry);
    }

    // 2. Run install command if specified
    if (entry.install?.command) {
      await this.runInstallCommand(entry);
    }

    // 3. Save entry manifest to installed dir
    const manifestPath = path.join(this.installedDir, `${entry.id}.json`);
    fs.writeFileSync(manifestPath, JSON.stringify(entry, null, 2));

    // 4. Build server config
    const config = this.buildServerConfig(entry, toolFilter, credentials);

    // 5. Save the generated config
    const configPath = path.join(this.installedDir, `${entry.id}-config.json`);
    fs.writeFileSync(configPath, JSON.stringify(config, null, 2));

    log.info(`Installed MCP entry "${entry.id}" successfully`);
    return config;
  }

  /**
   * Uninstall a catalog entry (remove config and optionally bootstrap).
   */
  async uninstallEntry(entryId: string, removeBootstrap = false): Promise<void> {
    const entry = this.catalog.get(entryId);
    if (!entry) throw new Error(`Catalog entry "${entryId}" not found`);

    log.info(`Uninstalling MCP entry "${entry.name}"...`);

    // Remove config
    const configPath = path.join(this.installedDir, `${entry.id}-config.json`);
    if (fs.existsSync(configPath)) fs.unlinkSync(configPath);

    const manifestPath = path.join(this.installedDir, `${entry.id}.json`);
    if (fs.existsSync(manifestPath)) fs.unlinkSync(manifestPath);

    // Remove bootstrap directory if desired
    if (removeBootstrap) {
      const bootstrapDir = path.join(this.toolsDir, entry.id);
      if (fs.existsSync(bootstrapDir)) {
        fs.rmSync(bootstrapDir, { recursive: true, force: true });
      }
    }

    log.info(`Uninstalled MCP entry "${entry.id}"`);
  }

  /**
   * Get all installed entry IDs.
   */
  getInstalledEntries(): string[] {
    if (!fs.existsSync(this.installedDir)) return [];

    return fs.readdirSync(this.installedDir)
      .filter((f) => f.endsWith('-config.json'))
      .map((f) => f.replace('-config.json', ''));
  }

  /**
   * Load a previously-installed config.
   */
  loadInstalledConfig(entryId: string): MCPServerConfig | null {
    const configPath = path.join(this.installedDir, `${entryId}-config.json`);
    if (!fs.existsSync(configPath)) return null;

    try {
      return JSON.parse(fs.readFileSync(configPath, 'utf-8')) as MCPServerConfig;
    } catch {
      return null;
    }
  }

  // ── Query Methods ──────────────────────────────────────────────────────────

  /**
   * Get a single catalog entry by ID.
   */
  getEntry(entryId: string): MCPCatalogEntry | undefined {
    return this.catalog.get(entryId);
  }

  /**
   * List all catalog entries.
   */
  listEntries(): MCPCatalogEntry[] {
    return Array.from(this.catalog.values());
  }

  /**
   * Search catalog entries by name, description, or id.
   */
  searchEntries(query: string): MCPCatalogEntry[] {
    const lower = query.toLowerCase();
    return Array.from(this.catalog.values()).filter(
      (entry) =>
        entry.id.toLowerCase().includes(lower) ||
        entry.name.toLowerCase().includes(lower) ||
        entry.description.toLowerCase().includes(lower)
    );
  }

  /**
   * Get entries by trust level.
   */
  getEntriesByTrustLevel(level: MCPTrustLevel): MCPCatalogEntry[] {
    return Array.from(this.catalog.values()).filter((e) => e.trustLevel === level);
  }

  /**
   * Get the trust level for an entry.
   */
  getTrustLevel(entryId: string): MCPTrustLevel | undefined {
    const entry = this.catalog.get(entryId);
    return entry?.trustLevel;
  }

  /**
   * Check if catalog has been loaded.
   */
  isReady(): boolean {
    return this.ready;
  }

  /**
   * Reload catalog from disk.
   */
  async reload(): Promise<void> {
    this.catalog.clear();
    this.ready = false;
    await this.loadCatalog();
  }

  // ── Private Methods ────────────────────────────────────────────────────────

  /**
   * Validate a catalog entry has the required fields.
   */
  private validateEntry(entry: MCPCatalogEntry, source: string): void {
    const errors: string[] = [];

    if (!entry.id) errors.push('Missing "id"');
    if (!entry.name) errors.push('Missing "name"');
    if (!entry.description) errors.push('Missing "description"');
    if (!entry.source) errors.push('Missing "source"');
    if (!entry.transport) errors.push('Missing "transport"');
    if (entry.transport === 'stdio' && !entry.command) errors.push('stdio transport requires "command"');
    if (entry.transport === 'http' && !entry.url) errors.push('http transport requires "url"');
    if (!entry.trustLevel) errors.push('Missing "trustLevel"');
    if (!entry.tools) errors.push('Missing "tools"');
    if (entry.manifestVersion === undefined) errors.push('Missing "manifestVersion"');

    if (errors.length > 0) {
      throw new Error(`Invalid catalog entry "${entry.id || 'unknown'}" in ${source}: ${errors.join(', ')}`);
    }
  }

  /**
   * Run bootstrap commands (e.g., git clone, pip install, npm install).
   */
  private async runBootstrap(entry: MCPCatalogEntry): Promise<void> {
    const bootstrapDir = path.join(this.toolsDir, entry.id);
    fs.mkdirSync(bootstrapDir, { recursive: true });

    for (const cmd of entry.install!.bootstrap!) {
      log.info(`Running bootstrap command for "${entry.id}": ${cmd}`);
      try {
        const { stdout, stderr } = await execAsync(cmd, {
          cwd: bootstrapDir,
          env: { ...process.env, HOME: process.env.HOME },
          timeout: 120000, // 2 min timeout
        });
        if (stdout) log.debug(`Bootstrap stdout: ${stdout.slice(0, 500)}`);
        if (stderr) log.debug(`Bootstrap stderr: ${stderr.slice(0, 500)}`);
      } catch (err) {
        throw new Error(`Bootstrap command failed for "${entry.id}": ${(err as Error).message}`);
      }
    }
  }

  /**
   * Run the install command (npx, pipx, etc.).
   */
  private async runInstallCommand(entry: MCPCatalogEntry): Promise<void> {
    const cmd = entry.install!.command!;
    const args = entry.install?.args ?? [];
    const fullCmd = [cmd, ...args].join(' ');

    log.info(`Running install command for "${entry.id}": ${fullCmd}`);
    try {
      const { stdout, stderr } = await execAsync(fullCmd, {
        env: { ...process.env, HOME: process.env.HOME },
        timeout: 120000,
      });
      if (stdout) log.debug(`Install stdout: ${stdout.slice(0, 500)}`);
      if (stderr) log.debug(`Install stderr: ${stderr.slice(0, 500)}`);
    } catch (err) {
      throw new Error(`Install command failed for "${entry.id}": ${(err as Error).message}`);
    }
  }

  /**
   * Build an MCPServerConfig from a catalog entry.
   */
  private buildServerConfig(
    entry: MCPCatalogEntry,
    toolFilter?: string[],
    credentials?: Record<string, string>
  ): MCPServerConfig {
    const config: MCPServerConfig = {
      name: entry.id,
      transport: entry.transport,
      command: entry.command,
      args: entry.args,
      url: entry.url,
      auth: entry.auth ?? 'none',
      enabled: true,
      supportsParallelToolCalls: true,
      tools: {
        include: toolFilter ?? entry.tools.defaultEnabled,
      },
      timeout: 30000,
      connectTimeout: 15000,
      idleTimeoutSeconds: 300,
    };

    // Apply credentials if provided
    if (credentials && entry.auth === 'api_key') {
      const apiKeyKey = Object.keys(credentials).find(
        (k) => k.toLowerCase().includes('key') || k.toLowerCase().includes('token')
      );
      if (apiKeyKey) {
        config.apiKey = credentials[apiKeyKey];
      }
      config.env = { ...config.env, ...credentials };
    }

    return config;
  }

  /**
   * Simple YAML parser for catalog files.
   * Supports: strings, numbers, booleans, arrays (inline: [a, b, c]),
   * nested objects, multi-line strings, and comments.
   * This is intentionally minimal — use js-yaml for production.
   */
  private parseSimpleYaml(content: string): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    const lines = content.split('\n');
    const stack: { indent: number; key: string; obj: Record<string, unknown> }[] = [
      { indent: -1, key: '', obj: result },
    ];

    for (const rawLine of lines) {
      // Strip comments
      const line = rawLine.replace(/\s*#.*$/, '').trimEnd();
      if (!line.trim() || line.trim().startsWith('#')) continue;

      const indent = line.search(/\S/);
      const trimmed = line.trim();

      // Determine if this is a key: value pair or list item
      if (trimmed.startsWith('- ')) {
        // List item
        const value = trimmed.slice(2).trim();
        // Find the parent object on the stack
        while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
          stack.pop();
        }
        const parent = stack[stack.length - 1].obj;
        const currentKey = stack[stack.length - 1].key;

        // If value contains ":", it's a nested object in the list
        if (value.includes(': ')) {
          const colonIdx = value.indexOf(': ');
          const subKey = value.slice(0, colonIdx).trim();
          const subValue = this.parseYamlValue(value.slice(colonIdx + 2).trim());
          if (!Array.isArray(parent[currentKey])) {
            parent[currentKey] = [];
          }
          const list = parent[currentKey] as Record<string, unknown>[];
          const lastItem = list.length > 0 ? list[list.length - 1] : null;
          if (lastItem && subValue === null) {
            // Adding property to the last list item
            lastItem[subKey] = this.parseYamlValue(value.slice(colonIdx + 2).trim());
          } else {
            const newItem: Record<string, unknown> = {};
            newItem[subKey] = subValue ?? {};
            // Check if there's more after the key
            const rest = value.slice(colonIdx + 2).trim();
            newItem[subKey] = this.parseYamlValue(rest) ?? {};
            list.push(newItem);
          }
        } else {
          // Simple list value
          if (!Array.isArray(parent[currentKey])) {
            parent[currentKey] = [];
          }
          (parent[currentKey] as unknown[]).push(this.parseYamlValue(value) ?? value);
        }
      } else {
        // Key-value pair
        const colonIdx = trimmed.indexOf(':');
        if (colonIdx === -1) continue;

        const key = trimmed.slice(0, colonIdx).trim();
        const valueStr = trimmed.slice(colonIdx + 1).trim();
        const value = this.parseYamlValue(valueStr);

        // Pop stack to correct indent level
        while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
          stack.pop();
        }

        const currentObj = stack[stack.length - 1].obj;

        if (value === null) {
          // Nested object starts
          const nested: Record<string, unknown> = {};
          currentObj[key] = nested;
          stack.push({ indent, key, obj: nested });
        } else {
          currentObj[key] = value;
        }
      }
    }

    return result;
  }

  /**
   * Parse a YAML value string into its typed equivalent.
   */
  private parseYamlValue(value: string): string | number | boolean | null {
    if (value === '' || value === undefined || value === null) return null;
    if (value === 'null' || value === '~') return null;
    if (value === 'true') return true;
    if (value === 'false') return false;
    if (/^\d+$/.test(value)) return parseInt(value, 10);
    if (/^\d+\.\d+$/.test(value)) return parseFloat(value);
    if (value.startsWith('[') && value.endsWith(']')) {
      // Simple inline array
      return value.slice(1, -1).split(',').map((s) => {
        const clean = s.trim().replace(/^["']|["']$/g, '');
        const parsed = this.parseYamlValue(clean);
        return parsed !== null ? parsed : clean;
      });
    }
    // String: remove surrounding quotes
    return value.replace(/^["']|["']$/g, '');
  }
}
