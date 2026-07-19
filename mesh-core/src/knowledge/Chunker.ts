import {
  CodeChunk, CodeSymbol, KnowledgeDocument, ChunkingStrategy,
  computeChecksum, detectLanguage,
} from './types';

export class ASTChunker implements ChunkingStrategy {
  name = 'ast';
  private maxSize: number;
  private overlap: number;

  constructor(maxSize = 500, overlap = 50) {
    this.maxSize = maxSize;
    this.overlap = overlap;
  }

  chunk(doc: KnowledgeDocument): CodeChunk[] {
    const chunks: CodeChunk[] = [];
    const lines = doc.content.split('\n');

    if (doc.symbols.length === 0) {
      return this.fallbackChunk(doc, lines);
    }

    const sorted = [...doc.symbols].sort((a, b) => a.location.startLine - b.location.startLine);
    const usedLines = new Set<number>();
    let chunkIndex = 0;

    for (const sym of sorted) {
      if (usedLines.has(sym.location.startLine)) continue;

      const startLine = Math.max(0, sym.location.startLine - 1 - this.overlap);
      const endLine = Math.min(lines.length, sym.location.endLine + this.overlap);
      const chunkLines = lines.slice(startLine, endLine);
      const content = chunkLines.join('\n');

      for (let i = startLine; i < endLine; i++) usedLines.add(i);

      const chunk: CodeChunk = {
        id: `${doc.id}:chunk:${chunkIndex++}`,
        content,
        location: { file: doc.path, startLine: startLine + 1, endLine },
        language: doc.language,
        symbols: [sym],
        tokenCount: content.split(/\s+/).length,
        checksum: computeChecksum(content),
        metadata: { chunker: 'ast', symbolCount: 1 },
      };
      chunks.push(chunk);
    }

    return chunks;
  }

  private fallbackChunk(doc: KnowledgeDocument, lines: string[]): CodeChunk[] {
    const chunks: CodeChunk[] = [];
    for (let i = 0; i < lines.length; i += this.maxSize) {
      const end = Math.min(i + this.maxSize, lines.length);
      const start = Math.max(0, i - this.overlap);
      const content = lines.slice(start, end).join('\n');
      chunks.push({
        id: `${doc.id}:chunk:${i}`,
        content,
        location: { file: doc.path, startLine: start + 1, endLine: end },
        language: doc.language,
        symbols: [],
        tokenCount: content.split(/\s+/).length,
        checksum: computeChecksum(content),
        metadata: { chunker: 'fallback' },
      });
    }
    return chunks;
  }
}

export class SemanticChunker implements ChunkingStrategy {
  name = 'semantic';
  private maxSize: number;

  constructor(maxSize = 500) {
    this.maxSize = maxSize;
  }

  chunk(doc: KnowledgeDocument): CodeChunk[] {
    const lines = doc.content.split('\n');
    const chunks: CodeChunk[] = [];
    const currentStart = 0;

    const boundaries = this.findBoundaries(lines);
    const segments = [{ start: 0 }, ...boundaries.map(b => ({ start: b })), { start: lines.length }];

    for (let i = 0; i < segments.length - 1; i++) {
      const start = segments[i].start;
      const end = segments[i + 1].start;
      const chunkLines = lines.slice(start, end);
      const content = chunkLines.join('\n');
      if (!content.trim()) continue;
      chunks.push({
        id: `${doc.id}:chunk:sem:${i}`,
        content,
        location: { file: doc.path, startLine: start + 1, endLine: end },
        language: doc.language,
        symbols: [],
        tokenCount: content.split(/\s+/).length,
        checksum: computeChecksum(content),
        metadata: { chunker: 'semantic' },
      });
    }
    return chunks;
  }

  private findBoundaries(lines: string[]): number[] {
    const boundaries: number[] = [];
    for (let i = 1; i < lines.length; i++) {
      const prev = lines[i - 1].trim();
      const curr = lines[i].trim();
      if (prev === '' && (curr.endsWith('{') || curr.startsWith('import') || curr.startsWith('export') || curr.startsWith('#'))) {
        boundaries.push(i);
      }
    }
    return boundaries;
  }
}

export class FixedSizeChunker implements ChunkingStrategy {
  name = 'fixed';
  private size: number;
  private overlap: number;

  constructor(size = 500, overlap = 50) {
    this.size = size;
    this.overlap = overlap;
  }

  chunk(doc: KnowledgeDocument): CodeChunk[] {
    const lines = doc.content.split('\n');
    const chunks: CodeChunk[] = [];

    for (let i = 0; i < lines.length; i += this.size - this.overlap) {
      const start = i;
      const end = Math.min(i + this.size, lines.length);
      const content = lines.slice(start, end).join('\n');
      chunks.push({
        id: `${doc.id}:chunk:fixed:${i}`,
        content,
        location: { file: doc.path, startLine: start + 1, endLine: end },
        language: doc.language,
        symbols: [],
        tokenCount: content.split(/\s+/).length,
        checksum: computeChecksum(content),
        metadata: { chunker: 'fixed', chunkIndex: i / (this.size - this.overlap) },
      });
    }
    return chunks;
  }
}

export const chunkerRegistry = new Map<string, ChunkingStrategy>();
chunkerRegistry.set('ast', new ASTChunker());
chunkerRegistry.set('semantic', new SemanticChunker());
chunkerRegistry.set('fixed', new FixedSizeChunker());

export function getChunker(strategy: string): ChunkingStrategy {
  return chunkerRegistry.get(strategy) || chunkerRegistry.get('ast')!;
}
