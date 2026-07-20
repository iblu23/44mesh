import {
  MeshFlow, FlowBuilder, FlowVisualizer, FlowSerializer,
  type FlowStepHandler, type MeshState
} from '../index';
import { JSONPersistenceAdapter } from '../flow/JSONPersistenceAdapter';
import * as fs from 'fs/promises';
import * as path from 'path';

export interface CLIOptions {
  verbose?: boolean;
  config?: string;
}

const PERSISTENCE_DIR = '.mesh/executions';

function makeDefaultState(data: Record<string, unknown> = {}): MeshState {
  return {
    sessionId: `sess_${Date.now()}`,
    metadata: {},
    timestamp: Date.now(),
    data,
    version: 1,
    checkpoints: [],
  };
}

// ---------- cmdInit ----------

export async function cmdInit(options: CLIOptions): Promise<void> {
  const dirs = ['.mesh', 'flows', 'handlers'];
  for (const dir of dirs) {
    await fs.mkdir(dir, { recursive: true });
  }

  const config = {
    name: path.basename(process.cwd()),
    version: '0.1.0',
    defaultFlow: 'hello-world',
    flows: ['./flows/hello-world.json'],
  };
  await fs.writeFile('mesh.json', JSON.stringify(config, null, 2), 'utf-8');

  const sampleFlow = {
    id: 'hello-world',
    name: 'Hello World',
    description: 'A simple hello world flow',
    initialState: { data: { name: 'World' }, version: 1 },
    steps: [
      {
        id: 'greet',
        type: 'start' as const,
        handler: '(state) => ({ success: true, output: "Hello, " + state.data.name + "!", stateDiff: { greeting: "Hello, " + state.data.name + "!" } })',
      },
      {
        id: 'log',
        type: 'listen' as const,
        sourceStep: 'greet',
        handler: '(state) => { console.log("  >> " + state.data.greeting); return { success: true, output: state.data.greeting }; }',
        options: {},
      },
    ],
    edges: [{ from: 'greet', to: 'log' }],
  };
  await fs.writeFile('flows/hello-world.json', JSON.stringify(sampleFlow, null, 2), 'utf-8');

  console.log('  ✓ mesh.json');
  console.log('  ✓ flows/hello-world.json');
  console.log('  ✓ handlers/');
  console.log('');
  console.log('Run `mesh run hello-world` to execute the sample flow.');
}

// ---------- cmdDev ----------

export async function cmdDev(options: CLIOptions): Promise<void> {
  const configPath = options.config || 'mesh.json';

  async function runDefault(): Promise<void> {
    try {
      const raw = await fs.readFile(configPath, 'utf-8');
      const cfg = JSON.parse(raw);
      if (cfg.defaultFlow) {
        console.log(`\n[${new Date().toLocaleTimeString()}] Running: ${cfg.defaultFlow}`);
        await executeFlow(cfg.defaultFlow, { config: configPath });
        console.log(`[${new Date().toLocaleTimeString()}] Done. Watching for changes...`);
      }
    } catch {
      // ignore
    }
  }

  await runDefault();

  const mtimes = new Map<string, number>();
  setInterval(async () => {
    const targets = [configPath, 'flows'];
    for (const t of targets) {
      try {
        const s = await fs.stat(t);
        if ((mtimes.get(t) || 0) < s.mtimeMs) {
          mtimes.set(t, s.mtimeMs);
          await runDefault();
          break;
        }
      } catch { /* ignore */ }
    }
  }, 1500);
}

// ---------- executeFlow (shared) ----------

