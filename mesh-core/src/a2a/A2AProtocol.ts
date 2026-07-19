/**
 * A2A Protocol - Agent-to-Agent communication for distributed mesh
 */

import { EventEmitter } from 'events';
import {
  A2AAgentCard,
  A2ACapability,
  A2ASkill,
  A2ATask,
  A2ATaskResult,
  A2AAuth,
  A2ASecurityConfig,
  A2ANodeConfig,
  CostSnapshot,
  JSONSchema
} from '../types';
</Schema>
<parameter=oldString>
import { EventEmitter } from 'events';
import {
  A2AAgentCard,
  A2ACapability,
  A2ASkill,
  A2ATask,
  A2ATaskResult,
  A2AAuth,
  A2ASecurityConfig,
  A2ANodeConfig,
  CostSnapshot,
} from '../types';

export interface A2AClientConfig {
  meshId: string;
  nodeId: string;
  endpoint: string;
  capabilities: A2ACapability[];
  skills: A2ASkill[];
  auth: A2AAuth;
  security: A2ASecurityConfig;
}

export interface MeshNode {
  config: A2ANodeConfig;
  healthy: boolean;
  load: number;
  lastHealthCheck: number;
}

export class A2AClient extends EventEmitter {
  private config: A2AClientConfig;
  private nodes: Map<string, MeshNode> = new Map();
  private authenticated = false;
  private token?: string;
  private tokenExpiry = 0;

  constructor(config: A2AClientConfig) {
    super();
    this.config = config;
  }

  async initialize(): Promise<void> {
    await this.authenticate();
    this.startHeartbeat();
  }

  async shutdown(): Promise<void> {
    // Cleanup
  }

