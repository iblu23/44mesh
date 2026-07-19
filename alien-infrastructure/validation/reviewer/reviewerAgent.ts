import type { ReviewerCertificate, ValidationConfig } from '../contracts/types';
import { digestJson, hmacSignature } from '../provenance/crypto';

export function validateReviewIndependence(config: ValidationConfig): { ok: boolean; reason: string } {
  if (!config.reviewer.required) {
    return { ok: true, reason: 'Reviewer gate disabled by configuration' };
  }
  if (config.reviewer.executionAgentName === config.reviewer.reviewerAgentName) {
    return { ok: false, reason: 'Reviewer agent must be independent from execution agent' };
  }
  return { ok: true, reason: 'Reviewer independence constraint satisfied' };
}

export function createReviewerCertificate(
  config: ValidationConfig,
  runPayload: unknown,
  accepted: boolean,
  reason: string,
): ReviewerCertificate {
  const artifactDigest = digestJson(runPayload);
  const signedBody = `${config.reviewer.reviewerAgentName}:${artifactDigest}:${accepted}`;
  const signature = hmacSignature(signedBody, config.reviewer.signingSecret);

  return {
    reviewer: config.reviewer.reviewerAgentName,
    accepted,
    reason,
    artifactDigest,
    signature,
    issuedAt: new Date().toISOString(),
  };
}