async function executeFlow(flowId: string, opts: { config?: string }): Promise<void> {
  const configPath = opts.config || 'mesh.json';
  const raw = await fs.readFile(configPath, 'utf-8');
  const config = JSON.parse(raw);

  const flowFiles: string[] = config.flows || [];
  let flowDef: any = null;

  for (const f of flowFiles) {
    try {
      const d = JSON.parse(await fs.readFile(path.resolve(f), 'utf-8'));
      if (d.id === flowId) { flowDef = d; break; }
    } catch { /* skip */ }
  }
  if (!flowDef) throw new Error(`Flow "${flowId}" not found`);

  const builder = new FlowBuilder(flowDef.id, flowDef.name, flowDef.description);

  for (const step of flowDef.steps || []) {
    const handler: FlowStepHandler = step.handler
      ? (async (s, e, c) => new Function('state', 'execution', 'context',
          `return (${step.handler})(state, execution, context)`)(s, e, c))
      : (async () => ({ success: true }));

    switch (step.type) {
      case 'start':
        builder.addStartStep(step.id, handler, step.options);
        break;
      case 'listen':
        builder.addListenStep(step.id, step.sourceStep, handler, step.options);
        break;
      case 'router':
        builder.addRouterStep(step.id, step.sourceStep, step.routes || [], step.defaultRoute);
        break;
      case 'parallel':
        builder.addParallelStep(step.id, step.sourceSteps || [], handler, step.options);
        break;
      case 'human':
        builder.addHumanGateStep(step.id, step.sourceStep, handler, step.options);
        break;
      case 'subflow':
        builder.addSubflowStep(step.id, step.sourceStep, handler, step.options);
        break;
    }
  }

  for (const edge of flowDef.edges || []) {
    builder.addEdge(edge.from, edge.to, edge.condition);
  }

  const definition = builder.build();
  const initialState: MeshState = {
    ...makeDefaultState(flowDef.initialState?.data || {}),
    ...flowDef.initialState,
  };
  const persistence = new JSONPersistenceAdapter({ baseDir: PERSISTENCE_DIR });
  const flow = new MeshFlow(definition, initialState, persistence);

  flow.on('step:start', ({ stepId }) => console.log(`  → ${stepId}`));
  flow.on('step:complete', ({ stepId, output }) => {
    if (output !== undefined) console.log(`  ✓ ${stepId}: ${JSON.stringify(output)}`);
    else console.log(`  ✓ ${stepId}`);
  });
  flow.on('step:error', ({ stepId, error }) => console.error(`  ✗ ${stepId}: ${error}`));

  const execution = await flow.start();
  console.log(`Execution ${execution.id} → ${execution.status}`);
}

// ---------- cmdTrace ----------

export async function cmdTrace(options: CLIOptions & { executionId?: string }): Promise<void> {
  const adapter = new JSONPersistenceAdapter({ baseDir: PERSISTENCE_DIR });

  if (options.executionId) {
    const exec = await adapter.loadExecution(options.executionId);
    if (!exec) {
      console.error(`Execution "${options.executionId}" not found`);
      return;
    }
    console.log(`Execution: ${exec.id}`);
    console.log(`Status:    ${exec.status}`);
    console.log(`Start:     ${new Date(exec.startTime).toISOString()}`);
    if (exec.endTime) console.log(`End:       ${new Date(exec.endTime).toISOString()}`);
    console.log(`Trace:     ${exec.trace.length} events`);
    console.log(`Cost:      $${exec.cost.totalCostUsd.toFixed(6)}`);
    console.log('');
    for (const event of exec.trace) {
      const dur = event.durationMs ? ` (${event.durationMs}ms)` : '';
      console.log(`  [${event.type.padEnd(12)}] ${event.stepId} @ ${new Date(event.timestamp).toISOString()}${dur}`);
      if (event.output !== undefined && options.verbose) {
        console.log(`        → ${JSON.stringify(event.output)}`);
      }
    }
    if (exec.errors.length > 0) {
      console.log('\nErrors:');
      for (const err of exec.errors) {
        console.log(`  ${err.stepId}: ${err.error}`);
      }
    }
    return;
  }

  let entries: string[];
  try { entries = await fs.readdir(PERSISTENCE_DIR); } catch {
    console.log('No executions found.');
    return;
  }

  const list: { id: string; status: string; time: number }[] = [];
  for (const e of entries) {
    try {
      const d = JSON.parse(await fs.readFile(path.join(PERSISTENCE_DIR, e, 'execution.json'), 'utf-8'));
      list.push({ id: d.id, status: d.status, time: d.startTime || 0 });
    } catch { /* skip */ }
  }
  list.sort((a, b) => b.time - a.time);

  if (list.length === 0) { console.log('No executions found.'); return; }

  console.log('Recent executions:');
  for (const x of list) {
    console.log(`  ${x.id}  ${x.status.padEnd(12)} ${new Date(x.time).toLocaleString()}`);
  }
  console.log('\nUse `mesh trace <execution-id>` for full details.');
}

