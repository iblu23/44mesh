/**
 * Core type definitions for 31 Mesh
 */

export type MemoryScope = 'SESSION' | 'PROJECT' | 'USER' | 'ORG' | 'UNIVERSAL';
export type Language = 'python' | 'typescript' | 'javascript' | 'go' | 'rust' | 'java' | 'csharp';
export type Framework = string;

export interface MeshContext {
  sessionId: string;
  projectId?: string;
  userId?: string;
  orgId?: string;
  language?: Language;
  framework?: Framework;
  metadata: Record<string, unknown>;
  timestamp: number;
}

export interface MeshState extends MeshContext {
  data: Record<string, unknown>;
  version: number;
  checkpoints: Checkpoint[];
}

export interface Checkpoint {
  id: string;
  stepId: string;
  state: Record<string, unknown>;
  timestamp: number;
  metadata: Record<string, unknown>;
}

export interface JSONSchema {
  type: string;
  properties?: Record<string, JSONSchema>;
  items?: JSONSchema;
  additionalProperties?: boolean | JSONSchema;
  required?: string[];
  enum?: unknown[];
  default?: unknown;
  description?: string;
}

export interface AgentCapability {
  name: string;
  description: string;
  inputSchema: JSONSchema;
  outputSchema: JSONSchema;
  languages?: Language[];
  frameworks?: Framework[];
}

export interface AgentConstraints {
  maxIterations: number;
  maxTokensPerStep: number;
  timeoutSeconds: number;
  rateLimitRPM: number;
}

export interface AgentMemoryConfig {
  enabled: boolean;
  scopes: MemoryScope[];
}

export interface ToolRef {
  id: string;
  type: 'builtin' | 'mcp' | 'custom';
  config: Record<string, unknown>;
}

export interface LLMPreference {
  model: string;
  temperature: number;
  maxTokens?: number;
  provider?: string;
  fallback?: boolean;
}

export interface DelegationConfig {
  allowed: boolean;
  maxDepth: number;
  allowedAgents?: string[];
}

export interface AgentSpec {
  id: string;
  name: string;
  role: string;
  capabilities: AgentCapability[];
  constraints: AgentConstraints;
  memory: AgentMemoryConfig;
  tools: ToolRef[];
  outputSchema: JSONSchema;
  llmPreferences: LLMPreference[];
  delegation: DelegationConfig;
  metadata: Record<string, unknown>;
}

export interface ToolSpec {
  id: string;
  name: string;
  description: string;
  type: 'builtin' | 'mcp' | 'custom';
  inputSchema: JSONSchema;
  outputSchema: JSONSchema;
  config: Record<string, unknown>;
  languages?: Language[];
  frameworks?: Framework[];
}

export interface TaskSpec {
  id: string;
  name: string;
  description: string;
  capabilitiesRequired: string[];
  inputs: Record<string, JSONSchema>;
  outputs: Record<string, JSONSchema>;
  dependsOn?: string[];
  humanGate?: boolean;
  retryPolicy?: RetryPolicy;
}

export interface RetryPolicy {
  maxAttempts: number;
  onFailure: 'escalate' | 'retry' | 'fail';
  backoff?: 'exponential' | 'linear' | 'fixed';
  baseDelayMs?: number;
}

export interface SkillSpec {
  id: string;
  name: string;
  version: string;
  description: string;
  parameters: Record<string, JSONSchema>;
  steps: SkillStep[];
  agents: AgentSpec[];
  tasks: TaskSpec[];
  tools: ToolSpec[];
  tests: SkillTest[];
  metadata: SkillMetadata;
}

export interface SkillStep {
  id: string;
  agent: string;
  task: string;
  dependsOn?: string[];
  condition?: string;
}

export interface SkillTest {
  name: string;
  input: Record<string, unknown>;
  expectedOutput: Record<string, unknown>;
  assertions: TestAssertion[];
}

export interface TestAssertion {
  type: 'equals' | 'contains' | 'matches' | 'schema' | 'custom';
  path: string;
  expected: unknown;
  customFn?: string;
}

