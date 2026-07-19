# ALIEN.py Subsystem File Map

**Source File:** `/home/iblu/ALIEN/ALIEN.py`  
**Total Lines:** 5,388  
**Generated:** April 21, 2026

---

## Subsystem Index

| # | Subsystem | Line Range | Description |
|---|-----------|------------|-------------|
| 1 | [Secure Tool Action Wrapping](#1-secure-tool-action-wrapping) | 1806-2038 | Safe file edit, terminal, and delegate operations |
| 2 | [Dynamic Skill Registry](#2-dynamic-skill-registry) | 2041-2252 | Skills JSON routing with semantic intent matching |
| 3 | [Sub-Agent Orchestration Engine](#3-sub-agent-orchestration-engine) | 2255-2582 | Parallel execution with retry and conflict resolution |
| 4 | [Structured Operation Logging](#4-structured-operation-logging) | 1341-1605 | Dual human/JSON output logging |
| 5 | [Validation Pipeline](#5-validation-pipeline) | 2585-2734 | typecheck, lint, test, build validation |
| 6 | [Standardized Prompt Templating](#6-standardized-prompt-templating) | 2786-2915 | CoT/ReACT formatted prompts |
| 7 | [Persistent Memory & Context](#7-persistent-memory--context) | 2918-3182 | TaskHistory and context retrieval |
| 8 | [Security & Compliance](#8-security--compliance) | 3185-3443 | PII scrubbing, secrets guard, command restrictions |
| 9 | [SEO Intelligence Engine](#9-seo-intelligence-engine) | 529-617 / 3743-3801 | Keyword clustering, content optimization, Schema.org |
| 10 | [Core Web Vitals & Performance](#10-core-web-vitals--performance) | 618-679 / 3804-3868 | LCP/CLS/INP/TTFB optimization |
| 11 | [UX Polish & Microinteraction](#11-ux-polish--microinteraction) | 682-742 / 3870-3888 | Premium interaction refinement |
| 12 | [Conversion Rate Optimization](#12-conversion-rate-optimization) | 745-802 / 3890-3908 | Consultation pathway optimization |
| 13 | [Content Quality & E-E-A-T](#13-content-quality--e-e-a-t) | 805-859 / 3910-3928 | Medical authority and trust signals |
| 14 | [Structured Data & Rich Snippet](#14-structured-data--rich-snippet) | 862-918 / 3930-3956 | JSON-LD, OpenGraph, Schema.org markup |
| 15 | [Internal Linking Graph](#15-internal-linking-graph) | 921-979 / 3958-3984 | Link equity flow, orphan detection |
| 16 | [Visual & Brand Consistency](#16-visual--brand-consistency) | 982-1050 / 3986-4015 | Token audit, WCAG AAA compliance |
| 17 | [Accessibility Enforcement](#17-accessibility-enforcement) | 1053-1113 / 4017-4035 | WCAG AAA validation |
| 18 | [Analytics & Feedback Intelligence](#18-analytics--feedback-intelligence) | 1116-1174 / 4037-4056 | Heatmaps, scroll tracking, drop-off detection |
| 19 | [Deployment & Release Intelligence](#19-deployment--release-intelligence) | 1177-1232 / 4058-4076 | Canary release, rollback, feature flags |
| 20 | [Reputation & Trust Signals](#20-reputation--trust-signals) | 1235-1281 / 4078-4096 | Testimonials, badges, social proof |
| 21 | [Final Polish Orchestrator](#21-final-polish-orchestrator) | 1284-1339 / 4098-4133 | Phase-6 meta-layer coordination |

---

## Detailed Code Placement

### 1. Secure Tool Action Wrapping
**Lines:** 1806-2038

| Component | Lines | Description |
|-----------|-------|-------------|
| `SafeToolError` | 1810-1811 | Exception class alias |
| `_resolve_sandbox()` | 1814-1819 | Path traversal prevention |
| `safe_file_edit()` | 1822-1867 | File editing with backup, validation |
| `safe_terminal()` | 1870-1973 | Command execution with allowlist |
| `WorkItem` | 1978-1986 | Dataclass for sub-agent work units |
| `safe_delegate()` | 1988-2037 | Sub-agent delegation with guards |

---

### 2. Dynamic Skill Registry
**Lines:** 2041-2252

| Component | Lines | Description |
|-----------|-------|-------------|
| `SkillEntry` | 2044-2053 | Dataclass for skill metadata |
| `SkillRegistry` | 2055-2252 | Main registry class |
| - `_entries()` | 2065-2080 | Parse skills from JSON |
| - `_cosine_similarity()` | 2082-2091 | Embedding comparison |
| - `_keyword_score()` | 2093-2097 | Keyword matching |
| - `select_skills()` | 2149-2239 | Semantic intent routing |
| - `risk_map()` | 2249-2251 | Skill-to-risk mapping |

---

### 3. Sub-Agent Orchestration Engine
**Lines:** 2255-2582

| Component | Lines | Description |
|-----------|-------|-------------|
| `SubAgentEntry` | 2258-2287 | Agent registration entry |
| `SubAgentRegistry` | 2289-2319 | Agent registry management |
| `assign_sub_agents()` | 2321-2366 | Match skills to agents |
| `SubAgentResult` | 2369-2377 | Result dataclass |
| `_run_subagent_task()` | 2379-2441 | Task execution with retry |
| `Orchestrator` | 2444-2582 | Parallel execution controller |
| - `parallelize()` | 2466-2568 | ThreadPoolExecutor dispatch |
| - `get_progress()` | 2570-2572 | Progress tracking |
| - `health()` | 2574-2581 | Health check |

---

### 4. Structured Operation Logging
**Lines:** 1341-1605

| Component | Lines | Description |
|-----------|-------|-------------|
| `ToolCallRecord` | 1346-1378 | Single tool invocation record |
| `SubAgentAssignmentRecord` | 1380-1401 | Sub-agent assignment tracking |
| `OperationLog` | 1403-1592 | Main logging class |
| - `record_tool_call()` | 1431-1458 | Tool execution logging |
| - `record_skills()` | 1460-1462 | Skill usage tracking |
| - `record_subagent()` | 1464-1466 | Assignment recording |
| - `finalize()` | 1482-1484 | Complete logging session |
| - `to_json()` | 1486-1521 | Machine-readable output |
| - `to_human_summary()` | 1523-1574 | Human-readable output |
| - `emit()` | 1576-1591 | Dual output dispatch |
| `_structured_logger` | 1594-1605 | JSON line logger setup |

---

### 5. Validation Pipeline
**Lines:** 2585-2734

| Component | Lines | Description |
|-----------|-------|-------------|
| `_VALIDATION_COMMANDS` | 2588-2593 | Default validation steps |
| `ValidationStepResult` | 2596-2606 | Per-step result dataclass |
| `ValidationResult` | 2608-2646 | Aggregate result dataclass |
| `validate_codebase()` | 2648-2734 | Main validation runner |
| - typecheck | 2668 | npm run typecheck |
| - lint | 2669 | npm run lint |
| - test | 2670 | npm test |
| - build | 2671 | npm run build |

---

### 6. Standardized Prompt Templating
**Lines:** 2786-2915

| Component | Lines | Description |
|-----------|-------|-------------|
| `PromptTemplate` | 2789-2887 | CoT/ReACT template builder |
| - `render()` | 2811-2875 | Generate full prompt |
| - `to_dict()` | 2877-2887 | Serialize configuration |
| `build_prompt_template()` | 2889-2914 | Factory function |

---

### 7. Persistent Memory & Context
**Lines:** 2918-3182

| Component | Lines | Description |
|-----------|-------|-------------|
| `_TASK_HISTORY_PATH` | 2921 | History file location |
| `TaskHistoryEntry` | 2925-2958 | Single task record |
| `TaskHistory` | 2960-3088 | History persistence class |
| - `_load()` | 2981-3007 | Load from disk |
| - `_save()` | 3008-3017 | Persist to disk |
| - `record()` | 3019-3051 | Add completed task |
| - `search()` | 3057-3078 | Keyword search |
| `task_history_retriever()` | 3090-3124 | Retrieve relevant context |
| `task_summary()` | 3127-3181 | Distill OperationLog to entry |

---

### 8. Security & Compliance
**Lines:** 3185-3443

| Component | Lines | Description |
|-----------|-------|-------------|
| `scrub_pii()` | 3216-3221 | PII redaction from text |
| `_PII_PATTERNS` | 3192-3209 | Email, phone, PESEL, etc. |
| `scrub_secrets()` | 3256-3261 | API key/token redaction |
| `_SECRET_PATTERNS` | 3226-3249 | AWS, GitHub, OpenAI keys |
| `check_secret_exfiltration()` | 3264-3272 | Detect secret leaks |
| `check_dangerous_command()` | 3339-3347 | Block rm -rf, sudo, etc. |
| `_DANGEROUS_COMMANDS` | 3277-3298 | Dangerous command patterns |
| `check_network_restriction()` | 3350-3367 | Limit network commands |
| `_NETWORK_COMMANDS` | 3306-3320 | Network command patterns |
| `_NETWORK_ALLOWLIST` | 3327-3336 | Permitted network commands |
| `ComplianceGuard` | 3370-3441 | Unified enforcement class |

---

### 9. SEO Intelligence Engine
**Lines:** 529-617 (Schema) / 3743-3801 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_SEO_ENGINE_DESCRIPTION` | 532-554 | Engine capabilities doc |
| `_SEO_OUTPUT_SCHEMA` | 556-609 | JSON schema example |
| `_SEO_SUB_AGENTS` | 611-617 | Sub-agent list |
| `_seo_engine_handler()` | 3743-3801 | Tool handler implementation |
| - KeywordStrategist | 3756 | keyword_clustering skill |
| - ContentOptimizer | 3757 | content_optimization skill |
| - TechnicalSEOAuditor | 3758 | technical_seo_audit skill |
| - BacklinkAnalyst | 3759 | backlink_analysis skill |

---

### 10. Core Web Vitals & Performance
**Lines:** 618-679 (Schema) / 3804-3868 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_CWV_ENGINE_DESCRIPTION` | 622-645 | Engine capabilities doc |
| `_CWV_OUTPUT_SCHEMA` | 647-672 | JSON schema example |
| `_CWV_SUB_AGENTS` | 674-679 | Sub-agent list |
| `_cwv_optimizer_handler()` | 3804-3868 | Tool handler implementation |
| - CriticalRenderPathAnalyzer | 3817 | critical_css skill |
| - AssetCompressor | 3818 | image_optimization skill |
| - LazyLoadController | 3819 | lazy_loading skill |
| - CacheStrategyManager | 3820 | cache_control skill |

---

### 11. UX Polish & Microinteraction
**Lines:** 682-742 (Schema) / 3870-3888 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_UX_POLISH_ENGINE_DESCRIPTION` | 685-699 | Engine capabilities doc |
| `_UX_POLISH_OUTPUT_SCHEMA` | 701-735 | JSON schema example |
| `_UX_POLISH_SUB_AGENTS` | 737-742 | Sub-agent list |
| `_ux_polish_engine_handler()` | 3870-3888 | Tool handler implementation |
| - MicrointeractionOptimizer | 3873 | microinteraction_refinement |
| - VisualRhythmAuditor | 3874 | visual_rhythm_audit |
| - CTAInteractionDesigner | 3875 | cta_clarity_optimization |
| - AccessibilityPolisher | 3876 | accessibility_polish |

---

### 12. Conversion Rate Optimization
**Lines:** 745-802 (Schema) / 3890-3908 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_CRO_ENGINE_DESCRIPTION` | 748-764 | Engine capabilities doc |
| `_CRO_OUTPUT_SCHEMA` | 766-795 | JSON schema example |
| `_CRO_SUB_AGENTS` | 797-802 | Sub-agent list |
| `_cro_system_handler()` | 3890-3908 | Tool handler implementation |
| - BehaviorAnalyst | 3893 | behavior_analysis skill |
| - LuxuryCopyStrategist | 3894 | conversion_copy_optimization |
| - PatientJourneyArchitect | 3895 | funnel_architecture skill |
| - ConversionExperimentDesigner | 3896 | experiment_design skill |

---

### 13. Content Quality & E-E-A-T
**Lines:** 805-859 (Schema) / 3910-3928 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_EEAT_ENGINE_DESCRIPTION` | 808-823 | Engine capabilities doc |
| `_EEAT_OUTPUT_SCHEMA` | 825-852 | JSON schema example |
| `_EEAT_SUB_AGENTS` | 854-859 | Sub-agent list |
| `_eeat_engine_handler()` | 3910-3928 | Tool handler implementation |
| - SurgeonAuthorityValidator | 3913 | author_credibility_audit |
| - PatientExperienceAuditor | 3914 | patient_experience_depth |
| - MedicalAuthorityMapper | 3915 | topical_authority_analysis |
| - TrustSignalContinuityChecker | 3916 | trust_signal_review |

---

### 14. Structured Data & Rich Snippet
**Lines:** 862-918 (Schema) / 3930-3956 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_STRUCTURED_DATA_ENGINE_DESCRIPTION` | 865-883 | Engine capabilities doc |
| `_STRUCTURED_DATA_OUTPUT_SCHEMA` | 885-910 | JSON schema example |
| `_STRUCTURED_DATA_SUB_AGENTS` | 913-918 | Sub-agent list |
| `_structured_data_engine_handler()` | 3930-3956 | Tool handler implementation |
| - StructuredDataGenerator | 3941 | json_ld_generation skill |
| - SchemaValidator | 3942 | schema_validation skill |
| - OpenGraphBuilder | 3943 | opengraph_generation skill |
| - EntityExtractor | 3944 | entity_extraction skill |

---

### 15. Internal Linking Graph
**Lines:** 921-979 (Schema) / 3958-3984 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_INTERNAL_LINKING_ENGINE_DESCRIPTION` | 924-941 | Engine capabilities doc |
| `_INTERNAL_LINKING_OUTPUT_SCHEMA` | 943-971 | JSON schema example |
| `_INTERNAL_LINKING_SUB_AGENTS` | 974-979 | Sub-agent list |
| `_internal_linking_handler()` | 3958-3984 | Tool handler implementation |
| - TopicClusterModeler | 3969 | topic_cluster_modeling |
| - LinkEquityCalculator | 3970 | link_equity_calculation |
| - AnchorTextGenerator | 3971 | anchor_text_generation |
| - OrphanPageDetector | 3972 | orphan_page_detection |

---

### 16. Visual & Brand Consistency
**Lines:** 982-1050 (Schema) / 3986-4015 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_BRAND_CONSISTENCY_ENGINE_DESCRIPTION` | 985-1008 | Engine capabilities doc |
| `_BRAND_CONSISTENCY_OUTPUT_SCHEMA` | 1010-1041 | JSON schema example |
| `_BRAND_CONSISTENCY_SUB_AGENTS` | 1043-1050 | Sub-agent list |
| `_brand_consistency_handler()` | 3986-4015 | Tool handler implementation |
| - ColourTokenAuditor | 3998 | colour_token_audit |
| - TypographyAuditor | 3999 | typography_hierarchy_audit |
| - SpacingGridAuditor | 4000 | spacing_grid_audit |
| - IconStyleAuditor | 4001 | icon_style_audit |
| - GradientComplianceAuditor | 4002 | gradient_token_audit |
| - AnimationComplianceAuditor | 4003 | animation_token_audit |

---

### 17. Accessibility Enforcement
**Lines:** 1053-1113 (Schema) / 4017-4035 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_ACCESSIBILITY_ENFORCEMENT_ENGINE_DESCRIPTION` | 1056-1072 | Engine capabilities doc |
| `_ACCESSIBILITY_ENFORCEMENT_OUTPUT_SCHEMA` | 1074-1106 | JSON schema example |
| `_ACCESSIBILITY_ENFORCEMENT_SUB_AGENTS` | 1108-1113 | Sub-agent list |
| `_accessibility_enforcement_handler()` | 4017-4035 | Tool handler implementation |
| - ContrastRatioAuditor | 4020 | contrast_ratio_validation |
| - KeyboardNavigationAuditor | 4021 | keyboard_navigation_audit |
| - ScreenReaderSemanticAnalyzer | 4022 | screen_reader_semantics |
| - AriaComplianceChecker | 4023 | aria_correctness_validation |

---

### 18. Analytics & Feedback Intelligence
**Lines:** 1116-1174 (Schema) / 4037-4056 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_ANALYTICS_FEEDBACK_INTELLIGENCE_DESCRIPTION` | 1119-1134 | Engine capabilities doc |
| `_ANALYTICS_FEEDBACK_OUTPUT_SCHEMA` | 1136-1165 | JSON schema example |
| `_ANALYTICS_FEEDBACK_SUB_AGENTS` | 1168-1174 | Sub-agent list |
| `_analytics_feedback_intelligence_handler()` | 4037-4056 | Tool handler implementation |
| - HeatmapAnalyst | 4040 | heatmap_analysis skill |
| - ScrollBehaviorTracker | 4041 | scroll_tracking_analysis |
| - SessionReplayAnalyst | 4042 | session_replay_analysis |
| - DropoffDetector | 4043 | dropoff_detection skill |
| - InsightGenerator | 4044 | insight_generation skill |

---

### 19. Deployment & Release Intelligence
**Lines:** 1177-1232 (Schema) / 4058-4076 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_DEPLOYMENT_RELEASE_INTELLIGENCE_DESCRIPTION` | 1180-1194 | Engine capabilities doc |
| `_DEPLOYMENT_RELEASE_OUTPUT_SCHEMA` | 1196-1225 | JSON schema example |
| `_DEPLOYMENT_RELEASE_SUB_AGENTS` | 1227-1232 | Sub-agent list |
| `_deployment_release_intelligence_handler()` | 4058-4076 | Tool handler implementation |
| - CanaryReleaseManager | 4061 | canary_release_management |
| - RollbackDirector | 4062 | rollback_automation |
| - FeatureFlagOrchestrator | 4063 | feature_flag_orchestration |
| - PerformanceRegressionSentinel | 4064 | performance_regression_alerting |

---

### 20. Reputation & Trust Signals
**Lines:** 1235-1281 (Schema) / 4078-4096 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_REPUTATION_TRUST_SIGNAL_ENGINE_DESCRIPTION` | 1238-1250 | Engine capabilities doc |
| `_REPUTATION_TRUST_SIGNAL_OUTPUT_SCHEMA` | 1252-1274 | JSON schema example |
| `_REPUTATION_TRUST_SIGNAL_SUB_AGENTS` | 1276-1281 | Sub-agent list |
| `_reputation_trust_signal_handler()` | 4078-4096 | Tool handler implementation |
| - TestimonialFormatter | 4081 | testimonial_formatting |
| - TrustBadgeStrategist | 4082 | trust_badge_placement |
| - SocialProofOptimizer | 4083 | social_proof_optimization |
| - ReviewSchemaManager | 4084 | review_schema_markup |

---

### 21. Final Polish Orchestrator
**Lines:** 1284-1339 (Schema) / 4098-4133 (Handler)

| Component | Lines | Description |
|-----------|-------|-------------|
| `_FINAL_POLISH_ORCHESTRATOR_DESCRIPTION` | 1287-1305 | Engine capabilities doc |
| `_FINAL_POLISH_OUTPUT_SCHEMA` | 1307-1334 | JSON schema example |
| `_FINAL_POLISH_SUB_AGENTS` | 1336-1339 | Sub-agent list |
| `_final_polish_orchestrator_handler()` | 4098-4133 | Tool handler implementation |
| - PremiumPolishConductor | 4101 | final_polish_orchestration |
| Coordinates engines | 4117-4125 | UX, SEO, CRO, Brand, Accessibility |

---

## Tool Registration in `make_alien_agent()`

All 31 subsystems are registered as LangChain Tools at lines **4270-4521**:

| Tool Name | Lines | Handler Function |
|-----------|-------|------------------|
| `SEOEngine` | 4341-4354 | `_seo_engine_handler()` |
| `CWVOptimizer` | 4355-4368 | `_cwv_optimizer_handler()` |
| `UXPolishEngine` | 4369-4380 | `_ux_polish_engine_handler()` |
| `CROSystem` | 4381-4393 | `_cro_system_handler()` |
| `EEATEngine` | 4394-4405 | `_eeat_engine_handler()` |
| `StructuredDataEngine` | 4406-4419 | `_structured_data_engine_handler()` |
| `InternalLinkingOptimizer` | 4420-4433 | `_internal_linking_handler()` |
| `BrandConsistencyEngine` | 4434-4449 | `_brand_consistency_handler()` |
| `AccessibilityEnforcementEngine` | 4450-4462 | `_accessibility_enforcement_handler()` |
| `AnalyticsFeedbackIntelligence` | 4463-4474 | `_analytics_feedback_intelligence_handler()` |
| `DeploymentReleaseIntelligence` | 4475-4486 | `_deployment_release_intelligence_handler()` |
| `ReputationTrustSignalEngine` | 4487-4498 | `_reputation_trust_signal_handler()` |
| `FinalPolishOrchestrator` | 4499-4509 | `_final_polish_orchestrator_handler()` |
| `MaxedOutPipeline` | 4510-4521 | `_maxed_out_pipeline_handler()` |

---

## Sub-Agent Registration in `_register_default_subagents()`

All sub-agents are registered at lines **4645-5262**. Key groupings:

| Agent Category | Lines | Count |
|---------------|-------|-------|
| Primary Agents | 4653-4669 | 1 (ALIEN) |
| Domain Skill Agents | 4690-4736 | 6 (Engineering, Design, Medical, Security, Performance, I18n) |
| SEO Engine Sub-agents | 4799-4834 | 4 |
| CWV Optimizer Sub-agents | 4836-4869 | 4 |
| UX Polish Sub-agents | 4871-4903 | 4 |
| CRO Sub-agents | 4905-4937 | 4 |
| E-E-A-T Sub-agents | 4939-4971 | 4 |
| Structured Data Sub-agents | 4973-5006 | 4 |
| Internal Linking Sub-agents | 5008-5040 | 4 |
| Brand Consistency Sub-agents | 5042-5090 | 6 |
| Accessibility Sub-agents | 5092-5128 | 4 |
| Analytics Sub-agents | 5130-5175 | 5 |
| Deployment Sub-agents | 5177-5213 | 4 |
| Reputation Sub-agents | 5215-5251 | 4 |
| Final Polish Sub-agents | 5253-5262 | 1 |

**Total Sub-Agents Registered:** 53

---

## Supporting Infrastructure

| Component | Lines | Purpose |
|-----------|-------|---------|
| Imports & LangChain Runtime | 48-119 | External dependencies |
| Logging with Correlation IDs | 121-159 | Structured logging setup |
| Constants & Configuration | 162-234 | File paths, allowlists, limits |
| `stable_text_embedding()` | 237-265 | Deterministic local embeddings |
| `CircuitBreaker` | 1706-1756 | Failure protection |
| `HotConfig` | 1759-1804 | Config hot-reloading |
| `HealthAggregator` | 3447-3468 | Subsystem health checks |
| `build_vector_store()` | 3474-3482 | Chroma vector store setup |
| `run_alien_task()` | 4568-4639 | Main task execution loop |
| `main()` | 5265-5384 | CLI entry point |

---

## Seven-Phase Pipeline Execution

The `_maxed_out_pipeline_handler()` (lines **4135-4268**) orchestrates all subsystems:

| Phase | Lines | Systems Invoked |
|-------|-------|-----------------|
| **ANALYZE** | 4140-4154 | EEATEngine, AccessibilityEnforcementEngine, AnalyticsFeedbackIntelligence |
| **PRUNE** | 4156-4170 | EEATEngine, InternalLinkingOptimizer, ReputationTrustSignalEngine |
| **UPGRADE** | 4172-4186 | DeploymentReleaseIntelligence, StructuredDataEngine, ReputationTrustSignalEngine |
| **OPTIMIZE** | 4188-4202 | CWVOptimizer, CROSystem, AnalyticsFeedbackIntelligence |
| **VALIDATE** | 4204-4221 | ValidateCodebase, AccessibilityEnforcementEngine, BrandConsistencyEngine |
| **POLISH** | 4223-4234 | FinalPolishOrchestrator |
| **GROWTH** | 4236-4260 | SEOEngine, CROSystem, AnalyticsFeedbackIntelligence, StructuredDataEngine, InternalLinkingOptimizer, ReputationTrustSignalEngine |

---

## External Imports

| Module | Line | Purpose |
|--------|------|---------|
| `cli.standalone` | 71 | CLI parser |
| `core.design_token_registry` | 72 | DESIGN.md token loading |
| `core.engine_outputs` | 73 | Output validation |
| `infrastructure.compliance` | 74 | Tiered compliance guard |
| `infrastructure.safe_tools` | 75 | Safe file edit primitives |
| `infrastructure.vector_index` | 76-79 | Vector store operations |

---

## File Architecture Summary

```
ALIEN.py
├── Header & Imports (1-119)
├── Logging Infrastructure (121-159)
├── Constants & Utilities (162-516)
├── Subsystem Schemas (529-1339)
│   ├── 9-21: Specialized Engine Descriptions & Schemas
├── Core Infrastructure (1341-2038)
│   ├── 4: Structured Operation Logging
│   ├── 1: Secure Tool Action Wrapping
├── Registry & Orchestration (2041-2582)
│   ├── 2: Dynamic Skill Registry
│   ├── 3: Sub-Agent Orchestration Engine
├── Validation (2585-2734)
│   └── 5: Validation Pipeline
├── Prompt System (2786-2915)
│   └── 6: Standardized Prompt Templating
├── Memory (2918-3182)
│   └── 7: Persistent Memory & Context
├── Security (3185-3443)
│   └── 8: Security & Compliance Enforcement
├── Agent Factory (3578-4562)
│   └── make_alien_agent() with 21 tool handlers
├── Task Runner (4568-4639)
│   └── run_alien_task()
├── Sub-Agent Registration (4645-5262)
│   └── _register_default_subagents()
└── CLI Entry Point (5265-5388)
    └── main()
```
