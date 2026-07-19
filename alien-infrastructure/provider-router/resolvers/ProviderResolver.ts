// ---------------------------------------------------------------------------
// Provider Resolver
// ---------------------------------------------------------------------------
// Core resolver for model routing — resolves provider + model to a complete
// ModelRoute with credentials, handles fallback chains, credential rotation,
// and auxiliary task-specific model overrides.
// ---------------------------------------------------------------------------

import {
  type ProviderConfig,
  type ProviderCredentials,
  type CredentialPool,
  type ModelRoute,
  type RoutingConfig,
  type AuxiliaryTaskConfig,
  type ResolutionResult,
  ProviderResolutionError,
} from '../contracts/interfaces';
import { CredentialPoolManager } from './CredentialPool';

// ---------------------------------------------------------------------------
// Smart routing context — used for endpoint selection
// ---------------------------------------------------------------------------

interface SmartRoutingContext {
  taskType?: string;
  requiredCapabilities?: string[];
  maxCostTier?: 'low' | 'medium' | 'high';
  preferLowLatency?: boolean;
}

// ---------------------------------------------------------------------------
// ProviderResolver
// ---------------------------------------------------------------------------

export class ProviderResolver {
  private providers: Map<string, ProviderConfig> = new Map();
  private fallbackChains: Map<string, ModelRoute[]> = new Map();
  private routingConfigs: Map<string, RoutingConfig> = new Map();
  private auxiliaryTasks: Map<string, AuxiliaryTaskConfig> = new Map();
  private credentialsManager: CredentialPoolManager;

  /** Simple key-based credentials for providers without pools */
  private directCredentials: Map<string, ProviderCredentials> = new Map();

  constructor(credentialManager?: CredentialPoolManager) {
    this.credentialsManager = credentialManager ?? new CredentialPoolManager();
  }

  // ---------------------------------------------------------------
  // Registration
  // ---------------------------------------------------------------

  registerProvider(config: ProviderConfig): void {
    if (this.providers.has(config.id)) {
      throw new Error(`Provider '${config.id}' is already registered`);
    }
    this.providers.set(config.id, config);

    // If provider has a direct API key, store it
    if (config.apiKey) {
      this.directCredentials.set(config.id, {
        apiKey: config.apiKey,
        baseUrl: config.baseUrl,
      });
    }
  }

  updateProvider(config: ProviderConfig): void {
    if (!this.providers.has(config.id)) {
      throw new Error(`Provider '${config.id}' is not registered`);
    }
    this.providers.set(config.id, config);

    if (config.apiKey) {
      this.directCredentials.set(config.id, {
        apiKey: config.apiKey,
        baseUrl: config.baseUrl,
      });
    }
  }

  unregisterProvider(providerId: string): void {
    this.providers.delete(providerId);
    this.directCredentials.delete(providerId);
    this.fallbackChains.delete(providerId);
    this.routingConfigs.delete(providerId);
  }

  registerCredentialPool(pool: CredentialPool): Promise<void> {
    return this.credentialsManager.createPool(pool);
  }

  registerFallbackChain(
    providerId: string,
    chain: ModelRoute[]
  ): void {
    this.fallbackChains.set(providerId, chain);
  }

  registerRoutingConfig(providerId: string, config: RoutingConfig): void {
    this.routingConfigs.set(providerId, config);
  }

  registerAuxiliaryTask(config: AuxiliaryTaskConfig): void {
    this.auxiliaryTasks.set(config.task, config);
  }

  registerAuxiliaryTasks(configs: AuxiliaryTaskConfig[]): void {
    for (const config of configs) {
      this.auxiliaryTasks.set(config.task, config);
    }
  }

  // ---------------------------------------------------------------
  // Core Resolution
  // ---------------------------------------------------------------

