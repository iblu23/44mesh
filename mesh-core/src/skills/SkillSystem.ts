/**
 * Skill System - Reusable, versioned capability packages
 */

import { EventEmitter } from 'events';
import {
  SkillSpec,
  SkillPackage,
  SkillTest,
  SkillMetadata,
  SkillDependency,
  LockFile,
  SkillLockEntry,
  ToolLockEntry,
  AgentSpec,
  TaskSpec,
  ToolSpec,
  KnowledgeRef,
  TemplateRef,
} from '../types';

export interface SkillResolutionResult {
  skill: SkillPackage;
  dependencies: SkillPackage[];
  lockEntry: SkillLockEntry;
}

export interface SkillInstallOptions {
  registry?: string;
  offline?: boolean;
  force?: boolean;
  dev?: boolean;
}

export interface SkillPublishOptions {
  registry: string;
  token: string;
  publicKey?: string;
  privateKey?: string;
}

export class SkillRegistry extends EventEmitter {
  private skills: Map<string, SkillPackage> = new Map();
  private versions: Map<string, Map<string, SkillPackage>> = new Map();
  private lockFile: LockFile | null = null;
  private registryUrl: string;

  constructor(registryUrl = 'https://registry.31mesh.io') {
    super();
    this.registryUrl = registryUrl;
  }

  async initialize(lockFilePath?: string): Promise<void> {
    if (lockFilePath) {
      await this.loadLockFile(lockFilePath);
    }
    this.emit('initialized');
  }

  async loadLockFile(path: string): Promise<void> {
    const fs = await import('fs/promises');
    const content = await fs.readFile(path, 'utf-8');
    this.lockFile = JSON.parse(content);
    this.emit('lockfile:loaded', this.lockFile);
  }

  async saveLockFile(path: string): Promise<void> {
    if (!this.lockFile) return;
    const fs = await import('fs/promises');
    this.lockFile.hash = await this.computeLockHash();
    await fs.writeFile(path, JSON.stringify(this.lockFile, null, 2));
    this.emit('lockfile:saved', path);
  }

  private async computeLockHash(): Promise<string> {
    if (!this.lockFile) return '';
    const crypto = await import('crypto');
    const content = JSON.stringify({
      skills: this.lockFile.skills,
      tools: this.lockFile.tools,
    });
    return crypto.createHash('sha256').update(content).digest('hex');
  }

  register(skill: SkillPackage): void {
    const id = skill.manifest.id;
    const version = skill.manifest.version;

    if (!this.versions.has(id)) {
      this.versions.set(id, new Map());
    }
    
    this.versions.get(id)!.set(version, skill);
    this.skills.set(`${id}@${version}`, skill);
    this.emit('registered', { id, version });
  }

  unregister(id: string, version?: string): boolean {
    if (version) {
      const key = `${id}@${version}`;
      const result = this.skills.delete(key);
      this.versions.get(id)?.delete(version);
      this.emit('unregistered', { id, version });
      return result;
    }

    const versions = this.versions.get(id);
    if (!versions) return false;
    
    for (const [ver] of versions) {
      this.skills.delete(`${id}@${ver}`);
    }
    this.versions.delete(id);
    this.emit('unregistered', { id, version: 'all' });
    return true;
  }

  get(id: string, version?: string): SkillPackage | undefined {
    if (version) {
      return this.skills.get(`${id}@${version}`);
    }
    const versions = this.versions.get(id);
    if (!versions || versions.size === 0) return undefined;
    
    const sortedVersions = Array.from(versions.keys()).sort(this.compareVersions).reverse();
    return versions.get(sortedVersions[0]);
  }

  getAll(): SkillPackage[] {
    return Array.from(this.skills.values());
  }

  getVersions(id: string): string[] {
    const versions = this.versions.get(id);
    if (!versions) return [];
    return Array.from(versions.keys()).sort(this.compareVersions).reverse();
  }

