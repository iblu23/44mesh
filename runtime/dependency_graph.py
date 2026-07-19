"""
runtime/dependency_graph.py
Dependency graph and service boundary definitions.

This module defines the explicit dependency relationships between all
31 systems, enforces cluster boundaries, and prevents circular dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Cluster, SystemId


# =============================================================================
# Dependency Graph
# =============================================================================

@dataclass(frozen=True)
class DependencyEdge:
    """A directed dependency edge from source to target."""

    source: SystemId
    target: SystemId
    dependency_type: str  # "required", "optional", "event"
    description: str


class SystemDependencyGraph:
    """Canonical dependency graph for the 31-System Mesh.

    Enforces the architectural rule: dependencies flow outward from
    Cognitive/Infrastructure toward Growth/Polish, with Orchestrator at the root.
    """

    # Canonical dependency definitions
    # Format: (source, target, type, description)
    _DEPENDENCIES: Tuple[DependencyEdge, ...] = (
        # Cognitive Cluster internal dependencies
        DependencyEdge(
            SystemId.DYNAMIC_SKILL_REGISTRY,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Skill registry requires secure tool execution",
        ),
        DependencyEdge(
            SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Sub-agent orchestration uses secure tool wrapping",
        ),
        DependencyEdge(
            SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
            SystemId.DYNAMIC_SKILL_REGISTRY,
            "required",
            "Sub-agent orchestration depends on skill routing",
        ),
        DependencyEdge(
            SystemId.STRUCTURED_OPERATION_LOGGING,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Logging captures tool execution events",
        ),
        DependencyEdge(
            SystemId.STANDARDIZED_PROMPT_TEMPLATING,
            SystemId.DYNAMIC_SKILL_REGISTRY,
            "required",
            "Prompt templating uses skill context",
        ),
        DependencyEdge(
            SystemId.PERSISTENT_MEMORY_CONTEXT,
            SystemId.STRUCTURED_OPERATION_LOGGING,
            "required",
            "Memory context uses structured logging for provenance",
        ),
        DependencyEdge(
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Security enforcement wraps tool actions",
        ),
        DependencyEdge(
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            SystemId.STRUCTURED_OPERATION_LOGGING,
            "required",
            "Security compliance uses structured logging",
        ),

        # Infrastructure Cluster internal dependencies
        DependencyEdge(
            SystemId.VALIDATION_PIPELINE,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Validation pipeline uses secure tool execution",
        ),
        DependencyEdge(
            SystemId.VALIDATION_PIPELINE,
            SystemId.STRUCTURED_OPERATION_LOGGING,
            "required",
            "Validation results are logged structurally",
        ),
        DependencyEdge(
            SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
            SystemId.VALIDATION_PIPELINE,
            "required",
            "Performance metrics feed validation pipeline",
        ),
        DependencyEdge(
            SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
            SystemId.SEO_INTELLIGENCE_ENGINE,
            "optional",
            "Performance data enriches SEO signals",
        ),
        DependencyEdge(
            SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            "required",
            "Analytics respects security compliance boundaries",
        ),
        DependencyEdge(
            SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
            "required",
            "Analytics integrates performance metrics",
        ),
        DependencyEdge(
            SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM,
            SystemId.VALIDATION_PIPELINE,
            "required",
            "Deployment requires validation gates",
        ),
        DependencyEdge(
            SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM,
            SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
            "required",
            "Deployment uses performance metrics for canary analysis",
        ),
        DependencyEdge(
            SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM,
            SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            "required",
            "Deployment analytics feedback loop",
        ),

        # Growth Cluster dependencies (from Infrastructure)
        DependencyEdge(
            SystemId.SEO_INTELLIGENCE_ENGINE,
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            "required",
            "SEO engine respects security boundaries",
        ),
        DependencyEdge(
            SystemId.CONVERSION_RATE_OPTIMIZATION_SYSTEM,
            SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
            "required",
            "CRO builds on UX polish foundation",
        ),
        DependencyEdge(
            SystemId.CONTENT_QUALITY_EEAT_ENGINE,
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            "required",
            "Content quality enforces security compliance",
        ),
        DependencyEdge(
            SystemId.CONTENT_QUALITY_EEAT_ENGINE,
            SystemId.SEO_INTELLIGENCE_ENGINE,
            "required",
            "Content quality uses SEO signals",
        ),
        DependencyEdge(
            SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE,
            SystemId.SEO_INTELLIGENCE_ENGINE,
            "required",
            "Structured data uses SEO intent mapping",
        ),
        DependencyEdge(
            SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE,
            SystemId.CONTENT_QUALITY_EEAT_ENGINE,
            "required",
            "Structured data validates content quality",
        ),
        DependencyEdge(
            SystemId.INTERNAL_LINKING_GRAPH_OPTIMIZER,
            SystemId.SEO_INTELLIGENCE_ENGINE,
            "required",
            "Internal linking uses SEO topic mapping",
        ),
        DependencyEdge(
            SystemId.INTERNAL_LINKING_GRAPH_OPTIMIZER,
            SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE,
            "required",
            "Internal linking validates structured data entities",
        ),
        DependencyEdge(
            SystemId.REPUTATION_TRUST_SIGNAL_ENGINE,
            SystemId.CONTENT_QUALITY_EEAT_ENGINE,
            "required",
            "Reputation signals validate content authority",
        ),
        DependencyEdge(
            SystemId.REPUTATION_TRUST_SIGNAL_ENGINE,
            SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE,
            "required",
            "Reputation signals integrate structured data",
        ),

        # Polish Cluster dependencies (from Infrastructure/Growth)
        DependencyEdge(
            SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
            SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
            "required",
            "UX polish respects performance budgets",
        ),
        DependencyEdge(
            SystemId.VISUAL_BRAND_CONSISTENCY_ENGINE,
            SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
            "required",
            "Brand consistency builds on UX polish",
        ),
        DependencyEdge(
            SystemId.ACCESSIBILITY_ENFORCEMENT_ENGINE,
            SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
            "required",
            "Accessibility validates UX polish outputs",
        ),
        DependencyEdge(
            SystemId.ACCESSIBILITY_ENFORCEMENT_ENGINE,
            SystemId.VISUAL_BRAND_CONSISTENCY_ENGINE,
            "required",
            "Accessibility validates brand consistency",
        ),

        # Orchestrator dependencies (from all clusters)
        DependencyEdge(
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            SystemId.VALIDATION_PIPELINE,
            "required",
            "Orchestrator uses validation gates",
        ),
        DependencyEdge(
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
            "required",
            "Orchestrator finalizes UX polish",
        ),
        DependencyEdge(
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            SystemId.VISUAL_BRAND_CONSISTENCY_ENGINE,
            "required",
            "Orchestrator validates brand consistency",
        ),
        DependencyEdge(
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            SystemId.ACCESSIBILITY_ENFORCEMENT_ENGINE,
            "required",
            "Orchestrator enforces accessibility compliance",
        ),
        DependencyEdge(
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            SystemId.REPUTATION_TRUST_SIGNAL_ENGINE,
            "required",
            "Orchestrator validates trust signals",
        ),

        # Wave 1-4 Extension System dependencies
        # System 22 (Runtime Kernel) — delegates to System 1 substrate
        DependencyEdge(
            SystemId.RUNTIME_KERNEL,
            SystemId.SECURE_TOOL_ACTION_WRAPPING,
            "required",
            "Kernel delegates sandbox execution to System 1",
        ),
        DependencyEdge(
            SystemId.RUNTIME_KERNEL,
            SystemId.STRUCTURED_OPERATION_LOGGING,
            "required",
            "Kernel audit trail uses structured logging",
        ),
        DependencyEdge(
            SystemId.RUNTIME_KERNEL,
            SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
            "required",
            "Kernel enforces security policies on all executions",
        ),

        # System 23 (Event Intelligence Mesh) — event backbone
        DependencyEdge(
            SystemId.EVENT_INTELLIGENCE_MESH,
            SystemId.STRUCTURED_OPERATION_LOGGING,
            "required",
            "Event mesh logs all event operations",
        ),

        # System 24 (Knowledge Graph Intelligence) — depends on memory store
        DependencyEdge(
            SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE,
            SystemId.PERSISTENT_MEMORY_CONTEXT,
            "required",
            "Knowledge graph uses persistent memory graph store",
        ),
        DependencyEdge(
            SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE,
            SystemId.EVENT_INTELLIGENCE_MESH,
            "optional",
            "Graph subscribes to repo and memory events",
        ),

        # System 25 (Self-Evolution Engine) — learning signals
        DependencyEdge(
            SystemId.SELF_EVOLUTION_ENGINE,
            SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            "required",
            "Evolution engine consumes analytics signals",
        ),
        DependencyEdge(
            SystemId.SELF_EVOLUTION_ENGINE,
            SystemId.VALIDATION_PIPELINE,
            "required",
            "Evolution engine consumes validation outcomes",
        ),
        DependencyEdge(
            SystemId.SELF_EVOLUTION_ENGINE,
            SystemId.EVENT_INTELLIGENCE_MESH,
            "optional",
            "Evolution subscribes to agent and routing events",
        ),

        # System 26 (Model Intelligence Router) — task routing
        DependencyEdge(
            SystemId.MODEL_INTELLIGENCE_ROUTER,
            SystemId.DYNAMIC_SKILL_REGISTRY,
            "required",
            "Model router uses skill context for task classification",
        ),
        DependencyEdge(
            SystemId.MODEL_INTELLIGENCE_ROUTER,
            SystemId.SELF_EVOLUTION_ENGINE,
            "optional",
            "Model router receives routing weight updates from evolution",
        ),

        # System 27 (Repository Cognition Engine) — repo intelligence
        DependencyEdge(
            SystemId.REPOSITORY_COGNITION_ENGINE,
            SystemId.RUNTIME_KERNEL,
            "required",
            "Repo cognition subscribes to kernel execution events",
        ),
        DependencyEdge(
            SystemId.REPOSITORY_COGNITION_ENGINE,
            SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE,
            "required",
            "Repo cognition exports entities to knowledge graph",
        ),

        # System 28 (Durable Workflow Engine) — top-level harness
        DependencyEdge(
            SystemId.DURABLE_WORKFLOW_ENGINE,
            SystemId.FINAL_POLISH_ORCHESTRATOR,
            "required",
            "Workflow engine wraps orchestrator for goal intake",
        ),
        DependencyEdge(
            SystemId.DURABLE_WORKFLOW_ENGINE,
            SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
            "required",
            "Workflow steps dispatch via sub-agent orchestration",
        ),
        DependencyEdge(
            SystemId.DURABLE_WORKFLOW_ENGINE,
            SystemId.RUNTIME_KERNEL,
            "required",
            "Workflow executes all steps through kernel",
        ),
        DependencyEdge(
            SystemId.DURABLE_WORKFLOW_ENGINE,
            SystemId.EVENT_INTELLIGENCE_MESH,
            "required",
            "Workflow checkpoints persist to event store",
        ),
        DependencyEdge(
            SystemId.DURABLE_WORKFLOW_ENGINE,
            SystemId.MODEL_INTELLIGENCE_ROUTER,
            "optional",
            "Workflow uses model router for step model selection",
        ),
    )

    def __init__(self) -> None:
        self._edges = list(self._DEPENDENCIES)
        self._adjacency: Dict[SystemId, Set[SystemId]] = {}
        self._reverse_adjacency: Dict[SystemId, Set[SystemId]] = {}
        self._build_graph()

    def _build_graph(self) -> None:
        """Build adjacency lists from edge definitions."""
        for edge in self._edges:
            if edge.source not in self._adjacency:
                self._adjacency[edge.source] = set()
            if edge.target not in self._reverse_adjacency:
                self._reverse_adjacency[edge.target] = set()

            self._adjacency[edge.source].add(edge.target)
            self._reverse_adjacency[edge.target].add(edge.source)

    def get_dependencies(self, system: SystemId) -> Set[SystemId]:
        """Get all direct dependencies of a system."""
        return self._adjacency.get(system, set())

    def get_dependents(self, system: SystemId) -> Set[SystemId]:
        """Get all systems that depend on this system."""
        return self._reverse_adjacency.get(system, set())

    def get_all_dependencies(
        self, system: SystemId, visited: Optional[Set[SystemId]] = None
    ) -> Set[SystemId]:
        """Get all transitive dependencies of a system (recursive)."""
        if visited is None:
            visited = set()

        if system in visited:
            return set()

        visited.add(system)
        direct = self.get_dependencies(system)
        all_deps = set(direct)

        for dep in direct:
            all_deps.update(self.get_all_dependencies(dep, visited))

        return all_deps

    def detect_circular(self) -> List[List[SystemId]]:
        """Detect circular dependencies using DFS."""
        cycles: List[List[SystemId]] = []
        visited: Set[SystemId] = set()
        rec_stack: Set[SystemId] = set()
        path: List[SystemId] = []

        def dfs(node: SystemId) -> bool:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in self.get_dependencies(node):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])
                    return True

            path.pop()
            rec_stack.remove(node)
            return False

        for system in SystemId:
            if system not in visited:
                dfs(system)

        return cycles

    def validate_cluster_boundaries(self) -> List[str]:
        """Validate that dependencies respect cluster boundaries.

        Rules:
        1. Cognitive can depend on Cognitive
        2. Infrastructure can depend on Cognitive and Infrastructure
        3. Growth can depend on Infrastructure (not Cognitive directly)
        4. Polish can depend on Growth and Infrastructure (not Cognitive directly)
        5. Orchestrator can depend on all clusters
        """
        violations: List[str] = []

        for edge in self._edges:
            source_cluster = edge.source.cluster
            target_cluster = edge.target.cluster

            # Check forbidden cross-cluster dependencies
            if source_cluster == Cluster.GROWTH and target_cluster == Cluster.COGNITIVE:
                violations.append(
                    f"Violation: {edge.source.name} (Growth) -> {edge.target.name} (Cognitive). "
                    "Growth should not depend directly on Cognitive."
                )

            if source_cluster == Cluster.POLISH and target_cluster in (
                Cluster.COGNITIVE,
                Cluster.GROWTH,
            ):
                if target_cluster == Cluster.COGNITIVE:
                    violations.append(
                        f"Violation: {edge.source.name} (Polish) -> {edge.target.name} (Cognitive). "
                        "Polish should not depend directly on Cognitive."
                    )
                elif target_cluster == Cluster.GROWTH:
                    violations.append(
                        f"Violation: {edge.source.name} (Polish) -> {edge.target.name} (Growth). "
                        "Polish should not depend directly on Growth."
                    )

        return violations

    def get_dependency_chain(self, from_system: SystemId, to_system: SystemId) -> List[SystemId]:
        """Find a dependency chain from one system to another using BFS."""
        if from_system == to_system:
            return [from_system]

        queue: List[List[SystemId]] = [[from_system]]
        visited: Set[SystemId] = {from_system}

        while queue:
            path = queue.pop(0)
            current = path[-1]

            for neighbor in self.get_dependencies(current):
                if neighbor == to_system:
                    return path + [neighbor]

                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])

        return []  # No path found

    def get_edges_for_cluster(self, cluster: Cluster) -> List[DependencyEdge]:
        """Get all dependency edges where source is in the specified cluster."""
        return [e for e in self._edges if e.source.cluster == cluster]

    def to_mermaid(self) -> str:
        """Generate Mermaid diagram syntax for the dependency graph."""
        lines = ["graph TD"]

        cluster_colors = {
            Cluster.COGNITIVE: "#3b82f6",  # Blue
            Cluster.INFRASTRUCTURE: "#6366f1",  # Indigo
            Cluster.GROWTH: "#10b981",  # Emerald
            Cluster.POLISH: "#f59e0b",  # Amber
            Cluster.ORCHESTRATOR: "#ec4899",  # Pink
        }

        # Add node definitions with colors
        for system in SystemId:
            color = cluster_colors.get(system.cluster, "#6b7280")
            short_name = system.name.replace("_", " ").title()
            lines.append(f'    S{system.value}["{short_name}"]')
            lines.append(f"    style S{system.value} fill:{color},stroke:#1f2937,stroke-width:2px")

        # Add edges
        for edge in self._edges:
            line_style = "-.->" if edge.dependency_type == "optional" else "-->"
            lines.append(f'    S{edge.source.value} {line_style}|{edge.dependency_type}| S{edge.target.value}')

        return "\n".join(lines)


# =============================================================================
# Service Boundaries
# =============================================================================

@dataclass(frozen=True)
class ServiceBoundary:
    """Defines the boundaries and ownership of a service."""

    service_name: str
    system_id: SystemId
    cluster: Cluster
    owner: str  # Team or individual responsible
    public_apis: List[str] = field(default_factory=list)
    private_apis: List[str] = field(default_factory=list)
    consumed_events: List[str] = field(default_factory=list)
    produced_events: List[str] = field(default_factory=list)
    data_owned: List[str] = field(default_factory=list)
    sla_ms: int = 1000  # Response time SLA in milliseconds


# Canonical service boundary definitions
SERVICE_BOUNDARIES: Dict[SystemId, ServiceBoundary] = {
    SystemId.SECURE_TOOL_ACTION_WRAPPING: ServiceBoundary(
        service_name="SecureToolService",
        system_id=SystemId.SECURE_TOOL_ACTION_WRAPPING,
        cluster=Cluster.COGNITIVE,
        owner="Platform Security Team",
        public_apis=["safe_file_edit", "safe_apply_patch", "safe_terminal"],
        data_owned=["tool_audit_log", "command_execution_log"],
        sla_ms=500,
    ),
    SystemId.DYNAMIC_SKILL_REGISTRY: ServiceBoundary(
        service_name="SkillRegistryService",
        system_id=SystemId.DYNAMIC_SKILL_REGISTRY,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["select_skills", "get_skill_by_id", "search_skills"],
        data_owned=["skill_registry", "skill_embeddings"],
        sla_ms=100,
    ),
    SystemId.SUB_AGENT_ORCHESTRATION_ENGINE: ServiceBoundary(
        service_name="SubAgentOrchestrator",
        system_id=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
        cluster=Cluster.COGNITIVE,
        owner="Agent Platform Team",
        public_apis=["submit_task", "get_task_result", "cancel_task"],
        consumed_events=["task_completed", "task_failed"],
        produced_events=["task_assigned", "task_started"],
        data_owned=["task_queue", "agent_assignments"],
        sla_ms=200,
    ),
    SystemId.STRUCTURED_OPERATION_LOGGING: ServiceBoundary(
        service_name="LoggingService",
        system_id=SystemId.STRUCTURED_OPERATION_LOGGING,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["log_event", "query_logs", "export_logs"],
        data_owned=["operation_logs", "audit_trail"],
        sla_ms=50,
    ),
    SystemId.VALIDATION_PIPELINE: ServiceBoundary(
        service_name="ValidationService",
        system_id=SystemId.VALIDATION_PIPELINE,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Quality Assurance Team",
        public_apis=["validate_gate", "run_validation_suite"],
        data_owned=["validation_results", "gate_status"],
        sla_ms=500,
    ),
    SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER: ServiceBoundary(
        service_name="PerformanceService",
        system_id=SystemId.CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Performance Engineering Team",
        public_apis=["measure_cwv", "optimize_assets", "generate_critical_css"],
        data_owned=["performance_metrics", "cwv_scores"],
        sla_ms=2000,
    ),
    SystemId.SEO_INTELLIGENCE_ENGINE: ServiceBoundary(
        service_name="SeoService",
        system_id=SystemId.SEO_INTELLIGENCE_ENGINE,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["analyze_seo", "optimize_content", "check_indexation"],
        data_owned=["seo_scores", "keyword_mappings"],
        sla_ms=1000,
    ),
    SystemId.VISUAL_BRAND_CONSISTENCY_ENGINE: ServiceBoundary(
        service_name="BrandService",
        system_id=SystemId.VISUAL_BRAND_CONSISTENCY_ENGINE,
        cluster=Cluster.POLISH,
        owner="Design System Team",
        public_apis=["verify_brand_consistency", "check_spacing_scale"],
        data_owned=["design_tokens", "brand_violations"],
        sla_ms=500,
    ),
    SystemId.ACCESSIBILITY_ENFORCEMENT_ENGINE: ServiceBoundary(
        service_name="AccessibilityService",
        system_id=SystemId.ACCESSIBILITY_ENFORCEMENT_ENGINE,
        cluster=Cluster.POLISH,
        owner="Accessibility Team",
        public_apis=["audit_accessibility", "check_contrast", "validate_aria"],
        data_owned=["accessibility_reports", "contrast_violations"],
        sla_ms=1000,
    ),
    SystemId.FINAL_POLISH_ORCHESTRATOR: ServiceBoundary(
        service_name="FinalPolishOrchestrator",
        system_id=SystemId.FINAL_POLISH_ORCHESTRATOR,
        cluster=Cluster.ORCHESTRATOR,
        owner="Platform Architecture Team",
        public_apis=["validate_completion", "run_final_checks"],
        consumed_events=["validation_completed", "polish_completed"],
        produced_events=["orchestration_completed", "completion_failed"],
        data_owned=["completion_diagnostics", "orchestration_state"],
        sla_ms=5000,
    ),
    # -------------------------------------------------------------------------
    # Cognitive Cluster — Systems 6, 7
    # -------------------------------------------------------------------------
    SystemId.STANDARDIZED_PROMPT_TEMPLATING: ServiceBoundary(
        service_name="PromptTemplatingService",
        system_id=SystemId.STANDARDIZED_PROMPT_TEMPLATING,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["render_prompt", "validate_template", "get_template"],
        private_apis=["compile_cot_template", "compile_react_template"],
        data_owned=["prompt_templates", "template_registry"],
        sla_ms=100,
    ),
    SystemId.PERSISTENT_MEMORY_CONTEXT: ServiceBoundary(
        service_name="MemoryContextService",
        system_id=SystemId.PERSISTENT_MEMORY_CONTEXT,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["store_memory", "retrieve_memory", "search_memory", "summarise_context"],
        private_apis=["evict_ring_buffer", "hash_chain_entry"],
        consumed_events=["task_completed", "task_failed"],
        produced_events=["memory_stored", "context_updated"],
        data_owned=["task_history", "episodic_memory", "semantic_index"],
        sla_ms=200,
    ),
    # -------------------------------------------------------------------------
    # Infrastructure Cluster — Systems 8, 18, 19
    # -------------------------------------------------------------------------
    SystemId.SECURITY_COMPLIANCE_ENFORCEMENT: ServiceBoundary(
        service_name="SecurityComplianceService",
        system_id=SystemId.SECURITY_COMPLIANCE_ENFORCEMENT,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Security Team",
        public_apis=["scrub_pii", "scrub_secrets", "check_command", "validate_compliance"],
        private_apis=["check_network_restriction", "check_secret_exfiltration"],
        produced_events=["security_violation_detected", "compliance_blocked"],
        data_owned=["compliance_audit_log", "blocked_command_log"],
        sla_ms=50,
    ),
    SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER: ServiceBoundary(
        service_name="AnalyticsIntelService",
        system_id=SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["analyse", "process_heatmap", "analyse_sessions", "synthesise_insights"],
        private_apis=["aggregate_feedback"],
        consumed_events=["page_view", "click_event", "session_started", "session_ended"],
        produced_events=["insights_ready", "friction_detected"],
        data_owned=["heatmap_data", "session_replays", "feedback_themes", "insight_log"],
        sla_ms=2000,
    ),
    SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM: ServiceBoundary(
        service_name="CostGovernanceService",
        system_id=SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["audit", "track_usage", "check_budgets", "suggest_optimizations"],
        private_apis=["forecast_usage"],
        produced_events=["budget_exceeded", "cost_alert_raised"],
        data_owned=["resource_usage_log", "budget_thresholds", "cost_optimizations"],
        sla_ms=1000,
    ),
    # -------------------------------------------------------------------------
    # Growth Cluster — Systems 12, 13, 14, 15, 20
    # -------------------------------------------------------------------------
    SystemId.CONVERSION_RATE_OPTIMIZATION_SYSTEM: ServiceBoundary(
        service_name="CROService",
        system_id=SystemId.CONVERSION_RATE_OPTIMIZATION_SYSTEM,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["run_cro_analysis", "create_experiment", "get_funnel_analysis"],
        private_apis=["score_cta_placement", "compute_experiment_significance"],
        consumed_events=["page_view", "conversion_event", "experiment_enrolled"],
        produced_events=["experiment_concluded", "cro_report_ready"],
        data_owned=["cro_experiments", "funnel_analytics", "variant_results"],
        sla_ms=1000,
    ),
    SystemId.CONTENT_QUALITY_EEAT_ENGINE: ServiceBoundary(
        service_name="ContentQualityService",
        system_id=SystemId.CONTENT_QUALITY_EEAT_ENGINE,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["score_content", "audit_eeat", "check_ymyl_compliance"],
        private_apis=["score_expertise", "score_authority", "score_trust"],
        data_owned=["content_scores", "eeat_audit_log", "ymyl_flags"],
        sla_ms=1500,
    ),
    SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE: ServiceBoundary(
        service_name="StructuredDataService",
        system_id=SystemId.STRUCTURED_DATA_RICH_SNIPPET_ENGINE,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["generate_jsonld", "validate_schema", "inject_structured_data"],
        private_apis=["generate_medical_procedure_schema", "generate_faq_schema", "generate_local_business_schema"],
        produced_events=["structured_data_injected"],
        data_owned=["schema_registry", "structured_data_audit"],
        sla_ms=500,
    ),
    SystemId.INTERNAL_LINKING_GRAPH_OPTIMIZER: ServiceBoundary(
        service_name="InternalLinkingService",
        system_id=SystemId.INTERNAL_LINKING_GRAPH_OPTIMIZER,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["optimise_links", "detect_orphans", "compute_pagerank", "detect_cannibalization"],
        private_apis=["build_link_graph", "route_authority_corridor"],
        data_owned=["link_graph", "pagerank_scores", "orphan_pages", "anchor_diversity_log"],
        sla_ms=3000,
    ),
    SystemId.REPUTATION_TRUST_SIGNAL_ENGINE: ServiceBoundary(
        service_name="TrustSignalService",
        system_id=SystemId.REPUTATION_TRUST_SIGNAL_ENGINE,
        cluster=Cluster.GROWTH,
        owner="Growth Team",
        public_apis=["generate_trust_signals", "aggregate_reviews", "get_credential_badges"],
        private_apis=["score_social_proof", "validate_review_schema"],
        consumed_events=["review_submitted", "credential_verified"],
        produced_events=["trust_signal_updated"],
        data_owned=["trust_signals", "review_aggregate", "credential_registry"],
        sla_ms=500,
    ),
    # -------------------------------------------------------------------------
    # Polish Cluster — System 11
    # -------------------------------------------------------------------------
    SystemId.UX_POLISH_MICROINTERACTION_ENGINE: ServiceBoundary(
        service_name="UXPolishService",
        system_id=SystemId.UX_POLISH_MICROINTERACTION_ENGINE,
        cluster=Cluster.POLISH,
        owner="Design System Team",
        public_apis=["audit_microinteractions", "check_cta_rhythm", "validate_transitions"],
        private_apis=["score_hover_polish", "score_focus_ring", "score_loading_state"],
        data_owned=["ux_audit_log", "microinteraction_violations"],
        sla_ms=800,
    ),
    # -------------------------------------------------------------------------
    # Wave 1-4 Extension Systems (22-28)
    # -------------------------------------------------------------------------
    SystemId.RUNTIME_KERNEL: ServiceBoundary(
        service_name="RuntimeKernelService",
        system_id=SystemId.RUNTIME_KERNEL,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["execute", "cancel", "get_state", "get_metrics"],
        consumed_events=["kernel.execution.*"],
        produced_events=["kernel.execution.started", "kernel.execution.completed", "kernel.execution.failed", "kernel.quota.violated"],
        data_owned=["execution_lifecycle", "kernel_audit_trail", "kernel_telemetry"],
        sla_ms=500,
    ),
    SystemId.EVENT_INTELLIGENCE_MESH: ServiceBoundary(
        service_name="EventMeshService",
        system_id=SystemId.EVENT_INTELLIGENCE_MESH,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["publish", "subscribe", "replay", "get_health"],
        consumed_events=[],
        produced_events=["mesh.replay.completed", "mesh.dlq.event_added"],
        data_owned=["event_store", "subscription_registry", "dead_letter_queue"],
        sla_ms=50,
    ),
    SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE: ServiceBoundary(
        service_name="KnowledgeGraphService",
        system_id=SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["add_entity", "add_relation", "query", "get_subgraph", "find_path"],
        consumed_events=["repo.symbol.indexed", "memory.record.stored"],
        produced_events=["graph.entity.committed", "graph.entity.proposed", "graph.contradiction.detected"],
        data_owned=["graph_entities", "graph_relations", "graph_schema"],
        sla_ms=200,
    ),
    SystemId.SELF_EVOLUTION_ENGINE: ServiceBoundary(
        service_name="SelfEvolutionService",
        system_id=SystemId.SELF_EVOLUTION_ENGINE,
        cluster=Cluster.INFRASTRUCTURE,
        owner="Platform Infrastructure Team",
        public_apis=["get_agent_ranking", "get_recommendations", "apply_action", "get_learning_signals"],
        consumed_events=["analytics.*", "agent.completed", "agent.failed", "validation.gate.*"],
        produced_events=["evolution.action.proposed", "evolution.action.applied", "evolution.signal.received"],
        data_owned=["learning_signals", "agent_profiles", "evolution_actions", "optimization_state"],
        sla_ms=5000,
    ),
    SystemId.MODEL_INTELLIGENCE_ROUTER: ServiceBoundary(
        service_name="ModelRouterService",
        system_id=SystemId.MODEL_INTELLIGENCE_ROUTER,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["route", "register_model", "get_capability", "run_benchmark"],
        consumed_events=["agent.assigned", "kernel.execution.*", "evolution.routing.weights.*"],
        produced_events=["router.decision.made", "router.decision.corrected"],
        data_owned=["model_capability_profiles", "routing_decisions", "benchmark_results"],
        sla_ms=100,
    ),
    SystemId.REPOSITORY_COGNITION_ENGINE: ServiceBoundary(
        service_name="RepoCognitionService",
        system_id=SystemId.REPOSITORY_COGNITION_ENGINE,
        cluster=Cluster.COGNITIVE,
        owner="AI Platform Team",
        public_apis=["analyze_repository", "get_snapshot", "compute_impact", "get_symbol"],
        consumed_events=["kernel.execution.completed"],
        produced_events=["repo.symbol.indexed", "repo.snapshot.created", "repo.dependency.mapped"],
        data_owned=["cognitive_snapshots", "symbol_registry", "cognitive_dependency_graph"],
        sla_ms=3000,
    ),
    SystemId.DURABLE_WORKFLOW_ENGINE: ServiceBoundary(
        service_name="DurableWorkflowService",
        system_id=SystemId.DURABLE_WORKFLOW_ENGINE,
        cluster=Cluster.ORCHESTRATOR,
        owner="Platform Architecture Team",
        public_apis=["create_workflow", "start_workflow", "get_state", "approve_gate", "cancel_workflow"],
        consumed_events=["workflow.approval.granted", "workflow.*"],
        produced_events=["workflow.created", "workflow.step.completed", "workflow.checkpoint.created", "workflow.completed", "workflow.failed"],
        data_owned=["workflow_definitions", "workflow_instances", "workflow_checkpoints"],
        sla_ms=10000,
    ),
}


def get_service_boundary(system_id: SystemId) -> Optional[ServiceBoundary]:
    """Get the service boundary definition for a system."""
    return SERVICE_BOUNDARIES.get(system_id)


def get_services_by_cluster(cluster: Cluster) -> List[ServiceBoundary]:
    """Get all service boundaries for a cluster."""
    return [b for b in SERVICE_BOUNDARIES.values() if b.cluster == cluster]
