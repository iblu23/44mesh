/**
 * Agent & Task Specifications - Universal agent definitions
 */

import {
  AgentSpec,
  AgentCapability,
  AgentConstraints,
  AgentMemoryConfig,
  LLMPreference,
  DelegationConfig,
  TaskSpec,
  RetryPolicy,
  JSONSchema,
  Language,
  Framework,
} from '../types';

export interface AgentInstance {
  spec: AgentSpec;
  state: AgentState;
  context: AgentContext;
}

export interface AgentState {
  id: string;
  status: 'idle' | 'running' | 'waiting' | 'completed' | 'failed' | 'paused';
  currentTask?: string;
  iteration: number;
  tokensUsed: number;
  startTime: number;
  lastActivity: number;
  memory: Map<string, unknown>;
}

export interface AgentContext {
  flowId?: string;
  executionId?: string;
  stepId?: string;
  parentAgent?: string;
  variables: Record<string, unknown>;
  secrets: Map<string, string>;
}

export interface AgentResult {
  success: boolean;
  output?: unknown;
  error?: string;
  artifacts?: AgentArtifact[];
  cost?: {
    tokensInput: number;
    tokensOutput: number;
    costUsd: number;
    model: string;
  };
  nextActions?: string[];
}

export interface AgentArtifact {
  id: string;
  name: string;
  type: 'file' | 'code' | 'document' | 'data' | 'image' | 'binary';
  content: string | Uint8Array;
  mimeType: string;
  metadata: Record<string, unknown>;
}

export class AgentRegistry {
  private agents: Map<string, AgentSpec> = new Map();
  private capabilitiesIndex: Map<string, Set<string>> = new Map();

  register(spec: AgentSpec): void {
    if (this.agents.has(spec.id)) {
      throw new Error(`Agent ${spec.id} already registered`);
    }
    this.agents.set(spec.id, spec);
    this.indexCapabilities(spec);
  }

  unregister(agentId: string): boolean {
    const spec = this.agents.get(agentId);
    if (!spec) return false;
    this.agents.delete(agentId);
    this.removeFromCapabilitiesIndex(spec);
    return true;
  }

  get(agentId: string): AgentSpec | undefined {
    return this.agents.get(agentId);
  }

  getAll(): AgentSpec[] {
    return Array.from(this.agents.values());
  }

  findByCapability(capability: string): AgentSpec[] {
    const agentIds = this.capabilitiesIndex.get(capability) || new Set();
    return Array.from(agentIds).map(id => this.agents.get(id)!).filter(Boolean);
  }

  findByLanguage(language: Language): AgentSpec[] {
    return this.getAll().filter(agent => 
      agent.capabilities.some(c => !c.languages || c.languages.includes(language))
    );
  }

  findByFramework(framework: Framework): AgentSpec[] {
    return this.getAll().filter(agent =>
      agent.capabilities.some(c => !c.frameworks || c.frameworks.includes(framework))
    );
  }

  findBestMatch(criteria: AgentMatchCriteria): AgentSpec | null {
    const candidates = this.getAll().filter(agent => {
      if (criteria.capabilities) {
        const agentCaps = agent.capabilities.map(c => c.name);
        if (!criteria.capabilities.every(c => agentCaps.includes(c))) return false;
      }
      if (criteria.language) {
        const hasLang = agent.capabilities.some(c => c.languages?.includes(criteria.language!));
        if (!hasLang) return false;
      }
      if (criteria.framework) {
        const hasFw = agent.capabilities.some(c => c.frameworks?.includes(criteria.framework!));
        if (!hasFw) return false;
      }
      return true;
    });

    if (candidates.length === 0) return null;

    const scored = candidates.map(agent => ({
      agent,
      score: this.scoreAgent(agent, criteria),
    }));

    scored.sort((a, b) => b.score - a.score);
    return scored[0].agent;
  }

  private scoreAgent(agent: AgentSpec, criteria: AgentMatchCriteria): number {
    let score = 0;
    if (criteria.capabilities) {
      const matched = criteria.capabilities.filter(c => 
        agent.capabilities.some(ac => ac.name === c)
      ).length;
      score += matched * 10;
    }
    if (criteria.language) {
      const hasLang = agent.capabilities.some(c => c.languages?.includes(criteria.language!));
      if (hasLang) score += 5;
    }
    if (criteria.framework) {
      const hasFw = agent.capabilities.some(c => c.frameworks?.includes(criteria.framework!));
      if (hasFw) score += 5;
    }
    score -= agent.constraints.maxIterations * 0.1;
    return score;
  }

  private indexCapabilities(spec: AgentSpec): void {
    for (const cap of spec.capabilities) {
      if (!this.capabilitiesIndex.has(cap.name)) {
        this.capabilitiesIndex.set(cap.name, new Set());
      }
      this.capabilitiesIndex.get(cap.name)!.add(spec.id);
    }
  }

