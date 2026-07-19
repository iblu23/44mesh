#!/usr/bin/env node
import {
  cmdInit, cmdDev, cmdTrace, cmdRun, cmdVisualize, cmdExport, cmdImport,
} from '../src/cli/index';

async function main(): Promise<void> {
  const args = process.argv.slice(2);
  const command = args[0];

  if (!command || command === '--help' || command === '-h') {
    console.log(`
mesh — 31 Mesh universal software generation system

Usage:
  mesh init                  Initialize a new mesh project
  mesh dev                   Start development mode (watch + hot-reload)
  mesh run <flow-id>         Execute a flow
  mesh trace [id]            Inspect flow execution trace
  mesh visualize <id>        Generate flow diagram (mermaid/graphviz/html)
  mesh export <id> --output  Export flow definition to JSON/YAML
  mesh import <file>         Import a flow definition from JSON

Options:
  --verbose, -v              Verbose output
  --format <fmt>             Output format (mermaid, graphviz, html, json, yaml)
  --output <file>            Write output to file
`);
    return;
  }

  const verbose = args.includes('--verbose') || args.includes('-v');
  const options = { verbose };

  switch (command) {
    case 'init':
      await cmdInit(options);
      break;
    case 'dev':
      await cmdDev(options);
      break;
    case 'trace': {
      const fmtIdx = args.indexOf('--format');
      await cmdTrace({ ...options, executionId: args[1], format: fmtIdx >= 0 ? args[fmtIdx + 1] : undefined });
      break;
    }
    case 'run': {
      const flowId = args[1];
      if (!flowId) {
        console.error('Usage: mesh run <flow-id>');
        return;
      }
      await cmdRun({ ...options, flowId });
      break;
    }
    case 'visualize': {
      const flowId = args[1];
      if (!flowId) {
        console.error('Usage: mesh visualize <flow-id> [--format mermaid|graphviz|html] [--output file]');
        return;
      }
      const fmtIdx = args.indexOf('--format');
      const outIdx = args.indexOf('--output');
      await cmdVisualize({
        ...options,
        flowId,
        format: fmtIdx >= 0 ? args[fmtIdx + 1] : undefined,
        output: outIdx >= 0 ? args[outIdx + 1] : undefined,
      });
      break;
    }
    case 'export': {
      const flowId = args[1];
      const outIdx = args.indexOf('--output');
      const fmtIdx = args.indexOf('--format');
      if (!flowId || outIdx < 0) {
        console.error('Usage: mesh export <flow-id> --output <file> [--format json|yaml]');
        return;
      }
      await cmdExport({
        ...options,
        flowId,
        output: args[outIdx + 1],
        format: fmtIdx >= 0 ? args[fmtIdx + 1] : undefined,
      });
      break;
    }
    case 'import': {
      const file = args[1];
      const asIdx = args.indexOf('--as');
      if (!file) {
        console.error('Usage: mesh import <file> [--as <flow-id>]');
        return;
      }
      await cmdImport({
        ...options,
        file,
        flowId: asIdx >= 0 ? args[asIdx + 1] : undefined,
      });
      break;
    }
    default:
      console.error(`Unknown command: ${command}`);
      console.error('Run `mesh --help` for usage.');
      process.exit(1);
  }
}

main().catch((err) => {
  console.error('Fatal error:', err);
  process.exit(1);
});
