import crypto from 'node:crypto';

import type { EmbeddingVector } from './types';

export interface EmbeddingRuntime {
  model: string;
  dimension: number;
  update_cadence: 'on_write' | 'scheduled';
}

function tokenHash(token: string): number {
  const digest = crypto.createHash('sha256').update(token).digest();
  return digest.readUInt32BE(0);
}

function normalize(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9\s_-]/g, ' ')
    .split(/\s+/)
    .map((token) => token.trim())
    .filter((token) => token.length > 0);
}

export function embeddingId(content: string, model: string, dimension: number): string {
  const digest = crypto
    .createHash('sha256')
    .update(`${model}:${dimension}:${content}`)
    .digest('hex')
    .slice(0, 24);
  return `emb.${digest}`;
}

export function buildEmbedding(content: string, runtime: EmbeddingRuntime): EmbeddingVector {
  const vector = new Array(runtime.dimension).fill(0);
  const tokens = normalize(content);

  for (const token of tokens) {
    const hash = tokenHash(token);
    const index = hash % runtime.dimension;
    const sign = (hash & 1) === 0 ? 1 : -1;
    vector[index] += sign;
  }

  const norm = Math.sqrt(vector.reduce((acc, value) => acc + value * value, 0)) || 1;
  const normalized = vector.map((value) => Number((value / norm).toFixed(6)));

  return {
    embedding_id: embeddingId(content, runtime.model, runtime.dimension),
    model: runtime.model,
    dimension: runtime.dimension,
    vector: normalized,
    created_at: new Date().toISOString(),
  };
}

export function cosineSimilarity(a: number[], b: number[]): number {
  if (a.length !== b.length || a.length === 0) {
    return 0;
  }

  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < a.length; i += 1) {
    dot += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }

  if (normA === 0 || normB === 0) {
    return 0;
  }

  return Number((dot / (Math.sqrt(normA) * Math.sqrt(normB))).toFixed(6));
}
