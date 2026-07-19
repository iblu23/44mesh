export interface OpenAIEmbedderConfig {
  apiKey?: string;
  model?: string;
  dimensions?: number;
  batchSize?: number;
  baseUrl?: string;
}

export class OpenAIEmbedder {
  name = 'openai';
  dimensions: number;
  private apiKey: string;
  private model: string;
  private batchSize: number;
  private baseUrl: string;
  private initialized = false;

  constructor(config: OpenAIEmbedderConfig = {}) {
    this.apiKey = config.apiKey || process.env.OPENAI_API_KEY || '';
    this.model = config.model || 'text-embedding-3-small';
    this.dimensions = config.dimensions || 1536;
    this.batchSize = config.batchSize || 20;
    this.baseUrl = config.baseUrl || 'https://api.openai.com/v1';
  }

  async initialize(): Promise<void> {
    if (!this.apiKey) {
      throw new Error(
        'OpenAI API key not set. Provide it in config or set OPENAI_API_KEY environment variable.'
      );
    }
    this.initialized = true;
  }

  async shutdown(): Promise<void> {
    this.initialized = false;
  }

  async embed(text: string): Promise<number[]> {
    if (!this.initialized) await this.initialize();
    const result = await this.embedBatch([text]);
    return result[0];
  }

  async embedBatch(texts: string[]): Promise<number[][]> {
    if (!this.initialized) await this.initialize();

    const results: number[][] = [];
    for (let i = 0; i < texts.length; i += this.batchSize) {
      const batch = texts.slice(i, i + this.batchSize);
      const embeddings = await this.callApi(batch);
      results.push(...embeddings);
    }
    return results;
  }

  getDimensions(): number {
    return this.dimensions;
  }

  private async callApi(inputs: string[]): Promise<number[][]> {
    const body: Record<string, unknown> = {
      model: this.model,
      input: inputs,
    };
    if (this.dimensions <= 1536) {
      body.dimensions = this.dimensions;
    }

    const response = await fetch(`${this.baseUrl}/embeddings`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${this.apiKey}`,
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const err = await response.text().catch(() => response.statusText);
      throw new Error(`OpenAI embedding API error ${response.status}: ${err}`);
    }

    const data = await response.json() as {
      data: Array<{ embedding: number[] }>;
    };
    return data.data.map(d => d.embedding);
  }
}
