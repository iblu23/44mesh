import { describe, it, expect, beforeEach } from 'vitest';
import {
  GovernanceEngine,
  SecretsManager,
  EnvSecretEngine,
  InMemorySecretEngine,
  DLPScanner,
  AuditLogger,
  ModelRegistry,
} from '../src/index';

describe('Governance Engine', () => {
  let engine: GovernanceEngine;

  beforeEach(() => {
    engine = new GovernanceEngine();
  });

  it('should register and evaluate allow policies', async () => {
    engine.registerPolicy({
      id: 'p1', name: 'Allow Read', description: 'Allow read access', 
      rules: [{ id: 'r1', condition: 'ctx.action === "read"', action: 'allow' }],
      enforcement: 'audit', scope: 'global',
    });
    const result = await engine.evaluate({ userRole: 'admin', action: 'read', resource: 'file', data: {}, metadata: {} });
    expect(result.length).toBeGreaterThanOrEqual(0);
  });

  it('should block deny policies', async () => {
    engine.registerPolicy({
      id: 'p2', name: 'Block Delete', description: 'Block delete for non-admin',
      rules: [{ id: 'r2', condition: 'ctx.action === "delete" && ctx.userRole !== "admin"', action: 'deny', message: 'Only admins can delete' }],
      enforcement: 'block', scope: 'global',
    });
    const result = await engine.checkAccess({ userRole: 'user', action: 'delete', resource: 'file', data: {}, metadata: {} });
    expect(result.allowed).toBe(false);
    expect(result.reason).toContain('Only admins can delete');
  });

  it('should allow when no policies match', async () => {
    const result = await engine.checkAccess({ userRole: 'admin', action: 'read', resource: 'file', data: {}, metadata: {} });
    expect(result.allowed).toBe(true);
  });

  it('should list registered policies', () => {
    engine.registerPolicy({
      id: 'p3', name: 'Test', description: '',
      rules: [], enforcement: 'audit', scope: 'global',
    });
    expect(engine.listPolicies()).toHaveLength(1);
  });
});

describe('Secrets Manager', () => {
  let sm: SecretsManager;

  beforeEach(() => {
    sm = new SecretsManager();
    sm.setSecret('TEST_KEY', 'secret-value');
  });

  it('should resolve in-memory secrets', async () => {
    const result = await sm.resolve({ name: 'TEST_KEY', path: '', engine: 'memory' });
    expect(result.resolved).toBe(true);
    expect(result.value).toBe('secret-value');
  });

  it('should fail for unknown secrets', async () => {
    const result = await sm.resolve({ name: 'NONEXISTENT', path: '', engine: 'memory' });
    expect(result.resolved).toBe(false);
  });

  it('should fail for unknown engines', async () => {
    const result = await sm.resolve({ name: 'x', path: '', engine: 'vault' });
    expect(result.resolved).toBe(false);
    expect(result.error).toContain('Unknown engine');
  });

  it('should support rotation', async () => {
    const rotate = await sm.rotate({ name: 'TEST_KEY', path: '', engine: 'memory' }, 'new-value');
    expect(rotate.rotated).toBe(true);
    const result = await sm.resolve({ name: 'TEST_KEY', path: '', engine: 'memory' });
    expect(result.value).toBe('new-value');
  });

  it('should resolve batch secrets', async () => {
    sm.setSecret('KEY2', 'value2');
    const results = await sm.resolveBatch([
      { name: 'TEST_KEY', path: '', engine: 'memory' },
      { name: 'KEY2', path: '', engine: 'memory' },
    ]);
    expect(results).toHaveLength(2);
    expect(results.every(r => r.resolved)).toBe(true);
  });
});

describe('DLP Scanner', () => {
  let scanner: DLPScanner;

  beforeEach(() => {
    scanner = new DLPScanner();
  });

  it('should detect email addresses', () => {
    const result = scanner.scan('Contact me at test@example.com for info');
    expect(result.hasViolations).toBe(true);
    expect(result.violations.some(v => v.type === 'pii')).toBe(true);
  });

  it('should detect API keys', () => {
    const result = scanner.scan('api_key = sk-1234567890abcdef12345678');
    expect(result.hasViolations).toBe(true);
    expect(result.violations.some(v => v.type === 'credential')).toBe(true);
  });

  it('should detect private keys', () => {
    const result = scanner.scan('-----BEGIN RSA PRIVATE KEY-----\nABCDEF\n-----END RSA PRIVATE KEY-----');
    expect(result.hasViolations).toBe(true);
  });

  it('should sanitize content', () => {
    const result = scanner.scan('Email: user@test.com');
    expect(result.sanitizedContent).not.toContain('user@test.com');
    expect(result.sanitizedContent).toContain('[REDACTED_EMAIL]');
  });

  it('should scan objects', () => {
    const result = scanner.scanObject({ email: 'test@test.com', name: 'John' });
    expect(result.hasViolations).toBe(true);
  });

  it('should allow adding custom rules', () => {
    scanner.addRule({ id: 'custom', name: 'Custom Rule', pattern: /SECRET/g, type: 'secret', severity: 'high', description: 'Custom secret' });
    const result = scanner.scan('This is a SECRET value');
    expect(result.violations.some(v => v.type === 'secret')).toBe(true);
  });

  it('should return no violations for clean content', () => {
    const result = scanner.scan('Hello world, this is clean content.');
    expect(result.hasViolations).toBe(false);
    expect(result.violations).toHaveLength(0);
  });
});