// ---------- cmdRun ----------

export async function cmdRun(options: CLIOptions & { flowId?: string }): Promise<void> {
  if (!options.flowId) {
    console.error('Usage: mesh run <flow-id>');
    return;
  }

  try {
    await executeFlow(options.flowId, { config: options.config });
  } catch (err) {
    console.error('Failed:', err instanceof Error ? err.message : String(err));
    process.exit(1);
  }
}

// ---------- cmdVisualize ----------

export async function cmdVisualize(options: CLIOptions & { flowId?: string; format?: string; output?: string }): Promise<void> {
  if (!options.flowId) {
    console.error('Usage: mesh visualize <flow-id> [--format mermaid|graphviz|html] [--output file]');
    return;
  }

  // Try to load flow from config for richer visualization
  const configPath = options.config || 'mesh.json';
  let flowDef: any = null;
  try {
    const raw = await fs.readFile(configPath, 'utf-8');
    const config = JSON.parse(raw);
    const flowFiles: string[] = config.flows || [];
    for (const f of flowFiles) {
      try {
        const d = JSON.parse(await fs.readFile(path.resolve(f), 'utf-8'));
        if (d.id === options.flowId) { flowDef = d; break; }
      } catch { /* skip */ }
    }
  } catch { /* no config, use empty flow */ }

  const format = (options.format || 'mermaid') as 'mermaid' | 'graphviz' | 'html';
  const viz = new FlowVisualizer();

  if (flowDef) {
    const builder = new FlowBuilder(flowDef.id, flowDef.name, flowDef.description);
    const stubHandler: FlowStepHandler = async () => ({ success: true });
    for (const step of flowDef.steps || []) {
      switch (step.type) {
        case 'start': builder.addStartStep(step.id, stubHandler, step.options); break;
        case 'listen': builder.addListenStep(step.id, step.sourceStep, stubHandler, step.options); break;
        case 'router': builder.addRouterStep(step.id, step.sourceStep, step.routes || [], step.defaultRoute); break;
        case 'parallel': builder.addParallelStep(step.id, step.sourceSteps || [], stubHandler, step.options); break;
        case 'human': builder.addHumanGateStep(step.id, step.sourceStep, stubHandler, step.options); break;
        case 'subflow': builder.addSubflowStep(step.id, step.sourceStep, stubHandler, step.options); break;
      }
    }
    for (const edge of flowDef.edges || []) {
      builder.addEdge(edge.from, edge.to, edge.condition);
    }
    const result = viz.generate(builder.build(), { format, theme: options.verbose ? 'dark' : 'light' });
    if (options.output) {
      await fs.writeFile(options.output, result, 'utf-8');
      console.log(`Written to ${options.output}`);
    } else {
      console.log(result);
    }
  } else {
    const builder = new FlowBuilder(options.flowId, options.flowId, '');
    const result = viz.generate(builder.build(), { format, theme: options.verbose ? 'dark' : 'light' });
    if (options.output) {
      await fs.writeFile(options.output, result, 'utf-8');
      console.log(`Written to ${options.output}`);
    } else {
      console.log(result);
    }
  }
}

// ---------- cmdExport ----------