  /**
   * Resolve a provider + model to a fully credentialed ModelRoute.
   * Optionally accepts a credential pool ID for pool-based resolution.
   */
  async resolve(
    provider: string,
    model: string,
    credentialPoolId?: string
  ): Promise<ModelRoute> {
    const providerConfig = this.providers.get(provider);
    if (!providerConfig) {
      throw new ProviderResolutionError(
        `Provider '${provider}' is not registered`,
        provider,
        model
      );
    }

    // Determine the model to use
    const resolvedModel = model || providerConfig.defaultModel;
    if (!resolvedModel) {
      throw new ProviderResolutionError(
        `No model specified and no default model for provider '${provider}'`,
        provider,
        model
      );
    }

    if (!providerConfig.models.includes(resolvedModel)) {
      throw new ProviderResolutionError(
        `Model '${resolvedModel}' is not available for provider '${provider}'. ` +
        `Available models: ${providerConfig.models.join(', ')}`,
        provider,
        resolvedModel
      );
    }

    // Resolve credentials
    const credentials = await this.resolveCredentials(provider, credentialPoolId);

    // Build the route
    const route: ModelRoute = {
      providerId: provider,
      model: resolvedModel,
      apiMode: providerConfig.apiMode,
      baseUrl: credentials.baseUrl ?? providerConfig.baseUrl,
      apiKey: credentials.apiKey,
    };

    return route;
  }

  /**
   * Resolve with full fallback chain.
   */
  async resolveWithFallback(
    provider: string,
    model: string,
    credentialPoolId?: string
  ): Promise<ResolutionResult> {
    const providerConfig = this.providers.get(provider);
    if (!providerConfig) {
      throw new ProviderResolutionError(
        `Provider '${provider}' is not registered`,
        provider,
        model
      );
    }

    // Resolve primary
    const primary = await this.resolve(provider, model, credentialPoolId);

    // Resolve fallbacks from chain
    const chain = this.fallbackChains.get(provider) ?? [];
    const fallbacks = await this.resolveFallbackChain(chain, credentialPoolId);

    return {
      primary,
      fallbacks,
      providerConfig,
      credentialPoolId: credentialPoolId ?? undefined,
      resolvedAt: new Date().toISOString(),
    };
  }

  // ---------------------------------------------------------------
  // Smart Routing
  // ---------------------------------------------------------------

  /**
   * Resolve using smart routing — selects best endpoint based on context.
   */
  async resolveSmart(
    provider: string,
    model: string,
    context?: SmartRoutingContext,
    credentialPoolId?: string
  ): Promise<ModelRoute> {
    const providerConfig = this.providers.get(provider);
    if (!providerConfig) {
      throw new ProviderResolutionError(
        `Provider '${provider}' is not registered`,
        provider,
        model
      );
    }

    const routingConfig = this.routingConfigs.get(provider);

    // If smart routing is explicitly enabled and we have a routing config
    if (routingConfig?.smartRouting) {
      // Check for task-specific route
      if (context?.taskType && routingConfig.taskRouting[context.taskType]) {
        const taskRoute = routingConfig.taskRouting[context.taskType];
        const credentials = await this.resolveCredentials(
          taskRoute.providerId,
          credentialPoolId
        );
        return {
          ...taskRoute,
          apiKey: credentials.apiKey,
          baseUrl: credentials.baseUrl ?? taskRoute.baseUrl,
        };
      }

      // Basic smart selection: prefer routes with higher weight
      const resolvedModel = model || providerConfig.defaultModel;
      if (!resolvedModel) {
        throw new ProviderResolutionError(
          `No model specified and no default model for provider '${provider}'`,
          provider,
          model
        );
      }

      const credentials = await this.resolveCredentials(provider, credentialPoolId);
      const baseRoute: ModelRoute = {
        providerId: provider,
        model: resolvedModel,
        apiMode: providerConfig.apiMode,
        baseUrl: credentials.baseUrl ?? providerConfig.baseUrl,
        apiKey: credentials.apiKey,
        weight: 1,
      };

      return baseRoute;
    }

    // Fall back to standard resolution
    return this.resolve(provider, model, credentialPoolId);
  }

  // ---------------------------------------------------------------
  // Fallback Chain Resolution
  // ---------------------------------------------------------------

