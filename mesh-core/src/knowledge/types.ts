import type { Language } from '../types';

export interface CodeLocation {
  file: string;
  startLine: number;
  startCol?: number;
  endLine: number;
  endCol?: number;
}

export interface CodeSymbol {
  id: string;
  name: string;
  kind: SymbolKind;
  location: CodeLocation;
  signature?: string;
  documentation?: string;
  modifiers: string[];
  language: Language;
  parentId?: string;
  children: string[];
  dependencies: string[];
}

export type SymbolKind =
  | 'function' | 'method' | 'class' | 'interface'
  | 'type' | 'enum' | 'variable' | 'constant'
  | 'module' | 'namespace' | 'decorator' | 'annotation'
  | 'property' | 'parameter' | 'constructor';

export interface CodeChunk {
  id: string;
  content: string;
  location: CodeLocation;
  language: Language;
  symbols: CodeSymbol[];
  embedding?: number[];
  tokenCount: number;
  checksum: string;
  metadata: Record<string, unknown>;
}

export interface KnowledgeDocument {
  id: string;
  path: string;
  language: Language;
  content: string;
  checksum: string;
  size: number;
  chunks: CodeChunk[];
  symbols: CodeSymbol[];
  imports: CodeImport[];
  exports: CodeExport[];
  indexedAt: number;
  version: string;
  metadata: Record<string, unknown>;
}

export interface CodeImport {
  source: string;
  names: string[];
  type: 'default' | 'named' | 'side_effect' | 'dynamic';
  location: CodeLocation;
}

export interface CodeExport {
  name: string;
  kind: SymbolKind;
  location: CodeLocation;
}

export interface CodeRelationship {
  id: string;
  type: RelationshipType;
  sourceId: string;
  targetId: string;
  strength: number;
  metadata: Record<string, unknown>;
}

export type RelationshipType =
  | 'imports' | 'extends' | 'implements' | 'calls'
  | 'references' | 'composes' | 'inherits' | 'defines'
  | 'contains' | 'overrides' | 'decorates';

export interface KnowledgeQuery {
  text?: string;
  language?: Language;
  symbolName?: string;
  symbolKind?: SymbolKind;
  filePattern?: string;
  relationshipType?: RelationshipType;
  tags?: string[];
  limit: number;
  offset: number;
  embedding?: number[];
  minScore?: number;
}

export interface KnowledgeQueryResult {
  documents: KnowledgeDocument[];
  chunks: CodeChunk[];
  symbols: CodeSymbol[];
  relationships: CodeRelationship[];
  totalCount: number;
  queryTimeMs: number;
}

export interface ChunkingStrategy {
  name: string;
  chunk(doc: KnowledgeDocument): CodeChunk[];
}

export interface ASTParser {
  name: string;
  supportedLanguages: Language[];
  parse(content: string, language: Language, filePath: string): { symbols: CodeSymbol[]; imports: CodeImport[]; exports: CodeExport[] };
}

export interface KnowledgeSource {
  name: string;
  type: 'git' | 'filesystem' | 'http' | 'package_registry';
  fetchDocuments(): Promise<{ path: string; content: string; language: Language }[]>;
}

export interface KnowledgeIndexConfig {
  chunkingStrategy: 'ast' | 'semantic' | 'fixed';
  maxChunkSize: number;
  chunkOverlap: number;
  batchSize: number;
  parallelism: number;
  incremental: boolean;
}

export const DEFAULT_INDEXING_CONFIG: KnowledgeIndexConfig = {
  chunkingStrategy: 'ast',
  maxChunkSize: 500,
  chunkOverlap: 50,
  batchSize: 10,
  parallelism: 2,
  incremental: true,
};

export function detectLanguage(filePath: string): Language | null {
  const ext = filePath.split('.').pop()?.toLowerCase();
  const map: Record<string, Language> = {
    ts: 'typescript', tsx: 'typescript', js: 'javascript', jsx: 'javascript',
    py: 'python', go: 'go', rs: 'rust', java: 'java', cs: 'csharp',
    mjs: 'javascript', cjs: 'javascript', mts: 'typescript', cts: 'typescript',
  };
  return map[ext || ''] || null;
}

export function computeChecksum(content: string): string {
  let hash = 0;
  for (let i = 0; i < content.length; i++) {
    const char = content.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash;
  }
  return hash.toString(16);
}
