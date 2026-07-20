"""
runtime/workflow/nexus_pipeline.py
System 28 (Durable Workflow Engine) — NEXUS pipeline doctrine port.

NEXUS = Network of EXperts, Unified in Strategy. A 7-phase multi-agent
orchestration doctrine ported from agency-agents/strategy/ (by msitarzewski)
into the existing system-28 Durable Workflow Engine.

7 phases:
    DISCOVERY -> STRATEGY -> FOUNDATION -> BUILD -> HARDENING -> LAUNCH -> OPERATE

3 deployment modes:
    FULL   (12-24 weeks)  — all 7 phases, complete product lifecycle
    SPRINT (2-6 weeks)    — 5 phases (skip discovery), feature/MVP build
    MICRO  (1-5 days)     — 3 phases (discovery+build+hardening), targeted task

4 scenario runbooks:
    startup-mvp, enterprise-feature, marketing-campaign, incident-response

Python-only. No external deps. Uses dataclasses + typing + enum. The actual
playbook markdown is preserved verbatim under runtime/playbooks/nexus/ for
agent reference; this module is the machine-readable companion.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


# =============================================================================
# Enums
# =============================================================================

class NexusPhase(str, Enum):
    """The 7 NEXUS pipeline phases (0-indexed to match playbook numbering)."""

    DISCOVERY = "discovery"        # Phase 0 — Intelligence & Discovery
    STRATEGY = "strategy"          # Phase 1 — Strategy & Architecture
    FOUNDATION = "foundation"      # Phase 2 — Foundation & Scaffolding
    BUILD = "build"                # Phase 3 — Build & Iterate (Dev<->QA loops)
    HARDENING = "hardening"        # Phase 4 — Quality & Hardening (Reality Checker)
    LAUNCH = "launch"              # Phase 5 — Launch & Growth
    OPERATE = "operate"            # Phase 6 — Operate & Evolve (ongoing)


class NexusPipelineMode(str, Enum):
    """NEXUS deployment modes — sizes the team and selects which phases run."""

    FULL = "full"        # 12-24 weeks, all agents, all 7 phases
    SPRINT = "sprint"    # 2-6 weeks, 15-25 agents, 5 phases (skip discovery)
    MICRO = "micro"      # 1-5 days, 5-10 agents, 3 phases (discovery+build+hardening)


# Phase order (used for advancement logic)
_PHASE_ORDER: List[NexusPhase] = [
    NexusPhase.DISCOVERY,
    NexusPhase.STRATEGY,
    NexusPhase.FOUNDATION,
    NexusPhase.BUILD,
    NexusPhase.HARDENING,
    NexusPhase.LAUNCH,
    NexusPhase.OPERATE,
]

# Mode -> phases selected
_MODE_PHASES: Dict[NexusPipelineMode, List[NexusPhase]] = {
    NexusPipelineMode.FULL: list(_PHASE_ORDER),
    NexusPipelineMode.SPRINT: [
        NexusPhase.STRATEGY,
        NexusPhase.FOUNDATION,
        NexusPhase.BUILD,
        NexusPhase.HARDENING,
        NexusPhase.LAUNCH,
    ],
    NexusPipelineMode.MICRO: [
        NexusPhase.DISCOVERY,
        NexusPhase.BUILD,
        NexusPhase.HARDENING,
    ],
}


# =============================================================================
# Phase spec dataclass
# =============================================================================

@dataclass
class NexusPhaseSpec:
    """Specification for a single NEXUS phase (derived from the playbook .md)."""

    phase: NexusPhase
    name: str                                   # Human name e.g. "Intelligence & Discovery"
    description: str                            # Objective from playbook
    entry_criteria: List[str] = field(default_factory=list)
    exit_criteria: List[str] = field(default_factory=list)
    deliverables: List[str] = field(default_factory=list)
    agents: List[str] = field(default_factory=list)
    quality_gates: List[str] = field(default_factory=list)
    gate_keepers: List[str] = field(default_factory=list)
    duration: str = ""                          # e.g. "3-7 days", "Ongoing"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["phase"] = self.phase.value
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "NexusPhaseSpec":
        phase_val = d.get("phase", "discovery")
        phase = NexusPhase(phase_val) if isinstance(phase_val, str) else phase_val
        return cls(
            phase=phase,
            name=d.get("name", ""),
            description=d.get("description", ""),
            entry_criteria=list(d.get("entry_criteria", [])),
            exit_criteria=list(d.get("exit_criteria", [])),
            deliverables=list(d.get("deliverables", [])),
            agents=list(d.get("agents", [])),
            quality_gates=list(d.get("quality_gates", [])),
            gate_keepers=list(d.get("gate_keepers", [])),
            duration=d.get("duration", ""),
        )


# =============================================================================
# NEXUS_PHASES constant — 7 specs (one per phase, derived from playbooks)
# =============================================================================

NEXUS_PHASES: List[NexusPhaseSpec] = [
    NexusPhaseSpec(
        phase=NexusPhase.DISCOVERY,
        name="Intelligence & Discovery",
        description=(
            "Validate the opportunity before committing resources. No building "
            "until the problem, market, and regulatory landscape are understood."
        ),
        entry_criteria=[
            "Project brief or initial concept exists",
            "Stakeholder sponsor identified",
            "Budget for discovery phase approved",
        ],
        exit_criteria=[
            "Executive Summary with GO / NO-GO / PIVOT decision",
            "All 6 discovery reports delivered",
        ],
        deliverables=[
            "Market Analysis Report (TAM/SAM/SOM)",
            "Synthesized Feedback Report",
            "Research Findings Report (personas, journey maps)",
            "Data Audit Report",
            "Compliance Requirements Matrix",
            "Tech Stack Assessment",
            "Executive Summary (<=500 words, SCQA)",
        ],
        agents=[
            "Trend Researcher", "Feedback Synthesizer", "UX Researcher",
            "Analytics Reporter", "Legal Compliance Checker", "Tool Evaluator",
            "Executive Summary Generator",
        ],
        quality_gates=[
            "Market opportunity validated with TAM > minimum viable threshold",
            ">=3 validated user pain points with supporting data",
            "No blocking compliance issues identified",
            "Key metrics and data sources identified",
            "Technology stack feasible and assessed",
            "Executive summary delivered with GO/NO-GO recommendation",
        ],
        gate_keepers=["Executive Summary Generator"],
        duration="3-7 days",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.STRATEGY,
        name="Strategy & Architecture",
        description=(
            "Define what we're building, how it's structured, and what success "
            "looks like before writing a single line of code. Every "
            "architectural decision documented. Every feature prioritized."
        ),
        entry_criteria=[
            "Phase 0 Quality Gate passed (GO decision)",
            "Phase 0 Handoff Package received",
            "Stakeholder alignment on project scope",
        ],
        exit_criteria=[
            "Architecture Package approved (dual sign-off)",
        ],
        deliverables=[
            "Strategic Portfolio Plan",
            "Brand Identity System",
            "Financial Plan with ROI Projections",
            "CSS Design System + UX Architecture",
            "System Architecture Specification",
            "ML System Design (if applicable)",
            "Comprehensive Task List",
            "Prioritized Sprint Plan",
        ],
        agents=[
            "Studio Producer", "Brand Guardian", "Finance Tracker",
            "UX Architect", "Backend Architect", "AI Engineer",
            "Senior Project Manager", "Sprint Prioritizer",
        ],
        quality_gates=[
            "Architecture covers 100% of spec requirements",
            "Brand system complete (logo, colors, typography, voice)",
            "All technical components have implementation path",
            "Budget approved and within constraints",
            "Sprint plan is velocity-based and realistic",
            "Security architecture defined",
            "Compliance requirements integrated into architecture",
        ],
        gate_keepers=["Studio Producer", "Reality Checker"],
        duration="5-10 days",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.FOUNDATION,
        name="Foundation & Scaffolding",
        description=(
            "Build the technical and operational foundation that all subsequent "
            "work depends on. Get the skeleton standing before adding muscle."
        ),
        entry_criteria=[
            "Phase 1 Quality Gate passed (Architecture Package approved)",
            "Phase 1 Handoff Package received",
            "All architecture documents finalized",
        ],
        exit_criteria=[
            "Working skeleton application running",
            "CI/CD pipeline operational",
            "Evidence Collector has verified all foundation elements",
        ],
        deliverables=[
            "CI/CD Pipeline with security scanning",
            "Infrastructure as Code (Terraform/CDK)",
            "Cloud Resources + Monitoring Stack",
            "Operations Playbook (git workflow, templates)",
            "Project Scaffolding + Component Library",
            "Application Shell (routing, layouts, error boundaries)",
            "Database Setup (migrations, indexing, seed data)",
            "API Scaffold (auth, middleware, health checks)",
            "CSS Design System Implementation (light/dark/system)",
        ],
        agents=[
            "DevOps Automator", "Infrastructure Maintainer", "Studio Operations",
            "Frontend Developer", "Backend Architect", "UX Architect",
            "Evidence Collector",
        ],
        quality_gates=[
            "CI/CD pipeline builds, tests, and deploys",
            "Database schema deployed with all tables/indexes",
            "API scaffold responding on health check",
            "Frontend skeleton renders in browser",
            "Monitoring dashboards showing metrics",
            "Design system tokens implemented",
            "Theme toggle functional (light/dark/system)",
            "Git workflow and processes documented",
        ],
        gate_keepers=["DevOps Automator", "Evidence Collector"],
        duration="3-5 days",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.BUILD,
        name="Build & Iterate",
        description=(
            "Implement all features through continuous Dev<->QA loops. Every "
            "task is validated before the next begins. NEXUS's orchestration "
            "delivers the most value here."
        ),
        entry_criteria=[
            "Phase 2 Quality Gate passed (foundation verified)",
            "Sprint Prioritizer backlog available with RICE scores",
            "CI/CD pipeline operational",
            "Design system and component library ready",
            "API scaffold with auth system ready",
        ],
        exit_criteria=[
            "All sprint tasks pass QA (100% completion)",
            "All API endpoints validated",
            "Performance baselines met (P95 < 200ms)",
            "No critical bugs (zero P0/P1 open)",
        ],
        deliverables=[
            "Feature-complete application",
            "QA evidence per task (Dev<->QA loop screenshots)",
            "API Tester regression report",
            "Performance Benchmarker baseline data",
            "Brand Guardian consistency audit",
            "Known issues list (if any accepted limitations)",
        ],
        agents=[
            "Agents Orchestrator", "Frontend Developer", "Backend Architect",
            "AI Engineer", "Mobile App Builder", "Senior Developer",
            "DevOps Automator", "Rapid Prototyper", "Evidence Collector",
            "API Tester", "Test Results Analyzer", "Performance Benchmarker",
            "Workflow Optimizer", "Brand Guardian", "Growth Hacker",
            "Content Creator", "Social Media Strategist", "App Store Optimizer",
        ],
        quality_gates=[
            "All sprint tasks pass QA (100% completion)",
            "All API endpoints validated",
            "Performance baselines met (P95 < 200ms)",
            "Brand consistency verified (95%+ adherence)",
            "No critical bugs (zero P0/P1 open)",
            "All acceptance criteria met",
            "Code review completed for all PRs",
        ],
        gate_keepers=["Agents Orchestrator"],
        duration="2-12 weeks (varies by scope)",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.HARDENING,
        name="Quality & Hardening",
        description=(
            "The final quality gauntlet. Reality Checker defaults to "
            "NEEDS WORK — you must prove production readiness with "
            "overwhelming evidence."
        ),
        entry_criteria=[
            "Phase 3 Quality Gate passed (all tasks QA'd)",
            "Phase 3 Handoff Package received",
            "All features implemented and individually verified",
        ],
        exit_criteria=[
            "Reality Checker issues READY verdict with overwhelming evidence",
            "NEEDS WORK is the expected first-pass result (return to Phase 3)",
        ],
        deliverables=[
            "Screenshot Evidence Package (desktop/tablet/mobile)",
            "API Test Report with pass/fail per endpoint",
            "Performance Certification Report (load + CWV)",
            "Compliance Certification Report",
            "Quality Metrics Dashboard",
            "Optimization Recommendations Report",
            "Infrastructure Readiness Report",
            "Reality-Based Integration Report",
        ],
        agents=[
            "Evidence Collector", "API Tester", "Performance Benchmarker",
            "Legal Compliance Checker", "Test Results Analyzer",
            "Workflow Optimizer", "Infrastructure Maintainer",
            "Reality Checker",
        ],
        quality_gates=[
            "User journeys complete (all critical paths end-to-end)",
            "Cross-device consistency (desktop + tablet + mobile)",
            "Performance certified (P95 < 200ms, LCP < 2.5s, uptime > 99.9%)",
            "Security validated (zero critical vulnerabilities)",
            "Compliance certified (all regulatory requirements met)",
            "Specification compliance (100% of spec requirements)",
            "Infrastructure ready (production environment validated)",
        ],
        gate_keepers=["Reality Checker"],  # sole authority
        duration="3-7 days",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.LAUNCH,
        name="Launch & Growth",
        description=(
            "Coordinate go-to-market execution across all channels "
            "simultaneously. Maximum impact at launch. Every marketing agent "
            "fires in concert while engineering ensures stability."
        ),
        entry_criteria=[
            "Phase 4 Quality Gate passed (Reality Checker READY verdict)",
            "Phase 4 Handoff Package received",
            "Production deployment plan approved",
            "Marketing content pipeline ready (from Phase 3 Track B)",
        ],
        exit_criteria=[
            "Product deployed (zero-downtime)",
            "Systems stable for 48+ hours",
            "Growth channels active",
            "Feedback loop operational",
        ],
        deliverables=[
            "Blue-green deployment to production",
            "Cross-platform marketing campaign live",
            "Support operational (FAQ, help docs, escalation)",
            "Real-time analytics dashboard",
            "Daily stakeholder briefings",
            "A/B test framework armed",
        ],
        agents=[
            "Content Creator", "Social Media Strategist", "Growth Hacker",
            "App Store Optimizer", "DevOps Automator",
            "Infrastructure Maintainer", "Project Shepherd",
            "Twitter Engager", "Reddit Community Builder",
            "Instagram Curator", "TikTok Strategist", "Support Responder",
            "Analytics Reporter", "Feedback Synthesizer",
            "Executive Summary Generator", "Experiment Tracker",
        ],
        quality_gates=[
            "Deployment successful (zero-downtime)",
            "Systems stable (no P0/P1 in 48 hours)",
            "User acquisition channels active",
            "Feedback loop operational",
            "Stakeholders informed",
            "Support operational",
            "Growth metrics tracking",
        ],
        gate_keepers=["Studio Producer", "Analytics Reporter"],
        duration="2-4 weeks (T-7 through T+14)",
    ),
    NexusPhaseSpec(
        phase=NexusPhase.OPERATE,
        name="Operate & Evolve",
        description=(
            "Sustained operations with continuous improvement. The product is "
            "live — now make it thrive. No end date; runs as long as the "
            "product is in market."
        ),
        entry_criteria=[
            "Phase 5 Quality Gate passed (stable launch)",
            "Phase 5 Handoff Package received",
            "Operational cadences established",
            "Baseline metrics documented",
        ],
        exit_criteria=[
            "Ongoing — no exit (runs while product is in market)",
        ],
        deliverables=[
            "Daily KPI dashboard updates",
            "Weekly analytics + feedback synthesis + sprint planning",
            "Monthly executive summary + financial review + compliance check",
            "Quarterly strategic review + process optimization",
            "Incident response (P0-P3 with MTTR < 30min for P0)",
            "Continuous improvement loop (Measure->Analyze->Plan->Build->Validate->Deploy)",
        ],
        agents=[
            "Infrastructure Maintainer", "Support Responder", "DevOps Automator",
            "Analytics Reporter", "Feedback Synthesizer", "Sprint Prioritizer",
            "Growth Hacker", "Project Shepherd", "Experiment Tracker",
            "Content Creator", "Executive Summary Generator", "Finance Tracker",
            "Legal Compliance Checker", "Trend Researcher", "Brand Guardian",
            "Studio Producer", "Workflow Optimizer", "Performance Benchmarker",
            "Tool Evaluator",
        ],
        quality_gates=[
            "System uptime > 99.9%",
            "MTTR < 30 minutes",
            "MoM user growth > 20%",
            "Day 7 retention > 40%",
            "LTV:CAC ratio > 3:1",
            "NPS score > 50",
            "Regulatory adherence > 98%",
        ],
        gate_keepers=["Studio Producer"],  # governance
        duration="Ongoing",
    ),
]


# =============================================================================
# Scenario specs (from runbooks.json — 4 scenarios)
# =============================================================================

@dataclass
class NexusScenarioSpec:
    """A NEXUS scenario runbook spec (startup-mvp, enterprise-feature, etc.)."""

    slug: str
    title: str
    mode: NexusPipelineMode
    duration: str
    summary: str
    roster_groups: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slug": self.slug,
            "title": self.title,
            "mode": self.mode.value,
            "duration": self.duration,
            "summary": self.summary,
            "roster_groups": list(self.roster_groups),
        }


NEXUS_SCENARIOS: Dict[str, NexusScenarioSpec] = {
    "startup-mvp": NexusScenarioSpec(
        slug="startup-mvp",
        title="Startup MVP Build",
        mode=NexusPipelineMode.SPRINT,
        duration="4-6 weeks",
        summary="Idea to live product with real users, fast — without skipping QA.",
        roster_groups=[
            {"group": "Core Team", "activation": "always", "agents": [
                "agents-orchestrator", "project-manager-senior",
                "product-sprint-prioritizer", "design-ux-architect",
                "engineering-frontend-developer", "engineering-backend-architect",
                "engineering-devops-automator", "testing-evidence-collector",
                "testing-reality-checker",
            ]},
            {"group": "Growth Team", "activation": "week 3+", "agents": [
                "marketing-growth-hacker", "marketing-content-creator",
                "marketing-social-media-strategist",
            ]},
            {"group": "Support Team", "activation": "as needed", "agents": [
                "design-brand-guardian", "support-analytics-reporter",
                "engineering-rapid-prototyper", "engineering-ai-engineer",
                "testing-performance-benchmarker", "support-infrastructure-maintainer",
            ]},
        ],
    ),
    "enterprise-feature": NexusScenarioSpec(
        slug="enterprise-feature",
        title="Enterprise Feature Development",
        mode=NexusPipelineMode.SPRINT,
        duration="6-12 weeks",
        summary=(
            "Ship a major feature into an existing enterprise product with "
            "non-negotiable compliance, security, and quality gates."
        ),
        roster_groups=[
            {"group": "Core Team", "activation": "always", "agents": [
                "agents-orchestrator", "project-management-project-shepherd",
                "project-manager-senior", "product-sprint-prioritizer",
                "design-ux-architect", "design-ux-researcher", "design-ui-designer",
                "engineering-frontend-developer", "engineering-backend-architect",
                "engineering-senior-developer", "engineering-devops-automator",
                "testing-evidence-collector", "testing-api-tester",
                "testing-reality-checker", "testing-performance-benchmarker",
            ]},
            {"group": "Compliance & Governance", "activation": "as needed", "agents": [
                "support-legal-compliance-checker", "design-brand-guardian",
                "support-finance-tracker", "support-executive-summary-generator",
            ]},
            {"group": "Quality Assurance", "activation": "as needed", "agents": [
                "testing-test-results-analyzer", "testing-workflow-optimizer",
                "project-management-experiment-tracker",
            ]},
        ],
    ),
    "marketing-campaign": NexusScenarioSpec(
        slug="marketing-campaign",
        title="Multi-Channel Marketing Campaign",
        mode=NexusPipelineMode.SPRINT,
        duration="2-4 weeks",
        summary=(
            "Launch a coordinated, brand-consistent campaign across channels "
            "that drives measurable acquisition and engagement."
        ),
        roster_groups=[
            {"group": "Campaign Core", "activation": "always", "agents": [
                "marketing-social-media-strategist", "marketing-content-creator",
                "marketing-growth-hacker", "design-brand-guardian",
                "support-analytics-reporter",
            ]},
            {"group": "Platform Specialists", "activation": "as needed", "agents": [
                "marketing-twitter-engager", "marketing-tiktok-strategist",
                "marketing-instagram-curator", "marketing-reddit-community-builder",
                "marketing-app-store-optimizer",
            ]},
            {"group": "Support", "activation": "as needed", "agents": [
                "product-trend-researcher", "project-management-experiment-tracker",
                "support-executive-summary-generator",
                "support-legal-compliance-checker",
            ]},
        ],
    ),
    "incident-response": NexusScenarioSpec(
        slug="incident-response",
        title="Incident Response",
        mode=NexusPipelineMode.MICRO,
        duration="Minutes to hours",
        summary=(
            "Detection through post-mortem for a production incident — fast "
            "response without cutting corners."
        ),
        roster_groups=[
            {"group": "P0 Critical Response", "activation": "always", "agents": [
                "support-infrastructure-maintainer", "engineering-devops-automator",
                "engineering-backend-architect", "engineering-frontend-developer",
                "support-support-responder", "support-executive-summary-generator",
            ]},
            {"group": "Verification & Post-Mortem", "activation": "post-fix", "agents": [
                "testing-evidence-collector", "testing-api-tester",
                "testing-workflow-optimizer", "product-sprint-prioritizer",
            ]},
        ],
    ),
}


# =============================================================================
# NexusPipeline class
# =============================================================================

class NexusPipeline:
    """A NEXUS pipeline instance bound to a deployment mode.

    The pipeline is the machine-readable companion to the playbook markdown
    under runtime/playbooks/nexus/. It exposes the phase sequence for the
    chosen mode, advancement logic, and quality-gate hooks into system-5
    (ValidationPipeline).
    """

    def __init__(self, mode: NexusPipelineMode = NexusPipelineMode.SPRINT) -> None:
        self.mode = mode
        self._phase_specs: Dict[NexusPhase, NexusPhaseSpec] = {
            spec.phase: spec for spec in NEXUS_PHASES
        }
        self._current_index = 0
        self._gate_results: Dict[NexusPhase, bool] = {}

    def phases(self) -> List[NexusPhaseSpec]:
        """Return the phase specs for this pipeline's mode (ordered)."""
        selected = _MODE_PHASES[self.mode]
        return [self._phase_specs[p] for p in selected if p in self._phase_specs]

    def phase_names(self) -> List[str]:
        """Return phase names (strings) for this mode — convenience for probes."""
        return [spec.phase.value for spec in self.phases()]

    def current_phase(self) -> NexusPhaseSpec:
        """Return the current phase spec (or first if not yet advanced)."""
        selected = self.phases()
        if not selected:
            return NEXUS_PHASES[0]
        idx = min(self._current_index, len(selected) - 1)
        return selected[idx]

    def advance(self, current_phase: NexusPhase, phase_result: Optional[Dict[str, Any]] = None) -> NexusPhase:
        """Advance to the next phase if the quality gate passed.

        Args:
            current_phase: The phase just completed.
            phase_result: Optional result dict with 'gate_passed' bool.

        Returns:
            The next NexusPhase (or the same phase if gate failed / no next).

        Raises:
            ValueError: if current_phase is not in this pipeline's mode.
        """
        selected = _MODE_PHASES[self.mode]
        if current_phase not in selected:
            raise ValueError(
                f"Phase {current_phase} not in mode {self.mode.value} "
                f"(phases: {[p.value for p in selected]})"
            )
        gate_passed = True
        if phase_result and isinstance(phase_result, dict):
            gate_passed = bool(phase_result.get("gate_passed", True))
        self._gate_results[current_phase] = gate_passed
        if not gate_passed:
            return current_phase  # stay on current phase
        idx = selected.index(current_phase)
        if idx + 1 < len(selected):
            self._current_index = idx + 1
            return selected[idx + 1]
        return current_phase  # no next phase (e.g. OPERATE is terminal)

    def gate_check(self, current_phase: NexusPhase, validation_result: Dict[str, Any]) -> bool:
        """Check the quality gate for a phase via system-5 ValidationPipeline.

        This is a thin hook — the actual ValidationPipeline lives in
        runtime.validation.pipeline. We accept its result dict and apply
        the phase's passing_threshold (default: all checks must pass).

        Args:
            current_phase: The phase being gated.
            validation_result: Dict from ValidationPipeline.validate() with
                at minimum {'passed': bool, 'checks': [...]} or
                {'available': bool, ...}.

        Returns:
            True if the gate passed, False otherwise.
        """
        if not validation_result:
            return False
        # If validation pipeline was unavailable, fail closed.
        if validation_result.get("available") is False:
            return False
        # Direct 'passed' field wins.
        if "passed" in validation_result:
            return bool(validation_result["passed"])
        # Fallback: compute pass ratio from checks list.
        checks = validation_result.get("checks", [])
        if not checks:
            return False
        passed = sum(1 for c in checks if isinstance(c, dict) and c.get("passed"))
        return passed == len(checks)

    def gate_history(self) -> Dict[NexusPhase, bool]:
        """Return the recorded gate results (phase -> passed bool)."""
        return dict(self._gate_results)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode.value,
            "phases": [spec.to_dict() for spec in self.phases()],
            "current_index": self._current_index,
            "gate_results": {p.value: v for p, v in self._gate_results.items()},
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "NexusPipeline":
        mode_val = d.get("mode", "sprint")
        mode = NexusPipelineMode(mode_val) if isinstance(mode_val, str) else mode_val
        pipe = cls(mode=mode)
        pipe._current_index = int(d.get("current_index", 0))
        gate_results = d.get("gate_results", {})
        for phase_str, passed in gate_results.items():
            try:
                pipe._gate_results[NexusPhase(phase_str)] = bool(passed)
            except ValueError:
                continue
        return pipe

    def health(self) -> Dict[str, Any]:
        """Return a health dict matching 43mesh probe conventions."""
        return {
            "mode": self.mode.value,
            "phases_count": len(self.phases()),
            "current_phase": self.current_phase().phase.value,
            "gates_passed": sum(1 for v in self._gate_results.values() if v),
            "gates_failed": sum(1 for v in self._gate_results.values() if not v),
        }


__all__ = [
    "NexusPhase",
    "NexusPipelineMode",
    "NexusPhaseSpec",
    "NexusScenarioSpec",
    "NexusPipeline",
    "NEXUS_PHASES",
    "NEXUS_SCENARIOS",
]
