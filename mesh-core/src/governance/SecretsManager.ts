import type { SecretRef } from '../types';

export interface SecretResolution {
  name: string;
  value: string | null;
  resolved: boolean;
  engine: string;
  version?: string;
  error?: string;
}

export interface RotationResult {
  name: string;
  rotated: boolean;
  newVersion?: string;
  error?: string;
}

export class SecretsManager {
  private secrets: Map<string, string> = new Map();
  private engines: Map<string, SecretEngine> = new Map();

  constructor() {
    this.registerEngine('env', new EnvSecretEngine());
    this.registerEngine('memory', new InMemorySecretEngine(this.secrets));
  }

  registerEngine(name: string, engine: SecretEngine): void {
    this.engines.set(name, engine);
  }

  setSecret(name: string, value: string): void {
    this.secrets.set(name, value);
  }

  async resolve(ref: SecretRef): Promise<SecretResolution> {
    const engine = this.engines.get(ref.engine);
    if (!engine) {
      return { name: ref.name, value: null, resolved: false, engine: ref.engine, error: `Unknown engine: ${ref.engine}` };
    }

    try {
      const value = await engine.resolve(ref);
      return { name: ref.name, value, resolved: true, engine: ref.engine, version: ref.version };
    } catch (err) {
      return { name: ref.name, value: null, resolved: false, engine: ref.engine, error: String(err) };
    }
  }

  async resolveBatch(refs: SecretRef[]): Promise<SecretResolution[]> {
    return Promise.all(refs.map(r => this.resolve(r)));
  }

  async rotate(ref: SecretRef, newValue?: string): Promise<RotationResult> {
    const engine = this.engines.get(ref.engine);
    if (!engine) {
      return { name: ref.name, rotated: false, error: `Unknown engine: ${ref.engine}` };
    }
    if (!engine.rotate) {
      return { name: ref.name, rotated: false, error: `Engine ${ref.engine} does not support rotation` };
    }
    try {
      const newVersion = await engine.rotate(ref, newValue);
      return { name: ref.name, rotated: true, newVersion };
    } catch (err) {
      return { name: ref.name, rotated: false, error: String(err) };
    }
  }
}

export interface SecretEngine {
  name: string;
  resolve(ref: SecretRef): Promise<string>;
  rotate?(ref: SecretRef, newValue?: string): Promise<string>;
}

export class EnvSecretEngine implements SecretEngine {
  name = 'env';

  async resolve(ref: SecretRef): Promise<string> {
    const value = process.env[ref.name];
    if (value === undefined) {
      throw new Error(`Environment variable ${ref.name} not set`);
    }
    return value;
  }
}

export class InMemorySecretEngine implements SecretEngine {
  name = 'memory';
  private store: Map<string, string>;

  constructor(store: Map<string, string>) {
    this.store = store;
  }

  async resolve(ref: SecretRef): Promise<string> {
    const value = this.store.get(ref.name);
    if (value === undefined) {
      throw new Error(`Secret ${ref.name} not found in memory store`);
    }
    return value;
  }

  async rotate(ref: SecretRef, newValue?: string): Promise<string> {
    if (newValue) {
      this.store.set(ref.name, newValue);
    }
    return 'rotated';
  }
}

export const secretsManager = new SecretsManager();
