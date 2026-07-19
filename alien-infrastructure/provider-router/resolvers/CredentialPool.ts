// ---------------------------------------------------------------------------
// Credential Pool Manager
// ---------------------------------------------------------------------------
// Manages credential pools with round-robin, priority, and failover
// strategies. Supports health tracking — credentials that fail are
// temporarily suspended until they recover.
// ---------------------------------------------------------------------------

import {
  type ProviderCredentials,
  type CredentialPool,
  type CredentialStrategy,
  CredentialPoolExhaustedError,
} from '../contracts/interfaces';

// ---------------------------------------------------------------------------
// Internal tracking for credential health
// ---------------------------------------------------------------------------

interface CredentialHealth {
  failedAt: number | null;
  failureCount: number;
  cooldownUntilMs: number;
}

interface PoolState {
  pool: CredentialPool;
  health: Map<number, CredentialHealth>;
  lastRotatedAt: number;
}

// ---------------------------------------------------------------------------
// CredentialPoolManager
// ---------------------------------------------------------------------------

export class CredentialPoolManager {
  private pools: Map<string, PoolState> = new Map();

  /** Default cooldown period for failed credentials (30 seconds) */
  private readonly defaultCooldownMs = 30_000;

  /** Maximum consecutive failures before marking as dead */
  private readonly maxFailuresBeforeCooldown = 3;

  // ---------------------------------------------------------------
  // Lifecycle
  // ---------------------------------------------------------------

  async createPool(pool: CredentialPool): Promise<void> {
    if (this.pools.has(pool.id)) {
      throw new Error(`Credential pool '${pool.id}' already exists`);
    }
    if (pool.credentials.length === 0) {
      throw new Error(`Credential pool '${pool.id}' must have at least one credential`);
    }

    const health = new Map<number, CredentialHealth>();
    for (let i = 0; i < pool.credentials.length; i++) {
      health.set(i, {
        failedAt: null,
        failureCount: 0,
        cooldownUntilMs: 0,
      });
    }

    this.pools.set(pool.id, {
      pool: {
        ...pool,
        currentIndex: pool.currentIndex ?? 0,
        usageCounts: pool.usageCounts ?? new Array(pool.credentials.length).fill(0),
      },
      health,
      lastRotatedAt: Date.now(),
    });
  }

  async updatePool(pool: CredentialPool): Promise<void> {
    if (!this.pools.has(pool.id)) {
      throw new Error(`Credential pool '${pool.id}' does not exist`);
    }
    const existing = this.pools.get(pool.id)!;

    // Preserve health for credentials that still exist
    const newHealth = new Map<number, CredentialHealth>();
    for (let i = 0; i < pool.credentials.length; i++) {
      const existingHealth = existing.health.get(i);
      newHealth.set(i, existingHealth ?? {
        failedAt: null,
        failureCount: 0,
        cooldownUntilMs: 0,
      });
    }

    this.pools.set(pool.id, {
      pool: { ...pool },
      health: newHealth,
      lastRotatedAt: Date.now(),
    });
  }

  async deletePool(poolId: string): Promise<void> {
    this.pools.delete(poolId);
  }

  // ---------------------------------------------------------------
  // Credential Management
  // ---------------------------------------------------------------