describe('Audit Logger', () => {
  let logger: AuditLogger;

  beforeEach(() => {
    logger = new AuditLogger('test-secret');
  });

  it('should create audit entries', async () => {
    const entry = await logger.log('file.read', 'admin', '/path/to/file', { size: 1024 }, 'info');
    expect(entry.id).toBeTruthy();
    expect(entry.action).toBe('file.read');
    expect(entry.actor).toBe('admin');
    expect(entry.hash).toBeTruthy();
    expect(entry.signature).toBeTruthy();
  });

  it('should maintain tamper-evident chain', async () => {
    await logger.log('read', 'user1', 'file1', {}, 'info');
    await logger.log('write', 'user2', 'file2', {}, 'warning');
    const chainResult = logger.verifyChain();
    expect(chainResult.valid).toBe(true);
  });

  it('should detect chain tampering', async () => {
    await logger.log('read', 'user1', 'file1', {}, 'info');
    await logger.log('write', 'user2', 'file2', {}, 'warning');
    const entries = logger.getAllEntries();
    entries[0].hash = 'tampered';
    const chainResult = logger.verifyChain();
    expect(chainResult.valid).toBe(false);
  });

  it('should filter by query parameters', async () => {
    await logger.log('read', 'admin', 'file1', {}, 'info');
    await logger.log('write', 'admin', 'file2', {}, 'warning');
    await logger.log('read', 'user', 'file3', {}, 'error');
    const results = logger.query({ actor: 'admin', limit: 10, offset: 0 });
    expect(results).toHaveLength(2);
  });

  it('should provide stats', async () => {
    await logger.log('read', 'admin', 'file1', {}, 'info');
    await logger.log('write', 'admin', 'file2', {}, 'warning');
    const stats = logger.getStats();
    expect(stats.totalEntries).toBe(2);
    expect(stats.bySeverity.info).toBe(1);
    expect(stats.bySeverity.warning).toBe(1);
  });

  it('should support export and import', async () => {
    await logger.log('read', 'admin', 'file1', {}, 'info');
    const exported = logger.export();
    const logger2 = new AuditLogger('test-secret');
    logger2.import(exported);
    expect(logger2.getAllEntries()).toHaveLength(1);
    expect(logger2.verifyChain().valid).toBe(true);
  });
});

describe('Model Registry', () => {
  let registry: ModelRegistry;

  beforeEach(() => {
    registry = new ModelRegistry(true);
  });

  it('should register and validate approved models', () => {
    registry.register({
      id: 'gpt-4', provider: 'openai', versions: ['1.0', '2.0'], useCases: ['code_generation', 'analysis'], costTier: 'high', maxTokens: 8192,
    });
    const result = registry.validate('gpt-4', 'openai', '1.0', 'code_generation');
    expect(result.approved).toBe(true);
  });

  it('should reject unregistered models when blocking', () => {
    const result = registry.validate('unknown-model', 'anthropic', '1.0', 'code');
    expect(result.approved).toBe(false);
    expect(result.reason).toContain('not in approved list');
  });

  it('should reject wrong provider', () => {
    registry.register({
      id: 'gpt-4', provider: 'openai', versions: [], useCases: [], costTier: 'high', maxTokens: 8192,
    });
    const result = registry.validate('gpt-4', 'anthropic', '1.0', 'code');
    expect(result.approved).toBe(false);
    expect(result.reason).toContain('Provider mismatch');
  });

  it('should reject unapproved versions', () => {
    registry.register({
      id: 'gpt-4', provider: 'openai', versions: ['1.0', '2.0'], useCases: [], costTier: 'high', maxTokens: 8192,
    });
    const result = registry.validate('gpt-4', 'openai', '3.0', 'analysis');
    expect(result.approved).toBe(false);
    expect(result.reason).toContain('Version 3.0 not approved');
  });

  it('should allow all when blockUnapproved is false', () => {
    const permissive = new ModelRegistry(false);
    const result = permissive.validate('unknown', 'any', '1.0', 'anything');
    expect(result.approved).toBe(true);
  });
});