export interface SkillMetadata {
  author: string;
  license: string;
  repository?: string;
  dependencies: SkillDependency[];
  tags: string[];
  languages: Language[];
  frameworks: Framework[];
  signed: boolean;
  signature?: string;
}

export interface SkillDependency {
  id: string;
  version: string;
  optional: boolean;
}

export interface FlowSpec {
  id: string;
  name: string;
  description: string;
  stateSchema: JSONSchema;
  steps: FlowStep[];
  edges: FlowEdge[];
  routers: FlowRouter[];
  metadata: Record<string, unknown>;
}

export interface FlowStep {
  id: string;
  type: 'crew' | 'agent' | 'tool' | 'human' | 'parallel' | 'subflow';
  config: Record<string, unknown>;
  dependsOn?: string[];
  condition?: string;
  retryPolicy?: RetryPolicy;
  timeoutSeconds?: number;
  humanGate?: boolean;
}

export interface FlowEdge {
  from: string;
  to: string;
  condition?: string;
}

export interface FlowRouter {
  id: string;
  sourceStep: string;
  routes: FlowRoute[];
  defaultRoute?: string;
}

export interface FlowRoute {
  condition: string;
  targetStep: string;
}

export interface CrewSpec {
  id: string;
  name: string;
  description: string;
  agents: AgentSpec[];
  tasks: TaskSpec[];
  process: 'sequential' | 'hierarchical' | 'parallel';
  managerAgent?: string;
  memory: boolean;
  maxIterations: number;
}

export interface FlowExecution {
  id: string;
  flowId: string;
  state: MeshState;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'paused' | 'cancelled';
  currentStep?: string;
  startTime: number;
  endTime?: number;
  checkpoints: Checkpoint[];
  trace: TraceEvent[];
  cost: CostBreakdown;
  errors: FlowError[];
}

export interface TraceEvent {
  id: string;
  stepId: string;
  type: 'start' | 'end' | 'error' | 'checkpoint' | 'router' | 'human_gate';
  timestamp: number;
  durationMs?: number;
  input?: unknown;
  output?: unknown;
  stateDiff?: StateDiff;
  cost?: CostSnapshot;
}

export interface StateDiff {
  added: Record<string, unknown>;
  modified: Record<string, { old: unknown; new: unknown }>;
  removed: string[];
}

export interface CostSnapshot {
  tokensInput: number;
  tokensOutput: number;
  costUsd: number;
  model: string;
}

export interface CostBreakdown {
  totalTokensInput: number;
  totalTokensOutput: number;
  totalCostUsd: number;
  byModel: Record<string, CostSnapshot>;
  byStep: Record<string, CostSnapshot>;
  byAgent: Record<string, CostSnapshot>;
}

export interface FlowError {
  stepId: string;
  error: string;
  timestamp: number;
  recoverable: boolean;
  retryCount: number;
}

export interface MemoryItem {
  id: string;
  scope: MemoryScope;
  content: string;
  embedding?: number[];
  tags: string[];
  metadata: MemoryMetadata;
  language?: Language;
  framework?: Framework;
  createdAt: number;
  updatedAt: number;
  accessCount: number;
  lastAccessedAt: number;
}

export interface MemoryMetadata {
  source: string;
  tags: string[];
  importance: number;
  expiresAt?: number;
  projectId?: string;
  userId?: string;
  orgId?: string;
  entityId?: string;
  createdAt: number;
  accessedAt: number;
  accessCount: number;
  custom: Record<string, unknown>;
}

export interface ContextQuery {
  query: string;
  scopes: MemoryScope[];
  language?: Language;
  framework?: Framework;
  limit: number;
  minImportance?: number;
  minScore?: number;
  queryEmbedding?: number[];
  tags?: string[];
  timeRange?: { start: number; end: number };
}

export interface ContextResult {
  items: MemoryItem[];
  totalCount: number;
  queryTimeMs: number;
}

export interface EmbeddingProvider {
  name: string;
  dimensions: number;
  embed(text: string): Promise<number[]>;
  embedBatch(texts: string[]): Promise<number[][]>;
}

