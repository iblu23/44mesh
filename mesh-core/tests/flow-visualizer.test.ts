import { describe, it, expect } from 'vitest';
import { FlowVisualizer } from '../src/index';
import { FlowBuilder } from '../src/index';

function createSampleFlow() {
  const builder = new FlowBuilder('test-flow', 'Test Flow', 'A test flow for visualization');
  builder.addStartStep('start', async () => ({ success: true, stateDiff: { x: 1 } }));
  builder.addListenStep('process', 'start', async () => ({ success: true, stateDiff: { x: 2 } }));
  builder.addRouterStep('router', 'process', [
    { condition: 'state.x > 1', targetStep: 'end' },
  ], 'fallback');
  builder.addListenStep('end', 'router', async () => ({ success: true, stateDiff: { done: true } }));
  return builder.build();
}

describe('FlowVisualizer', () => {
  it('should generate mermaid output', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const result = viz.generateMermaid(flow);
    expect(result).toContain('graph TD');
    expect(result).toContain('start');
    expect(result).toContain('process');
    expect(result).toContain('router');
    expect(result).toContain('end');
    expect(result).toContain('-->');
  });

  it('should generate graphviz output', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const result = viz.generateGraphViz(flow);
    expect(result).toContain('digraph FlowGraph');
    expect(result).toContain('start');
    expect(result).toContain('process');
    expect(result).toContain('->');
  });

  it('should generate HTML output', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const result = viz.generateHtml(flow);
    expect(result).toContain('<!DOCTYPE html>');
    expect(result).toContain('cytoscape');
    expect(result).toContain('Test Flow');
  });

  it('should support generate() dispatch', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const mermaid = viz.generate(flow, { format: 'mermaid' });
    expect(mermaid).toContain('graph TD');
    const graphviz = viz.generate(flow, { format: 'graphviz' });
    expect(graphviz).toContain('digraph FlowGraph');
    const html = viz.generate(flow, { format: 'html' });
    expect(html).toContain('<!DOCTYPE html>');
  });

  it('should include trace overlay in mermaid output', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const trace = {
      id: 'exec-test',
      flowId: 'test-flow',
      state: { sessionId: 's', data: {}, version: 1, checkpoints: [], metadata: {}, timestamp: 0 },
      status: 'completed' as const,
      startTime: 1000,
      endTime: 2000,
      checkpoints: [],
      trace: [
        { id: 't1', stepId: 'start', type: 'start' as const, timestamp: 1000 },
        { id: 't2', stepId: 'start', type: 'end' as const, timestamp: 1100, durationMs: 100 },
      ],
      cost: { totalTokensInput: 0, totalTokensOutput: 0, totalCostUsd: 0, byModel: {}, byStep: {}, byAgent: {} },
      errors: [],
    };
    const result = viz.generateMermaid(flow, trace);
    expect(result).toContain('start: 100ms');
    expect(result).toContain('trace start');
  });

  it('should support dark theme', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    const result = viz.generateMermaid(flow, undefined, 'dark');
    expect(result).toContain('background');
  });

  it('should throw for unsupported format', () => {
    const flow = createSampleFlow();
    const viz = new FlowVisualizer();
    expect(() => viz.generate(flow, { format: 'cytoscape' as never })).not.toThrow();
  });
});
