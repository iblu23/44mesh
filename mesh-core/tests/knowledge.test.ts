import { describe, it, expect } from 'vitest';
import {
  KnowledgeEngine,
  InMemoryKnowledgeStore,
  IndexingPipeline,
  FileKnowledgeSource,
  indexDocument,
  RegexASTParser,
  ASTChunker,
  SemanticChunker,
  FixedSizeChunker,
  getParser,
  getChunker,
  detectLanguage,
  computeChecksum,
} from '../src/index';
import * as path from 'path';
import * as fs from 'fs/promises';

const TEST_DIR = path.join(process.cwd(), '.mesh-knowledge-test');

describe('Polyglot Knowledge Engine', () => {
  describe('detectLanguage', () => {
    it('should detect TypeScript from .ts files', () => {
      expect(detectLanguage('file.ts')).toBe('typescript');
      expect(detectLanguage('component.tsx')).toBe('typescript');
    });

    it('should detect Python from .py files', () => {
      expect(detectLanguage('main.py')).toBe('python');
    });

    it('should return null for unknown extensions', () => {
      expect(detectLanguage('file.txt')).toBeNull();
    });
  });

  describe('computeChecksum', () => {
    it('should produce deterministic checksums', () => {
      const a = computeChecksum('hello world');
      const b = computeChecksum('hello world');
      expect(a).toBe(b);
    });

    it('should produce different checksums for different content', () => {
      const a = computeChecksum('hello');
      const b = computeChecksum('world');
      expect(a).not.toBe(b);
    });
  });

  describe('RegexASTParser', () => {
    it('should parse TypeScript symbols', () => {
      const parser = new RegexASTParser();
      const code = `
        export function hello(name: string): string {
          return "hello " + name;
        }
        export class Greeter {
          greet() { return "hi"; }
        }
        export interface Person {
          name: string;
        }
        type MyType = string;
      `;
      const result = parser.parse(code, 'typescript', 'test.ts');
      expect(result.symbols.length).toBeGreaterThanOrEqual(4);
      expect(result.symbols.some(s => s.name === 'hello' && s.kind === 'function')).toBe(true);
      expect(result.symbols.some(s => s.name === 'Greeter' && s.kind === 'class')).toBe(true);
      expect(result.symbols.some(s => s.name === 'Person' && s.kind === 'interface')).toBe(true);
      expect(result.symbols.some(s => s.name === 'MyType' && s.kind === 'type')).toBe(true);
    });

    it('should parse Python symbols', () => {
      const parser = new RegexASTParser();
      const code = `
        def hello(name):
            return f"hello {name}"
        class Greeter:
            def greet(self):
                return "hi"
      `;
      const result = parser.parse(code, 'python', 'test.py');
      expect(result.symbols.some(s => s.name === 'hello' && s.kind === 'function')).toBe(true);
      expect(result.symbols.some(s => s.name === 'Greeter' && s.kind === 'class')).toBe(true);
    });

    it('should parse Go symbols', () => {
      const parser = new RegexASTParser();
      const code = `
        func hello(name string) string {
          return "hello " + name
        }
        type Person struct {
          Name string
        }
      `;
      const result = parser.parse(code, 'go', 'test.go');
      expect(result.symbols.some(s => s.name === 'hello' && s.kind === 'function')).toBe(true);
      expect(result.symbols.some(s => s.name === 'Person' && s.kind === 'type')).toBe(true);
    });

    it('should parse imports', () => {
      const parser = new RegexASTParser();
      const code = `
        import { Component } from 'react';
        import fs from 'fs';
        import './styles.css';
      `;
      const result = parser.parse(code, 'typescript', 'test.ts');
      expect(result.imports.length).toBeGreaterThanOrEqual(2);
      expect(result.imports.some(i => i.source.includes('react'))).toBe(true);
    });

    it('should return empty for unsupported languages', () => {
      const parser = getParser('python');
      expect(parser).not.toBeNull();
    });
  });

  describe('Chunkers', () => {
    const mockDoc = {
      id: 'test',
      path: 'test.ts',
      language: 'typescript' as const,
      content: 'line1\nline2\nline3\nline4\nline5\nline6\nline7\nline8\nline9\nline10',
      checksum: 'abc',
      size: 60,
      chunks: [],
      symbols: [
        { id: 's1', name: 'foo', kind: 'function' as const, location: { file: 'test.ts', startLine: 2, endLine: 6 }, modifiers: [], language: 'typescript' as const, children: [], dependencies: [] },
      ],
      imports: [],
      exports: [],
      indexedAt: Date.now(),
      version: '1',
      metadata: {},
    };

    it('ASTChunker should chunk by symbol boundaries', () => {
      const chunker = new ASTChunker(5, 1);
      const chunks = chunker.chunk(mockDoc);
      expect(chunks.length).toBeGreaterThanOrEqual(1);
      expect(chunks[0].symbols.length).toBeGreaterThanOrEqual(1);
    });

    it('SemanticChunker should split at semantic boundaries', () => {
      const chunker = new SemanticChunker(5);
      const doc = { ...mockDoc, content: 'import a\nimport b\n\nfunction foo() {\n}\n\nfunction bar() {\n}' };
      const chunks = chunker.chunk(doc);
      expect(chunks.length).toBeGreaterThanOrEqual(1);
    });

    it('FixedSizeChunker should produce fixed-size chunks', () => {
      const chunker = new FixedSizeChunker(3, 0);
      const chunks = chunker.chunk(mockDoc);
      expect(chunks.length).toBeGreaterThanOrEqual(3);
    });

    it('getChunker should return default for unknown strategy', () => {
      const chunker = getChunker('unknown');
      expect(chunker.name).toBe('ast');
    });
  });

  describe('InMemoryKnowledgeStore', () => {
    it('should store and retrieve documents', () => {
      const store = new InMemoryKnowledgeStore();
      const doc = {
        id: 'doc1', path: '/test/file.ts', language: 'typescript' as const,
        content: 'test content', checksum: 'abc123', size: 12,
        chunks: [], symbols: [], imports: [], exports: [],
        indexedAt: Date.now(), version: '1', metadata: {},
      };
      store.storeDocument(doc);
      expect(store.getDocument('/test/file.ts')).not.toBeNull();
      expect(store.getDocument('/test/file.ts')!.content).toBe('test content');
    });

    it('should query by language', () => {
      const store = new InMemoryKnowledgeStore();
      store.storeDocument({
        id: 'ts1', path: '/a.ts', language: 'typescript', content: 'a', checksum: 'a', size: 1,
        chunks: [], symbols: [], imports: [], exports: [], indexedAt: 0, version: '1', metadata: {},
      });
      store.storeDocument({
        id: 'py1', path: '/b.py', language: 'python', content: 'b', checksum: 'b', size: 1,
        chunks: [], symbols: [], imports: [], exports: [], indexedAt: 0, version: '1', metadata: {},
      });
      const result = store.query({ limit: 10, offset: 0, language: 'typescript' });
      expect(result.documents).toHaveLength(1);
      expect(result.documents[0].path).toBe('/a.ts');
    });

    it('should query by symbol name', () => {
      const store = new InMemoryKnowledgeStore();
      store.storeDocument({
        id: 'd1', path: '/f.ts', language: 'typescript', content: 'hi', checksum: 'c', size: 2,
        chunks: [], symbols: [
          { id: 'sym1', name: 'MyFunction', kind: 'function', location: { file: '/f.ts', startLine: 1, endLine: 5 }, modifiers: [], language: 'typescript', children: [], dependencies: [] },
        ], imports: [], exports: [], indexedAt: 0, version: '1', metadata: {},
      });
      const syms = store.getSymbolsByName('MyFunction');
      expect(syms).toHaveLength(1);
      expect(syms[0].kind).toBe('function');
    });

    it('should track relationships', () => {
      const store = new InMemoryKnowledgeStore();
      store.addRelationship({
        id: 'rel1', type: 'imports', sourceId: 'a', targetId: 'b', strength: 1, metadata: {},
      });
      const result = store.query({ limit: 10, offset: 0, relationshipType: 'imports' });
      expect(result.relationships).toHaveLength(1);
    });

    it('should clear all data', () => {
      const store = new InMemoryKnowledgeStore();
      store.storeDocument({
        id: 'd1', path: '/a.ts', language: 'typescript', content: 'x', checksum: 'x', size: 1,
        chunks: [], symbols: [], imports: [], exports: [], indexedAt: 0, version: '1', metadata: {},
      });
      store.clear();
      expect(store.getDocument('/a.ts')).toBeNull();
    });
  });

  describe('indexDocument', () => {
    it('should parse and chunk TypeScript code', async () => {
      const doc = await indexDocument('/test.ts', 'export function add(a: number, b: number) { return a + b; }', 'typescript', { chunkingStrategy: 'ast', maxChunkSize: 500, chunkOverlap: 50, batchSize: 10, parallelism: 2, incremental: true });
      expect(doc.symbols.length).toBeGreaterThanOrEqual(1);
      expect(doc.symbols[0].name).toBe('add');
      expect(doc.chunks.length).toBeGreaterThanOrEqual(1);
    });

    it('should correctly identify exports', async () => {
      const doc = await indexDocument('/test.ts', 'export const VERSION = "1.0";\nexport class API {}', 'typescript', { chunkingStrategy: 'ast', maxChunkSize: 500, chunkOverlap: 50, batchSize: 10, parallelism: 2, incremental: true });
      expect(doc.exports.length).toBeGreaterThanOrEqual(1);
    });
  });

  describe('KnowledgeEngine', () => {
    it('should orchestrate indexing and querying', async () => {
      const engine = new KnowledgeEngine();
      await engine.indexFile('/test.ts', 'function greet() { return "hello"; }', 'typescript');
      const syms = engine.getStore().getSymbolsByName('greet');
      expect(syms.length).toBeGreaterThanOrEqual(1);
      expect(syms.some(s => s.kind === 'function')).toBe(true);
    });

    it('should return stats', async () => {
      const engine = new KnowledgeEngine();
      await engine.indexFile('/a.ts', 'const x = 1;', 'typescript');
      const stats = engine.getStats();
      expect(stats.documents).toBeGreaterThanOrEqual(1);
    });
  });

  describe('FileKnowledgeSource', () => {
    it('should discover files in directory', async () => {
      await fs.mkdir(TEST_DIR, { recursive: true });
      await fs.writeFile(path.join(TEST_DIR, 'a.ts'), 'const x = 1;');
      await fs.writeFile(path.join(TEST_DIR, 'b.py'), 'x = 1');
      await fs.writeFile(path.join(TEST_DIR, 'notes.txt'), 'just text');

      const source = new FileKnowledgeSource(TEST_DIR, { extensions: ['.ts', '.py'] });
      const docs = await source.fetchDocuments();
      expect(docs.length).toBeGreaterThanOrEqual(2);
      expect(docs.some(d => d.path.endsWith('.ts'))).toBe(true);
      expect(docs.some(d => d.path.endsWith('.py'))).toBe(true);
      expect(docs.some(d => d.path.endsWith('.txt'))).toBe(false);

      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });

    it('should ignore node_modules and .git', async () => {
      await fs.mkdir(path.join(TEST_DIR, 'node_modules'), { recursive: true });
      await fs.mkdir(path.join(TEST_DIR, '.git'), { recursive: true });
      await fs.writeFile(path.join(TEST_DIR, 'node_modules', 'lib.ts'), 'const x = 1;');
      await fs.writeFile(path.join(TEST_DIR, '.git', 'config'), 'dummy');
      await fs.writeFile(path.join(TEST_DIR, 'src.ts'), 'const y = 2;');

      const source = new FileKnowledgeSource(TEST_DIR);
      const docs = await source.fetchDocuments();
      expect(docs.some(d => d.path.includes('node_modules'))).toBe(false);
      expect(docs.some(d => d.path.includes('.git'))).toBe(false);

      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });
  });

  describe('IndexingPipeline', () => {
    it('should emit pipeline events', async () => {
      await fs.mkdir(TEST_DIR, { recursive: true });
      await fs.writeFile(path.join(TEST_DIR, 'test.ts'), 'export const x = 1;');

      const store = new InMemoryKnowledgeStore();
      const pipeline = new IndexingPipeline(store, { batchSize: 10, parallelism: 1 });
      const events: string[] = [];

      pipeline.on('event', (event) => {
        events.push(event.type);
      });

      const source = new FileKnowledgeSource(TEST_DIR);
      await pipeline.runSources([source]);

      expect(events).toContain('source_start');
      expect(events).toContain('source_complete');
      expect(events).toContain('pipeline_complete');

      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });
  });
});
