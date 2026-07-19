// ─── Scheduler — Main cron tick engine ──────────────────────────────────────
// Hermes-inspired: polls for due jobs, executes them with script pre-runs,
// skill-loading, multi-platform delivery, and [SILENT] pattern support.

import { execSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { CronJob, JobResult, SchedulerConfig, DEFAULT_SCHEDULER_CONFIG } from '../contracts/interfaces';
import { JobStore } from '../store/JobStore';
import { DeliveryManager } from '../delivery/DeliveryManager';

export type JobExecutionListener = (jobId: string, result: JobResult) => void;

export class Scheduler {
  private jobStore: JobStore;
  private deliveryManager: DeliveryManager;
  private config: SchedulerConfig;
  private running = false;
  private tickTimer: ReturnType<typeof setInterval> | null = null;
  private activeJobs: Set<string> = new Set();
  private listeners: JobExecutionListener[] = [];
  private stopped = false;

  constructor(
    jobStore: JobStore,
    deliveryManager: DeliveryManager,
    config?: Partial<SchedulerConfig>,
  ) {
    this.jobStore = jobStore;
    this.deliveryManager = deliveryManager;
    this.config = { ...DEFAULT_SCHEDULER_CONFIG, ...config };
  }

  onJobComplete(listener: JobExecutionListener): void {
    this.listeners.push(listener);
  }

  on(
    event: 'job:complete' | 'job:start' | 'job:error',
    listener: (...args: unknown[]) => void,
  ): void {
    // Simple event emitter shim: job:complete routes to onJobComplete
    if (event === 'job:complete') {
      this.listeners.push(listener as JobExecutionListener);
    }
  }

  // ─── Lifecycle ─────────────────────────────────────────────────────────────

  async start(): Promise<void> {
    if (this.running) {
      console.warn('[Scheduler] Already running');
      return;
    }

    this.stopped = false;
    this.running = true;

    // Load all enabled jobs, ensure they have next_run calculated
    const jobs = await this.jobStore.listJobs({ enabled: true });
    for (const job of jobs) {
      if (!job.nextRun) {
        try {
          const cronExpr = JobStore.parseSchedule(job.schedule);
          const nextRun = JobStore.getNextRun(cronExpr);
          await this.jobStore.updateNextRun(job.id, nextRun.toISOString());
        } catch (err) {
          console.error(`[Scheduler] Failed to calculate next run for job "${job.name}":`, err);
        }
      }
    }

    console.log(
      `[Scheduler] Started — monitoring ${jobs.length} jobs every ${this.config.tickIntervalMs}ms`,
    );

    // Tick immediately, then every interval
    await this.tick();
    this.tickTimer = setInterval(() => {
      if (!this.stopped) {
        this.tick().catch((err) => {
          console.error('[Scheduler] Tick error:', err);
        });
      }
    }, this.config.tickIntervalMs);
  }

  async stop(): Promise<void> {
    this.stopped = true;
    this.running = false;

    if (this.tickTimer) {
      clearInterval(this.tickTimer);
      this.tickTimer = null;
    }

    // Wait for active jobs with timeout
    if (this.activeJobs.size > 0) {
      console.log(`[Scheduler] Waiting for ${this.activeJobs.size} active job(s) to finish...`);
      const deadline = Date.now() + 30_000; // 30s grace period
      while (this.activeJobs.size > 0 && Date.now() < deadline) {
        await sleep(500);
      }
      if (this.activeJobs.size > 0) {
        console.warn(
          `[Scheduler] ${this.activeJobs.size} job(s) still running after grace period — forcing stop`,
        );
        this.activeJobs.clear();
      }
    }

    console.log('[Scheduler] Stopped');
  }

  // ─── Tick ──────────────────────────────────────────────────────────────────

  async tick(): Promise<void> {
    if (!this.running || this.stopped) return;

    try {
      const dueJobs = await this.jobStore.getDueJobs();

      if (dueJobs.length > 0) {
        console.log(`[Scheduler] Tick — ${dueJobs.length} job(s) due`);
      }

      // Throttle concurrent jobs
      const slotsAvailable = this.config.maxConcurrentJobs - this.activeJobs.size;
      const toRun = dueJobs.slice(0, Math.max(0, slotsAvailable));

      if (toRun.length < dueJobs.length && dueJobs.length > 0) {
        console.log(
          `[Scheduler] Throttling ${dueJobs.length - toRun.length} job(s) — ` +
            `${this.activeJobs.size} active, max ${this.config.maxConcurrentJobs}`,
        );
      }

      for (const job of toRun) {
        this.activeJobs.add(job.id);

        // Execute async — don't block the tick
        this.executeJob(job)
          .then((result) => {
            this.activeJobs.delete(job.id);

            // Update store
            this.jobStore.updateJobResult(job.id, result).catch((err) => {
              console.error(`[Scheduler] Failed to update result for job "${job.name}":`, err);
            });

            // Calculate and store next run
            this.calculateAndStoreNextRun(job);

            // Notify listeners
            for (const listener of this.listeners) {
              try {
                listener(job.id, result);
              } catch (err) {
                console.error('[Scheduler] Listener error:', err);
              }
            }
          })
          .catch((err) => {
            this.activeJobs.delete(job.id);
            console.error(`[Scheduler] Fatal error executing job "${job.name}":`, err);

            // Record failure
            const failureResult: JobResult = {
              success: false,
              ranAt: new Date().toISOString(),
              durationMs: 0,
              error: `Fatal execution error: ${(err as Error).message}`,
              toolCallCount: 0,
              apiCallCount: 0,
            };
            this.jobStore.updateJobResult(job.id, failureResult).catch(() => {});
            this.calculateAndStoreNextRun(job);
          });
      }
    } catch (err) {
      console.error('[Scheduler] Tick error:', err);
    }
  }

  private async calculateAndStoreNextRun(job: CronJob): Promise<void> {
    try {
      const cronExpr = JobStore.parseSchedule(job.schedule);
      const nextRun = JobStore.getNextRun(cronExpr);
      await this.jobStore.updateNextRun(job.id, nextRun.toISOString());
    } catch (err) {
      console.error(`[Scheduler] Failed to calculate next run for job "${job.name}":`, err);
    }
  }

  // ─── Job Execution ─────────────────────────────────────────────────────────

  async executeJob(job: CronJob): Promise<JobResult> {
    const startTime = Date.now();
    const toolCallCount = 0;
    const apiCallCount = 0;

    try {
      // 1. Execute pre-run script (if configured)
      let scriptContext = '';
      if (job.script) {
        try {
          scriptContext = await this.executeScript(job.script);
        } catch (scriptErr) {
          console.warn(
            `[Scheduler] Script execution warning for job "${job.name}":`,
            (scriptErr as Error).message,
          );
          scriptContext = `# Script execution warning\n${(scriptErr as Error).message}`;
        }
      }

      // 2. Build agent prompt
      let fullPrompt = job.prompt;
      if (scriptContext) {
        fullPrompt = `## Context from pre-run script\n\`\`\`\n${scriptContext}\n\`\`\`\n\n## Instruction\n${job.prompt}`;
      }

      // 3. Load skills (if configured)
      let skillContext = '';
      if (job.skills && job.skills.length > 0) {
        skillContext = await this.loadSkills(job.skills);
        if (skillContext) {
          fullPrompt = `${skillContext}\n\n${fullPrompt}`;
        }
      }

      // 4. Run the agent's job logic
      const output = await this.runAgentLogic(fullPrompt, job.timeoutMs || this.config.defaultTimeoutMs);

      // 5. Check [SILENT] pattern
      const silent = this.checkSilentPattern(output);

      // 6. Deliver result unless silent with silentOnNoChange
      if (!(silent && job.delivery.silentOnNoChange)) {
        const deliveryFormat = job.delivery.format || 'markdown';
        const formattedContent = this.formatDelivery(output, deliveryFormat);
        try {
          await this.deliveryManager.deliver(job.delivery, formattedContent, job.name);
        } catch (deliveryErr) {
          console.error(
            `[Scheduler] Delivery failed for job "${job.name}":`,
            (deliveryErr as Error).message,
          );
        }
      }

      const durationMs = Date.now() - startTime;

      return {
        success: true,
        ranAt: new Date().toISOString(),
        durationMs,
        output,
        toolCallCount,
        apiCallCount,
      };
    } catch (err) {
      const durationMs = Date.now() - startTime;
      const errorMessage = (err as Error).message;

      // Try to deliver error notification unless silent pattern on errors
      if (!job.delivery.silentOnNoChange) {
        try {
          const errorContent = `# ❌ Job Failed: ${job.name}\n\n**Error:** ${errorMessage}\n\n**Time:** ${new Date().toISOString()}\n**Duration:** ${durationMs}ms`;
          await this.deliveryManager.deliver(
            job.delivery,
            errorContent,
            `${job.name}-error`,
          );
        } catch {
          // Best-effort delivery of errors — don't throw again
        }
      }

      return {
        success: false,
        ranAt: new Date().toISOString(),
        durationMs,
        error: errorMessage,
        toolCallCount,
        apiCallCount,
      };
    }
  }

  // ─── Script Execution ──────────────────────────────────────────────────────

  private async executeScript(scriptPath: string): Promise<string> {
    // Resolve relative paths
    const resolvedPath = scriptPath.startsWith('/')
      ? scriptPath
      : join(process.cwd(), scriptPath);

    try {
      const stdout = execSync(`python3 "${resolvedPath}"`, {
        timeout: 30_000,
        maxBuffer: 10 * 1024 * 1024, // 10MB
        encoding: 'utf-8',
      });
      return stdout.trim();
    } catch (err) {
      const error = err as { stdout?: string; stderr?: string; message?: string };
      const stderrOutput = error.stderr || '';
      const stdoutOutput = error.stdout || '';
      const message = `Script exited with error:\n${error.message || 'Unknown'}`;
      if (stderrOutput) {
        return `${message}\nstderr:\n${stderrOutput}`;
      }
      if (stdoutOutput) {
        return `${message}\nstdout before error:\n${stdoutOutput}`;
      }
      throw new Error(message);
    }
  }

  // ─── Skill Loading ─────────────────────────────────────────────────────────

  private async loadSkills(skills: string[]): Promise<string> {
    const parts: string[] = [];

    for (const skillName of skills) {
      try {
        // Look for SKILL.md in standard locations
        const paths = [
          join(this.getAgentsDir(), 'skills', skillName, 'SKILL.md'),
          join(this.getAgentsDir(), 'skills', skillName, 'skill.md'),
          join(this.getSkillsDir(), skillName, 'SKILL.md'),
        ];

        let loaded = false;
        for (const skillPath of paths) {
          try {
            const content = readFileSync(skillPath, 'utf-8');
            // Strip YAML frontmatter
            const body = content.replace(/^---[\s\S]*?---\n*/, '');
            parts.push(`## Loaded Skill: ${skillName}\n${body.trim()}`);
            loaded = true;
            break;
          } catch {
            // Try next path
          }
        }

        if (!loaded) {
          parts.push(`## Skill Not Found: ${skillName}\n(SKILL.md not found in standard locations)`);
        }
      } catch {
        parts.push(`## Skill Error: ${skillName}\n(Failed to load)`);
      }
    }

    return parts.join('\n\n---\n\n');
  }

  // ─── Agent Logic (pluggable) ───────────────────────────────────────────────

  private async runAgentLogic(prompt: string, timeoutMs: number): Promise<string> {
    // In a full Hermes integration, this calls the agent runtime.
    // For now, it provides the prompt as output so delivery still works.
    //
    // Integration points:
    //   - Import { execute } from 'alien-agents/core/CronSchedulerAgent'
    //   - Create InputContext with intent='run_job' and payload={prompt, ...}
    //   - Call execute(context, systemsBinding)
    //
    // The timeout is respected via AbortController / Promise.race.

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      // --- PLACEHOLDER: Replace with actual agent execution ---
      // This section runs the prompt through the agent system.
      // Currently it returns the prompt itself as a passthrough.
      //
      // In production:
      //   const result = await agentRuntime.run(prompt, { signal: controller.signal });
      //   return result.output;

      await sleep(100); // Simulate minimal processing

      if (controller.signal.aborted) {
        throw new Error(`Job timed out after ${timeoutMs}ms`);
      }

      // Default behavior: return the prompt as a run record
      const lines = [
        '# Cron Job Execution',
        `**Run at:** ${new Date().toISOString()}`,
        `**Prompt:** ${prompt.slice(0, 200)}${prompt.length > 200 ? '...' : ''}`,
        '',
        '---',
        'This is a default output. Connect the CronSchedulerAgent.execute()',
        'implementation to replace this with real agent output.',
      ];
      return lines.join('\n');
    } finally {
      clearTimeout(timeoutId);
    }
  }

  // ─── [SILENT] Pattern Detection ────────────────────────────────────────────

  private checkSilentPattern(output: string): boolean {
    return output.includes('[SILENT]');
  }

  // ─── Delivery Formatting ───────────────────────────────────────────────────

  private formatDelivery(output: string, format: 'text' | 'markdown' | 'html'): string {
    switch (format) {
      case 'text':
        return output
          .replace(/^#+\s+/gm, '') // strip markdown headings
          .replace(/\*\*/g, '') // strip bold
          .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1') // strip links
          .trim();
      case 'html':
        return output
          .replace(/^# (.+)$/gm, '<h1>$1</h1>')
          .replace(/^## (.+)$/gm, '<h2>$1</h2>')
          .replace(/^### (.+)$/gm, '<h3>$1</h3>')
          .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
          .replace(/`([^`]+)`/g, '<code>$1</code>')
          .replace(/\n/g, '<br>');
      case 'markdown':
      default:
        return output;
    }
  }

  // ─── Path Resolution ───────────────────────────────────────────────────────

  private getAgentsDir(): string {
    // Walk up from current file to find alien-agents/
    let dir = dirname(fileURLToPath(import.meta.url));
    for (let i = 0; i < 10; i++) {
      if (dir.endsWith('alien-infrastructure') || dir.endsWith('31 Mesh')) {
        return join(dir, 'alien-agents');
      }
      const parent = dirname(dir);
      if (parent === dir) break;
      dir = parent;
    }
    return join(process.cwd(), 'alien-agents');
  }

  private getSkillsDir(): string {
    let dir = dirname(fileURLToPath(import.meta.url));
    for (let i = 0; i < 10; i++) {
      if (dir.endsWith('alien-infrastructure') || dir.endsWith('31 Mesh')) {
        return join(dir, '.agents', 'skills');
      }
      const parent = dirname(dir);
      if (parent === dir) break;
      dir = parent;
    }
    return join(process.cwd(), '.agents', 'skills');
  }

  // ─── Status ────────────────────────────────────────────────────────────────

  getStatus(): {
    running: boolean;
    activeJobs: number;
    jobCount: number;
    enabledJobCount: number;
    config: SchedulerConfig;
  } {
    return {
      running: this.running,
      activeJobs: this.activeJobs.size,
      jobCount: this.jobStore.getJobCount(),
      enabledJobCount: this.jobStore.getEnabledJobCount(),
      config: { ...this.config },
    };
  }

  isRunning(): boolean {
    return this.running;
  }
}

// ─── Utility ─────────────────────────────────────────────────────────────────

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