export interface StorageBackend {
  name: string;
  init(config: Record<string, unknown>): Promise<void>;
  store(item: MemoryItem): Promise<void>;
  storeBatch(items: MemoryItem[]): Promise<void>;
  query(query: ContextQuery): Promise<ContextResult>;
  delete(id: string): Promise<void>;
  deleteByScope(scope: MemoryScope, projectId?: string): Promise<number>;
  close(): Promise<void>;
}

export interface MCPServerConfig {
  name: string;
  command: string;
  args: string[];
  env?: Record<string, string>;
  transport: 'stdio' | 'sse' | 'websocket';
  url?: string;
}

export interface MCPTool {
  name: string;
  description: string;
  inputSchema: JSONSchema;
  server: string;
}

export interface MCPResource {
  uri: string;
  name: string;
  description: string;
  mimeType: string;
  server: string;
}

export interface MCPPrompt {
  name: string;
  description: string;
  arguments: JSONSchema[];
  server: string;
}

export interface A2AAgentCard {
  id: string;
  name: string;
  description: string;
  endpoint: string;
  capabilities: A2ACapability[];
  skills: A2ASkill[];
  authentication: A2AAuth;
  metadata: Record<string, unknown>;
}

export interface A2ACapability {
  name: string;
  description: string;
  inputSchema: JSONSchema;
  outputSchema: JSONSchema;
}

export interface A2ASkill {
  id: string;
  name: string;
  description: string;
  tags: string[];
  examples: string[];
}

export interface A2AAuth {
  type: 'none' | 'bearer' | 'api_key' | 'oauth2' | 'mtls';
  config: Record<string, unknown>;
}

export interface A2ATask {
  id: string;
  skillId: string;
  input: Record<string, unknown>;
  context: Record<string, unknown>;
  priority: 'low' | 'normal' | 'high' | 'critical';
  timeoutSeconds: number;
}

export interface A2ATaskResult {
  taskId: string;
  status: 'completed' | 'failed' | 'cancelled';
  output?: Record<string, unknown>;
  error?: string;
  artifacts?: A2AArtifact[];
  cost?: CostSnapshot;
}

export interface A2AArtifact {
  id: string;
  name: string;
  mimeType: string;
  data: string | Uint8Array;
  metadata: Record<string, unknown>;
}

export interface VisualizationConfig {
  format: 'mermaid' | 'graphviz' | 'cytoscape' | 'html';
  includeTrace?: boolean;
  trace?: FlowExecution;
  theme?: 'light' | 'dark';
  layout?: 'dagre' | 'cose' | 'cola' | 'fcose';
}

export interface GovernancePolicy {
  id: string;
  name: string;
  description: string;
  rules: PolicyRule[];
  enforcement: 'block' | 'warn' | 'audit';
  scope: 'global' | 'project' | 'org' | 'user';
}

export interface PolicyRule {
  id: string;
  condition: string;
  action: 'allow' | 'deny' | 'require_approval' | 'redact' | 'transform';
  message?: string;
  metadata: Record<string, unknown>;
}

export interface SecretRef {
  name: string;
  path: string;
  version?: string;
  engine: 'vault' | 'aws_secrets_manager' | 'azure_key_vault' | 'gcp_secret_manager' | 'env';
}

export interface DLPResult {
  hasViolations: boolean;
  violations: DLPViolation[];
  sanitizedContent?: string;
}

export interface DLPViolation {
  type: 'pii' | 'phi' | 'secret' | 'credential' | 'custom';
  location: { start: number; end: number };
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  suggestedRedaction?: string;
}

export interface SkillPackage {
  manifest: SkillSpec;
  agents: Map<string, AgentSpec>;
  tasks: Map<string, TaskSpec>;
  tools: Map<string, ToolSpec>;
  knowledge: Map<string, any>;
  templates: Map<string, any>;
  tests: SkillTest[];
  signature?: string;
  publicKey?: string;
}

export interface LockFile {
  version: 1;
  skills: SkillLockEntry[];
  tools: ToolLockEntry[];
  generatedAt: number;
  hash: string;
}

export interface SkillLockEntry {
  id: string;
  version: string;
  resolvedVersion: string;
  dependencies: SkillDependency[];
  hash: string;
  source: string;
}

export interface ToolLockEntry {
  id: string;
  version: string;
  hash: string;
  source: string;
}

