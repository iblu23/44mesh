const EMAIL_PATTERN = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g;
const PHONE_PATTERN = /\+?[0-9][0-9\s-]{7,}[0-9]/g;
const PESEL_PATTERN = /\b\d{11}\b/g;

export interface PiiScanResult {
  piiDetected: boolean;
  piiTypes: string[];
}

export function detectPii(content: string): PiiScanResult {
  const piiTypes: string[] = [];

  EMAIL_PATTERN.lastIndex = 0;
  PHONE_PATTERN.lastIndex = 0;
  PESEL_PATTERN.lastIndex = 0;

  if (EMAIL_PATTERN.test(content)) {
    piiTypes.push('email');
  }
  if (PHONE_PATTERN.test(content)) {
    piiTypes.push('phone');
  }
  if (PESEL_PATTERN.test(content)) {
    piiTypes.push('national_id');
  }

  return {
    piiDetected: piiTypes.length > 0,
    piiTypes,
  };
}

export function redactPii(content: string): string {
  return content
    .replace(EMAIL_PATTERN, '[REDACTED_EMAIL]')
    .replace(PHONE_PATTERN, '[REDACTED_PHONE]')
    .replace(PESEL_PATTERN, '[REDACTED_NATIONAL_ID]');
}

export function previewText(content: string, maxLength = 160): string {
  const normalized = content.replace(/\s+/g, ' ').trim();
  if (normalized.length <= maxLength) {
    return normalized;
  }
  return `${normalized.slice(0, maxLength - 3)}...`;
}
