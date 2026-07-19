import crypto from 'node:crypto';

function resolveKey(): Buffer {
  const raw = process.env.ALIEN_MEMORY_ENCRYPTION_KEY || 'alien-memory-default-dev-key-32-bytes!';
  const key = Buffer.from(raw, 'utf8');
  if (key.length >= 32) {
    return key.subarray(0, 32);
  }
  const padded = Buffer.alloc(32);
  key.copy(padded);
  return padded;
}

export interface EncryptedPayload {
  iv: string;
  authTag: string;
  ciphertext: string;
}

export function encryptString(content: string): EncryptedPayload {
  const iv = crypto.randomBytes(12);
  const key = resolveKey();
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const encrypted = Buffer.concat([cipher.update(content, 'utf8'), cipher.final()]);
  const authTag = cipher.getAuthTag();

  return {
    iv: iv.toString('base64'),
    authTag: authTag.toString('base64'),
    ciphertext: encrypted.toString('base64'),
  };
}

export function decryptString(payload: EncryptedPayload): string {
  const key = resolveKey();
  const decipher = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(payload.iv, 'base64'));
  decipher.setAuthTag(Buffer.from(payload.authTag, 'base64'));
  const decrypted = Buffer.concat([
    decipher.update(Buffer.from(payload.ciphertext, 'base64')),
    decipher.final(),
  ]);
  return decrypted.toString('utf8');
}

export function stableRecordId(content: string, source: string, author: string): string {
  const digest = crypto
    .createHash('sha256')
    .update(`${source}:${author}:${content.trim().toLowerCase()}`)
    .digest('hex')
    .slice(0, 16);
  return `mem.${digest}`;
}