export interface KnowledgeRef {
  id: string;
  name: string;
  type: string;
  path?: string;
  content?: string;
  metadata?: Record<string, unknown>;
}

export interface TemplateRef {
  id: string;
  name: string;
  content: string;
  variables?: string[];
  metadata?: Record<string, unknown>;
}

export interface TestSuite {
  name: string;
  languageMatrix: Language[];
  frameworkMatrix: Record<Language, Framework[]>;
  scenarios: TestScenario[];
  evaluation: EvaluationConfig;
}

export interface TestScenario {
  name: string;
  input: string;
  expected: TestExpectation;
  language: Language;
  framework?: Framework;
}

export interface TestExpectation {
  compiles: boolean;
  testsPass: boolean;
  lintClean: boolean;
  securityScan: 'pass' | 'warn' | 'fail';
  coverage?: string;
  customAssertions?: CustomAssertion[];
}

export interface CustomAssertion {
  name: string;
  fn: string;
  params: Record<string, unknown>;
}

export interface EvaluationConfig {
  metrics: EvaluationMetric[];
  thresholds: Record<string, number>;
}

export interface EvaluationMetric {
  name: string;
  type: 'correctness' | 'style' | 'performance' | 'security' | 'custom';
  method: 'property_based' | 'lint' | 'benchmark' | 'static_analysis' | 'custom';
  weight: number;
  config: Record<string, unknown>;
}

export interface MeshConfig {
  version: string;
  project: ProjectConfig;
  agents: Map<string, AgentSpec>;
  flows: Map<string, FlowSpec>;
  crews: Map<string, CrewSpec>;
  skills: Map<string, SkillSpec>;
  tools: Map<string, ToolSpec>;
  memory: MemoryConfig;
  knowledge: KnowledgeConfig;
  mcp: MCPConfig;
  a2a: A2AConfig;
  observability: ObservabilityConfig;
  governance: GovernanceConfig;
  cli: CLIConfig;
}

export interface ProjectConfig {
  name: string;
  version: string;
  description: string;
  languages: Language[];
  frameworks: Record<Language, Framework[]>;
  defaultLanguage: Language;
  defaultFramework?: Framework;
}

export interface MemoryConfig {
  storage: StorageConfig;
  embedder: EmbedderConfig;
  scopes: MemoryScopeConfig[];
  consolidation: ConsolidationConfig;
}

export interface StorageConfig {
  type: 'redis' | 'postgres' | 'sqlite' | 'file' | 'memory';
  config: Record<string, unknown>;
}

export interface EmbedderConfig {
  provider: string;
  model: string;
  dimensions: number;
  batchSize: number;
  config: Record<string, unknown>;
}

export interface MemoryScopeConfig {
  scope: MemoryScope;
  ttlSeconds?: number;
  maxItems?: number;
  importanceThreshold?: number;
}

export interface ConsolidationConfig {
  enabled: boolean;
  intervalHours: number;
  minItemsForConsolidation: number;
  analysisPrompt: string;
}

export interface KnowledgeConfig {
  sources: KnowledgeSourceConfig[];
  storage: KnowledgeStorageConfig;
  chunking: ChunkingConfig;
  indexing: IndexingConfig;
}

export interface KnowledgeSourceConfig {
  id: string;
  type: 'git' | 'filesystem' | 'http' | 'database' | 'package_registry' | 'lsp';
  config: Record<string, unknown>;
  languages?: Language[];
  frameworks?: Framework[];
  schedule?: string;
}

export interface KnowledgeStorageConfig {
  vector: StorageConfig;
  graph: StorageConfig;
  keyword: StorageConfig;
  symbol: StorageConfig;
}

export interface ChunkingConfig {
  strategy: 'ast' | 'semantic' | 'fixed' | 'hybrid';
  maxChunkSize: number;
  overlap: number;
  languageParsers: Record<Language, string>;
}

export interface IndexingConfig {
  batchSize: number;
  parallelism: number;
  incremental: boolean;
}

export interface MCPConfig {
  servers: MCPServerConfig[];
  client: MCPClientConfig;
}

