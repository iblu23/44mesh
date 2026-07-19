import { FlowDefinition } from './Flow';
import type { FlowExecution, VisualizationConfig } from '../types';

type Theme = 'light' | 'dark';

interface ThemeColors {
  bg: string; text: string; edge: string;
  nodeStart: string; nodeListen: string; nodeRouter: string;
  nodeParallel: string; nodeHuman: string; nodeSubflow: string;
  nodeSuccess: string; nodeFailed: string; nodeRunning: string;
}

const THEMES: Record<Theme, ThemeColors> = {
  light: {
    bg: '#ffffff', text: '#333333', edge: '#666666',
    nodeStart: '#4CAF50', nodeListen: '#2196F3', nodeRouter: '#FF9800',
    nodeParallel: '#9C27B0', nodeHuman: '#F44336', nodeSubflow: '#00BCD4',
    nodeSuccess: '#4CAF50', nodeFailed: '#F44336', nodeRunning: '#FFC107',
  },
  dark: {
    bg: '#1e1e1e', text: '#e0e0e0', edge: '#888888',
    nodeStart: '#66BB6A', nodeListen: '#42A5F5', nodeRouter: '#FFA726',
    nodeParallel: '#AB47BC', nodeHuman: '#EF5350', nodeSubflow: '#26C6DA',
    nodeSuccess: '#66BB6A', nodeFailed: '#EF5350', nodeRunning: '#FFCA28',
  },
};

function getStepStatus(stepId: string, trace?: FlowExecution): 'pending' | 'running' | 'success' | 'failed' {
  if (!trace) return 'pending';
  const events = trace.trace.filter((e: { stepId: string }) => e.stepId === stepId);
  const last = events[events.length - 1];
  if (!last) return 'pending';
  if (last.type === 'end') return 'success';
  if (last.type === 'error') return 'failed';
  if (last.type === 'start') return 'running';
  return 'pending';
}

function getStepDuration(stepId: string, trace?: FlowExecution): number | undefined {
  if (!trace) return undefined;
  const start = trace.trace.find((e: { stepId: string; type: string }) => e.stepId === stepId && e.type === 'start');
  const end = trace.trace.find((e: { stepId: string; type: string }) => e.stepId === stepId && e.type === 'end');
  return start && end ? end.timestamp - start.timestamp : undefined;
}

function nodeShape(type: string): string {
  switch (type) {
    case 'router': return '{}';
    case 'human': return '(())';
    case 'parallel': return '[#parallel]';
    case 'subflow': return '[[subflow]]';
    default: return '[]';
  }
}

export class FlowVisualizer {
  generateMermaid(flow: FlowDefinition, trace?: FlowExecution, theme: Theme = 'light'): string {
    const t = THEMES[theme];
    const lines: string[] = [];
    lines.push('%%{init: {\'theme\': \'base\', \'themeVariables\': {');
    lines.push(`  'background': '${t.bg}',`);
    lines.push(`  'primaryColor': '${t.nodeStart}',`);
    lines.push(`  'primaryTextColor': '${t.text}',`);
    lines.push(`  'lineColor': '${t.edge}',`);
    lines.push('}}}%%');
    lines.push('graph TD');

    for (const [stepId, step] of flow.steps) {
      const status = getStepStatus(stepId, trace);
      const duration = getStepDuration(stepId, trace);
      let fillColor: string;
      if (status === 'success' && trace) fillColor = t.nodeSuccess;
      else if (status === 'failed' && trace) fillColor = t.nodeFailed;
      else if (status === 'running' && trace) { fillColor = t.nodeRunning; }
      else {
        switch (step.type) {
          case 'start': fillColor = t.nodeStart; break;
          case 'router': fillColor = t.nodeRouter; break;
          case 'parallel': fillColor = t.nodeParallel; break;
          case 'human': fillColor = t.nodeHuman; break;
          case 'subflow': fillColor = t.nodeSubflow; break;
          default: fillColor = t.nodeListen; break;
        }
      }
      const label = `${stepId}${nodeShape(step.type)}`;
      lines.push(`    ${label}`);
      lines.push(`    style ${stepId} fill:${fillColor},stroke:${fillColor},color:#fff`);
      if (duration !== undefined) lines.push(`    %% ${stepId}: ${duration}ms`);
    }

    for (const edge of flow.edges) {
      const label = edge.condition ? ` -- ${edge.condition} --> ` : ' --> ';
      lines.push(`    ${edge.from}${label}${edge.to}`);
    }

    if (trace) {
      for (const event of trace.trace) {
        if (event.durationMs) lines.push(`    %% trace ${event.stepId}: ${event.type} ${event.durationMs}ms`);
      }
    }

    return lines.join('\n');
  }

