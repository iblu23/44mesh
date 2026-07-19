// ── Tool Auto-Discovery ──────────────────────────────────────────────────────
// Scans directories for tool definitions and automatically registers them
// with the ToolRegistry. Supports both direct .ts/.py file scanning and
// package-based discovery via exported `registerTools(registry)` functions.
// ──────────────────────────────────────────────────────────────────────────────

import * as fs from 'node:fs';
import * as path from 'node:path';
import type { ToolDefinition } from '../contracts/interfaces';

// ── Logger ────────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[tool-discovery] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[tool-discovery] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[tool-discovery] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.TOOL_DISCOVERY_DEBUG) console.error(`[tool-discovery] DEBUG: ${msg}`, ...args);
  },
};

// ── Result Types ──────────────────────────────────────────────────────────────

export interface ToolDiscoveryResult {
  filePath: string;
  tools: ToolDefinition[];
  errors: string[];
}

export interface DiscoverySummary {
  totalFiles: number;
  totalTools: number;
  totalErrors: number;
  results: ToolDiscoveryResult[];
}

// ── Auto-Discovery ────────────────────────────────────────────────────────────

export class AutoDiscovery {
  private scannedPaths = new Set<string>();

  /**
   * Scan a directory for tool definition files (*.ts, *.py).
   * Attempts to import each file and collect top-level tool registrations.
   */
  async scanDirectory(dirPath: string): Promise<ToolDefinition[]> {
    const absPath = path.resolve(dirPath);

    if (!fs.existsSync(absPath)) {
      log.debug(`Directory not found: ${absPath}`);
      return [];
    }

    if (this.scannedPaths.has(absPath)) {
      log.debug(`Already scanned: ${absPath}`);
      return [];
    }

    this.scannedPaths.add(absPath);

    const results: ToolDefinition[] = [];
    const entries = fs.readdirSync(absPath, { withFileTypes: true });

    for (const entry of entries) {
      const fullPath = path.join(absPath, entry.name);

      if (entry.isDirectory()) {
        // Skip node_modules, .git, hidden dirs
        if (entry.name.startsWith('.') || entry.name === 'node_modules') continue;

        // Recursively scan subdirectories
        const subResults = await this.scanDirectory(fullPath);
        results.push(...subResults);
      } else if (entry.isFile()) {
        const ext = path.extname(entry.name).toLowerCase();

        if (ext === '.ts' || ext === '.js' || ext === '.mjs') {
          const toolResults = await this.scanFile(fullPath);
          results.push(...toolResults.tools);
        } else if (ext === '.py') {
          const toolResults = await this.scanPythonFile(fullPath);
          results.push(...toolResults.tools);
        }
      }
    }

    log.info(`Scanned ${absPath}: found ${results.length} tools`);
    return results;
  }

  /**
   * Scan a package for tool exports.
   * Looks for an exported `registerTools(registry)` function.
   */
  async scanPackage(packageName: string): Promise<ToolDefinition[]> {
    log.debug(`Scanning package: ${packageName}`);

    try {
      // Dynamic import — this works at runtime for local packages
      const pkg = await import(packageName);

      if (typeof pkg.registerTools === 'function') {
        // Create a temporary collector
        const collected: ToolDefinition[] = [];
        const mockRegistry = {
          register: (tool: ToolDefinition) => collected.push(tool),
          registerMany: (tools: ToolDefinition[]) => collected.push(...tools),
        };

        await pkg.registerTools(mockRegistry);
        log.info(`Package "${packageName}" registered ${collected.length} tools`);
        return collected;
      }

      // Also look for default export with tools array
      if (Array.isArray(pkg.default)) {
        log.info(`Package "${packageName}" exported ${pkg.default.length} tools as default`);
        return pkg.default as ToolDefinition[];
      }

      // Look for `tools` export
      if (Array.isArray(pkg.tools)) {
        log.info(`Package "${packageName}" exported ${pkg.tools.length} tools`);
        return pkg.tools as ToolDefinition[];
      }
    } catch (err) {
      log.warn(`Failed to scan package "${packageName}": ${(err as Error).message}`);
    }

    return [];
  }

  /**
   * Scan a single file for tool definitions.
   */
  async scanFile(filePath: string): Promise<ToolDiscoveryResult> {
    const result: ToolDiscoveryResult = {
      filePath,
      tools: [],
      errors: [],
    };

    try {
      const content = fs.readFileSync(filePath, 'utf-8');

      // Parse tool definitions from the file content
      const tools = this.parseToolDefinitions(filePath, content);
      result.tools.push(...tools);

      // If this looks like a tool module, try dynamic import
      if (tools.length === 0 && this.looksLikeToolModule(content)) {
        try {
          const mod = await import(filePath);
          const extracted = this.extractToolsFromModule(mod, filePath);
          result.tools.push(...extracted);
        } catch (importErr) {
          // Dynamic import may fail for various reasons; that's ok
          log.debug(`Could not dynamically import ${filePath}: ${(importErr as Error).message}`);
        }
      }
    } catch (err) {
      result.errors.push(`Failed to read ${filePath}: ${(err as Error).message}`);
      log.warn(`Error scanning ${filePath}: ${(err as Error).message}`);
    }

    return result;
  }