export async function cmdExport(options: CLIOptions & { flowId?: string; format?: string; output?: string }): Promise<void> {
  if (!options.flowId || !options.output) {
    console.error('Usage: mesh export <flow-id> --output <file> [--format json|yaml]');
    return;
  }

  const configPath = options.config || 'mesh.json';
  let flowDef: any = null;
  try {
    const raw = await fs.readFile(configPath, 'utf-8');
    const cfg = JSON.parse(raw);
    const flowFiles: string[] = cfg.flows || [];
    for (const f of flowFiles) {
      try {
        const d = JSON.parse(await fs.readFile(path.resolve(f), 'utf-8'));
        if (d.id === options.flowId) { flowDef = d; break; }
      } catch { /* skip */ }
    }
  } catch {
    console.error('No mesh.json config found.');
    return;
  }

  if (!flowDef) {
    console.error(`Flow "${options.flowId}" not found.`);
    return;
  }

  const builder = new FlowBuilder(flowDef.id, flowDef.name, flowDef.description);
  const stubHandler: FlowStepHandler = async () => ({ success: true });
  for (const step of flowDef.steps || []) {
    switch (step.type) {
      case 'start': builder.addStartStep(step.id, stubHandler, step.options); break;
      case 'listen': builder.addListenStep(step.id, step.sourceStep, stubHandler, step.options); break;
      case 'router': builder.addRouterStep(step.id, step.sourceStep, step.routes || [], step.defaultRoute); break;
      case 'parallel': builder.addParallelStep(step.id, step.sourceSteps || [], stubHandler, step.options); break;
      case 'human': builder.addHumanGateStep(step.id, step.sourceStep, stubHandler, step.options); break;
      case 'subflow': builder.addSubflowStep(step.id, step.sourceStep, stubHandler, step.options); break;
    }
  }
  for (const edge of flowDef.edges || []) {
    builder.addEdge(edge.from, edge.to, edge.condition);
  }
  const definition = builder.build();

  const fmt = options.format || 'json';
  const handlerCodes: Record<string, string> = {};
  for (const step of flowDef.steps || []) {
    if (step.handler) handlerCodes[step.id] = step.handler;
  }

  let output: string;
  if (fmt === 'yaml') {
    output = FlowSerializer.toYAMLString(definition);
  } else {
    output = FlowSerializer.toJSONString(definition, handlerCodes);
  }

  await fs.writeFile(options.output, output, 'utf-8');
  console.log(`Exported flow "${options.flowId}" to ${options.output} (${fmt})`);
}

// ---------- cmdImport ----------

export async function cmdImport(options: CLIOptions & { file?: string; flowId?: string }): Promise<void> {
  if (!options.file) {
    console.error('Usage: mesh import <file> [--as <flow-id>]');
    return;
  }

  const raw = await fs.readFile(options.file, 'utf-8');
  let serialized: import('../index').SerializableFlow;
  if (options.file.endsWith('.json')) {
    serialized = JSON.parse(raw);
  } else {
    console.error('Only JSON import is supported. Use .json extension.');
    return;
  }

  const flowId = options.flowId || serialized.id;

  // Register in mesh.json
  const configPath = 'mesh.json';
  let config: any = {};
  try {
    config = JSON.parse(await fs.readFile(configPath, 'utf-8'));
  } catch {
    // create fresh config
  }

  if (!config.flows) config.flows = [];
  const outFile = `flows/${flowId}.json`;
  if (!config.flows.includes(outFile)) config.flows.push(outFile);

  const steps = serialized.steps.map(s => ({
    id: s.id,
    type: s.type,
    sourceStep: s.sourceStep,
    sourceSteps: s.sourceSteps,
    options: s.options,
    routes: s.routes,
    defaultRoute: s.defaultRoute,
    handler: s.handlerCode || '',
  }));

  const imported = {
    id: flowId,
    name: serialized.name,
    description: serialized.description,
    initialState: { data: {}, version: 1 },
    steps,
    edges: serialized.edges,
  };

  await fs.writeFile(outFile, JSON.stringify(imported, null, 2), 'utf-8');
  await fs.writeFile(configPath, JSON.stringify(config, null, 2), 'utf-8');

  console.log(`Imported flow "${flowId}" from ${options.file} → ${outFile}`);
}
