/* global console */
import { SystemSelector, SystemSelectorEngine, selectSystemsDetailed } from './system-selector.js';
import mapData from './skill-to-system-map.json' with { type: 'json' };

const sharedCache = new Map();
const engine = new SystemSelectorEngine(mapData, {
  maxSystemsPerRequest: 3,
  cache: sharedCache,
  onDecision: (obs) => {
    console.log('OBS', JSON.stringify(obs));
  },
});

const known = selectSystemsDetailed('api route validation and secure endpoint checks', { mapData });
const unknown = selectSystemsDetailed('completely unrelated intent phrase xyz', { mapData });
const broad = engine.selectDetailed('design seo analytics conversion accessibility trust schema performance');

console.log('KNOWN', known.systems);
console.log('UNKNOWN', unknown.systems);
console.log('BROAD', broad.systems, broad.observability.warning);
console.log('SIGNATURE_ONLY', SystemSelector('ui redesign microinteraction polish', { mapData }));
console.log('METRICS', JSON.stringify(engine.getMetrics(), null, 2));