  private compareVersions(a: string, b: string): number {
    const parseVersion = (v: string) => v.split('.').map(n => parseInt(n) || 0);
    const pa = parseVersion(a);
    const pb = parseVersion(b);
    for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
      const na = pa[i] || 0;
      const nb = pb[i] || 0;
      if (na !== nb) return na - nb;
    }
    return 0;
  }

  async install(spec: string, options: SkillInstallOptions = {}): Promise<SkillResolutionResult> {
    const { name, version } = this.parseSpec(spec);
    
    if (this.lockFile && !options.force) {
      const lockEntry = this.lockFile.skills.find(e => e.id === name);
      if (lockEntry && (!version || this.satisfies(lockEntry.resolvedVersion, version))) {
        const skill = this.get(name, lockEntry.resolvedVersion);
        if (skill) {
          return { skill, dependencies: [], lockEntry };
        }
      }
    }

    // In a real implementation, this would fetch from registry
    throw new Error(`Registry resolution not implemented for ${name}@${version}`);
  }

  private parseSpec(spec: string): { name: string; version?: string } {
    const [name, version] = spec.split('@');
    return { name, version };
  }

  private satisfies(installed: string, required: string): boolean {
    if (required.startsWith('^')) {
      const reqMajor = parseInt(required.slice(1).split('.')[0]);
      const insMajor = parseInt(installed.split('.')[0]);
      return insMajor === reqMajor;
    }
    if (required.startsWith('~')) {
      const [reqMajor, reqMinor] = required.slice(1).split('.').map(n => parseInt(n));
      const [insMajor, insMinor] = installed.split('.').map(n => parseInt(n));
      return insMajor === reqMajor && insMinor === reqMinor;
    }
    return installed === required;
  }

  private async updateLockFile(skill: SkillPackage, dependencies: SkillPackage[]): Promise<void> {
    if (!this.lockFile) {
      this.lockFile = {
        version: 1,
        skills: [],
        tools: [],
        generatedAt: Date.now(),
        hash: '',
      };
    }

    const existingIndex = this.lockFile.skills.findIndex(e => e.id === skill.manifest.id);
    const lockEntry: SkillLockEntry = {
      id: skill.manifest.id,
      version: skill.manifest.version,
      resolvedVersion: skill.manifest.version,
      dependencies: skill.manifest.metadata.dependencies.map(d => ({ id: d.id, version: d.version, optional: d.optional })),
      hash: await this.computePackageHash(skill),
      source: 'registry',
    };

    if (existingIndex >= 0) {
      this.lockFile.skills[existingIndex] = lockEntry;
    } else {
      this.lockFile.skills.push(lockEntry);
    }

    for (const dep of dependencies) {
      const depIndex = this.lockFile.skills.findIndex(e => e.id === dep.manifest.id);
      const depEntry: SkillLockEntry = {
        id: dep.manifest.id,
        version: dep.manifest.version,
        resolvedVersion: dep.manifest.version,
        dependencies: dep.manifest.metadata.dependencies.map(d => ({ id: d.id, version: d.version, optional: d.optional })),
        hash: await this.computePackageHash(dep),
        source: 'registry',
      };
      if (depIndex >= 0) {
        this.lockFile.skills[depIndex] = depEntry;
      } else {
        this.lockFile.skills.push(depEntry);
      }
    }

    this.lockFile.generatedAt = Date.now();
  }

  private async computePackageHash(skill: SkillPackage): Promise<string> {
    const crypto = await import('crypto');
    const content = JSON.stringify({
      manifest: skill.manifest,
      agents: Array.from(skill.agents.entries()),
      tasks: Array.from(skill.tasks.entries()),
      tools: Array.from(skill.tools.entries()),
    });
    return crypto.createHash('sha256').update(content).digest('hex');
  }
}

export class SkillLoader {
  private registry: SkillRegistry;

  constructor(registry: SkillRegistry) {
    this.registry = registry;
  }

  async loadFromDirectory(dirPath: string): Promise<SkillPackage[]> {
    const fs = await import('fs/promises');
    const path = await import('path');
    
    const entries = await fs.readdir(dirPath, { withFileTypes: true });
    const skills: SkillPackage[] = [];

    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      
      const skillDir = path.join(dirPath, entry.name);
      try {
        const skill = await this.loadSkill(skillDir);
        this.registry.register(skill);
        skills.push(skill);
      } catch (error) {
        this.registry.emit('loadError', { skillDir, error });
      }
    }