  /**
   * Scan a Python file for tool definitions.
   * Uses regex to detect tool decorators/registrations.
   */
  async scanPythonFile(filePath: string): Promise<ToolDiscoveryResult> {
    const result: ToolDiscoveryResult = {
      filePath,
      tools: [],
      errors: [],
    };

    try {
      const content = fs.readFileSync(filePath, 'utf-8');

      // Python tool patterns: @tool, registry.register(), tool_def = {...}
      const toolMatches = content.matchAll(/@tool\s*\n\s*def\s+(\w+)/g);
      for (const match of toolMatches) {
        const name = match[1];
        result.tools.push({
          name,
          description: `Python tool: ${name} (from ${path.basename(filePath)})`,
          parameters: {},
          handler: async () => ({
            message: `Python tool "${name}" requires manual import. File: ${filePath}`,
            pythonFile: filePath,
          }),
          platforms: ['cli', 'agent'],
        });
      }

      // Also check for registry.register() calls
      const registerMatches = content.matchAll(/registry\.register\(\s*\{?\s*['"]name['"]:\s*['"]([^'"]+)['"]/g);
      for (const match of registerMatches) {
        const name = match[1];
        // Avoid duplicates
        if (!result.tools.some((t) => t.name === name)) {
          result.tools.push({
            name,
            description: `Python registered tool: ${name} (from ${path.basename(filePath)})`,
            parameters: {},
            handler: async () => ({
              message: `Python tool "${name}" requires manual import. File: ${filePath}`,
              pythonFile: filePath,
            }),
            platforms: ['cli', 'agent'],
          });
        }
      }
    } catch (err) {
      result.errors.push(`Failed to read Python file ${filePath}: ${(err as Error).message}`);
    }

    return result;
  }

  /**
   * Generate a markdown index of all discovered tools.
   * Useful for documentation and debugging.
   */
  async generateToolIndex(discovered: ToolDefinition[]): Promise<string> {
    const lines: string[] = [];
    lines.push('# Tool Discovery Index');
    lines.push('');
    lines.push(`Generated: ${new Date().toISOString()}`);
    lines.push(`Total tools: ${discovered.length}`);
    lines.push('');

    // Group by toolset
    const grouped = new Map<string, ToolDefinition[]>();
    for (const tool of discovered) {
      const group = tool.toolset ?? 'uncategorized';
      if (!grouped.has(group)) grouped.set(group, []);
      grouped.get(group)!.push(tool);
    }

    for (const [group, tools] of grouped) {
      lines.push(`## ${group}`);
      lines.push('');
      lines.push('| Name | Description | Read-Only | Platforms |');
      lines.push('|------|-------------|-----------|-----------|');

      for (const tool of tools.sort((a, b) => a.name.localeCompare(b.name))) {
        const platforms = tool.platforms?.join(', ') ?? 'all';
        const readOnly = tool.isReadOnly ? 'Yes' : 'No';
        lines.push(`| ${tool.name} | ${tool.description} | ${readOnly} | ${platforms} |`);
      }
      lines.push('');
    }

    // Parameters summary
    lines.push('## Detailed Parameters');
    lines.push('');
    for (const tool of discovered.sort((a, b) => a.name.localeCompare(b.name))) {
      const paramCount = Object.keys(tool.parameters).length;
      if (paramCount > 0) {
        lines.push(`### ${tool.name}`);
        lines.push('');
        lines.push(`**Description:** ${tool.description}`);
        lines.push(`**Parameters:** ${paramCount}`);
        lines.push('```json');
        lines.push(JSON.stringify(tool.parameters, null, 2));
        lines.push('```');
        lines.push('');
      }
    }

    return lines.join('\n');
  }

  // ── Private ─────────────────────────────────────────────────────────────────

  /**
   * Parse tool definitions from file content using regex patterns.
   */
  private parseToolDefinitions(filePath: string, content: string): ToolDefinition[] {
    const tools: ToolDefinition[] = [];
    const fileName = path.basename(filePath);

    // Pattern 1: `registry.register({ name: '...', ... })` 
    const registerPattern = /registry\.register\(\s*\{([\s\S]*?\})\s*\)/g;
    let match: RegExpExecArray | null;

    while ((match = registerPattern.exec(content)) !== null) {
      const block = match[1];
      const name = this.extractStringValue(block, 'name');
      const description = this.extractStringValue(block, 'description');
      const toolset = this.extractStringValue(block, 'toolset');
      const isReadOnlyStr = this.extractStringValue(block, 'isReadOnly');
      const platformsStr = this.extractStringValue(block, 'platforms');

      if (name) {
        tools.push({
          name,
          description: description ?? `Tool from ${fileName}`,
          parameters: {},  // Detailed param parsing would need AST
          handler: async () => ({
            message: `Discovered tool "${name}" from ${fileName}. Register a proper handler.`,
          }),
          toolset: toolset ?? undefined,
          isReadOnly: isReadOnlyStr === 'true',
          platforms: platformsStr ? this.parseArrayString(platformsStr) : undefined,
        });
      }
    }

    // Pattern 2: Export const toolDef: ToolDefinition = { name: '...', ... }
    const exportPattern = /export\s+(?:const|let|var)\s+\w+\s*[=:]\s*\{([\s\S]*?\})\s*as\s+(?:const\s+)?ToolDefinition/g;
    while ((match = exportPattern.exec(content)) !== null) {
      const block = match[1];
      const name = this.extractStringValue(block, 'name');
      const description = this.extractStringValue(block, 'description');

      if (name && !tools.some((t) => t.name === name)) {
        tools.push({
          name,
          description: description ?? `Tool definition from ${fileName}`,
          parameters: {},
          handler: async () => ({
            message: `Discovered tool "${name}" from ${fileName}. Register a proper handler.`,
          }),
        });
      }
    }

    return tools;
  }

  /**
   * Extract a string value from a code block by key.
   */
  private extractStringValue(block: string, key: string): string | null {
    const regex = new RegExp(
      `['"]?${key}['"]?\\s*[:=]\\s*['"]([^'"]+)['"]`,
    );
    const match = regex.exec(block);
    return match ? match[1] : null;
  }

  /**
   * Parse a string array like "['vscode', 'cursor']" from code.
   */
  private parseArrayString(value: string): string[] {
    const items: string[] = [];
    const itemRegex = /['"]([^'"]+)['"]/g;
    let match: RegExpExecArray | null;
    while ((match = itemRegex.exec(value)) !== null) {
      items.push(match[1]);
    }
    return items;
  }

  /**
   * Heuristic check if a file looks like a tool module.
   */
  private looksLikeToolModule(content: string): boolean {
    const indicators = [
      /ToolDefinition/,
      /register\s*\(/,
      /handler\s*:/,
      /export\s+(?:async\s+)?function\s+handle/,
      /toolset\s*:/,
      /platforms\s*:/,
      /isReadOnly\s*:/,
    ];

    return indicators.some((pattern) => pattern.test(content));
  }

  /**
   * Extract tools from a dynamically imported module.
   */
  private extractToolsFromModule(mod: Record<string, unknown>, filePath: string): ToolDefinition[] {
    const tools: ToolDefinition[] = [];
    const fileName = path.basename(filePath);

    // Look for export named 'tools' (array)
    if (Array.isArray(mod.tools)) {
      for (const tool of mod.tools) {
        if (this.isValidToolShape(tool)) {
          tools.push(tool as ToolDefinition);
        }
      }
    }

    // Look for export named 'toolDefinitions' (array)
    if (Array.isArray(mod.toolDefinitions)) {
      for (const tool of mod.toolDefinitions) {
        if (this.isValidToolShape(tool)) {
          tools.push(tool as ToolDefinition);
        }
      }
    }

    // Look for default export (could be a single tool or array)
    if (mod.default) {
      if (Array.isArray(mod.default)) {
        for (const tool of mod.default) {
          if (this.isValidToolShape(tool)) {
            tools.push(tool as ToolDefinition);
          }
        }
      } else if (this.isValidToolShape(mod.default)) {
        tools.push(mod.default as ToolDefinition);
      }
    }

    // If no named export found, look for exported variables matching tool shape
    if (tools.length === 0) {
      for (const [key, value] of Object.entries(mod)) {
        if (key === 'default' || key === 'tools' || key === 'toolDefinitions') continue;
        if (this.isValidToolShape(value)) {
          tools.push(value as ToolDefinition);
        }
      }
    }

    log.debug(`Extracted ${tools.length} tools from ${fileName}`);
    return tools;
  }

  /**
   * Check if a value looks like a valid ToolDefinition.
   */
  private isValidToolShape(value: unknown): boolean {
    if (typeof value !== 'object' || value === null) return false;
    const obj = value as Record<string, unknown>;
    return (
      typeof obj.name === 'string' &&
      typeof obj.description === 'string' &&
      typeof obj.handler === 'function'
    );
  }

  /**
   * Clear the scanned paths cache.
   */
  resetScanCache(): void {
    this.scannedPaths.clear();
  }
}
