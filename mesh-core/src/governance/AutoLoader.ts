import { GovernanceEngine, governanceEngine } from './GovernanceEngine';
import { SecretsManager, secretsManager } from './SecretsManager';
import { DLPScanner, dlpScanner, DLPDetectionRule } from './DLPScanner';
import { ModelRegistry, modelRegistry } from './ModelRegistry';
import type { GovernanceConfig, GovernancePolicy, DLPConfig, SecretConfig, ModelRegistryConfig } from '../types';

export interface GovernanceAutoLoaderResult {
  engine: GovernanceEngine;
  secrets: SecretsManager;
  dlp: DLPScanner;
  registry: ModelRegistry;
}

export function configureGovernance(config: GovernanceConfig): GovernanceAutoLoaderResult {
  // Load policies
  for (const policy of config.policies) {
    governanceEngine.registerPolicy(policy);
  }

  // Configure secrets manager
  configureSecrets(config.secrets);

  // Configure DLP scanner
  configureDLP(config.dlp);

  // Configure model registry
  configureModelRegistry(config.modelRegistry);

  return {
    engine: governanceEngine,
    secrets: secretsManager,
    dlp: dlpScanner,
    registry: modelRegistry,
  };
}

function configureSecrets(config: SecretConfig): void {
  switch (config.engine) {
    case 'env':
      secretsManager.registerEngine('env', {
        name: 'env',
        resolve: async (ref: { path: string }) => process.env[ref.path] || '',
        rotate: async () => { throw new Error('Env engine does not support rotation'); },
      } as any);
      break;
    case 'vault':
    case 'aws_secrets_manager':
    case 'azure_key_vault':
    case 'gcp_secret_manager':
      // Cloud secret engines are registered on demand
      break;
  }

  if (config.rotationPolicy?.enabled) {
    // Rotation policy metadata stored for external rotation cron
    secretsManager.setSecret('_rotation_policy', JSON.stringify(config.rotationPolicy));
  }
}

function configureDLP(config: DLPConfig): void {
  if (!config.enabled) return;

  for (const rule of config.rules) {
    const detectionRule: DLPDetectionRule = {
      id: rule.id,
      name: rule.name,
      pattern: new RegExp(rule.pattern, 'g'),
      type: rule.type,
      severity: rule.severity,
      description: `DLP rule: ${rule.name}`,
    };
    dlpScanner.addRule(detectionRule);
  }
}

function configureModelRegistry(config: ModelRegistryConfig): void {
  modelRegistry.setBlockUnapproved(config.blockUnapproved);

  for (const model of config.approvedModels) {
    modelRegistry.register(model);
  }
}

export async function loadGovernanceFromFile(filePath: string): Promise<GovernanceAutoLoaderResult> {
  const fs = await import('fs/promises');
  const raw = await fs.readFile(filePath, 'utf-8');
  const config: GovernanceConfig = JSON.parse(raw);
  return configureGovernance(config);
}
