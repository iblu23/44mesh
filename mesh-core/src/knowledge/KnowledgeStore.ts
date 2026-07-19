import type { Language } from '../types';
import {
  CodeSymbol, CodeChunk, KnowledgeDocument, CodeImport, CodeExport,
  CodeRelationship, KnowledgeQuery, KnowledgeQueryResult,
  RelationshipType,
} from './types';

export interface SymbolIndex {
  byName: Map<string, CodeSymbol[]>;
  byKind: Map<string, CodeSymbol[]>;
  byFile: Map<string, CodeSymbol[]>;
  byLanguage: Map<string, CodeSymbol[]>;
}

export interface DocumentIndex {
  byPath: Map<string, KnowledgeDocument>;
  byLanguage: Map<string, KnowledgeDocument[]>;
  byChecksum: Map<string, KnowledgeDocument>;
}

export interface ChunkIndex {
  byDocument: Map<string, CodeChunk[]>;
  byLanguage: Map<string, CodeChunk[]>;
}

export interface GraphIndex {
  bySource: Map<string, CodeRelationship[]>;
  byTarget: Map<string, CodeRelationship[]>;
  byType: Map<string, CodeRelationship[]>;
}

export class InMemoryKnowledgeStore {
  documents: DocumentIndex = {
    byPath: new Map(),
    byLanguage: new Map(),
    byChecksum: new Map(),
  };

  symbols: SymbolIndex = {
    byName: new Map(),
    byKind: new Map(),
    byFile: new Map(),
    byLanguage: new Map(),
  };

  chunks: ChunkIndex = {
    byDocument: new Map(),
    byLanguage: new Map(),
  };

  graph: GraphIndex = {
    bySource: new Map(),
    byTarget: new Map(),
    byType: new Map(),
  };

  private imports: CodeImport[] = [];
  private exports: CodeExport[] = [];
  private relationships: CodeRelationship[] = [];

  private indexSymbol(sym: CodeSymbol): void {
    if (!this.symbols.byName.has(sym.name)) this.symbols.byName.set(sym.name, []);
    this.symbols.byName.get(sym.name)!.push(sym);

    if (!this.symbols.byKind.has(sym.kind)) this.symbols.byKind.set(sym.kind, []);
    this.symbols.byKind.get(sym.kind)!.push(sym);

    if (!this.symbols.byFile.has(sym.location.file)) this.symbols.byFile.set(sym.location.file, []);
    this.symbols.byFile.get(sym.location.file)!.push(sym);

    if (!this.symbols.byLanguage.has(sym.language)) this.symbols.byLanguage.set(sym.language, []);
    this.symbols.byLanguage.get(sym.language)!.push(sym);
  }

  storeDocument(doc: KnowledgeDocument): void {
    this.documents.byPath.set(doc.path, doc);
    this.documents.byChecksum.set(doc.checksum, doc);

    if (!this.documents.byLanguage.has(doc.language)) this.documents.byLanguage.set(doc.language, []);
    this.documents.byLanguage.get(doc.language)!.push(doc);

    for (const sym of doc.symbols) this.indexSymbol(sym);

    this.chunks.byDocument.set(doc.path, doc.chunks);
    for (const chunk of doc.chunks) {
      if (!this.chunks.byLanguage.has(chunk.language)) this.chunks.byLanguage.set(chunk.language, []);
      this.chunks.byLanguage.get(chunk.language)!.push(chunk);
    }

    this.imports.push(...doc.imports);
    this.exports.push(...doc.exports);
  }

  getDocument(path: string): KnowledgeDocument | null {
    return this.documents.byPath.get(path) || null;
  }

  getSymbolsByName(name: string): CodeSymbol[] {
    return this.symbols.byName.get(name) || [];
  }

  getSymbolsByKind(kind: string): CodeSymbol[] {
    return this.symbols.byKind.get(kind) || [];
  }

  getChunksForDocument(path: string): CodeChunk[] {
    return this.chunks.byDocument.get(path) || [];
  }

