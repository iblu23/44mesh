import type { DLPResult, DLPViolation } from '../types';

export interface DLPDetectionRule {
  id: string;
  name: string;
  pattern: RegExp;
  type: DLPViolation['type'];
  severity: DLPViolation['severity'];
  description: string;
  suggestedRedaction?: string;
}

const PII_PATTERNS: DLPDetectionRule[] = [
  { id: 'email', name: 'Email Address', pattern: /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g, type: 'pii', severity: 'high', description: 'Email address detected', suggestedRedaction: '[REDACTED_EMAIL]' },
  { id: 'phone', name: 'Phone Number', pattern: /(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}/g, type: 'pii', severity: 'high', description: 'Phone number detected', suggestedRedaction: '[REDACTED_PHONE]' },
  { id: 'ssn', name: 'SSN/PESEL', pattern: /\b\d{3}[-]?\d{2}[-]?\d{4}\b/g, type: 'pii', severity: 'critical', description: 'National ID / SSN detected', suggestedRedaction: '[REDACTED_ID]' },
  { id: 'ip', name: 'IP Address', pattern: /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/g, type: 'pii', severity: 'medium', description: 'IP address detected', suggestedRedaction: '[REDACTED_IP]' },
];

const CREDENTIAL_PATTERNS: DLPDetectionRule[] = [
  { id: 'api_key', name: 'API Key', pattern: /(?:api[_-]?key|apikey|api_key)\s*[:=]\s*['"]?[a-zA-Z0-9_\-]{16,64}['"]?/gi, type: 'credential', severity: 'critical', description: 'API key detected', suggestedRedaction: '[REDACTED_API_KEY]' },
  { id: 'jwt', name: 'JWT Token', pattern: /eyJ[a-zA-Z0-9_-]+\.eyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+/g, type: 'credential', severity: 'critical', description: 'JWT token detected', suggestedRedaction: '[REDACTED_TOKEN]' },
  { id: 'password', name: 'Password', pattern: /(?:password|passwd|pwd)\s*[:=]\s*['"]?[^'"\s]{4,}['"]?/gi, type: 'credential', severity: 'critical', description: 'Password detected', suggestedRedaction: '[REDACTED_CREDENTIAL]' },
  { id: 'private_key', name: 'Private Key', pattern: /-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----/g, type: 'credential', severity: 'critical', description: 'Private key detected', suggestedRedaction: '[REDACTED_KEY]' },
];

const PHI_PATTERNS: DLPDetectionRule[] = [
  { id: 'dob', name: 'Date of Birth', pattern: /\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b/g, type: 'phi', severity: 'critical', description: 'Date of birth detected', suggestedRedaction: '[REDACTED_DOB]' },
  { id: 'diagnosis', name: 'Diagnosis Code', pattern: /\b[A-Z]\d{2}\.\d{1,3}\b/g, type: 'phi', severity: 'high', description: 'ICD diagnosis code detected', suggestedRedaction: '[REDACTED_DIAGNOSIS]' },
];

export class DLPScanner {
  private rules: DLPDetectionRule[] = [];

  constructor() {
    this.rules.push(...PII_PATTERNS, ...CREDENTIAL_PATTERNS, ...PHI_PATTERNS);
  }

  addRule(rule: DLPDetectionRule): void {
    this.rules.push(rule);
  }

  removeRule(id: string): void {
    this.rules = this.rules.filter(r => r.id !== id);
  }

  listRules(): DLPDetectionRule[] {
    return [...this.rules];
  }

  scan(content: string): DLPResult {
    const violations: DLPViolation[] = [];

    for (const rule of this.rules) {
      rule.pattern.lastIndex = 0;
      let match: RegExpExecArray | null;
      while ((match = rule.pattern.exec(content)) !== null) {
        violations.push({
          type: rule.type,
          location: { start: match.index, end: match.index + match[0].length },
          severity: rule.severity,
          description: rule.description,
          suggestedRedaction: rule.suggestedRedaction,
        });
      }
    }

    return {
      hasViolations: violations.length > 0,
      violations,
      sanitizedContent: violations.length > 0 ? this.sanitize(content, violations) : content,
    };
  }

  scanObject(obj: Record<string, unknown>): DLPResult {
    const content = JSON.stringify(obj);
    return this.scan(content);
  }

  sanitize(content: string, violations?: DLPViolation[]): string {
    const v = violations || this.scan(content).violations;
    const sorted = [...v].sort((a, b) => b.location.start - a.location.start);
    let result = content;

    for (const violation of sorted) {
      const redaction = violation.suggestedRedaction || `[REDACTED_${violation.type.toUpperCase()}]`;
      const before = result.slice(0, violation.location.start);
      const after = result.slice(violation.location.end);
      result = before + redaction + after;
    }

    return result;
  }

  clear(): void {
    this.rules = [];
  }
}

export const dlpScanner = new DLPScanner();
