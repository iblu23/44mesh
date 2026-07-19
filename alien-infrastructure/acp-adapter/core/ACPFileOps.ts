// ── ACP File Operations ───────────────────────────────────────────────────────
// File system operations for IDE integration via ACP.
// Provides safe file read/write, diff generation, and code/file search
// with path traversal protection and .gitignore awareness.
// ──────────────────────────────────────────────────────────────────────────────

import * as fs from 'node:fs';
import * as path from 'node:path';

// ── Types ─────────────────────────────────────────────────────────────────────

export interface ACPFileDiffResult {
  filePath: string;
  diff: string;
  hasChanges: boolean;
  oldLineCount: number;
  newLineCount: number;
}

export interface ACPWriteFileResult {
  success: boolean;
  path: string;
  byteLength: number;
  created: boolean;
  updated: boolean;
}

export interface ACPFileSearchResult {
  file: string;
  matches: number;
  lines: Array<{ line: number; content: string; context: string }>;
}

export interface ACPCodeSearchResult {
  file: string;
  line: number;
  content: string;
  context: string;
  language?: string;
}

export interface ACPFileSearchOptions {
  maxResults?: number;
  includePatterns?: string[];
  excludePatterns?: string[];
}

export interface ACPCodeSearchOptions {
  language?: string;
  maxResults?: number;
  contextLines?: number;
}

// ── ACP File Operations ──────────────────────────────────────────────────────

export class ACPFileOps {
  private workspaceRoot: string = '';
  private gitignorePatterns: string[] = [];

  /**
   * Set the workspace root directory. All file operations are relative to this.
   */
  setWorkspace(workspacePath: string): void {
    this.workspaceRoot = path.resolve(workspacePath);
    this.loadGitignore();
  }

  /**
   * Get the current workspace root.
   */
  getWorkspace(): string {
    return this.workspaceRoot;
  }

  /**
   * Generate a unified diff between old and new content.
   * If oldContent is not provided, reads the current file from disk.
   */
  async diff(
    filePath: string,
    oldContent?: string,
    newContent?: string,
  ): Promise<ACPFileDiffResult> {
    const resolvedPath = this.resolvePath(filePath);

    let oldLines: string[];
    if (oldContent !== undefined) {
      oldLines = oldContent.split('\n');
    } else {
      try {
        const existing = await fs.promises.readFile(resolvedPath, 'utf-8');
        oldLines = existing.split('\n');
      } catch {
        oldLines = [];
      }
    }

    const newLines = newContent !== undefined ? newContent.split('\n') : oldLines;

    // Generate a simple unified diff
    const diffLines = this.generateUnifiedDiff(
      path.relative(this.workspaceRoot, resolvedPath),
      oldLines,
      newLines,
    );

    const hasChanges = oldLines.length !== newLines.length ||
      oldLines.some((line, i) => line !== newLines[i]);

    return {
      filePath: resolvedPath,
      diff: diffLines.join('\n'),
      hasChanges,
      oldLineCount: oldLines.length,
      newLineCount: newLines.length,
    };
  }

  /**
   * Write content to a file, creating parent directories as needed.
   * Validates the path is within the workspace (path traversal protection).
   */
  async writeFile(
    filePath: string,
    content: string,
  ): Promise<ACPWriteFileResult> {
    const resolvedPath = this.resolvePath(filePath);
    const exists = fs.existsSync(resolvedPath);

    // Create parent directories
    const dir = path.dirname(resolvedPath);
    await fs.promises.mkdir(dir, { recursive: true });

    // Write file
    await fs.promises.writeFile(resolvedPath, content, 'utf-8');

    return {
      success: true,
      path: resolvedPath,
      byteLength: Buffer.byteLength(content, 'utf-8'),
      created: !exists,
      updated: exists,
    };
  }

  /**
   * Read a file from the workspace.
   */
  async readFile(filePath: string): Promise<string> {
    const resolvedPath = this.resolvePath(filePath);
    return fs.promises.readFile(resolvedPath, 'utf-8');
  }

