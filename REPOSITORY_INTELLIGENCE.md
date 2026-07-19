# Repository Intelligence Architecture — Repository Intelligence Director

> **Version:** 2026.06.16-v1  
> **Status:** Production Implementation  
> **Owner:** Repository Intelligence Director  

---

## 1. Executive Summary

This document describes the deep repository intelligence system for the 31-System Mesh. It provides:

- **AST Analysis:** Semantic parsing with language-specific understanding
- **Symbol Indexing:** Cross-referenced symbol table with fast lookup
- **Dependency Mapping:** Multi-level dependency graphs with cycle detection
- **Architectural Understanding:** Pattern detection and metrics calculation
- **Impact Analysis:** Change impact assessment with risk scoring
- **Refactoring Framework:** Safe, validated code transformations

**Requirements Met:**
1. ✅ **Semantic understanding over text matching** — AST-based analysis, symbol-level understanding
2. ✅ **Build project knowledge graphs** — Dependency graphs, symbol relationships
3. ✅ **Track relationships between symbols** — Cross-references, usages, definitions
4. ✅ **Support large repositories** — Incremental indexing, efficient storage
5. ✅ **Enable safe automated modifications** — Impact analysis, safety checks, preview

---

## 2. Architecture Overview

### 2.1 System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      REPOSITORY INTELLIGENCE LAYER                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐   │
│  │    PARSER   │───▶│   INDEXER   │───▶│    MAPPER   │───▶│   ANALYZER  │   │
│  │  (AST/AST)  │    │ (Symbols)   │    │(Dependencies)│   │ (Metrics)   │   │
│  └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘   │
│         │                 │                  │                   │          │   │
│         │                 │                  │                   │          │   │
│         └─────────────────┴──────────────────┴───────────────────┘          │   │
│                                    │                                         │   │
│                           ┌────────┴────────┐                                │   │
│                           │  IMPACT ENGINE  │                                │   │
│                           │  (Change Analysis)│                                │   │
│                           └────────┬────────┘                                │   │
│                                    │                                         │   │
│                           ┌────────▼────────┐                                │   │
│                           │ REFACTOR ENGINE │                                │   │
│                           │  (Safe Changes) │                                │   │
│                           └─────────────────┘                                │   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Data Flow

```
SOURCE CODE
      │
      ├──▶ AST Parser
      │           • Python (ast module)
      │           • TypeScript (regex-based)
      │           • Language-agnostic AST nodes
      │           │
      ├──▶ Symbol Index
      │           • Symbol table
      │           • Cross-references (def/use)
      │           • Name/file indices
      │           │
      ├──▶ Dependency Mapper
      │           • Module dependencies
      │           • Symbol dependencies
      │           • Graph construction
      │           │
      ├──▶ Architecture Analyzer
      │           • Pattern detection
      │           • Metrics calculation
      │           • Smell detection
      │           │
      └──▶ Available for:
                  • Impact Analysis
                  • Refactoring
                  • Query/Search
```

---

## 3. Parsing Architecture

### 3.1 Multi-Language Support

| Language | Parser | Method | Accuracy |
|----------|--------|--------|----------|
| Python | PythonParser | `ast` module | High |
| TypeScript | TypeScriptParser | Regex + Heuristics | Medium |
| JavaScript | TypeScriptParser | Shared with TS | Medium |

### 3.2 AST Representation

```python
@dataclass
class ASTNode:
    node_id: str
    node_type: ASTNodeType  # module, class, function, method, variable
    name: str
    start_line: int
    end_line: int
    parent_id: Optional[str]
    children: List[str]
    metadata: Dict[str, Any]
```

### 3.3 Parse Result

```python
@dataclass
class ParseResult:
    file_path: str
    language: str
    nodes: Dict[str, ASTNode]
    symbols: List[str]      # Exported symbols
    imports: List[str]      # Imported modules
    errors: List[str]
    root_node_id: str
```

### 3.4 Usage Example

```python
from runtime.repository import ASTParser

parser = ASTParser()

# Parse Python file
result = parser.parse(Path("src/app.py"))
if result.is_ok:
    print(f"Found {len(result.value.symbols)} symbols")
    for node in result.value.nodes.values():
        print(f"  {node.node_type}: {node.name} (line {node.start_line})")
```

