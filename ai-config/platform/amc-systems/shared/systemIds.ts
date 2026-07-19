export const SYSTEM_IDS = [
  'system-01-secure-tool-action-wrapping',
  'system-02-dynamic-skill-registry',
  'system-03-sub-agent-orchestration-engine',
  'system-04-structured-operation-logging',
  'system-05-validation-pipeline',
  'system-06-standardized-prompt-templating',
  'system-07-persistent-memory-context',
  'system-08-security-compliance-enforcement',
  'system-09-seo-intelligence-engine',
  'system-10-core-web-vitals-performance-optimizer',
  'system-11-ux-polish-microinteraction-engine',
  'system-12-conversion-rate-optimization-system',
  'system-13-content-quality-eeat-engine',
  'system-14-structured-data-rich-snippet-engine',
  'system-15-internal-linking-graph-optimizer',
  'system-16-visual-brand-consistency-engine',
  'system-17-accessibility-enforcement-engine',
  'system-18-analytics-feedback-intelligence-layer',
  'system-19-deployment-release-intelligence-system',
  'system-20-reputation-trust-signal-engine',
  'system-21-final-polish-orchestrator',
] as const;

export type SystemId = (typeof SYSTEM_IDS)[number];

const SYSTEM_ID_SET = new Set<string>(SYSTEM_IDS);

export function isSystemId(value: string): value is SystemId {
  return SYSTEM_ID_SET.has(value);
}