  /**
   * Check if a file exists in the workspace.
   */
  async fileExists(filePath: string): Promise<boolean> {
    const resolvedPath = this.resolvePath(filePath);
    return fs.existsSync(resolvedPath);
  }

  /**
   * Delete a file from the workspace.
   */
  async deleteFile(filePath: string): Promise<boolean> {
    const resolvedPath = this.resolvePath(filePath);
    if (!fs.existsSync(resolvedPath)) return false;
    await fs.promises.unlink(resolvedPath);
    return true;
  }

  /**
   * Recursive file search with glob-like pattern matching.
   * Respects .gitignore patterns.
   */
  async searchFiles(
    pattern: string,
    searchPath?: string,
    options?: ACPFileSearchOptions,
  ): Promise<ACPFileSearchResult[]> {
    const root = searchPath
      ? this.resolvePath(searchPath)
      : this.workspaceRoot;

    if (!root || !fs.existsSync(root)) {
      return [];
    }

    const maxResults = options?.maxResults ?? 50;
    const results: ACPFileSearchResult[] = [];

    // Convert glob-like pattern to regex
    const regex = this.globToRegex(pattern);

    await this.walkDirectory(root, root, regex, results, maxResults);

    return results;
  }

  /**
   * Simple grep-based code search.
   * Returns matches with surrounding context lines.
   */
  async searchCode(
    query: string,
    options?: ACPCodeSearchOptions,
  ): Promise<ACPCodeSearchResult[]> {
    if (!this.workspaceRoot || !fs.existsSync(this.workspaceRoot)) {
      return [];
    }

    const maxResults = options?.maxResults ?? 30;
    const contextLines = options?.contextLines ?? 2;
    const languageFilter = options?.language;
    const results: ACPCodeSearchResult[] = [];

    // Supported extensions by language
    const languageExtensions: Record<string, string[]> = {
      typescript: ['.ts', '.tsx'],
      javascript: ['.js', '.jsx', '.mjs', '.cjs'],
      python: ['.py'],
      go: ['.go'],
      rust: ['.rs'],
      java: ['.java'],
      kotlin: ['kt', '.kts'],
      swift: ['.swift'],
      ruby: ['.rb'],
      php: ['.php'],
      csharp: ['.cs'],
      cpp: ['.cpp', '.cc', '.h', '.hpp'],
      c: ['.c', '.h'],
      html: ['.html', '.htm'],
      css: ['.css', '.scss', '.less', '.sass'],
      json: ['.json'],
      yaml: ['.yaml', '.yml'],
      markdown: ['.md', '.mdx'],
      sql: ['.sql'],
      shell: ['.sh', '.bash', '.zsh'],
      docker: ['Dockerfile', '.dockerfile'],
    };

    const targetExtensions = languageFilter
      ? (languageExtensions[languageFilter.toLowerCase()] ?? [])
      : null;

    const queryLower = query.toLowerCase();

    await this.walkDirectoryForCode(
      this.workspaceRoot,
      this.workspaceRoot,
      queryLower,
      results,
      maxResults,
      contextLines,
      targetExtensions,
    );

    return results;
  }

  // ── Private ─────────────────────────────────────────────────────────────────

  /**
   * Resolve a file path relative to the workspace root.
   * Guards against path traversal (rejects '../' that escapes the workspace).
   */
  private resolvePath(filePath: string): string {
    if (!this.workspaceRoot) {
      throw new Error('Workspace root not set. Call setWorkspace() first.');
    }

    const resolved = path.resolve(this.workspaceRoot, filePath);

    // Path traversal guard
    if (!resolved.startsWith(this.workspaceRoot)) {
      throw new Error(
        `Path traversal detected: "${filePath}" resolves outside workspace`,
      );
    }

    return resolved;
  }

