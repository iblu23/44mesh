# alien-systems Directory Structure

## Status: Structural Directories (Empty Implementation)

The 41 system directories in `alien-systems/` are **structural placeholders** that define the mesh topology but do not contain implementation files. The 2 Design DNA directories (S43, S44) are the exception — they ship with README documentation of their runtime implementations.

## Architecture: Decentralized Implementation

The actual subsystem implementations are distributed across the codebase:

### Primary Implementation: `runtime/`
- **Cognitive Systems**: `runtime/cognition/`, `runtime/orchestration/`, `runtime/kernel/`
- **Infrastructure Systems**: `runtime/kernel/`, `runtime/event_mesh/`, `runtime/security/`
- **Growth Systems**: `runtime/seo/`, `runtime/cro/`, `runtime/structured_data/`
- **Polish Systems**: `runtime/ux/`, `runtime/performance/`
- **Orchestrator Systems**: `runtime/workflow/`, `runtime/orchestration/`
- **Hermes Enhancement**: `runtime/hermes/`

### Infrastructure Components: `alien-infrastructure/`
- **S32 (Skill Evolution)**: `alien-infrastructure/skill-curator/`
- **S34 (Plugin System)**: `alien-infrastructure/plugin-system/`
- **S35 (MCP Integration)**: `alien-infrastructure/mcp-integration/`
- **S36 (Cron Scheduler)**: `alien-infrastructure/cron-scheduler/`
- **S37 (Messaging Gateway)**: `alien-infrastructure/messaging-gateway/`, `alien-infrastructure/context-compression/`, `alien-infrastructure/tool-system/`
- **S38 (Web Crawl Engine)**: `runtime/crawler_wave/web_crawl_engine.py`
- **S39 (Deep Crawl Traversal)**: `runtime/crawler_wave/deep_crawl_traversal.py`
- **S40 (Content Extraction Intelligence)**: `runtime/crawler_wave/content_extraction.py`
- **S41 (Crawl Source Intelligence)**: `runtime/crawler_wave/crawl_source_intelligence.py`

### Mesh Core: `mesh-core/`
- TypeScript implementations for agent-to-agent communication
- Type definitions and interfaces exported from `mesh-core/src/`

## Why Empty Directories?

1. **Architectural Intent**: The directories were created to represent the 41-system mesh topology in the filesystem, but implementations were consolidated into `runtime/` for better organization.

2. **Historical Evolution**: The mesh evolved from a directory-per-system model to a consolidated runtime model. The empty directories were retained for:
   - Documentation of the 41-system topology
   - Future expansion if needed
   - Reference for system boundaries

3. **Runtime Consolidation**: All subsystem logic is implemented in Python under `runtime/` with:
   - `runtime/orchestration/` - Agent orchestration and skill routing
   - `runtime/kernel/` - Runtime kernel and lifecycle management
   - `runtime/hermes/` - Hermes enhancement systems (S32-S37)
   - `runtime/crawler_wave/` - Crawler Capability Wave systems (S38-S41)
   - Domain-specific directories for each cluster

## Migration Path

If you need to populate these directories with actual implementations:

1. **Extract from runtime/**: Move relevant modules from `runtime/` to corresponding `alien-systems/` directories
2. **Update imports**: Change imports across the codebase to reference new locations
3. **Maintain compatibility**: Ensure `runtime/` imports continue to work during transition

## Current Recommendation

**Keep directories empty** and document the architecture as-is. The consolidated `runtime/` implementation is working and well-organized. Populating these directories would be a major refactoring with limited benefit.

## System Mapping

| System | Directory | Implementation Location |
|--------|-----------|--------------------------|
| S1 | system-01-secure-tool-action-wrapping | `runtime/execution/sandbox.py` |
| S2 | system-02-dynamic-skill-registry | `runtime/orchestration/skill_registry.py` |
| S3 | system-03-sub-agent-orchestration-engine | `runtime/orchestration/router.py` |
| S4 | system-04-structured-operation-logging | `runtime/logging/` |
| S5 | system-05-validation-pipeline | `runtime/validation/` |
| S6 | system-06-standardized-prompt-templating | `runtime/orchestration/prompt_builder.py` |
| S7 | system-07-persistent-memory-context | `runtime/memory/` |
| S8 | system-08-security-compliance-enforcement | `runtime/security/` |
| S9 | system-09-seo-intelligence-engine | `runtime/seo/` |
| S10 | system-10-core-web-vitals-performance-optimizer | `runtime/performance/` |
| S11 | system-11-ux-polish-microinteraction-engine | `runtime/ux/` |
| S12 | system-12-conversion-rate-optimization-system | `runtime/cro/` |
| S13 | system-13-content-quality-eeat-engine | `runtime/content/` |
| S14 | system-14-structured-data-rich-snippet-engine | `runtime/structured_data/` |
| S15 | system-15-internal-linking-graph-optimizer | `runtime/internal_linking/` |
| S16 | system-16-visual-brand-consistency-engine | `runtime/ux/brand.py` |
| S17 | system-17-accessibility-enforcement-engine | `runtime/ux/accessibility.py` |
| S18 | system-18-analytics-feedback-intelligence-layer | `runtime/analytics/` |
| S19 | system-19-deployment-release-intelligence-system | `runtime/deployment/` |
| S20 | system-20-reputation-trust-signal-engine | `runtime/growth/trust.py` |
| S21 | system-21-final-polish-orchestrator | `runtime/polish/conductor.py` |
| S22 | system-22-runtime-kernel | `runtime/kernel/` |
| S23 | system-23-event-intelligence-mesh | `runtime/event_mesh/` |
| S24 | system-24-knowledge-graph-intelligence | `runtime/knowledge/` |
| S25 | system-25-self-evolution-engine | `runtime/self_evolution/` |
| S26 | system-26-model-intelligence-router | `runtime/model_router/` |
| S27 | system-27-repository-cognition-engine | `runtime/repository/` |
| S28 | system-28-durable-workflow-engine | `runtime/workflow/` |
| S29 | system-29-execution-intelligence | `runtime/execution/` |
| S30 | system-30-context-intelligence | `runtime/memory/compaction.py` |
| S31 | system-31-adaptive-planning | `runtime/cognition/planning.py` |
| S32 | system-32-skill-evolution | `alien-infrastructure/skill-curator/` + `runtime/hermes/skill_evolution.py` |
| S33 | system-33-persistent-memory-v2 | `runtime/hermes/persistent_memory.py` |
| S34 | system-34-plugin-system | `alien-infrastructure/plugin-system/` + `runtime/hermes/plugin_system.py` |
| S35 | system-35-mcp-integration | `alien-infrastructure/mcp-integration/` + `runtime/hermes/mcp_integration.py` |
| S36 | system-36-cron-scheduler | `alien-infrastructure/cron-scheduler/` + `runtime/hermes/cron_scheduler.py` |
| S37 | system-37-messaging-gateway | `alien-infrastructure/messaging-gateway/` + `runtime/hermes/messaging_gateway.py` |
| S38 | system-38-web-crawl-engine | `runtime/crawler/core/web_crawler.py` |
| S39 | system-39-deep-crawl-traversal | `runtime/crawler/intelligence/deep_strategies.py` |
| S40 | system-40-content-extraction-intelligence | `runtime/crawler/intelligence/extraction.py` |
| S41 | system-41-crawl-source-intelligence | `runtime/crawler/sources/google_search.py` |
| S43 | system-43-design-dna-extraction | `runtime/design_dna/extraction.py` + `runtime/design_dna/schema.py` |
| S44 | system-44-visual-effects-rendering | `runtime/design_dna/generation.py` |
