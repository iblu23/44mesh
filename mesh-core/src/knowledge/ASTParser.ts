import type { Language } from '../types';
import type { CodeImport, CodeExport } from './types';
import {
  CodeSymbol, SymbolKind,
  ASTParser,
} from './types';

const TS_PATTERNS = [
  { kind: 'function' as SymbolKind, regex: /(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(/g },
  { kind: 'method' as SymbolKind, regex: /(?:async\s+)?(\w+)\s*\([^)]*\)\s*\{[^}]*\}/g },
  { kind: 'class' as SymbolKind, regex: /(?:export\s+)?(?:abstract\s+)?class\s+(\w+)/g },
  { kind: 'interface' as SymbolKind, regex: /(?:export\s+)?interface\s+(\w+)/g },
  { kind: 'type' as SymbolKind, regex: /(?:export\s+)?type\s+(\w+)/g },
  { kind: 'enum' as SymbolKind, regex: /(?:export\s+)?enum\s+(\w+)/g },
  { kind: 'variable' as SymbolKind, regex: /(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?::|=)/g },
];

const PY_PATTERNS = [
  { kind: 'function' as SymbolKind, regex: /(?:async\s+)?def\s+(\w+)\s*\(/g },
  { kind: 'class' as SymbolKind, regex: /class\s+(\w+)/g },
  { kind: 'variable' as SymbolKind, regex: /^(\w+)\s*=\s*/gm },
];

const GO_PATTERNS = [
  { kind: 'function' as SymbolKind, regex: /func\s+(\w+)\s*\(/g },
  { kind: 'method' as SymbolKind, regex: /func\s+\([^)]+\)\s+(\w+)\s*\(/g },
  { kind: 'type' as SymbolKind, regex: /type\s+(\w+)\s+(?:struct|interface)\s*\{/g },
];

const RS_PATTERNS = [
  { kind: 'function' as SymbolKind, regex: /(?:pub\s+)?(?:unsafe\s+)?fn\s+(\w+)\s*\(/g },
  { kind: 'class' as SymbolKind, regex: /(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)/g },
  { kind: 'type' as SymbolKind, regex: /(?:pub\s+)?type\s+(\w+)/g },
];

const JAVA_PATTERNS = [
  { kind: 'class' as SymbolKind, regex: /(?:public\s+)?(?:abstract\s+)?class\s+(\w+)/g },
  { kind: 'interface' as SymbolKind, regex: /(?:public\s+)?interface\s+(\w+)/g },
  { kind: 'method' as SymbolKind, regex: /(?:public|private|protected)\s+\w+\s+(\w+)\s*\(/g },
];

const CSHARP_PATTERNS = [
  { kind: 'class' as SymbolKind, regex: /(?:public\s+)?(?:abstract\s+)?class\s+(\w+)/g },
  { kind: 'interface' as SymbolKind, regex: /(?:public\s+)?interface\s+(\w+)/g },
  { kind: 'method' as SymbolKind, regex: /(?:public|private|protected)\s+\w+\s+(\w+)\s*\(/g },
];

const LANGUAGE_PATTERNS: Record<string, Array<{ kind: SymbolKind; regex: RegExp }>> = {
  typescript: TS_PATTERNS,
  javascript: TS_PATTERNS,
  python: PY_PATTERNS,
  go: GO_PATTERNS,
  rust: RS_PATTERNS,
  java: JAVA_PATTERNS,
  csharp: CSHARP_PATTERNS,
};

const IMPORT_PATTERNS: Record<string, RegExp> = {
  typescript: /(?:import\s+(?:\{[^}]*\}\s+from\s+)?['"]([^'"]+)['"]|from\s+['"]([^'"]+)['"])/g,
  javascript: /(?:import\s+(?:\{[^}]*\}\s+from\s+)?['"]([^'"]+)['"]|from\s+['"]([^'"]+)['"])/g,
  python: /(?:from\s+(\S+)\s+import|import\s+(\S+))/g,
  go: /(?:import\s+(?:\(?\s*"([^"]+)"|"([^"]+)")|"([^"]+)")/g,
  rust: /(?:use\s+(\S+)|extern\s+crate\s+(\S+))/g,
  java: /(?:import\s+([\w.]+);)/g,
  csharp: /(?:using\s+([\w.]+);)/g,
};

export class RegexASTParser implements ASTParser {
  name = 'regex_ast_parser';
  supportedLanguages: Language[] = ['typescript', 'javascript', 'python', 'go', 'rust', 'java', 'csharp'];

  parse(content: string, language: Language, filePath: string): { symbols: CodeSymbol[]; imports: CodeImport[]; exports: CodeExport[] } {
    const symbols: CodeSymbol[] = [];
    const imports: CodeImport[] = [];
    const exports: CodeExport[] = [];
    const lines = content.split('\n');

    const symbolMap = new Map<string, number>();
    let symbolCounter = 0;

    const patterns = LANGUAGE_PATTERNS[language] || LANGUAGE_PATTERNS.typescript;
    for (const { kind, regex } of patterns) {
      regex.lastIndex = 0;
      let match: RegExpExecArray | null;
      while ((match = regex.exec(content)) !== null) {
        const name = match[1] || 'anonymous';
        const pos = positionFromIndex(content, match.index, lines);
        const symbolId = `${filePath}:${name}:${symbolCounter++}`;
        symbolMap.set(name, symbolCounter);
        symbols.push({
          id: symbolId,
          name,
          kind,
          location: { file: filePath, startLine: pos.line, endLine: pos.line },
          modifiers: [],
          language,
          children: [],
          dependencies: [],
        });
        if (name !== 'anonymous') {
          exports.push({ name, kind, location: { file: filePath, startLine: pos.line, endLine: pos.line } });
        }
      }
    }

    const importPattern = IMPORT_PATTERNS[language];
    if (importPattern) {
      importPattern.lastIndex = 0;
      let match: RegExpExecArray | null;
      while ((match = importPattern.exec(content)) !== null) {
        const source = match[1] || match[2] || '';
        if (source) {
          const pos = positionFromIndex(content, match.index, lines);
          imports.push({
            source,
            names: [],
            type: 'named',
            location: { file: filePath, startLine: pos.line, endLine: pos.line },
          });
        }
      }
    }

    return { symbols, imports, exports };
  }
}

function positionFromIndex(content: string, index: number, lines: string[]): { line: number } {
  let line = 1;
  for (let i = 0; i < index && i < content.length; i++) {
    if (content[i] === '\n') line++;
  }
  return { line };
}

export const parserRegistry = new Map<string, ASTParser>();
export function registerParser(parser: ASTParser): void {
  parserRegistry.set(parser.name, parser);
}
export function getParser(language: Language): ASTParser | null {
  for (const parser of parserRegistry.values()) {
    if (parser.supportedLanguages.includes(language)) return parser;
  }
  return null;
}

registerParser(new RegexASTParser());