  generateGraphViz(flow: FlowDefinition, trace?: FlowExecution, theme: Theme = 'light'): string {
    const t = THEMES[theme];
    const lines: string[] = [];
    lines.push('digraph FlowGraph {');
    lines.push(`  bgcolor="${t.bg}";`);
    lines.push(`  fontcolor="${t.text}";`);
    lines.push('  fontname="Helvetica";');
    lines.push('  rankdir="TB";');
    lines.push('  node [fontname="Helvetica", fontsize="12", style="filled"];');
    lines.push(`  edge [fontname="Helvetica", fontsize="10", color="${t.edge}"];`);
    lines.push('');

    for (const [stepId, step] of flow.steps) {
      const status = getStepStatus(stepId, trace);
      const duration = getStepDuration(stepId, trace);
      let fillColor = t.nodeListen;
      let shape = 'box';
      let fontColor = '#ffffff';
      if (status === 'success' && trace) fillColor = t.nodeSuccess;
      else if (status === 'failed' && trace) fillColor = t.nodeFailed;
      else if (status === 'running' && trace) { fillColor = t.nodeRunning; fontColor = '#000000'; }
      else {
        switch (step.type) {
          case 'start': fillColor = t.nodeStart; shape = 'box'; break;
          case 'router': fillColor = t.nodeRouter; shape = 'diamond'; break;
          case 'parallel': fillColor = t.nodeParallel; shape = 'doublecircle'; break;
          case 'human': fillColor = t.nodeHuman; shape = 'ellipse'; break;
          case 'subflow': fillColor = t.nodeSubflow; shape = 'box3d'; break;
          default: fillColor = t.nodeListen; shape = 'box'; break;
        }
      }
      let label = stepId;
      if (duration !== undefined) label += `\\n(${duration}ms)`;
      lines.push(`  "${stepId}" [label="${label}", shape="${shape}", fillcolor="${fillColor}", fontcolor="${fontColor}"];`);
    }

    lines.push('');
    for (const edge of flow.edges) {
      const label = edge.condition ? ` [label="${edge.condition}"]` : '';
      lines.push(`  "${edge.from}" -> "${edge.to}"${label};`);
    }

    if (trace) {
      lines.push('', '  // Trace events');
      for (const event of trace.trace) {
        lines.push(`  // ${event.stepId} :: ${event.type} @ ${event.timestamp}`);
      }
    }

    lines.push('}');
    return lines.join('\n');
  }