  private async authenticate(): Promise<void> {
    if (this.config.auth.type === 'none') {
      this.authenticated = true;
      return;
    }
    // Simulate token-based auth
    this.token = `token_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    this.tokenExpiry = Date.now() + (this.config.security.tokenRotationHours * 60 * 60 * 1000);
    this.authenticated = true;
  }

  private startHeartbeat(): void {
    setInterval(() => {
      // Heartbeat logic
      this.emit('heartbeat');
    }, 30000);
  }

  addNode(node: A2ANodeConfig): void {
    this.nodes.set(node.id, {
      config: node,
      healthy: true,
      load: 0,
      lastHealthCheck: Date.now(),
    });
    this.emit('nodeAdded', node);
  }

  removeNode(nodeId: string): boolean {
    const removed = this.nodes.delete(nodeId);
    if (removed) this.emit('nodeRemoved', nodeId);
    return removed;
  }

  getNode(nodeId: string): MeshNode | undefined {
    return this.nodes.get(nodeId);
  }

  getNodes(): MeshNode[] {
    return Array.from(this.nodes.values());
  }

  getHealthyNodes(): MeshNode[] {
    return Array.from(this.nodes.values()).filter(n => n.healthy);
  }

  async updateNodeHealth(nodeId: string, healthy: boolean): Promise<void> {
    const node = this.nodes.get(nodeId);
    if (node) {
      node.healthy = healthy;
      node.lastHealthCheck = Date.now();
      this.emit('healthChanged', { nodeId, healthy });
    }
  }

  selectNode(capability: string): MeshNode | null {
    const healthyNodes = this.getHealthyNodes().filter(n => 
      n.config.capabilities.includes(capability)
    );

    if (healthyNodes.length === 0) return null;

    // Least loaded selection
    return healthyNodes.reduce((min, node) => node.load < min.load ? node : min);
  }

  incrementLoad(nodeId: string): void {
    const node = this.nodes.get(nodeId);
    if (node) node.load++;
  }

  decrementLoad(nodeId: string): void {
    const node = this.nodes.get(nodeId);
    if (node) node.load = Math.max(0, node.load - 1);
  }
}

export class A2ARegistry extends EventEmitter {
  private nodes: Map<string, A2AAgentCard> = new Map();
  private capabilityIndex: Map<string, Set<string>> = new Map();
  private skillIndex: Map<string, Set<string>> = new Map();

  async initialize(): Promise<void> {
    // Initialize registry
  }

  async shutdown(): Promise<void> {
    this.nodes.clear();
    this.capabilityIndex.clear();
    this.skillIndex.clear();
  }

  async register(card: A2AAgentCard): Promise<void> {
    this.nodes.set(card.id, card);
    
    for (const cap of card.capabilities) {
      if (!this.capabilityIndex.has(cap.name)) {
        this.capabilityIndex.set(cap.name, new Set());
      }
      this.capabilityIndex.get(cap.name)!.add(card.id);
    }

    for (const skill of card.skills) {
      if (!this.skillIndex.has(skill.name)) {
        this.skillIndex.set(skill.name, new Set());
      }
      this.skillIndex.get(skill.name)!.add(card.id);
    }

    this.emit('registered', card);
  }

  async deregister(nodeId: string): Promise<void> {
    const card = this.nodes.get(nodeId);
    if (!card) return;

    for (const cap of card.capabilities) {
      this.capabilityIndex.get(cap.name)?.delete(nodeId);
    }

    for (const skill of card.skills) {
      this.skillIndex.get(skill.name)?.delete(nodeId);
    }

    this.nodes.delete(nodeId);
    this.emit('deregistered', nodeId);
  }

  async heartbeat(nodeId: string): Promise<void> {
    const card = this.nodes.get(nodeId);
    if (card) {
      card.metadata.lastHeartbeat = Date.now();
      this.emit('heartbeat', nodeId);
    }
  }

  findByCapability(capabilityName: string): A2AAgentCard[] {
    const nodeIds = this.capabilityIndex.get(capabilityName) || new Set();
    return Array.from(nodeIds).map(id => this.nodes.get(id)!).filter(Boolean);
  }

  findBySkill(skillName: string): A2AAgentCard[] {
    const nodeIds = this.skillIndex.get(skillName) || new Set();
    return Array.from(nodeIds).map(id => this.nodes.get(id)!).filter(Boolean);
  }

  getNode(nodeId: string): A2AAgentCard | undefined {
    return this.nodes.get(nodeId);
  }

  getAllNodes(): A2AAgentCard[] {
    return Array.from(this.nodes.values());
  }
}

export class A2AServer extends EventEmitter {
  private config: A2AClientConfig;
  private handlers: Map<string, A2ATaskHandler> = new Map();

  constructor(config: A2AClientConfig) {
    super();
    this.config = config;
  }

  registerHandler(skillId: string, handler: A2ATaskHandler): void {
    this.handlers.set(skillId, handler);
  }

  unregisterHandler(skillId: string): void {
    this.handlers.delete(skillId);
  }

  async handleTask(task: A2ATask, context: Record<string, unknown>): Promise<A2ATaskResult> {
    const handler = this.handlers.get(task.skillId);
    if (!handler) {
      return {
        taskId: task.id,
        status: 'failed',
        error: `No handler for skill: ${task.skillId}`,
      };
    }

try {
      const output = await handler(task.input, context);
      const cost: CostSnapshot = {
        tokensInput: 0,
        tokensOutput: 0,
        costUsd: 0,
        model: 'unknown',
      };
      return {
        taskId: task.id,
        status: 'completed',
        output,
        cost,
      };
    } catch (error) {
      return {
        taskId: task.id,
        status: 'failed',
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  getRegisteredSkills(): string[] {
    return Array.from(this.handlers.keys());
  }
}

export type A2ATaskHandler = (input: Record<string, unknown>, context: Record<string, unknown>) => Promise<Record<string, unknown>>;

// Capability and Skill builders
export function createCapability(
  name: string,
  description: string,
  inputSchema: JSONSchema,
  outputSchema: JSONSchema
): A2ACapability {
  return { name, description, inputSchema, outputSchema };
}

export function createSkill(
  id: string,
  name: string,
  description: string,
  tags: string[] = [],
  examples: string[] = []
): A2ASkill {
  return { id, name, description, tags, examples };
}

export function createAuthConfig(type: A2AAuth['type'], config: Record<string, unknown> = {}): A2AAuth {
  return { type, config };
}