    return skills;
  }

  async loadSkill(skillDir: string): Promise<SkillPackage> {
    const fs = await import('fs/promises');
    const path = await import('path');
    const yaml = await import('js-yaml');

    const manifestPath = path.join(skillDir, 'skill.yaml');
    const manifestContent = await fs.readFile(manifestPath, 'utf-8');
    const manifest = yaml.load(manifestContent) as SkillSpec;

    const agents = new Map<string, AgentSpec>();
    const agentsDir = path.join(skillDir, 'agents');
    try {
      const agentFiles = await fs.readdir(agentsDir);
      for (const file of agentFiles) {
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          const content = await fs.readFile(path.join(agentsDir, file), 'utf-8');
          const agent = yaml.load(content) as AgentSpec;
          agents.set(agent.id, agent);
        }
      }
    } catch {}

    const tasks = new Map<string, TaskSpec>();
    const tasksDir = path.join(skillDir, 'tasks');
    try {
      const taskFiles = await fs.readdir(tasksDir);
      for (const file of taskFiles) {
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          const content = await fs.readFile(path.join(tasksDir, file), 'utf-8');
          const task = yaml.load(content) as TaskSpec;
          tasks.set(task.id, task);
        }
      }
    } catch {}

    const tools = new Map<string, ToolSpec>();
    const toolsDir = path.join(skillDir, 'tools');
    try {
      const toolFiles = await fs.readdir(toolsDir);
      for (const file of toolFiles) {
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          const content = await fs.readFile(path.join(toolsDir, file), 'utf-8');
          const tool = yaml.load(content) as ToolSpec;
          tools.set(tool.id, tool);
        }
      }
    } catch {}

    const templates = new Map<string, TemplateRef>();
    const templatesDir = path.join(skillDir, 'templates');
    try {
      const templateFiles = await fs.readdir(templatesDir);
      for (const file of templateFiles) {
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          const content = await fs.readFile(path.join(templatesDir, file), 'utf-8');
          const template = yaml.load(content) as TemplateRef;
          templates.set(template.id, template);
        }
      }
    } catch {}

    const tests: SkillTest[] = [];
    const testsDir = path.join(skillDir, 'tests');
    try {
      const testFiles = await fs.readdir(testsDir);
      for (const file of testFiles) {
        if (file.endsWith('.yaml') || file.endsWith('.yml')) {
          const content = await fs.readFile(path.join(testsDir, file), 'utf-8');
          const test = yaml.load(content) as SkillTest;
          tests.push(test);
        }
      }
    } catch {}

    const knowledge = new Map<string, KnowledgeRef>();

    return {
      manifest,
      agents,
      tasks,
      tools,
      knowledge,
      templates,
      tests,
    };
  }
}

export class SkillValidator {
  static validate(spec: SkillSpec): { valid: boolean; errors: string[]; warnings: string[] } {
    const errors: string[] = [];
    const warnings: string[] = [];

    if (!spec.id) errors.push('Skill must have an id');
    if (!spec.name) errors.push('Skill must have a name');
    if (!spec.version) errors.push('Skill must have a version');
    if (!spec.description) warnings.push('Skill should have a description');

    if (spec.version && !/^\d+\.\d+\.\d+(-.+)?$/.test(spec.version)) {
      errors.push('Version must follow semver format (x.y.z)');
    }

    const agentIds = new Set(spec.agents?.map(a => a.id) || []);
    const taskIds = new Set(spec.tasks?.map(t => t.id) || []);

    for (const step of spec.steps || []) {
      if (step.agent && !agentIds.has(step.agent)) {
        errors.push(`Step ${step.id} references unknown agent ${step.agent}`);
      }
      if (step.task && !taskIds.has(step.task)) {
        errors.push(`Step ${step.id} references unknown task ${step.task}`);
      }
      for (const dep of step.dependsOn || []) {
        if (!agentIds.has(dep) && !taskIds.has(dep)) {
          warnings.push(`Step ${step.id} depends on unknown ${dep}`);
        }
      }
    }

    for (const dep of spec.metadata?.dependencies || []) {
      if (!dep.id) errors.push('Dependency must have an id');
      if (!dep.version) warnings.push(`Dependency ${dep.id} should specify version`);
    }

    return { valid: errors.length === 0, errors, warnings };
  }

  static validatePackage(pkg: SkillPackage): { valid: boolean; errors: string[]; warnings: string[] } {
    const specErrors = this.validate(pkg.manifest);
    
    const toolIds = new Set(pkg.tools.keys());
    for (const agent of pkg.agents.values()) {
      for (const toolRef of agent.tools) {
        if (!toolIds.has(toolRef.id)) {
          specErrors.warnings.push(`Agent ${agent.id} references unknown tool ${toolRef.id}`);
        }
      }
    }

    return specErrors;
  }
}

export const skillRegistry = new SkillRegistry();
export const skillLoader = new SkillLoader(skillRegistry);