  generateHtml(flow: FlowDefinition, trace?: FlowExecution, theme: Theme = 'light'): string {
    const t = THEMES[theme];
    const nodes: Array<{ data: Record<string, unknown>; classes?: string }> = [];
    const edges: Array<{ data: Record<string, unknown> }> = [];

    for (const [stepId, step] of flow.steps) {
      const status = getStepStatus(stepId, trace);
      const duration = getStepDuration(stepId, trace);
      const classList: string[] = [step.type];
      if (trace) classList.push(status);
      nodes.push({
        data: { id: stepId, label: stepId, type: step.type, status, duration },
        classes: classList.join(' '),
      });
    }

    for (const edge of flow.edges) {
      edges.push({
        data: { id: `${edge.from}->${edge.to}`, source: edge.from, target: edge.to, label: edge.condition || '' },
      });
    }

  const traceData = trace ? {
    events: trace.trace.map((e: { stepId: string; type: string; timestamp: number; durationMs?: number; output?: unknown; cost?: unknown }) => ({
      stepId: e.stepId, type: e.type, timestamp: e.timestamp,
      durationMs: e.durationMs, output: e.output, cost: e.cost,
    })),
    cost: trace.cost, status: trace.status,
  } : null;

    const elementsJson = JSON.stringify({ nodes, edges });
    const traceJson = JSON.stringify(traceData);
    const themeJson = JSON.stringify(t);

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flow: ${flow.name}</title>
<script src="https://unpkg.com/cytoscape/dist/cytoscape.min.js"></script>
<script src="https://unpkg.com/cytoscape-dagre/cytoscape-dagre.js"></script>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: ${t.bg}; color: ${t.text}; }
#header { padding: 16px 24px; border-bottom: 1px solid ${t.edge}44; display: flex; justify-content: space-between; align-items: center; }
#header h1 { font-size: 18px; font-weight: 600; }
#header .meta { font-size: 12px; opacity: 0.7; }
#cy { width: 100%; height: calc(100vh - 60px); }
#info-panel { position: fixed; right: -400px; top: 60px; width: 380px; height: calc(100vh - 60px); background: ${t.bg}; border-left: 1px solid ${t.edge}33; padding: 20px; overflow-y: auto; transition: right 0.3s; z-index: 10; }
#info-panel.open { right: 0; }
#info-panel h2 { font-size: 14px; font-weight: 600; margin-bottom: 8px; }
#info-panel .detail { font-size: 12px; margin-bottom: 4px; }
#info-panel .close { float: right; cursor: pointer; font-size: 18px; }
#legend { position: fixed; bottom: 16px; left: 16px; background: ${t.bg}; border: 1px solid ${t.edge}33; border-radius: 8px; padding: 12px; font-size: 11px; z-index: 10; }
#legend .item { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
#legend .swatch { width: 12px; height: 12px; border-radius: 2px; }
#trace-bar { position: fixed; bottom: 16px; right: 16px; background: ${t.bg}; border: 1px solid ${t.edge}33; border-radius: 8px; padding: 12px; font-size: 11px; z-index: 10; display: flex; gap: 8px; align-items: center; }
</style>
</head>
<body>
<div id="header">
  <div><h1>${flow.name}</h1><div class="meta">${flow.id} &middot; ${flow.steps.size} steps &middot; ${flow.edges.length} edges</div></div>
  <div class="meta">${flow.description}</div>
</div>
<div id="cy"></div>
<div id="info-panel">
  <span class="close" onclick="this.parentElement.classList.remove('open')">&times;</span>
  <h2 id="info-title">Select a node</h2>
  <div id="info-content"></div>
</div>
<div id="legend">
  <div class="item"><span class="swatch" style="background:${t.nodeStart}"></span> Start</div>
  <div class="item"><span class="swatch" style="background:${t.nodeListen}"></span> Listen</div>
  <div class="item"><span class="swatch" style="background:${t.nodeRouter}"></span> Router</div>
  <div class="item"><span class="swatch" style="background:${t.nodeParallel}"></span> Parallel</div>
  <div class="item"><span class="swatch" style="background:${t.nodeHuman}"></span> Human</div>
  <div class="item"><span class="swatch" style="background:${t.nodeSubflow}"></span> Subflow</div>
</div>
${trace ? `<div id="trace-bar"><span>Status: ${trace.status}</span><span>Cost: $${trace.cost.totalCostUsd.toFixed(4)}</span></div>` : ''}
<script>
(function() {
  const elements = ${elementsJson};
  const trace = ${traceJson};
  const theme = ${themeJson};
  const cy = cytoscape({
    container: document.getElementById('cy'),
    elements: [
      ...elements.nodes.map((n) => ({ group: 'nodes', data: n.data, classes: n.classes || '' })),
      ...elements.edges.map((e) => ({ group: 'edges', data: e.data })),
    ],
    style: [
      { selector: 'node', style: { label: 'data(label)', 'text-valign': 'center', 'text-halign': 'center', color: '#fff', 'font-size': '11px', 'font-weight': 'bold', 'width': 'label', 'height': 'label', padding: '10px', 'border-width': 0, shape: 'roundrectangle' } },
      { selector: 'node.node-router', style: { shape: 'diamond' } },
      { selector: 'node.node-parallel', style: { shape: 'octagon' } },
      { selector: 'node.node-human', style: { shape: 'ellipse' } },
      { selector: 'node.node-subflow', style: { shape: 'round-rectangle', 'border-width': 2, 'border-color': '#fff', 'border-style': 'dashed' } },
      { selector: 'edge', style: { width: 1.5, 'line-color': theme.edge, 'target-arrow-color': theme.edge, 'target-arrow-shape': 'triangle', 'curve-style': 'bezier', label: 'data(label)', 'font-size': '9px', color: theme.edge, 'text-background-color': theme.bg, 'text-background-opacity': 0.8, 'text-background-padding': '2px' } },
      { selector: 'node.status-success', style: { 'border-color': theme.nodeSuccess, 'border-width': 3 } },
      { selector: 'node.status-failed', style: { 'border-color': theme.nodeFailed, 'border-width': 3 } },
      { selector: 'node.status-running', style: { 'border-color': theme.nodeRunning, 'border-width': 3 } },
    ],
    layout: { name: 'dagre', rankDir: 'TB', nodeSep: 40, rankSep: 60, edgeSep: 20, animate: true, animationDuration: 500 },
  });
  cy.on('tap', 'node', function(evt) {
    const node = evt.target;
    const data = node.data();
    const panel = document.getElementById('info-panel');
    document.getElementById('info-title').textContent = data.label || data.id;
    let html = '<div class="detail"><strong>ID:</strong> ' + data.id + '</div>';
    html += '<div class="detail"><strong>Type:</strong> ' + (data.type || 'unknown') + '</div>';
    html += '<div class="detail"><strong>Status:</strong> ' + (data.status || 'pending') + '</div>';
    if (data.duration) html += '<div class="detail"><strong>Duration:</strong> ' + data.duration + 'ms</div>';
    if (trace) {
      const nodeEvents = trace.events.filter(e => e.stepId === data.id);
      if (nodeEvents.length) {
        html += '<hr style="margin:8px 0;border:none;border-top:1px solid ' + theme.edge + '33"><h2>Trace Events</h2>';
        nodeEvents.forEach(e => {
          html += '<div class="detail"><strong>' + e.type + '</strong> @ ' + new Date(e.timestamp).toLocaleTimeString();
          if (e.durationMs) html += ' (' + e.durationMs + 'ms)';
          if (e.cost) html += ' &middot; $' + e.cost.costUsd.toFixed(6);
          html += '</div>';
        });
      }
    }
    document.getElementById('info-content').innerHTML = html;
    panel.classList.add('open');
  });
  cy.on('tap', function(evt) { if (evt.target === cy) document.getElementById('info-panel').classList.remove('open'); });
})();
</script>
</body>
</html>`;
  }

  generate(flow: FlowDefinition, config: VisualizationConfig): string {
    switch (config.format) {
      case 'mermaid': return this.generateMermaid(flow, config.trace, config.theme);
      case 'graphviz': return this.generateGraphViz(flow, config.trace, config.theme);
      case 'html':
      case 'cytoscape': return this.generateHtml(flow, config.trace, config.theme);
      default: throw new Error(`Unsupported format: ${config.format}`);
    }
  }
}

export default FlowVisualizer;