  /**
   * Build a complete fallback chain for a given provider + model.
   */
  async buildFallbackChain(
    provider: string,
    model: string,
    maxDepth?: number
  ): Promise<ModelRoute[]> {
    const providerConfig = this.providers.get(provider);
    if (!providerConfig) {
      throw new ProviderResolutionError(
        `Provider '${provider}' is not registered`,
        provider,
        model
      );
    }

    const chain: ModelRoute[] = [];
    const maxFallbackDepth = maxDepth ?? 3;

    // Primary route
    const primary = await this.resolve(provider, model);
    chain.push(primary);

    // Follow the fallback chain
    let currentFallbacks = this.fallbackChains.get(provider);
    while (currentFallbacks && chain.length <= maxFallbackDepth) {
      for (const fallback of currentFallbacks) {
        if (chain.length > maxFallbackDepth) break;

        try {
          const resolved = await this.resolve(
            fallback.providerId,
            fallback.model
          );
          chain.push(resolved);
        } catch {
          // If a fallback fails to resolve, skip it
          continue;
        }
      }

      // Check for nested fallbacks
      if (currentFallbacks.length > 0) {
        const lastFallback = currentFallbacks[currentFallbacks.length - 1];
        currentFallbacks = lastFallback.fallback ?? undefined;
      } else {
        currentFallbacks = undefined;
      }
    }

    return chain;
  }

  // ---------------------------------------------------------------
  // Credential Rotation
  // ---------------------------------------------------------------

  /**
   * Rotate credentials in the specified pool and return the new credential.
   */
  async rotateCredentials(poolId: string): Promise<ProviderCredentials> {
    return this.credentialsManager.getCredential(poolId);
  }

  /**
   * Get the next credential from a pool using its configured strategy.
   */
  getNextInPool(poolId: string): Promise<ProviderCredentials> {
    return this.credentialsManager.getCredential(poolId);
  }

  // ---------------------------------------------------------------
  // Auxiliary Task Routing
  // ---------------------------------------------------------------

  /**
   * Get model configuration for an auxiliary task (vision, summarization,
   * background review, etc.). Returns undefined if no override is configured.
   */
  getAuxiliaryConfig(task: string): AuxiliaryTaskConfig | undefined {
    return this.auxiliaryTasks.get(task);
  }

  /**
   * Resolve a route for an auxiliary task.
   */
  async resolveAuxiliaryRoute(task: string): Promise<ModelRoute | null> {
    const config = this.auxiliaryTasks.get(task);
    if (!config) return null;

    try {
      return await this.resolve(config.provider, config.model);
    } catch {
      return null;
    }
  }

  // ---------------------------------------------------------------
  // Introspection
  // ---------------------------------------------------------------

  getRegisteredProviders(): ProviderConfig[] {
    return Array.from(this.providers.values());
  }

  getProvider(providerId: string): ProviderConfig | undefined {
    return this.providers.get(providerId);
  }

  getRegisteredAuxiliaryTasks(): AuxiliaryTaskConfig[] {
    return Array.from(this.auxiliaryTasks.values());
  }

  getCredentialManager(): CredentialPoolManager {
    return this.credentialsManager;
  }

  // ---------------------------------------------------------------
  // Private Helpers
  // ---------------------------------------------------------------

  private async resolveCredentials(
    provider: string,
    poolId?: string
  ): Promise<ProviderCredentials> {
    // If a specific pool is requested, use it
    if (poolId) {
      return this.credentialsManager.getCredential(poolId);
    }

    // Check if there's a registered pool for this provider
    const poolStatus = this.credentialsManager.getPoolStatus(provider);
    if (poolStatus) {
      return this.credentialsManager.getCredential(provider);
    }

    // Fall back to direct credentials
    const direct = this.directCredentials.get(provider);
    if (direct) {
      return direct;
    }

    throw new ProviderResolutionError(
      `No credentials available for provider '${provider}'`,
      provider
    );
  }

  private async resolveFallbackChain(
    chain: ModelRoute[],
    credentialPoolId?: string
  ): Promise<ModelRoute[]> {
    const resolved: ModelRoute[] = [];

    for (const route of chain) {
      try {
        const credentials = await this.resolveCredentials(
          route.providerId,
          credentialPoolId
        );
        resolved.push({
          ...route,
          apiKey: credentials.apiKey,
          baseUrl: credentials.baseUrl ?? route.baseUrl,
        });

        // Resolve nested fallbacks recursively
        if (route.fallback && route.fallback.length > 0) {
          const nested = await this.resolveFallbackChain(
            route.fallback,
            credentialPoolId
          );
          resolved.push(...nested);
        }
      } catch {
        // Skip fallback routes that can't be resolved
        continue;
      }
    }

    return resolved;
  }

  /**
   * Validate that a model name is available for a given provider.
   */
  private validateModel(providerId: string, model: string): boolean {
    const provider = this.providers.get(providerId);
    if (!provider) return false;
    return provider.models.includes(model);
  }
}