---

## 4. Indexing Strategy

### 4.1 Symbol Types

| Symbol Type | Description | Example |
|-------------|-------------|---------|
| `module` | Python/TS module | `app.py` |
| `class` | Class definition | `UserController` |
| `function` | Standalone function | `calculate_total` |
| `method` | Class method | `get_by_id` |
| `variable` | Variable/constant | `MAX_RETRIES` |
| `import` | Import statement | `import os` |

### 4.2 Cross-Reference Types

| Reference Type | Direction | Example |
|----------------|-----------|---------|
| `definition` | Symbol defined | `def foo():` |
| `declaration` | Symbol declared | `class Foo:` |
| `usage` | Symbol used | `foo()` |
| `call` | Function called | `bar()` |
| `import` | Module imported | `import bar` |
| `inheritance` | Class inheritance | `class A(B)` |
| `override` | Method override | `def foo()` in subclass |

### 4.3 Index Structure

```python
class SymbolIndex:
    _symbols: Dict[str, SymbolInfo]           # symbol_id -> info
    _references: Dict[str, List[CrossReference]]  # symbol -> outgoing refs
    _reverse_refs: Dict[str, List[CrossReference]]  # symbol -> incoming refs
    _name_index: Dict[str, Set[str]]          # name -> symbol_ids
    _file_index: Dict[str, Set[str]]          # file -> symbol_ids
```

### 4.4 Indexing Performance

| Operation | Complexity | Notes |
|-----------|------------|-------|
| Add symbol | O(1) | Hash map insertion |
| Find by name | O(1) | Direct lookup |
| Find by file | O(k) | k = symbols in file |
| Get references | O(1) | Pre-computed lists |
| Search | O(n) | Linear scan with filter |

---

## 5. Knowledge Graph Model

### 5.1 Graph Schema

**Nodes (Entities):**
- File nodes
- Symbol nodes (classes, functions, variables)
- Module nodes

**Edges (Relations):**
- `imports` — File A imports File B
- `calls` — Function A calls Function B
- `inherits` — Class A inherits from Class B
- `part_of` — Symbol belongs to File/Class
- `uses` — General usage relationship

### 5.2 Dependency Types

```python
class DependencyType(Enum):
    IMPORTS = "imports"           # import statements
    CALLS = "calls"              # function/method calls
    INHERITS = "inherits"        # class inheritance
    IMPLEMENTS = "implements"    # interface implementation
    USES = "uses"               # general usage
    DATA_FLOW = "data_flow"     # data dependencies
    CONFIGURATION = "config"    # config dependencies
```

### 5.3 Graph Operations

| Operation | Complexity | Use Case |
|-----------|------------|----------|
| Add node | O(1) | Indexing |
| Add edge | O(1) | Linking |
| Get neighbors | O(1) | Direct deps |
| Transitive deps | O(n) | Full dependency tree |
| Cycle detection | O(n + e) | Architecture check |
| Path finding | O(n + e) | Impact analysis |

### 5.4 Dependency Visualization

```mermaid
graph TD
    A[auth.py] --> B[models.py]
    A --> C[utils.py]
    D[api.py] --> A
    D --> B
    E[tests/] --> D
    E --> A
```

---

## 6. Refactoring Framework

### 6.1 Refactoring Types

| Type | Safety | Description |
|------|--------|-------------|
| `RENAME` | High | Rename symbol and all references |
| `MOVE` | Medium | Move symbol to another file |
| `EXTRACT_METHOD` | High | Extract code block to method |
| `EXTRACT_CLASS` | Medium | Extract code to new class |
| `INLINE` | High | Replace call with body |
| `INTRODUCE_PARAMETER` | Medium | Add parameter to function |
| `PULL_UP` | Medium | Move method to superclass |
| `PUSH_DOWN` | Medium | Move method to subclass |

### 6.2 Safety Checks

```python
@dataclass
class SafetyCheck:
    check_name: str
    passed: bool
    message: str
    severity: str  # info, warning, error
    details: Dict[str, Any]
```