  /**
   * Load .gitignore patterns for the workspace.
   */
  private loadGitignore(): void {
    this.gitignorePatterns = [];
    const gitignorePath = path.join(this.workspaceRoot, '.gitignore');

    try {
      const content = fs.readFileSync(gitignorePath, 'utf-8');
      this.gitignorePatterns = content
        .split('\n')
        .map((line) => line.trim())
        .filter((line) => line && !line.startsWith('#'));
    } catch {
      // No .gitignore found; skip
    }
  }

  /**
   * Check if a path should be ignored based on .gitignore patterns.
   */
  private isIgnored(relativePath: string): boolean {
    for (const pattern of this.gitignorePatterns) {
      if (pattern.endsWith('/')) {
        // Directory pattern
        if (relativePath.startsWith(pattern) || relativePath.includes('/' + pattern)) {
          return true;
        }
      } else if (pattern.includes('*')) {
        // Glob pattern — simple wildcard match
        const regex = new RegExp(
          '^' + pattern.replace(/\./g, '\\.').replace(/\*/g, '.*') + '$',
        );
        if (regex.test(relativePath) || regex.test(path.basename(relativePath))) {
          return true;
        }
      } else {
        if (relativePath === pattern || path.basename(relativePath) === pattern) {
          return true;
        }
      }
    }
    return false;
  }

  /**
   * Convert a glob-like pattern to a RegExp.
   */
  private globToRegex(pattern: string): RegExp {
    const escaped = pattern
      .replace(/[.+^${}()|[\]\\]/g, '\\$&')
      .replace(/\*\*/g, '___DOUBLESTAR___')
      .replace(/\*/g, '[^/]*')
      .replace(/___DOUBLESTAR___/g, '.*');

    return new RegExp('^' + escaped + '$', 'i');
  }

  /**
   * Recursively walk a directory for file search.
   */
  private async walkDirectory(
    basePath: string,
    currentPath: string,
    regex: RegExp,
    results: ACPFileSearchResult[],
    maxResults: number,
  ): Promise<void> {
    if (results.length >= maxResults) return;

    let entries: fs.Dirent[];
    try {
      entries = await fs.promises.readdir(currentPath, { withFileTypes: true });
    } catch {
      return;
    }

    for (const entry of entries) {
      if (results.length >= maxResults) break;

      const fullPath = path.join(currentPath, entry.name);
      const relativePath = path.relative(basePath, fullPath);

      // Skip node_modules, .git, and hidden directories by default
      if (entry.name === 'node_modules' || entry.name === '.git' || entry.name.startsWith('.')) {
        continue;
      }

      // Skip ignored paths
      if (this.isIgnored(relativePath)) continue;

      if (entry.isDirectory()) {
        await this.walkDirectory(basePath, fullPath, regex, results, maxResults);
      } else if (entry.isFile() && regex.test(entry.name)) {
        results.push({
          file: relativePath,
          matches: 1,
          lines: [{ line: 0, content: '', context: '' }],
        });
      }
    }
  }

