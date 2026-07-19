import { trace, Span, SpanStatusCode, context, propagation, TextMapPropagator } from '@opentelemetry/api';
import { NodeTracerProvider } from '@opentelemetry/sdk-trace-node';
import { Resource } from '@opentelemetry/resources';
import { SemanticResourceAttributes } from '@opentelemetry/semantic-conventions';
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { HttpInstrumentation } from '@opentelemetry/instrumentation-http';
import { ExpressInstrumentation } from '@opentelemetry/instrumentation-express';
import { PgInstrumentation } from '@opentelemetry/instrumentation-pg';
import { DnsInstrumentation } from '@opentelemetry/instrumentation-dns';
import { IORedisInstrumentation } from '@opentelemetry/instrumentation-ioredis';
import { GraphQLInstrumentation } from '@opentelemetry/instrumentation-graphql';

export interface TracingConfig {
  serviceName: string;
  serviceVersion: string;
  environment: string;
  otlpEndpoint?: string;
  sampleRate?: number;
  enabled?: boolean;
  instrumentations?: string[];
}

export interface SpanAttributes {
  [key: string]: string | number | boolean | undefined;
}

export class AMCTracing {
  private tracer: ReturnType<typeof trace.getTracer>;
  private config: TracingConfig;
  private initialized = false;

  constructor(config: TracingConfig) {
    this.config = {
      sampleRate: 1.0,
      enabled: true,
      ...config,
    };
  }

  async initialize(): Promise<void> {
    if (this.initialized) return;

    // Create tracer provider
    const provider = new NodeTracerProvider({
      resource: new Resource({
        [SemanticResourceAttributes.SERVICE_NAME]: this.config.serviceName,
        [SemanticResourceAttributes.SERVICE_VERSION]: this.config.serviceVersion,
        [SemanticResourceAttributes.DEPLOYMENT_ENVIRONMENT]: this.config.environment,
      }),
    });

    // Add OTLP exporter if endpoint configured
    if (this.config.otlpEndpoint) {
      const exporter = new OTLPTraceExporter({
        url: this.config.otlpEndpoint,
      });
      provider.addSpanProcessor(new BatchSpanProcessor(exporter));
    }

    // Register instrumentations
    registerInstrumentations({
      instrumentations: [
        new HttpInstrumentation(),
        new ExpressInstrumentation(),
        new PgInstrumentation(),
        new DnsInstrumentation(),
        new IORedisInstrumentation(),
        new GraphQLInstrumentation(),
        // PrismaInstrumentation() - not using Prisma
      ],
    });

    provider.register();
    this.tracer = trace.getTracer(this.config.serviceName, this.config.serviceVersion);
    this.initialized = true;
  }

  getTracer() {
    return this.tracer;
  }

  startSpan(name: string, attributes?: SpanAttributes): Span {
    return this.tracer.startSpan(name, {
      attributes: {
        'service.name': this.config.serviceName,
        'service.version': this.config.serviceVersion,
        'deployment.environment': this.config.environment,
        ...attributes,
      },
    });
  }

  async runWithSpan<T>(name: string, fn: (span: Span) => Promise<T>, attributes?: SpanAttributes): Promise<T> {
    return this.tracer.startActiveSpan(name, { attributes }, async (span) => {
      try {
        const result = await fn(span);
        span.setStatus({ code: SpanStatusCode.OK });
        return result;
      } catch (error) {
        span.setStatus({
          code: SpanStatusCode.ERROR,
          message: error instanceof Error ? error.message : 'Unknown error',
        });
        span.recordException(error instanceof Error ? error : new Error(String(error)));
        throw error;
      } finally {
        span.end();
      }
    });
  }

  // Agent-specific tracing
  async traceAgentRun<T>(
    agentId: string,
    sessionId: string,
    taskId: string,
    fn: (span: Span) => Promise<T>
  ): Promise<T> {
    return this.runWithSpan(
      'agent.run',
      async (span) => {
        span.setAttribute('agent.id', agentId);
        span.setAttribute('session.id', sessionId);
        span.setAttribute('task.id', taskId);
        return fn(span);
      },
      {
        'agent.id': agentId,
        'session.id': sessionId,
        'task.id': taskId,
        'span.kind': 'internal',
      }
    );
  }

  async traceToolCall<T>(
    toolName: string,
    agentId: string,
    sessionId: string,
    fn: (span: Span) => Promise<T>
  ): Promise<T> {
    return this.runWithSpan(
      'tool.call',
      async (span) => {
        span.setAttribute('tool.name', toolName);
        span.setAttribute('agent.id', agentId);
        span.setAttribute('session.id', sessionId);
        return fn(span);
      },
      {
        'tool.name': toolName,
        'agent.id': agentId,
        'session.id': sessionId,
        'span.kind': 'client',
      }
    );
  }

