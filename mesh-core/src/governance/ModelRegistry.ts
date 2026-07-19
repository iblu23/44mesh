import type { ApprovedModel } from '../types';

export interface ModelValidationResult {
  modelId: string;
  approved: boolean;
  provider: string;
  version: string;
  useCase: string;
  reason?: string;
}

export class ModelRegistry {
  private models: Map<string, ApprovedModel> = new Map();
  private blockUnapproved: boolean;

  constructor(blockUnapproved = true) {
    this.blockUnapproved = blockUnapproved;
  }

  register(model: ApprovedModel): void {
    this.models.set(model.id, model);
  }

  remove(id: string): void {
    this.models.delete(id);
  }

  get(id: string): ApprovedModel | undefined {
    return this.models.get(id);
  }

  list(): ApprovedModel[] {
    return Array.from(this.models.values());
  }

  setBlockUnapproved(block: boolean): void {
    this.blockUnapproved = block;
  }

  validate(modelId: string, provider: string, version: string, useCase: string): ModelValidationResult {
    const model = this.models.get(modelId);

    if (!model) {
      return {
        modelId,
        approved: !this.blockUnapproved,
        provider,
        version,
        useCase,
        reason: this.blockUnapproved ? `Model ${modelId} not in approved list` : undefined,
      };
    }

    if (model.provider !== provider) {
      return {
        modelId,
        approved: false,
        provider,
        version,
        useCase,
        reason: `Provider mismatch: expected ${model.provider}, got ${provider}`,
      };
    }

    if (!model.versions.includes(version) && model.versions.length > 0) {
      return {
        modelId,
        approved: false,
        provider,
        version,
        useCase,
        reason: `Version ${version} not approved. Allowed: ${model.versions.join(', ')}`,
      };
    }

    if (!model.useCases.includes(useCase) && model.useCases.length > 0) {
      return {
        modelId,
        approved: false,
        provider,
        version,
        useCase,
        reason: `Use case ${useCase} not approved for this model. Allowed: ${model.useCases.join(', ')}`,
      };
    }

    return { modelId, approved: true, provider, version, useCase };
  }

  validateBatch(requests: Array<{ modelId: string; provider: string; version: string; useCase: string }>): ModelValidationResult[] {
    return requests.map(r => this.validate(r.modelId, r.provider, r.version, r.useCase));
  }

  clear(): void {
    this.models.clear();
  }
}

export const modelRegistry = new ModelRegistry();