  /**
   * Recursively walk a directory for code content search.
   */
  private async walkDirectoryForCode(
    basePath: string,
    currentPath: string,
    query: string,
    results: ACPCodeSearchResult[],
    maxResults: number,
    contextLines: number,
    targetExtensions: string[] | null,
  ): Promise<void> {
    if (results.length >= maxResults) return;

    let entries: fs.Dirent[];
    try {
      entries = await fs.promises.readdir(currentPath, { withFileTypes: true });
    } catch {
      return;
    }

    for (const entry of entries) {
      if (results.length >= maxResults) break;

      const fullPath = path.join(currentPath, entry.name);
      const relativePath = path.relative(basePath, fullPath);

      // Skip common non-code directories
      if (entry.name === 'node_modules' || entry.name === '.git' || entry.name.startsWith('.')) {
        continue;
      }

      if (this.isIgnored(relativePath)) continue;

      if (entry.isDirectory()) {
        await this.walkDirectoryForCode(
          basePath, fullPath, query, results, maxResults, contextLines, targetExtensions,
        );
      } else if (entry.isFile()) {
        // Check extension filter
        const ext = path.extname(entry.name).toLowerCase();
        if (targetExtensions && !targetExtensions.includes(ext) && !targetExtensions.includes(entry.name)) {
          continue;
        }

        // Skip binary files
        const binaryExtensions = new Set([
          '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg',
          '.woff', '.woff2', '.ttf', '.eot',
          '.zip', '.tar', '.gz', '.rar',
          '.pdf', '.doc', '.docx', '.xls', '.xlsx',
          '.mp3', '.mp4', '.avi', '.mov',
          '.ico', '.icns',
        ]);
        if (binaryExtensions.has(ext)) continue;

        try {
          const content = await fs.promises.readFile(fullPath, 'utf-8');
          const lines = content.split('\n');

          for (let i = 0; i < lines.length; i++) {
            if (results.length >= maxResults) break;
            if (lines[i].toLowerCase().includes(query)) {
              // Calculate context lines
              const contextStart = Math.max(0, i - contextLines);
              const contextEnd = Math.min(lines.length - 1, i + contextLines);
              const context = lines.slice(contextStart, contextEnd + 1).join('\n');

              results.push({
                file: relativePath,
                line: i + 1,
                content: lines[i].trim(),
                context,
                language: this.detectLanguage(ext),
              });
            }
          }
        } catch {
          // Skip unreadable files
        }
      }
    }
  }

  /**
   * Detect programming language from file extension.
   */
  private detectLanguage(ext: string): string | undefined {
    const languageMap: Record<string, string> = {
      '.ts': 'typescript',
      '.tsx': 'typescript',
      '.js': 'javascript',
      '.jsx': 'javascript',
      '.py': 'python',
      '.go': 'go',
      '.rs': 'rust',
      '.java': 'java',
      '.rb': 'ruby',
      '.php': 'php',
      '.cs': 'csharp',
      '.cpp': 'cpp',
      '.c': 'c',
      '.h': 'c',
      '.html': 'html',
      '.css': 'css',
      '.scss': 'scss',
      '.json': 'json',
      '.yaml': 'yaml',
      '.yml': 'yaml',
      '.md': 'markdown',
      '.sql': 'sql',
      '.sh': 'shell',
      '.bash': 'shell',
    };
    return languageMap[ext];
  }

  /**
   * Generate a unified diff between two arrays of lines.
   */
  private generateUnifiedDiff(
    filePath: string,
    oldLines: string[],
    newLines: string[],
  ): string[] {
    const diff: string[] = [];
    diff.push(`--- a/${filePath}`);
    diff.push(`+++ b/${filePath}`);

    // Simple line-by-line diff
    const maxLen = Math.max(oldLines.length, newLines.length);
    let chunkStart = -1;
    let oldChunk: string[] = [];
    let newChunk: string[] = [];

    const flushChunk = () => {
      if (chunkStart === -1) return;
      diff.push(`@@ -${chunkStart + 1},${oldChunk.length} +${chunkStart + 1},${newChunk.length} @@`);

      for (let i = 0; i < Math.max(oldChunk.length, newChunk.length); i++) {
        if (i < oldChunk.length && i < newChunk.length) {
          diff.push(` ${oldChunk[i]}`);
        } else if (i < oldChunk.length) {
          diff.push(`-${oldChunk[i]}`);
        } else {
          diff.push(`+${newChunk[i]}`);
        }
      }

      chunkStart = -1;
      oldChunk = [];
      newChunk = [];
    };

    for (let i = 0; i < maxLen; i++) {
      const oldLine = i < oldLines.length ? oldLines[i] : undefined;
      const newLine = i < newLines.length ? newLines[i] : undefined;

      if (oldLine !== newLine) {
        if (chunkStart === -1) chunkStart = i;
        if (oldLine !== undefined) oldChunk.push(oldLine);
        if (newLine !== undefined) newChunk.push(newLine);
      } else {
        flushChunk();
      }
    }

    flushChunk();

    return diff;
  }
}
