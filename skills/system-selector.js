/* global process */
import fs from 'node:fs';
import path from 'node:path';

const MAP_PATH = path.join(process.cwd(), 'skills', 'skill-to-system-map.json');

function normalizeText(value) {
    return String(value || '')
        .toLowerCase()
        .replace(/[^a-z0-9\s_-]/g, ' ')
        .replace(/[_-]+/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
}

function tokenize(value) {
    const normalized = normalizeText(value);
    return normalized.length === 0 ? [] : normalized.split(' ');
}

function levenshtein(a, b) {
    if (a === b) {
        return 0;
    }
    const m = a.length;
    const n = b.length;
    if (m === 0) {
        return n;
    }
    if (n === 0) {
        return m;
    }

    const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
    for (let i = 0; i <= m; i += 1) dp[i][0] = i;
    for (let j = 0; j <= n; j += 1) dp[0][j] = j;

    for (let i = 1; i <= m; i += 1) {
        for (let j = 1; j <= n; j += 1) {
            const cost = a[i - 1] === b[j - 1] ? 0 : 1;
            dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
        }
    }

    return dp[m][n];
}

function scoreHint(intentTokens, hint) {
    const hintTokens = tokenize(hint);
    if (hintTokens.length === 0) {
        return 0;
    }

    let exact = 0;
    let fuzzy = 0;
    for (const token of intentTokens) {
        if (token.length < 3) {
            continue;
        }
        if (hintTokens.includes(token)) {
            exact += 1;
            continue;
        }
        for (const hintToken of hintTokens) {
            if (hintToken.length < 3) {
                continue;
            }
            if (Math.abs(token.length - hintToken.length) > 2) {
                continue;
            }
            if (levenshtein(token, hintToken) <= 1) {
                fuzzy += 1;
                break;
            }
        }
    }

    return exact * 5 + fuzzy;
}

function loadMap() {
    const raw = fs.readFileSync(MAP_PATH, 'utf8');
    return JSON.parse(raw);
}

export class SystemSelectorEngine {
    constructor(mapData, options = {}) {
        this.mapData = mapData;
        this.maxSystemsPerRequest =
            options.maxSystemsPerRequest || mapData?.constraints?.maxSystemsPerRequest || 3;
        this.fallbackSystems = [
            ...(options.fallbackSystems || mapData?.constraints?.fallbackSystems || []),
        ];
        this.maxCacheEntries = options.maxCacheEntries ?? 256;
        this.onDecision = typeof options.onDecision === 'function' ? options.onDecision : null;
        this.cache = options.cache || new Map();
        this.metrics = {
            requests: 0,
            cacheHits: 0,
            totalResponseMs: 0,
            averageResponseMs: 0,
            lastRequest: null,
        };
    }

    _orderedSkills() {
        return Object.keys(this.mapData.mappings).sort();
    }

    _expandSkills(skills) {
        const graph = this.mapData.dependencyGraph || {};
        const orderedSet = new Set();

        const visit = (skill) => {
            if (orderedSet.has(skill)) {
                return;
            }
            orderedSet.add(skill);
            const deps = Array.isArray(graph[skill]) ? [...graph[skill]].sort() : [];
            for (const dep of deps) {
                visit(dep);
            }
        };

        for (const skill of skills) {
            visit(skill);
        }

        return [...orderedSet];
    }

    _rankSkills(intent) {
        const tokens = tokenize(intent);
        const hints = this.mapData.intentHints || {};

        const scored = this._orderedSkills().map((skill, idx) => {
            const skillHints = hints[skill] || [skill.replace(/_/g, ' ')];
            let score = 0;
            for (const hint of skillHints) {
                score = Math.max(score, scoreHint(tokens, hint));
            }

            return { skill, score, index: idx };
        });

        scored.sort((a, b) => {
            if (b.score !== a.score) return b.score - a.score;
            return a.index - b.index;
        });

        return scored;
    }

    _minimalSystemsFromSkills(skills) {
        const systems = [];
        const systemSet = new Set();
        const rationale = [];
        const details = this.mapData.details || {};

        for (const skill of skills) {
            const mapped = this.mapData.mappings[skill] || [];
            const detail = details[skill] || {};
            const required = detail.requiredSystems || [];
            const composed = detail.compositionEnabled ? detail.composedSystems || [] : [];
            const optional = detail.optionalSystems || [];

            const prioritized = [];
            for (const name of [...required, ...mapped, ...composed, ...optional]) {
                if (!prioritized.includes(name)) {
                    prioritized.push(name);
                }
            }

            if (prioritized.length === 0) continue;

            for (const systemName of prioritized) {
                if (!systemSet.has(systemName)) {
                    systems.push(systemName);
                    systemSet.add(systemName);
                }
            }
            rationale.push({ skill, systems: prioritized });
            if (systems.length >= this.maxSystemsPerRequest) {
                break;
            }
        }

        return {
            systems: systems.slice(0, this.maxSystemsPerRequest).sort(),
            rationale,
        };
    }

    selectDetailed(intent) {
        const started = Date.now();
        const normalized = normalizeText(intent);
        const cacheKey = `${normalized}|${this.maxSystemsPerRequest}`;

        this.metrics.requests += 1;

        if (this.cache.has(cacheKey)) {
            this.metrics.cacheHits += 1;
            const cached = this.cache.get(cacheKey);
            const responseMs = Date.now() - started;
            this.metrics.totalResponseMs += responseMs;
            this.metrics.averageResponseMs = this.metrics.totalResponseMs / this.metrics.requests;
            const hitDecision = {
                ...cached,
                observability: {
                    ...cached.observability,
                    intent,
                    normalizedIntent: normalized,
                    cacheHit: true,
                    responseMs,
                    at: new Date().toISOString(),
                },
            };
            this.metrics.lastRequest = {
                intent,
                selectedSystems: cached.systems,
                responseMs,
                cacheHit: true,
                at: new Date().toISOString(),
            };

            if (this.onDecision) {
                this.onDecision(hitDecision.observability);
            }

            return hitDecision;
        }

        const ranked = this._rankSkills(intent);
        const positive = ranked.filter((entry) => entry.score >= 3);

        let selected = [];
        let rationale = [];
        let warning = null;

        if (positive.length === 0) {
            selected = [...this.fallbackSystems].slice(0, this.maxSystemsPerRequest);
            rationale = [{ skill: '_fallback', systems: selected }];
        } else {
            const topSkills = positive.slice(0, 6).map((entry) => entry.skill);
            const expandedSkills = this._expandSkills(topSkills);
            const minimal = this._minimalSystemsFromSkills(expandedSkills);
            selected = minimal.systems;
            rationale = minimal.rationale;

            const rawCount = new Set(rationale.flatMap((r) => r.systems)).size;
            const skillBreadthPressure = positive.length > 6;
            if (rawCount > this.maxSystemsPerRequest || skillBreadthPressure) {
                warning = {
                    code: 'PERF_SYSTEM_CAP_EXCEEDED',
                    message: `Intent breadth requires ${rawCount} systems while max systems is ${this.maxSystemsPerRequest}`,
                    remediation: [
                        'Split broad skill into finer capability slices',
                        'Introduce dedicated intent profile with narrower mapping',
                        'Use fallback pathway for non-critical intents',
                    ],
                };
            }
        }

        const responseMs = Date.now() - started;
        this.metrics.totalResponseMs += responseMs;
        this.metrics.averageResponseMs = this.metrics.totalResponseMs / this.metrics.requests;

        const decision = {
            systems: selected,
            observability: {
                tag: 'SystemSelector.v1',
                intent,
                normalizedIntent: normalized,
                selectedSystemCount: selected.length,
                maxSystemsPerRequest: this.maxSystemsPerRequest,
                cacheHit: false,
                responseMs,
                rationale,
                warning,
                at: new Date().toISOString(),
            },
        };

        this.metrics.lastRequest = {
            intent,
            selectedSystems: selected,
            responseMs,
            cacheHit: false,
            at: new Date().toISOString(),
        };

        if (this.cache.size >= this.maxCacheEntries) {
            const firstKey = this.cache.keys().next().value;
            if (firstKey) {
                this.cache.delete(firstKey);
            }
        }
        this.cache.set(cacheKey, decision);

        if (this.onDecision) {
            this.onDecision(decision.observability);
        }

        return decision;
    }

    getMetrics() {
        const cacheHitRate =
            this.metrics.requests === 0 ? 0 : this.metrics.cacheHits / this.metrics.requests;
        return {
            requests: this.metrics.requests,
            cacheHits: this.metrics.cacheHits,
            cacheHitRate,
            averageResponseMs: this.metrics.averageResponseMs,
            lastRequest: this.metrics.lastRequest,
        };
    }
}

export function SystemSelector(intent, options = {}) {
    const data = options.mapData || loadMap();
    const engine = new SystemSelectorEngine(data, options);
    return engine.selectDetailed(intent).systems;
}

export function selectSystemsDetailed(intent, options = {}) {
    const data = options.mapData || loadMap();
    const engine = new SystemSelectorEngine(data, options);
    return engine.selectDetailed(intent);
}
