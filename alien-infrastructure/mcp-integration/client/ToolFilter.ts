// ── Tool Filter ──────────────────────────────────────────────────────────────
// Per-server tool filtering: include/exclude lists, medical-safe filtering,
// and name-prefix-based selection for the ALIEN MCP integration.
// ──────────────────────────────────────────────────────────────────────────────

import type {
  MCPToolDefinition,
  MCPServerConfig,
  ToolFilterConfig,
} from '../contracts/interfaces';

/**
 * ToolFilter provides static methods for filtering MCP tool definitions
 * based on include/exclude rules. This ensures that only medically-safe,
 * approved tools are exposed to the ALIEN mesh.
 */
export class ToolFilter {
  /**
   * Apply include/exclude filter to a list of available tools.
   *
   * Rules:
   * 1. If `include` is specified, ONLY those tools are returned (exclude is ignored).
   * 2. If only `exclude` is specified, all tools EXCEPT those excluded are returned.
   * 3. If neither is specified, all tools are returned unchanged.
   * 4. Tool names can be exact matches or glob-like prefix patterns (trailing `*`).
   * 5. Unknown tools in include/exclude lists are silently ignored.
   *
   * @param tools - Full list of tools from the MCP server
   * @param filter - Include/exclude configuration
   * @returns Filtered list of tools
   */
  static applyFilter(
    tools: MCPToolDefinition[],
    filter: ToolFilterConfig | null | undefined
  ): MCPToolDefinition[] {
    if (!filter) return [...tools];

    const include = this.normalizeList(filter.include);
    const exclude = this.normalizeList(filter.exclude);

    if (include.length === 0 && exclude.length === 0) {
      return [...tools];
    }

    if (include.length > 0) {
      // Include takes precedence: only return tools matching the include list
      return tools.filter((tool) => this.matchesList(tool.name, include));
    }

    // Exclude mode: return all tools except those in the exclude list
    return tools.filter((tool) => !this.matchesList(tool.name, exclude));
  }

  /**
   * Extract tool filter configuration from an MCPServerConfig.
   * Handles both structured and legacy formats.
   */
  static parseToolsFilter(config: MCPServerConfig): ToolFilterConfig {
    if (!config.tools) return {};

    const result: ToolFilterConfig = {};

    if (config.tools.include) {
      result.include = this.normalizeList(config.tools.include);
    }

    if (config.tools.exclude) {
      result.exclude = this.normalizeList(config.tools.exclude);
    }

    return result;
  }

  /**
   * Create a safely-wrapped tool name with server prefix.
   * Format: mcp_<server>_<tool>
   * This prevents naming collisions between different MCP servers.
   */
  static prefixToolName(serverName: string, toolName: string): string {
    const safeServer = serverName.replace(/[^a-zA-Z0-9_-]/g, '_').toLowerCase();
    const safeTool = toolName.replace(/[^a-zA-Z0-9_-]/g, '_').toLowerCase();
    return `mcp_${safeServer}_${safeTool}`;
  }

  /**
   * Strip the MCP prefix from a tool name to recover the original name.
   * Returns null if the name doesn't have a valid MCP prefix.
   */
  static stripPrefix(registeredName: string): { serverName: string; toolName: string } | null {
    const prefix = 'mcp_';
    if (!registeredName.startsWith(prefix)) return null;

    const rest = registeredName.slice(prefix.length);
    const firstUnderscore = rest.indexOf('_');
    if (firstUnderscore === -1) return null;

    return {
      serverName: rest.slice(0, firstUnderscore),
      toolName: rest.slice(firstUnderscore + 1),
    };
  }

  /**
   * Medical-safe tool filter: blocks tools with potentially dangerous capabilities
   * (e.g., executing arbitrary code, modifying system files, accessing PHI).
   *
   * Returns true if the tool is safe for medical use.
   */
  static isMedicalSafe(tool: MCPToolDefinition): boolean {
    const description = (tool.description || '').toLowerCase();
    const name = tool.name.toLowerCase();

    // Block tools that could compromise patient data or system integrity
    const blockedPatterns = [
      // System/file operations
      'execute_command', 'exec_command', 'shell_exec', 'run_shell',
      'delete_file', 'remove_file', 'unlink', 'rmdir',
      'chmod', 'chown', 'mkfs', 'format',
      // Database write operations that could corrupt data
      'drop_table', 'truncate', 'delete_from', 'update_without_where',
      // Network scanning
      'port_scan', 'network_scan', 'vulnerability_scan',
      // Privilege escalation
      'sudo', 'su_exec', 'become_user',
    ];

    if (blockedPatterns.some((p) => name.includes(p) || description.includes(p))) {
      return false;
    }

    // Block tools with dangerous description keywords
    const dangerousKeywords = [
      'execute arbitrary', 'remote code execution', 'shell injection',
      'delete permanently', 'irreversible', 'bypass security',
    ];

    if (dangerousKeywords.some((kw) => description.includes(kw))) {
      return false;
    }

    return true;
  }

  /**
   * Apply medical safety filter in addition to include/exclude rules.
   * This is the comprehensive filtering method used by MCPClientManager.
   */
  static applyFullFilter(
    tools: MCPToolDefinition[],
    filter: ToolFilterConfig | null | undefined,
    medicalSafeOnly = true
  ): MCPToolDefinition[] {
    let result = this.applyFilter(tools, filter);

    if (medicalSafeOnly) {
      result = result.filter((tool) => this.isMedicalSafe(tool));
    }

    return result;
  }

  // ── Private Helpers ──────────────────────────────────────────────────────

  /**
   * Normalize a filter list to string array, handling undefined and single values.
   */
  private static normalizeList(list: string | string[] | undefined): string[] {
    if (!list) return [];
    if (Array.isArray(list)) return list.filter((item) => typeof item === 'string' && item.length > 0);
    return [list];
  }

  /**
   * Check if a tool name matches any entry in a filter list.
   * Supports exact match and suffix wildcard (trailing `*`).
   */
  private static matchesList(toolName: string, list: string[]): boolean {
    return list.some((entry) => {
      if (entry.endsWith('*')) {
        // Prefix/glob match: e.g., "list_*" matches "list_issues"
        const prefix = entry.slice(0, -1);
        return toolName.startsWith(prefix);
      }
      // Exact match
      return toolName === entry;
    });
  }
}