  private removeFromCapabilitiesIndex(spec: AgentSpec): void {
    for (const cap of spec.capabilities) {
      this.capabilitiesIndex.get(cap.name)?.delete(spec.id);
    }
  }

  createInstance(agentId: string, context: AgentContext): AgentInstance | null {
    const spec = this.agents.get(agentId);
    if (!spec) return null;

    return {
      spec,
      state: {
        id: `agent_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        status: 'idle',
        iteration: 0,
        tokensUsed: 0,
        startTime: Date.now(),
        lastActivity: Date.now(),
        memory: new Map(),
      },
      context,
    };
  }
}

export interface AgentMatchCriteria {
  capabilities?: string[];
  language?: Language;
  framework?: Framework;
}

export class TaskRegistry {
  private tasks: Map<string, TaskSpec> = new Map();
  private dependencies: Map<string, Set<string>> = new Map();
  private dependents: Map<string, Set<string>> = new Map();

  register(spec: TaskSpec): void {
    if (this.tasks.has(spec.id)) {
      throw new Error(`Task ${spec.id} already registered`);
    }
    this.tasks.set(spec.id, spec);
    
    if (spec.dependsOn) {
      this.dependencies.set(spec.id, new Set(spec.dependsOn));
      for (const dep of spec.dependsOn) {
        if (!this.dependents.has(dep)) {
          this.dependents.set(dep, new Set());
        }
        this.dependents.get(dep)!.add(spec.id);
      }
    }
  }

  unregister(taskId: string): boolean {
    const spec = this.tasks.get(taskId);
    if (!spec) return false;

    this.tasks.delete(taskId);
    this.dependencies.delete(taskId);
    
    for (const dep of spec.dependsOn || []) {
      this.dependents.get(dep)?.delete(taskId);
    }
    this.dependents.delete(taskId);

    return true;
  }

  get(taskId: string): TaskSpec | undefined {
    return this.tasks.get(taskId);
  }

  getAll(): TaskSpec[] {
    return Array.from(this.tasks.values());
  }

  getDependencies(taskId: string): string[] {
    return Array.from(this.dependencies.get(taskId) || []);
  }

  getDependents(taskId: string): string[] {
    return Array.from(this.dependents.get(taskId) || []);
  }

  getExecutionOrder(taskIds: string[]): string[] {
    const visited = new Set<string>();
    const visiting = new Set<string>();
    const order: string[] = [];

    const visit = (taskId: string) => {
      if (visiting.has(taskId)) {
        throw new Error(`Circular dependency detected involving ${taskId}`);
      }
      if (visited.has(taskId)) return;

      visiting.add(taskId);
      for (const dep of this.getDependencies(taskId)) {
        if (taskIds.includes(dep)) {
          visit(dep);
        }
      }
      visiting.delete(taskId);
      visited.add(taskId);
      order.push(taskId);
    };

    for (const taskId of taskIds) {
      if (!visited.has(taskId)) {
        visit(taskId);
      }
    }

    return order;
  }

  validate(taskId: string): { valid: boolean; errors: string[] } {
    const spec = this.tasks.get(taskId);
    if (!spec) return { valid: false, errors: [`Task ${taskId} not found`] };

    const errors: string[] = [];

    for (const dep of spec.dependsOn || []) {
      if (!this.tasks.has(dep)) {
        errors.push(`Dependency ${dep} not found`);
      }
    }

    try {
      this.getExecutionOrder([taskId, ...this.getAllDependents(taskId)]);
    } catch (e) {
      errors.push(e instanceof Error ? e.message : String(e));
    }

    return { valid: errors.length === 0, errors };
  }

  private getAllDependents(taskId: string): string[] {
    const result = new Set<string>();
    const stack = [taskId];
    
    while (stack.length > 0) {
      const current = stack.pop()!;
      for (const dep of this.getDependents(current)) {
        if (!result.has(dep)) {
          result.add(dep);
          stack.push(dep);
        }
      }
    }
    
    return Array.from(result);
  }
}

export function createAgentSpec(overrides: Partial<AgentSpec> & { id: string; name: string; role: string }): AgentSpec {
  return {
    id: overrides.id,
    name: overrides.name,
    role: overrides.role,
    capabilities: overrides.capabilities || [],
    constraints: overrides.constraints || {
      maxIterations: 5,
      maxTokensPerStep: 8000,
      timeoutSeconds: 300,
      rateLimitRPM: 10,
    },
    memory: overrides.memory || { enabled: true, scopes: ['SESSION', 'PROJECT'] },
    tools: overrides.tools || [],
    outputSchema: overrides.outputSchema || { type: 'object' },
    llmPreferences: overrides.llmPreferences || [
      { model: 'gpt-4o', temperature: 0.1 },
      { model: 'claude-3.5-sonnet', temperature: 0.1 },
    ],
    delegation: overrides.delegation || { allowed: false, maxDepth: 1 },
    metadata: overrides.metadata || {},
  };
}

export function createTaskSpec(overrides: Partial<TaskSpec> & { id: string; name: string; description: string }): TaskSpec {
  return {
    id: overrides.id,
    name: overrides.name,
    description: overrides.description,
    capabilitiesRequired: overrides.capabilitiesRequired || [],
    inputs: overrides.inputs || {},
    outputs: overrides.outputs || {},
    dependsOn: overrides.dependsOn,
    humanGate: overrides.humanGate || false,
    retryPolicy: overrides.retryPolicy || { maxAttempts: 3, onFailure: 'escalate' },
  };
}

export function createCapability(
  name: string,
  description: string,
  inputSchema: JSONSchema,
  outputSchema: JSONSchema,
  options: { languages?: Language[]; frameworks?: Framework[] } = {}
): AgentCapability {
  return {
    name,
    description,
    inputSchema,
    outputSchema,
    languages: options.languages,
    frameworks: options.frameworks,
  };
}

export const StandardCapabilities = {
  codeGeneration: createCapability(
    'code_generation',
    'Generate code in specified language/framework',
    {
      type: 'object',
      properties: {
        language: { type: 'string' },
        framework: { type: 'string' },
        specification: { type: 'object' },
        context: { type: 'object' },
      },
      required: ['language', 'specification'],
    },
    {
      type: 'object',
      properties: {
        files: { type: 'object', additionalProperties: { type: 'string' } },
        tests: { type: 'object', additionalProperties: { type: 'string' } },
        documentation: { type: 'string' },
      },
    },
    { languages: ['python', 'typescript', 'javascript', 'go', 'rust', 'java', 'csharp'] }
  ),

  codeReview: createCapability(
    'code_review',
    'Review code for quality, security, and best practices',
    {
      type: 'object',
      properties: {
        files: { type: 'object', additionalProperties: { type: 'string' } },
        criteria: { type: 'array', items: { type: 'string' } },
      },
      required: ['files'],
    },
    {
      type: 'object',
      properties: {
        issues: { type: 'array', items: { type: 'object' } },
        score: { type: 'number' },
        suggestions: { type: 'array', items: { type: 'string' } },
      },
    }
  ),

  testing: createCapability(
    'testing',
    'Generate and run tests',
    {
      type: 'object',
      properties: {
        code: { type: 'object', additionalProperties: { type: 'string' } },
        language: { type: 'string' },
        framework: { type: 'string' },
        testTypes: { type: 'array', items: { type: 'string', enum: ['unit', 'integration', 'e2e', 'property'] } },
      },
      required: ['code', 'language'],
    },
    {
      type: 'object',
      properties: {
        testFiles: { type: 'object', additionalProperties: { type: 'string' } },
        results: { type: 'object' },
        coverage: { type: 'object' },
      },
    }
  ),

  refactoring: createCapability(
    'refactoring',
    'Refactor code for improved structure',
    {
      type: 'object',
      properties: {
        code: { type: 'object', additionalProperties: { type: 'string' } },
        goals: { type: 'array', items: { type: 'string' } },
        language: { type: 'string' },
      },
      required: ['code', 'language'],
    },
    {
      type: 'object',
      properties: {
        refactoredCode: { type: 'object', additionalProperties: { type: 'string' } },
        changes: { type: 'array', items: { type: 'object' } },
      },
    }
  ),

  documentation: createCapability(
    'documentation',
    'Generate documentation from code',
    {
      type: 'object',
      properties: {
        code: { type: 'object', additionalProperties: { type: 'string' } },
        language: { type: 'string' },
        format: { type: 'string', enum: ['markdown', 'openapi', 'jsdoc', 'docstring'] },
      },
      required: ['code', 'language'],
    },
    {
      type: 'object',
      properties: {
        documentation: { type: 'string' },
        metadata: { type: 'object' },
      },
    }
  ),

  architecture: createCapability(
    'architecture',
    'Design software architecture',
    {
      type: 'object',
      properties: {
        requirements: { type: 'object' },
        constraints: { type: 'object' },
        preferences: { type: 'object' },
      },
      required: ['requirements'],
    },
    {
      type: 'object',
      properties: {
        components: { type: 'array', items: { type: 'object' } },
        interfaces: { type: 'array', items: { type: 'object' } },
        dataFlow: { type: 'object' },
        decisions: { type: 'array', items: { type: 'object' } },
      },
    }
  ),

  deployment: createCapability(
    'deployment',
    'Create deployment configurations',
    {
      type: 'object',
      properties: {
        project: { type: 'object' },
        target: { type: 'string', enum: ['kubernetes', 'docker', 'serverless', 'vm', 'bare-metal'] },
        environment: { type: 'string', enum: ['development', 'staging', 'production'] },
      },
      required: ['project', 'target'],
    },
    {
      type: 'object',
      properties: {
        configs: { type: 'object', additionalProperties: { type: 'string' } },
        scripts: { type: 'object', additionalProperties: { type: 'string' } },
      },
    }
  ),
};

export const agentRegistry = new AgentRegistry();
export const taskRegistry = new TaskRegistry();