  async traceKnowledgeSearch<T>(
    knowledgeBaseId: string,
    query: string,
    fn: (span: Span) => Promise<T>
  ): Promise<T> {
    return this.runWithSpan(
      'knowledge.search',
      async (span) => {
        span.setAttribute('knowledge.base_id', knowledgeBaseId);
        span.setAttribute('query.text', query);
        return fn(span);
      },
      {
        'knowledge.base_id': knowledgeBaseId,
        'query.text': query,
        'span.kind': 'client',
      }
    );
  }

  async traceMemoryOperation<T>(
    operation: 'store' | 'retrieve' | 'delete',
    patientId: string,
    fn: (span: Span) => Promise<T>
  ): Promise<T> {
    return this.runWithSpan(
      `memory.${operation}`,
      async (span) => {
        span.setAttribute('memory.operation', operation);
        span.setAttribute('patient.id', patientId);
        return fn(span);
      },
      {
        'memory.operation': operation,
        'patient.id': patientId,
        'span.kind': 'client',
      }
    );
  }

  async traceModelCall<T>(
    model: string,
    operation: 'generate' | 'stream' | 'embed',
    fn: (span: Span) => Promise<T>
  ): Promise<T> {
    return this.runWithSpan(
      `model.${operation}`,
      async (span) => {
        span.setAttribute('model.name', model);
        span.setAttribute('model.operation', operation);
        return fn(span);
      },
      {
        'model.name': model,
        'model.operation': operation,
        'span.kind': 'client',
      }
    );
  }

  // Context propagation
  inject(carrier: Record<string, string>): void {
    propagation.inject(context.active(), carrier);
  }

  extract(carrier: Record<string, string>): context.Context {
    return propagation.extract(context.active(), carrier);
  }

  // Custom propagator for ALIEN
  getPropagator(): TextMapPropagator {
    return propagation.getGlobalPropagator();
  }

  // Health check
  isHealthy(): boolean {
    return this.initialized;
  }

  // Shutdown
  async shutdown(): Promise<void> {
    // Force flush any pending spans
    // Note: In practice, you'd call provider.shutdown()
    this.initialized = false;
  }
}

// Singleton instance
let tracingInstance: AMCTracing | null = null;

export function initTracing(config: TracingConfig): AMCTracing {
  if (tracingInstance) {
    return tracingInstance;
  }
  tracingInstance = new AMCTracing(config);
  return tracingInstance;
}

export function getTracing(): AMCTracing | null {
  return tracingInstance;
}

// Decorator for automatic tracing
export function traced(
    name?: string,
    attributes?: SpanAttributes
) {
    return function <T extends (...args: any[]) => any>(
        target: Object,
        propertyKey: string | symbol,
        descriptor: TypedPropertyDescriptor<T>
    ) {
    const originalMethod = descriptor.value;
    const spanName = name || `${target.constructor.name}.${String(propertyKey)}`;

    descriptor.value = async function (...args: unknown[]): Promise<ReturnType<T>> {
      const tracing = getTracing();
      if (!tracing) {
        return originalMethod.apply(this, args);
      }

      return tracing.runWithSpan(spanName, async (span) => {
        if (attributes) {
          Object.entries(attributes).forEach(([key, value]) => {
            if (value !== undefined) span.setAttribute(key, value);
          });
        }

        // Add method arguments as attributes (sanitized)
        if (args.length > 0) {
          span.setAttribute('method.args_count', args.length);
        }

        return originalMethod.apply(this, args);
      }, attributes);
    };

    return descriptor;
  };
}

// Helper to add attributes to current span
export function addSpanAttributes(attributes: SpanAttributes): void {
  const span = trace.getSpan(context.active());
  if (span) {
    Object.entries(attributes).forEach(([key, value]) => {
      if (value !== undefined) span.setAttribute(key, value);
    });
  }
}

// Helper to add event to current span
export function addSpanEvent(name: string, attributes?: SpanAttributes): void {
  const span = trace.getSpan(context.active());
  if (span) {
    span.addEvent(name, attributes);
  }
}

// Helper to record error on current span
export function recordSpanError(error: Error): void {
  const span = trace.getSpan(context.active());
  if (span) {
    span.recordException(error);
    span.setStatus({ code: SpanStatusCode.ERROR, message: error.message });
  }
}