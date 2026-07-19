import { describe, expect, it } from 'vitest';

import mapData from './skill-to-system-map.json';
import { SystemSelector, SystemSelectorEngine, selectSystemsDetailed } from './system-selector.js';

describe('SystemSelector Phase 5', () => {
  it('returns deterministic systems for known intent', () => {
    const first = SystemSelector('api route validator and endpoint security', { mapData });
    const second = SystemSelector('api route validator and endpoint security', { mapData });

    expect(first).toEqual(second);
    expect(first.length).toBeGreaterThan(0);
    expect(first.length).toBeLessThanOrEqual(3);
  });

  it('falls back for unknown intent', () => {
    const first = selectSystemsDetailed('unmapped-phrase-with-no-known-keywords', { mapData });
    const second = selectSystemsDetailed('unmapped-phrase-with-no-known-keywords', { mapData });
    expect(first.systems).toEqual(second.systems);
    expect(first.systems).toEqual(mapData.constraints.fallbackSystems.slice(0, 3));
    expect(first.observability.selectedSystemCount).toBeLessThanOrEqual(3);
  });

  it('signals warning when intent implies over-cap composition', () => {
    const engine = new SystemSelectorEngine(mapData, { maxSystemsPerRequest: 2 });
    const result = engine.selectDetailed('design seo analytics conversion accessibility trust schema performance');

    expect(result.systems.length).toBeLessThanOrEqual(2);
    expect(result.observability.warning).not.toBeNull();
    expect(result.observability.warning?.code).toBe('PERF_SYSTEM_CAP_EXCEEDED');
  });

  it('emits cache-hit observability and callback events', () => {
    const events: Array<{ cacheHit: boolean; selectedSystemCount: number }> = [];
    const engine = new SystemSelectorEngine(mapData, {
      onDecision: (event: { cacheHit: boolean; selectedSystemCount: number }) => {
        events.push({ cacheHit: event.cacheHit, selectedSystemCount: event.selectedSystemCount });
      },
    });

    const first = engine.selectDetailed('api route validator and endpoint security');
    const second = engine.selectDetailed('api route validator and endpoint security');

    expect(first.observability.cacheHit).toBe(false);
    expect(second.observability.cacheHit).toBe(true);
    expect(events.length).toBe(2);
    expect(events[0].cacheHit).toBe(false);
    expect(events[1].cacheHit).toBe(true);
  });

  it('keeps required composed system under cap for final polish intent', () => {
    const result = selectSystemsDetailed('final polish premium seo ux brand conversion', {
      mapData,
      maxSystemsPerRequest: 3,
    });

    expect(result.systems).toContain('system-21-final-polish-orchestrator');
    expect(result.systems.length).toBeLessThanOrEqual(3);
  });
});
