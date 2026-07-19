import type { ValidationCheckDefinition, ValidationDomain } from '../contracts/types';

export class CheckRegistry {
  private readonly checksByDomain = new Map<ValidationDomain, ValidationCheckDefinition[]>();

  register(check: ValidationCheckDefinition): void {
    const existing = this.checksByDomain.get(check.domain) || [];
    this.checksByDomain.set(check.domain, [...existing, check]);
  }

  getByDomain(domain: ValidationDomain): ValidationCheckDefinition[] {
    const checks = this.checksByDomain.get(domain) || [];
    return [...checks].sort((a, b) => a.name.localeCompare(b.name));
  }
}
