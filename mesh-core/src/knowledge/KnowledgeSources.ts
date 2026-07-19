import type { Language } from '../types';
import { KnowledgeSource, detectLanguage, KnowledgeDocument, CodeSymbol, CodeImport, CodeExport, computeChecksum, DEFAULT_INDEXING_CONFIG, KnowledgeIndexConfig } from './types';
import * as fs from 'fs/promises';
import * as path from 'path';
import { getParser } from './ASTParser';
import { getChunker } from './Chunker';

export class FileKnowledgeSource implements KnowledgeSource {
  name: string;
  type: 'filesystem' = 'filesystem';
  private rootDir: string;
  private extensions: string[];
  private ignorePatterns: string[];
  private includeHidden: boolean;

  constructor(rootDir: string, options?: { extensions?: string[]; ignorePatterns?: string[]; includeHidden?: boolean }) {
    this.name = `filesystem:${rootDir}`;
    this.rootDir = rootDir;
    this.extensions = options?.extensions || ['.ts', '.tsx', '.js', '.jsx', '.py', '.go', '.rs', '.java', '.cs', '.mjs', '.cjs'];
    this.ignorePatterns = options?.ignorePatterns || ['node_modules', '.git', 'dist', 'build', 'target', '.next', '.cache'];
    this.includeHidden = options?.includeHidden || false;
  }

  async fetchDocuments(): Promise<{ path: string; content: string; language: Language }[]> {
    const files: { path: string; content: string; language: Language }[] = [];
    await this.walkDir(this.rootDir, files);
    return files;
  }

  private async walkDir(dir: string, files: { path: string; content: string; language: Language }[]): Promise<void> {
    try {
      const entries = await fs.readdir(dir, { withFileTypes: true });
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        if (entry.name.startsWith('.') && !this.includeHidden) continue;
        if (this.ignorePatterns.includes(entry.name)) continue;
        if (entry.isDirectory()) {
          await this.walkDir(fullPath, files);
        } else if (entry.isFile()) {
          const ext = path.extname(entry.name);
          if (!this.extensions.includes(ext)) continue;
          const language = detectLanguage(fullPath);
          if (!language) continue;
          try {
            const content = await fs.readFile(fullPath, 'utf-8');
            files.push({ path: fullPath, content, language });
          } catch { continue; }
        }
      }
    } catch { /* skip */ }
  }
}

export async function indexDocument(
  filePath: string,
  content: string,
  language: Language,
  config: KnowledgeIndexConfig,
): Promise<KnowledgeDocument> {
  const parser = getParser(language);
  let symbols: CodeSymbol[] = [];
  let imports: CodeImport[] = [];
  let exports: CodeExport[] = [];

  if (parser) {
    const parsed = parser.parse(content, language, filePath);
    symbols = parsed.symbols;
    imports = parsed.imports;
    exports = parsed.exports;
  }

  const doc: KnowledgeDocument = {
    id: filePath,
    path: filePath,
    language,
    content,
    checksum: computeChecksum(content),
    size: content.length,
    chunks: [],
    symbols,
    imports,
    exports,
    indexedAt: Date.now(),
    version: '1',
    metadata: {},
  };

  const chunker = getChunker(config.chunkingStrategy);
  doc.chunks = chunker.chunk(doc);

  return doc;
}