export interface MCPClientConfig {
  timeoutSeconds: number;
  retryPolicy: RetryPolicy;
  capabilities: string[];
}

export interface A2AConfig {
  enabled: boolean;
  registry: A2ARegistryConfig;
  mesh: A2AMeshConfig;
  security: A2ASecurityConfig;
}

export interface A2ARegistryConfig {
  type: 'local' | 'consul' | 'etcd' | 'kubernetes';
  config: Record<string, unknown>;
}

export interface A2AMeshConfig {
  id: string;
  nodes: A2ANodeConfig[];
  routing: 'capability_match' | 'round_robin' | 'least_loaded' | 'custom';
}

export interface A2ANodeConfig {
  id: string;
  endpoint: string;
  capabilities: string[];
  languages: Language[];
  weight: number;
  healthCheckPath?: string;
}

export interface A2ASecurityConfig {
  mutualTLS: boolean;
  tokenRotationHours: number;
  auditLog: boolean;
}

export interface ObservabilityConfig {
  tracing: TracingConfig;
  metrics: MetricsConfig;
  logging: LoggingConfig;
  costTracking: CostTrackingConfig;
}

export interface TracingConfig {
  enabled: boolean;
  exporter: 'otlp' | 'jaeger' | 'zipkin' | 'console';
  endpoint?: string;
  sampleRate: number;
  attributes: Record<string, string>;
}

export interface MetricsConfig {
  enabled: boolean;
  exporter: 'prometheus' | 'otlp' | 'console';
  endpoint?: string;
  intervalSeconds: number;
  defaultLabels: Record<string, string>;
}

export interface LoggingConfig {
  level: 'trace' | 'debug' | 'info' | 'warn' | 'error' | 'fatal';
  format: 'json' | 'text';
  output: 'stdout' | 'file' | 'both';
  filePath?: string;
  maxFileSizeMB: number;
  maxFiles: number;
}

export interface CostTrackingConfig {
  enabled: boolean;
  currency: string;
  models: Record<string, ModelCost>;
  alerts: CostAlert[];
}

export interface ModelCost {
  inputPer1kTokens: number;
  outputPer1kTokens: number;
  currency: string;
}

export interface CostAlert {
  thresholdUsd: number;
  period: 'hour' | 'day' | 'week' | 'month';
  action: 'notify' | 'throttle' | 'block';
  recipients: string[];
}

export interface GovernanceConfig {
  policies: GovernancePolicy[];
  secrets: SecretConfig;
  dlp: DLPConfig;
  modelRegistry: ModelRegistryConfig;
}

export interface SecretConfig {
  engine: 'vault' | 'aws_secrets_manager' | 'azure_key_vault' | 'gcp_secret_manager' | 'env';
  config: Record<string, unknown>;
  rotationPolicy: RotationPolicy;
}

export interface RotationPolicy {
  enabled: boolean;
  intervalDays: number;
  notifyBeforeDays: number;
}

export interface DLPConfig {
  enabled: boolean;
  rules: DLPRule[];
  defaultAction: 'block' | 'redact' | 'audit';
}

export interface DLPRule {
  id: string;
  name: string;
  pattern: string;
  type: 'pii' | 'phi' | 'secret' | 'credential' | 'custom';
  severity: 'low' | 'medium' | 'high' | 'critical';
  action: 'block' | 'redact' | 'audit';
}

export interface ModelRegistryConfig {
  enabled: boolean;
  approvedModels: ApprovedModel[];
  blockUnapproved: boolean;
}

export interface ApprovedModel {
  id: string;
  provider: string;
  versions: string[];
  useCases: string[];
  maxTokens: number;
  costTier: 'free' | 'low' | 'medium' | 'high';
}

export interface CLIConfig {
  devMode: DevModeConfig;
  trace: TraceConfig;
  replay: ReplayConfig;
}

export interface DevModeConfig {
  watchPaths: string[];
  hotReload: boolean;
  logLevel: string;
}

export interface TraceConfig {
  format: 'tty' | 'web' | 'json';
  port: number;
  live: boolean;
}

export interface ReplayConfig {
  fromStep?: string;
  modifiedInputs?: Record<string, unknown>;
  fork: boolean;
}