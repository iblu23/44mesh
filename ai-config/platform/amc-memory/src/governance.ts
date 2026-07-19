export interface PrivacyImpactAssessment {
  system_name: string;
  processing_purpose: string;
  data_categories: string[];
  pii_present: boolean;
  legal_basis: string;
  retention_period_days: number;
  data_subject_rights_supported: string[];
  access_controls: string[];
  encryption_controls: string[];
  risk_summary: string;
  mitigation_actions: string[];
  owner: string;
  reviewed_at: string;
}

export const defaultPrivacyImpactAssessmentTemplate: PrivacyImpactAssessment = {
  system_name: 'alien-memory',
  processing_purpose: 'Context-aware retrieval with regression prevention',
  data_categories: ['operational summary', 'system decision logs'],
  pii_present: false,
  legal_basis: 'legitimate_interest',
  retention_period_days: 180,
  data_subject_rights_supported: ['access', 'delete', 'rectify'],
  access_controls: ['rbac', 'approval_required_for_restricted'],
  encryption_controls: ['aes-256-gcm-at-rest', 'tls-in-transit-upstream'],
  risk_summary: 'Low to medium; restricted records require explicit approval.',
  mitigation_actions: ['automated redaction', 'append-only audit logs', 'periodic access review'],
  owner: 'SecurityAgent',
  reviewed_at: new Date().toISOString(),
};