  async addCredential(poolId: string, credential: ProviderCredentials): Promise<void> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Pool '${poolId}' not found`);

    const newIndex = state.pool.credentials.length;
    state.pool.credentials.push(credential);
    state.health.set(newIndex, {
      failedAt: null,
      failureCount: 0,
      cooldownUntilMs: 0,
    });

    if (state.pool.usageCounts) {
      state.pool.usageCounts.push(0);
    }
  }

  async removeCredential(poolId: string, index: number): Promise<void> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Pool '${poolId}' not found`);
    if (index < 0 || index >= state.pool.credentials.length) {
      throw new Error(`Credential index ${index} out of range for pool '${poolId}'`);
    }
    if (state.pool.credentials.length <= 1) {
      throw new Error(`Cannot remove last credential from pool '${poolId}'`);
    }

    state.pool.credentials.splice(index, 1);
    state.health.delete(index);
    if (state.pool.usageCounts) {
      state.pool.usageCounts.splice(index, 1);
    }

    // Adjust currentIndex if needed
    if (state.pool.currentIndex >= state.pool.credentials.length) {
      state.pool.currentIndex = 0;
    }
  }

  // ---------------------------------------------------------------
  // Credential Retrieval
  // ---------------------------------------------------------------

  async getCredential(poolId: string): Promise<ProviderCredentials> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Credential pool '${poolId}' not found`);

    const availableCredentials = this.getAvailableIndices(state);
    if (availableCredentials.length === 0) {
      throw new CredentialPoolExhaustedError(
        `All credentials in pool '${poolId}' are exhausted or in cooldown`,
        poolId,
        state.pool.providerId
      );
    }

    let credential: ProviderCredentials;

    switch (state.pool.strategy) {
      case 'round-robin':
        credential = this.roundRobin(state, availableCredentials);
        break;
      case 'priority':
        credential = this.priority(state, availableCredentials);
        break;
      case 'failover':
        credential = this.failover(state, availableCredentials);
        break;
      default:
        credential = this.roundRobin(state, availableCredentials);
    }

    // Track usage
    if (state.pool.usageCounts) {
      const usedIndex = state.pool.credentials.indexOf(credential);
      if (usedIndex >= 0) {
        state.pool.usageCounts[usedIndex] = (state.pool.usageCounts[usedIndex] ?? 0) + 1;
      }
    }

    state.lastRotatedAt = Date.now();
    return credential;
  }

  /**
   * Returns all credentials in the pool (including those in cooldown).
   * Useful for diagnostics and pool inspection.
   */
  listCredentials(poolId: string): ProviderCredentials[] {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Credential pool '${poolId}' not found`);
    return [...state.pool.credentials];
  }

  /**
   * Returns the current pool state summary.
   */
  getPoolStatus(poolId: string): {
    poolId: string;
    providerId: string;
    strategy: CredentialStrategy;
    totalCredentials: number;
    availableCredentials: number;
    inCooldown: number;
    currentIndex: number;
  } {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Credential pool '${poolId}' not found`);

    const available = this.getAvailableIndices(state);
    const cooldown = this.getCooldownIndices(state);

    return {
      poolId: state.pool.id,
      providerId: state.pool.providerId,
      strategy: state.pool.strategy,
      totalCredentials: state.pool.credentials.length,
      availableCredentials: available.length,
      inCooldown: cooldown.length,
      currentIndex: state.pool.currentIndex,
    };
  }

  // ---------------------------------------------------------------
  // Health Management
  // ---------------------------------------------------------------

  async markFailed(poolId: string, credentialIndex: number): Promise<void> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Pool '${poolId}' not found`);

    const health = state.health.get(credentialIndex);
    if (!health) throw new Error(`Credential index ${credentialIndex} not found in pool '${poolId}'`);

    health.failedAt = Date.now();
    health.failureCount += 1;

    if (health.failureCount >= this.maxFailuresBeforeCooldown) {
      health.cooldownUntilMs = Date.now() + this.defaultCooldownMs;
    }
  }

  async markRecovered(poolId: string, credentialIndex: number): Promise<void> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Pool '${poolId}' not found`);

    const health = state.health.get(credentialIndex);
    if (!health) throw new Error(`Credential index ${credentialIndex} not found in pool '${poolId}'`);

    health.failedAt = null;
    health.failureCount = 0;
    health.cooldownUntilMs = 0;
  }

  /**
   * Reset health tracking for all credentials in a pool.
   */
  async resetPoolHealth(poolId: string): Promise<void> {
    const state = this.pools.get(poolId);
    if (!state) throw new Error(`Pool '${poolId}' not found`);

    for (const [index] of state.health) {
      const health = state.health.get(index)!;
      health.failedAt = null;
      health.failureCount = 0;
      health.cooldownUntilMs = 0;
    }
  }

  // ---------------------------------------------------------------
  // Strategy Implementations
  // ---------------------------------------------------------------

  private roundRobin(
    state: PoolState,
    available: number[]
  ): ProviderCredentials {
    const pool = state.pool;

    // Try starting from currentIndex, wrap around
    const startIndex = pool.currentIndex % pool.credentials.length;
    const sortedAvailable = this.sortByProximity(available, startIndex);

    if (sortedAvailable.length === 0) {
      // Fallback: should not happen since caller checks availability
      return pool.credentials[0];
    }

    const selectedIndex = sortedAvailable[0];
    pool.currentIndex = (selectedIndex + 1) % pool.credentials.length;

    return pool.credentials[selectedIndex];
  }

  private priority(
    _state: PoolState,
    available: number[]
  ): ProviderCredentials {
    // Return the lowest-index available credential
    const lowestIndex = Math.min(...available);
    return _state.pool.credentials[lowestIndex];
  }

  private failover(
    state: PoolState,
    available: number[]
  ): ProviderCredentials {
    const pool = state.pool;

    // Try credentials strictly in order, skipping those in cooldown
    for (let i = 0; i < pool.credentials.length; i++) {
      if (available.includes(i)) {
        // Mark this as tried — advance index past it
        pool.currentIndex = (i + 1) % pool.credentials.length;
        return pool.credentials[i];
      }
    }

    // Should never reach here since caller checks availability
    return pool.credentials[0];
  }

  // ---------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------

  private getAvailableIndices(state: PoolState): number[] {
    const now = Date.now();
    const available: number[] = [];

    for (let i = 0; i < state.pool.credentials.length; i++) {
      const health = state.health.get(i);
      if (!health) continue;

      // Check cooldown expiry
      if (health.cooldownUntilMs > 0 && health.cooldownUntilMs <= now) {
        // Cooldown expired — auto-recover
        health.failedAt = null;
        health.failureCount = 0;
        health.cooldownUntilMs = 0;
      }

      if (health.cooldownUntilMs === 0 || health.cooldownUntilMs <= now) {
        available.push(i);
      }
    }

    return available;
  }

  private getCooldownIndices(state: PoolState): number[] {
    const now = Date.now();
    const cooldown: number[] = [];

    for (let i = 0; i < state.pool.credentials.length; i++) {
      const health = state.health.get(i);
      if (health && health.cooldownUntilMs > now) {
        cooldown.push(i);
      }
    }

    return cooldown;
  }

  /**
   * Sort available indices by distance from a target index (circular buffer).
   */
  private sortByProximity(indices: number[], target: number): number[] {
    return [...indices].sort((a, b) => {
      const distA = ((a - target) % indices.length + indices.length) % indices.length;
      const distB = ((b - target) % indices.length + indices.length) % indices.length;
      return distA - distB;
    });
  }
}