**Standard Checks:**
1. Name conflict — Target name doesn't exist
2. Symbol exists — Source symbol is indexed
3. Scope validation — Change is within valid scope
4. Dependency check — No circular dependencies created
5. Breaking change — Public API changes flagged

### 6.3 Refactoring Workflow

```
PLAN
  │
  ├──▶ Analyze target
  ├──▶ Find all references
  ├──▶ Create operations
  └──▶ Generate preview
           │
           ▼
VALIDATE
  │
  ├──▶ Run safety checks
  ├──▶ Calculate impact
  └──▶ Estimate risk
           │
           ▼
PREVIEW
  │
  └──▶ Show before/after
           │
           ▼
EXECUTE (if safe)
  │
  ├──▶ Apply changes
  ├──▶ Update references
  └──▶ Verify consistency
```

### 6.4 Usage Example

```python
from runtime.repository import RefactoringEngine

engine = RefactoringEngine(index, graph, impact_analyzer)

# Plan rename
plan = engine.plan_rename(
    symbol_id="class:src/app.py:UserController",
    new_name="UserHandler"
)

print(f"Safety score: {plan.safety_score}")
print(f"Files affected: {plan.total_files_affected}")

# Preview
for file, before, after in engine.preview_changes(plan):
    print(f"{file}:\n  - {before}\n  + {after}")

# Execute if safe
if plan.can_execute:
    # Apply refactoring
    pass
```

---

## 7. Impact Analysis

### 7.1 Impact Levels

| Level | Description | Action Required |
|-------|-------------|-----------------|
| `NONE` | No impact | None |
| `LOW` | Minimal impact | Review optional |
| `MEDIUM` | Moderate impact | Review recommended |
| `HIGH` | Significant impact | Review required |
| `CRITICAL` | Severe impact | Approval required |

### 7.2 Change Impact Calculation

```python
@dataclass
class ChangeImpact:
    symbol_id: str
    modification_type: ModificationType
    impact_level: ImpactLevel
    affected_symbols: Set[str]      # Direct + transitive
    affected_files: Set[str]
    affected_tests: Set[str]
    risk_score: float                 # 0-1
    breaking_change: bool
    recommendations: List[str]
```

### 7.3 Impact Report

```python
@dataclass
class ImpactReport:
    total_changes: int
    impacts: List[ChangeImpact]
    summary: Dict[ImpactLevel, int]   # Count by level
    breaking_changes: List[ChangeImpact]
    files_to_review: Set[str]
    tests_to_run: Set[str]
    estimated_effort: str             # Small, Medium, Large
    overall_risk: ImpactLevel
    safe_to_proceed: bool
```

### 7.4 Usage Example

```python
from runtime.repository import ImpactAnalyzer

analyzer = ImpactAnalyzer(index, graph)

# Analyze single change
impact = analyzer.analyze_change(
    symbol_id="func:src/utils.py:calculate_total",
    modification_type=ModificationType.RENAME
)

print(f"Risk: {impact.risk_score}")
print(f"Breaking: {impact.breaking_change}")
print(f"Files: {len(impact.affected_files)}")

# Analyze multiple changes
changes = [
    ("sym1", ModificationType.MODIFY),
    ("sym2", ModificationType.DELETE),
]
report = analyzer.analyze_changes(changes)

print(f"Safe to proceed: {report.safe_to_proceed}")
print(f"Effort: {report.estimated_effort}")
```

---

## 8. Implementation Status

### 8.1 Completed Components

| Component | File | LOC | Features |
|-----------|------|-----|----------|
| **AST Parser** | `ast_parser.py` | ~350 | Python, TypeScript, caching |
| **Symbol Indexer** | `indexer.py` | ~320 | Cross-refs, name/file indices |
| **Dependency Mapper** | `mapper.py` | ~380 | Graph, cycles, paths |
| **Architecture Analyzer** | `analyzer.py` | ~450 | Patterns, metrics, smells |
| **Impact Analyzer** | `impact.py` | ~420 | Risk scoring, effort estimation |
| **Refactoring Engine** | `refactor.py` | ~400 | 8 refactoring types, safety |
| **Module Exports** | `__init__.py` | ~70 | Public API |
| **Documentation** | `REPOSITORY_INTELLIGENCE.md` | ~550 | This document |

