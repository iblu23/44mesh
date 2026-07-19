import type { GovernancePolicy, PolicyRule } from '../types';

export type EnforcementAction = 'allow' | 'deny' | 'require_approval' | 'redact' | 'transform';
export type EnforcementMode = 'block' | 'warn' | 'audit';

export interface PolicyEvaluation {
  policyId: string;
  policyName: string;
  ruleId: string;
  action: EnforcementAction;
  mode: EnforcementMode;
  matched: boolean;
  message?: string;
  timestamp: number;
}

export interface EvaluationContext {
  userRole: string;
  action: string;
  resource: string;
  data: Record<string, unknown>;
  metadata: Record<string, unknown>;
}

export class GovernanceEngine {
  private policies: Map<string, GovernancePolicy> = new Map();
  private evaluators: Map<string, (rule: PolicyRule, context: EvaluationContext) => Promise<boolean>> = new Map();

  registerPolicy(policy: GovernancePolicy): void {
    this.policies.set(policy.id, policy);
  }

  getPolicy(id: string): GovernancePolicy | undefined {
    return this.policies.get(id);
  }

  removePolicy(id: string): void {
    this.policies.delete(id);
  }

  listPolicies(): GovernancePolicy[] {
    return Array.from(this.policies.values());
  }

  registerConditionEvaluator(name: string, fn: (rule: PolicyRule, context: EvaluationContext) => Promise<boolean>): void {
    this.evaluators.set(name, fn);
  }

  async evaluate(context: EvaluationContext): Promise<PolicyEvaluation[]> {
    const results: PolicyEvaluation[] = [];

    for (const policy of this.policies.values()) {
      for (const rule of policy.rules) {
        const matched = await this.evaluateRule(rule, context);
        if (matched) {
          results.push({
            policyId: policy.id,
            policyName: policy.name,
            ruleId: rule.id,
            action: rule.action,
            mode: policy.enforcement,
            matched: true,
            message: rule.message,
            timestamp: Date.now(),
          });

          if (policy.enforcement === 'block' && rule.action === 'deny') {
            return results;
          }
        }
      }
    }

    return results;
  }

  private async evaluateRule(rule: PolicyRule, context: EvaluationContext): Promise<boolean> {
    if (!rule.condition || rule.condition === 'true') return true;

    const evaluator = this.evaluators.get(rule.condition);
    if (evaluator) return evaluator(rule, context);

    return this.defaultEvaluate(rule.condition, context);
  }

  private defaultEvaluate(condition: string, context: EvaluationContext): boolean {
    try {
      const fn = new Function('ctx', `return ${condition}`);
      return fn(context);
    } catch {
      return false;
    }
  }

  async checkAccess(context: EvaluationContext): Promise<{ allowed: boolean; evaluations: PolicyEvaluation[]; reason?: string }> {
    const evaluations = await this.evaluate(context);
    const blocked = evaluations.find(e => e.matched && e.action === 'deny' && e.mode === 'block');
    if (blocked) {
      return { allowed: false, evaluations, reason: blocked.message || `Blocked by policy ${blocked.policyName}` };
    }
    return { allowed: true, evaluations };
  }

  clear(): void {
    this.policies.clear();
    this.evaluators.clear();
  }
}

export const governanceEngine = new GovernanceEngine();
