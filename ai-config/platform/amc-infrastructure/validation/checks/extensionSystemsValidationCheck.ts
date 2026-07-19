import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { execSync } from 'node:child_process';
import type { ValidationCheckDefinition, ValidationCheckContext } from '../contracts/types';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = join(__dirname, '..', '..', '..', '..');

interface ExtensionSystemHealth {
    systemId: string;
    available: boolean;
    version?: string;
    error?: string;
}

async function checkExtensionSystemsHealth(): Promise<ExtensionSystemHealth[]> {
    const extensionSystems = [
        'system-22-runtime-kernel',
        'system-23-event-intelligence-mesh',
        'system-24-knowledge-graph-intelligence',
        'system-25-self-evolution-engine',
        'system-26-model-intelligence-router',
        'system-27-repository-cognition-engine',
        'system-28-durable-workflow-engine',
        'system-29-execution-intelligence',
        'system-30-context-intelligence',
        'system-31-adaptive-planning'
    ];

    const results: ExtensionSystemHealth[] = [];

    for (const systemId of extensionSystems) {
        try {
            // Check if the runtime module exists
            const modulePath = join(REPO_ROOT, 'runtime', systemId.replace('system-', ''));
            const exists = require('fs').existsSync(modulePath);
            results.push({ systemId, available: exists });
        } catch (error) {
            results.push({
                systemId,
                available: false,
                error: error instanceof Error ? error.message : 'Unknown error'
            });
        }
    }

    return results;
}

async function checkPlannerAgentMapping(): Promise<{ valid: boolean; missingSystems: string[] }> {
    const mappingPath = join(REPO_ROOT, 'alien-agents', 'mappings', 'planner-agent-system-mapping.json');
    const fs = require('fs');

    if (!fs.existsSync(mappingPath)) {
        return { valid: false, missingSystems: ['planner-agent-system-mapping.json not found'] };
    }

    const mapping = JSON.parse(fs.readFileSync(mappingPath, 'utf8'));
    const requiredSystems = [
        'system-22-runtime-kernel',
        'system-23-event-intelligence-mesh',
        'system-24-knowledge-graph-intelligence',
        'system-25-self-evolution-engine',
        'system-26-model-intelligence-router',
        'system-27-repository-cognition-engine',
        'system-28-durable-workflow-engine',
        'system-29-execution-intelligence',
        'system-30-context-intelligence',
        'system-31-adaptive-planning'
    ];

    const missingSystems: string[] = [];

    // Check if any agent has these dependencies
    const allDependencies = new Set<string>();
    for (const agent of mapping.agents) {
        agent.dependencies.forEach((dep: string) => allDependencies.add(dep));
    }

    for (const sys of requiredSystems) {
        if (!allDependencies.has(sys)) {
            missingSystems.push(sys);
        }
    }

    return { valid: missingSystems.length === 0, missingSystems };
}

async function checkSubAgentsExist(): Promise<{ valid: boolean; missingAgents: string[] }> {
    const requiredAgents = [
        'RuntimeKernelAgent',
        'EventMeshAgent',
        'KnowledgeGraphAgent',
        'SelfEvolutionAgent',
        'ModelRouterAgent',
        'RepoCognitionAgent',
        'DurableWorkflowAgent',
        'ExecutionIntelligenceAgent',
        'ContextIntelligenceAgent',
        'AdaptivePlanningAgent'
    ];

    const fs = require('fs');
    const missingAgents: string[] = [];

    for (const agentName of requiredAgents) {
        const agentPath = join(REPO_ROOT, 'alien-agents', 'subagents', agentName);
        if (!fs.existsSync(agentPath)) {
            missingAgents.push(agentName);
        } else {
            const contractPath = join(agentPath, 'contract.json');
            if (!fs.existsSync(contractPath)) {
                missingAgents.push(`${agentName} (missing contract.json)`);
            } else {
                const indexPath = join(agentPath, 'index.ts');
                if (!fs.existsSync(indexPath)) {
                    missingAgents.push(`${agentName} (missing index.ts)`);
                }
            }
        }
    }

    return { valid: missingAgents.length === 0, missingAgents };
}

async function checkSkillsExist(): Promise<{ valid: boolean; missingSkills: string[] }> {
    const skillsPath = join(REPO_ROOT, 'skills', 'skills.json');
    const fs = require('fs');

    if (!fs.existsSync(skillsPath)) {
        return { valid: false, missingSkills: ['skills.json not found'] };
    }

    const skills = JSON.parse(fs.readFileSync(skillsPath, 'utf8'));
    const requiredSkills = [
        'runtime_kernel_lifecycle_management',
        'event_mesh_observability',
        'knowledge_graph_reasoning',
        'self_evolution_optimization',
        'model_routing_multi_objective',
        'repo_cognition_ast_analysis',
        'durable_workflow_checkpointing',
        'execution_intelligence_tool_repair',
        'context_intelligence_compaction',
        'adaptive_planning_steering'
    ];

    const missingSkills: string[] = [];

    for (const skill of requiredSkills) {
        if (!skills[skill]) {
            missingSkills.push(skill);
        }
    }

    return { valid: missingSkills.length === 0, missingSkills };
}

export const extensionSystemsValidationCheck: ValidationCheckDefinition = {
    check_name: 'extension_systems_validation',
    domain: 'compliance',
    description: 'Validates that all 10 Wave 1-4 extension systems (22-31) are properly configured with health checks, planner mapping, sub-agents, and skills.',
    severity: 'high',
    timeout_ms: 30000,
    run: async (context: ValidationCheckContext) => {
        const startedAt = Date.now();
        const timestamp = new Date().toISOString();

        try {
            // Check 1: Extension systems health
            const healthResults = await checkExtensionSystemsHealth();
            const unavailableSystems = healthResults.filter(r => !r.available);

            // Check 2: Planner agent mapping
            const plannerResult = await checkPlannerAgentMapping();

            // Check 3: Sub-agents exist
            const subAgentResult = await checkSubAgentsExist();

            // Check 4: Skills exist
            const skillsResult = await checkSkillsExist();

            // Aggregate results
            const allIssues: string[] = [];
            if (unavailableSystems.length > 0) {
                allIssues.push(`Unavailable extension systems: ${unavailableSystems.map(s => s.systemId).join(', ')}`);
            }
            if (!plannerResult.valid) {
                allIssues.push(`Missing planner dependencies: ${plannerResult.missingSystems.join(', ')}`);
            }
            if (!subAgentResult.valid) {
                allIssues.push(`Missing sub-agents: ${subAgentResult.missingAgents.join(', ')}`);
            }
            if (!skillsResult.valid) {
                allIssues.push(`Missing skills: ${skillsResult.missingSkills.join(', ')}`);
            }

            const passed = allIssues.length === 0;
            const durationMs = Date.now() - startedAt;

            return {
                check_name: 'extension_systems_validation',
                status: passed ? 'pass' : 'fail',
                message: passed
                    ? 'All extension systems (22-31) validated successfully'
                    : `Validation failed: ${allIssues.join('; ')}`,
                timestamp,
                duration_ms: durationMs,
                metadata: {
                    health: healthResults,
                    planner: plannerResult,
                    subAgents: subAgentResult,
                    skills: skillsResult
                }
            };
        } catch (error) {
            return {
                check_name: 'extension_systems_validation',
                status: 'error',
                message: `Check execution failed: ${error instanceof Error ? error.message : 'Unknown error'}`,
                timestamp,
                duration_ms: Date.now() - startedAt
            };
        }
    }
};