**Total: ~2,940 LOC**

### 8.2 Supported Languages

| Language | Parsing | Indexing | Dependencies | Refactoring |
|----------|---------|----------|--------------|-------------|
| Python | ✅ Full AST | ✅ Full | ✅ Full | ✅ Full |
| TypeScript | ✅ Regex | ✅ Full | ✅ Full | ✅ Partial |
| JavaScript | ✅ Regex | ✅ Full | ✅ Full | ✅ Partial |

---

## 9. Usage Examples

### 9.1 Index Repository

```python
from runtime.repository import ASTParser, SymbolIndex

parser = ASTParser()
index = SymbolIndex()

# Index all Python files
for file_path in Path("src").glob("**/*.py"):
    result = parser.parse(file_path)
    if result.is_ok:
        # Add symbols to index
        for node in result.value.nodes.values():
            if node.node_type in ("class", "function"):
                symbol = SymbolInfo(
                    symbol_id=node.node_id,
                    name=node.name,
                    full_name=node.get_full_name(result.value.nodes),
                    symbol_type=SymbolType(node.node_type.upper()),
                    file_path=str(file_path),
                    start_line=node.start_line,
                    end_line=node.end_line,
                )
                index.add_symbol(symbol)

print(f"Indexed {len(index._symbols)} symbols")
```

### 9.2 Query Dependencies

```python
from runtime.repository import DependencyMapper

mapper = DependencyMapper()

# Map file dependencies
for file_path in Path("src").glob("**/*.py"):
    result = parser.parse(file_path)
    if result.is_ok:
        mapper.map_file_dependencies(file_path, result.value.imports)

# Detect cycles
cycles = mapper.graph.detect_cycles()
if cycles:
    print(f"Found {len(cycles)} circular dependencies")
    for cycle in cycles:
        print(f"  {' -> '.join(cycle)}")
```

### 9.3 Analyze Architecture

```python
from runtime.repository import ArchitecturalAnalyzer

analyzer = ArchitecturalAnalyzer(index, mapper)

# Get metrics
metrics = analyzer.analyze()
if metrics.is_ok:
    m = metrics.value
    print(f"Maintainability: {m.maintainability_index:.1f}/100")
    print(f"Coupling: {m.coupling_between_modules:.2f}")
    print(f"Cohesion: {m.cohesion_within_modules:.2f}")

# Detect patterns
patterns = analyzer.pattern_detector.detect_all()
for p in patterns:
    print(f"Pattern: {p.pattern.value} ({p.confidence:.0%} confidence)")

# Detect smells
smells = analyzer.detect_smells()
for smell in smells:
    print(f"Smell: {smell.smell_type} ({smell.severity})")
```

---

## 10. File Structure

```
runtime/repository/
├── __init__.py              # Public API exports
├── ast_parser.py            # Multi-language AST parsing
├── indexer.py               # Symbol indexing with cross-refs
├── mapper.py                # Dependency graph construction
├── analyzer.py              # Architecture analysis and patterns
├── impact.py                # Change impact analysis
├── refactor.py              # Safe refactoring framework
└── REPOSITORY_INTELLIGENCE.md  # This document
```

---

## 11. Integration with Other Systems

```
REPOSITORY INTELLIGENCE      OTHER SYSTEMS
        │                         │
   SymbolIndex ◀──────────────▶ Memory (knowledge graph)
        │                         │
   DependencyGraph ◀───────────▶ Orchestration (routing)
        │                         │
   ImpactAnalyzer ◀────────────▶ Execution (safety)
        │                         │
   RefactoringEngine ◀─────────▶ Safe Tools (modifications)
```

---

## 12. References

- **Knowledge Systems:** `KNOWLEDGE_ARCHITECTURE.md`
- **Orchestration:** `ORCHESTRATION_ARCHITECTURE.md`
- **Execution Runtime:** `EXECUTION_ARCHITECTURE.md`
- **Memory System:** `runtime/memory/`
- **Infrastructure:** `infrastructure/vector_index.py`

---

*End of Document*