  addRelationship(rel: CodeRelationship): void {
    this.relationships.push(rel);
    if (!this.graph.bySource.has(rel.sourceId)) this.graph.bySource.set(rel.sourceId, []);
    this.graph.bySource.get(rel.sourceId)!.push(rel);
    if (!this.graph.byTarget.has(rel.targetId)) this.graph.byTarget.set(rel.targetId, []);
    this.graph.byTarget.get(rel.targetId)!.push(rel);
    if (!this.graph.byType.has(rel.type)) this.graph.byType.set(rel.type, []);
    this.graph.byType.get(rel.type)!.push(rel);
  }

  query(query: KnowledgeQuery): KnowledgeQueryResult {
    const startTime = Date.now();
    const matchedDocs = new Set<KnowledgeDocument>();
    const matchedChunks = new Set<CodeChunk>();
    const matchedSymbols = new Set<CodeSymbol>();
    const matchedRels = new Set<CodeRelationship>();

    if (query.language) {
      const langDocs = this.documents.byLanguage.get(query.language) || [];
      for (const d of langDocs) matchedDocs.add(d);
      const langChunks = this.chunks.byLanguage.get(query.language) || [];
      for (const c of langChunks) matchedChunks.add(c);
      const langSyms = this.symbols.byLanguage.get(query.language) || [];
      for (const s of langSyms) matchedSymbols.add(s);
    } else {
      for (const d of this.documents.byPath.values()) matchedDocs.add(d);
      for (const c of this.chunks.byDocument.values()) for (const chunk of c) matchedChunks.add(chunk);
      for (const s of this.symbols.byName.values()) for (const sym of s) matchedSymbols.add(sym);
    }

    if (query.symbolName) {
      const nameSyms = this.symbols.byName.get(query.symbolName) || [];
      const nameSet = new Set(nameSyms);
      matchedSymbols.forEach(s => { if (!nameSet.has(s)) matchedSymbols.delete(s); });
    }

    if (query.symbolKind) {
      const kindSyms = this.symbols.byKind.get(query.symbolKind) || [];
      const kindSet = new Set(kindSyms);
      matchedSymbols.forEach(s => { if (!kindSet.has(s)) matchedSymbols.delete(s); });
    }

    if (query.filePattern) {
      const pattern = query.filePattern.replace(/\*/g, '.*');
      const re = new RegExp(pattern);
      matchedDocs.forEach(d => { if (!re.test(d.path)) matchedDocs.delete(d); });
    }

    if (query.relationshipType) {
      const typeRels = this.graph.byType.get(query.relationshipType) || [];
      for (const r of typeRels) matchedRels.add(r);
    } else {
      for (const r of this.relationships) matchedRels.add(r);
    }

    const result: KnowledgeQueryResult = {
      documents: Array.from(matchedDocs).slice(query.offset, query.offset + query.limit),
      chunks: Array.from(matchedChunks).slice(query.offset, query.offset + query.limit),
      symbols: Array.from(matchedSymbols).slice(query.offset, query.offset + query.limit),
      relationships: Array.from(matchedRels).slice(query.offset, query.offset + query.limit),
      totalCount: matchedDocs.size,
      queryTimeMs: Date.now() - startTime,
    };

    return result;
  }

  getStats(): Record<string, number> {
    const byLang: Record<string, number> = {};
    for (const [lang, docs] of this.documents.byLanguage) byLang[lang] = docs.length;
    return {
      documents: this.documents.byPath.size,
      symbols: this.symbols.byName.size,
      chunks: this.chunks.byDocument.size,
      relationships: this.relationships.length,
      imports: this.imports.length,
      exports: this.exports.length,
      byLanguage: byLang as unknown as number,
    };
  }

  clear(): void {
    this.documents = { byPath: new Map(), byLanguage: new Map(), byChecksum: new Map() };
    this.symbols = { byName: new Map(), byKind: new Map(), byFile: new Map(), byLanguage: new Map() };
    this.chunks = { byDocument: new Map(), byLanguage: new Map() };
    this.graph = { bySource: new Map(), byTarget: new Map(), byType: new Map() };
    this.imports = [];
    this.exports = [];
    this.relationships = [];
  }
}
