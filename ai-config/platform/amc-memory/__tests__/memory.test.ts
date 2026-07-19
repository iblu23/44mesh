import fs from 'node:fs';
import path from 'node:path';
import { beforeEach, describe, expect, it } from 'vitest';

import { MemoryStore } from '../src/index';

const TEST_BASE = path.join(process.cwd(), 'alien-memory', '.tmp-test-store');

function resetDir(): void {
  fs.rmSync(TEST_BASE, { recursive: true, force: true });
}

describe('alien-memory store and retrieveSimilar', () => {
  beforeEach(() => {
    resetDir();
  });

  it('stores idempotently for equivalent content', async () => {
    const store = new MemoryStore({ basePath: TEST_BASE });

    const first = await store.store({
      content: 'Validation pipeline completed with all checks passing.',
      content_type: 'summary',
      source: 'phase7-test',
      author: 'EngineeringAgent',
      tags: ['validation', 'phase7'],
    });

    const second = await store.store({
      content: 'Validation pipeline completed with all checks passing.',
      content_type: 'summary',
      source: 'phase7-test',
      author: 'EngineeringAgent',
      tags: ['validation', 'phase7'],
    });

    expect(first.record_id).toBe(second.record_id);
  });

  it('redacts pii in preview for restricted storage', async () => {
    const store = new MemoryStore({ basePath: TEST_BASE });

    await store.store({
      content: 'Patient contact email maria.test@example.com called today.',
      content_type: 'note',
      source: 'phase7-pii',
      author: 'SecurityAgent',
      pii_flag: true,
      access_level: 'restricted',
      access_controls: { roles: ['security'], approval_required: true },
      tags: ['patient', 'pii'],
    });

    const unauthorized = await store.retrieveSimilar({
      query: 'patient contact',
      top_k: 5,
      actor_roles: ['engineering'],
      include_restricted_content: false,
    });

    expect(unauthorized.length).toBe(0);

    const authorized = await store.retrieveSimilar({
      query: 'patient contact',
      top_k: 5,
      actor_roles: ['security'],
      include_restricted_content: true,
    });

    expect(authorized.length).toBe(1);
    expect(authorized[0].content_preview).toContain('[REDACTED_EMAIL]');
  });

  it('filters expired records by default', async () => {
    const store = new MemoryStore({ basePath: TEST_BASE });

    await store.store({
      content: 'Old cached memory should expire.',
      content_type: 'log',
      source: 'phase7-expiry',
      author: 'EngineeringAgent',
      ttl: 1,
    });

    await new Promise((resolve) => setTimeout(resolve, 1100));

    const results = await store.retrieveSimilar({
      query: 'cached memory',
      top_k: 3,
    });

    expect(results.length).toBe(0);
  });

  it('throws on malformed retrieve input', async () => {
    const store = new MemoryStore({ basePath: TEST_BASE });

    await expect(
      store.retrieveSimilar({
        query: '',
        top_k: 0,
      }),
    ).rejects.toThrowError();
  });
});
