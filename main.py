"""
main.py
System 21 — FinalPolishOrchestrator

Definitive system completion gatekeeper that enforces a multi-stage
validation protocol before certifying a task as production-ready.

Validates that a code delta has passed through:
  • Growth Cluster  (Systems 14–20)
  • Polish Cluster  (Systems 16–21)
and applies task-type-specific enforcement rules (e.g. mandatory
8px grid validation for UI_COMPONENT tasks).
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from runtime.interfaces import (
    Cluster,
    ExecutionContext,
    Result,
    Subsystem,
    SystemId,
)

from core.utils import _get_correlation_id, _iso_now, logger
from polish.brand_consistency import (
    BrandVerificationResult,
    SpacingViolation,
    enforce_spacing_scale,
    verify_8px_spacing,
    verify_brand_consistency,
)

# Observability: Import metrics from ALIEN if available
try:
    from ALIEN import get_metrics_report, print_metrics_summary
    _METRICS_AVAILABLE = True
except ImportError:
    _METRICS_AVAILABLE = False
    def get_metrics_report() -> Dict[str, Any]:
        return {"error": "metrics not available"}
    def print_metrics_summary() -> None:
        pass

# ---------------------------------------------------------------------------
# Task type classification
# ---------------------------------------------------------------------------


class TaskType(str, Enum):
    UI_COMPONENT = "UI_COMPONENT"
    API_ROUTE = "API_ROUTE"
    DATABASE = "DATABASE"
    CONTENT = "CONTENT"
    SECURITY = "SECURITY"
    PERFORMANCE = "PERFORMANCE"
    INFRASTRUCTURE = "INFRASTRUCTURE"
    GENERAL = "GENERAL"


# ---------------------------------------------------------------------------
# System registry — canonical system IDs for the Growth & Polish clusters
# ---------------------------------------------------------------------------

# Growth Cluster: Systems 9, 12, 13, 14, 15, 20
GROWTH_SYSTEMS: Dict[int, str] = {
    9:  "SEOIntelligenceEngine",
    12: "ConversionRateOptimizationSystem",
    13: "ContentQualityEEATEngine",
    14: "StructuredDataRichSnippetEngine",
    15: "InternalLinkingGraphOptimizer",
    20: "ReputationTrustSignalEngine",
}

# Polish Cluster: Systems 11, 16, 17
POLISH_SYSTEMS: Dict[int, str] = {
    11: "UXPolishMicrointeractionEngine",
    16: "VisualBrandConsistencyEngine",
    17: "AccessibilityEnforcementEngine",
}


# ---------------------------------------------------------------------------
# Diagnostic log
# ---------------------------------------------------------------------------


@dataclass
class DiagnosticEntry:
    system_id: int
    system_name: str
    passed: bool
    detail: str


@dataclass
class CompletionDiagnostic:
    task_type: str
    passed: bool
    timestamp: str = ""
    entries: List[DiagnosticEntry] = field(default_factory=list)
    spacing_violations: List[SpacingViolation] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_type": self.task_type,
            "passed": self.passed,
            "timestamp": self.timestamp,
            "entries": [
                {
                    "system_id": e.system_id,
                    "system_name": e.system_name,
                    "passed": e.passed,
                    "detail": e.detail,
                }
                for e in self.entries
            ],
            "spacing_violations": [
                {
                    "file": v.file,
                    "line": v.line,
                    "value": v.value,
                    "context": v.context,
                }
                for v in self.spacing_violations
            ],
        }

    def to_log_block(self) -> str:
        status = "PASS" if self.passed else "FAIL"
        lines = [
            f"FinalPolishOrchestrator:       {status}",
            f"  Task type:                  {self.task_type}",
            f"  Timestamp:                  {self.timestamp}",
        ]
        for entry in self.entries:
            flag = "OK" if entry.passed else "FAIL"
            lines.append(f"  [{flag}] System {entry.system_id} ({entry.system_name}): {entry.detail}")
        if self.spacing_violations:
            lines.append(f"  Spacing violations:         {len(self.spacing_violations)}")
            for v in self.spacing_violations[:10]:
                lines.append(f"    - L{v.line}: {v.value} — {v.context}")
            if len(self.spacing_violations) > 10:
                lines.append(f"    … and {len(self.spacing_violations) - 10} more")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# FinalPolishOrchestrator — System 21 completion gatekeeper
# ---------------------------------------------------------------------------


class FinalPolishOrchestrator(Subsystem):
    """Definitive system completion gatekeeper (System 21).

    Enforces a multi-stage validation protocol that certifies a task as
    production-ready only when the Growth Cluster (14–20), the Polish
    Cluster (16–21), and any task-type-specific rules have all passed.

    Usage
    -----
    >>> orchestrator = FinalPolishOrchestrator()
    >>> ok, diag = await orchestrator.validate_completion(
    ...     task_type=TaskType.UI_COMPONENT,
    ...     code_delta=component_source,
    ...     system_artifacts=artifacts_from_pipeline,
    ... )
    """

    def __init__(self, *, workspace_root: Optional[str] = None) -> None:
        super().__init__()
        self._workspace_root = workspace_root
        self._logger = logging.getLogger("main.FinalPolishOrchestrator")

    # ------------------------------------------------------------------
    # Subsystem identity
    # ------------------------------------------------------------------

    @property
    def system_id(self) -> SystemId:
        return SystemId.FINAL_POLISH_ORCHESTRATOR

    @property
    def cluster(self) -> Cluster:
        return SystemId.FINAL_POLISH_ORCHESTRATOR.cluster

    # ------------------------------------------------------------------
    # Subsystem lifecycle (ABC implementation)
    # ------------------------------------------------------------------

    async def initialize(self, config: Dict[str, Any]) -> Result[None, Exception]:
        """Initialize the orchestrator with optional config overrides."""
        if config.get("workspace_root"):
            self._workspace_root = config["workspace_root"]
        self._mark_initialized()
        self._logger.info(
            "[%s] FinalPolishOrchestrator initialised (System %d, Cluster %s)",
            _get_correlation_id(), self.system_id.value, self.cluster.value,
        )
        return Result.ok(None)

    async def execute(
        self, context: ExecutionContext, input_data: Dict[str, Any]
    ) -> Result[Dict[str, Any], Exception]:
        """Execute the completion gate as a Subsystem call.

        Expects *input_data* keys:
            task_type: str | TaskType
            code_delta: str
            system_artifacts: dict[int, dict] | None
        """
        try:
            raw_type = input_data.get("task_type", TaskType.GENERAL)
            task_type = (
                raw_type if isinstance(raw_type, TaskType)
                else TaskType(raw_type)
            )
            ok, diag = await self.validate_completion(
                task_type=task_type,
                code_delta=input_data.get("code_delta", ""),
                system_artifacts=input_data.get("system_artifacts"),
            )
            return Result.ok({"passed": ok, "diagnostic": diag.to_dict()})
        except Exception as exc:
            self._logger.error(
                "[%s] execute raised: %s", context.correlation_id, exc
            )
            return Result.err(exc)

    async def shutdown(self) -> Result[None, Exception]:
        """Graceful shutdown — no persistent resources to release."""
        self._logger.info(
            "[%s] FinalPolishOrchestrator shutting down", _get_correlation_id()
        )
        return Result.ok(None)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def validate_completion(
        self,
        task_type: TaskType,
        code_delta: str,
        system_artifacts: Optional[Dict[int, Dict[str, Any]]] = None,
    ) -> tuple[bool, CompletionDiagnostic]:
        """Run the full completion gate for *task_type* against *code_delta*.

        Parameters
        ----------
        task_type : TaskType
            Classification of the task being validated.
        code_delta : str
            Source code (diff or full text) produced by the task.
        system_artifacts : dict[int, dict], optional
            Keyed by system number (14–21).  Each value must contain at
            least ``{"status": "passed"}`` for the system to be considered
            complete.  When ``None``, the orchestrator runs live checks
            for the systems it can verify directly.

        Returns
        -------
        tuple[bool, CompletionDiagnostic]
            ``(True, diagnostic)`` when all gates pass, otherwise
            ``(False, diagnostic)`` with failure details.
        """
        return await asyncio.get_event_loop().run_in_executor(
            None, self._validate_completion_sync, task_type, code_delta, system_artifacts
        )

    def _validate_completion_sync(
        self,
        task_type: TaskType,
        code_delta: str,
        system_artifacts: Optional[Dict[int, Dict[str, Any]]] = None,
    ) -> tuple[bool, CompletionDiagnostic]:
        """Synchronous implementation — called via executor from async API."""
        cid = _get_correlation_id()
        start = time.monotonic()
        artifacts = system_artifacts or {}
        diagnostic = CompletionDiagnostic(
            task_type=task_type.value,
            passed=False,
            timestamp=_iso_now(),
        )

        self._logger.info(
            "[%s] validate_completion started — system=%d cluster=%s task_type=%s",
            cid, self.system_id.value, self.cluster.value, task_type.value,
        )

        # --- Stage 1: Growth Cluster verification (Systems 14–20) ---
        growth_ok = self._verify_cluster(
            cluster_name=Cluster.GROWTH.value,
            systems=GROWTH_SYSTEMS,
            artifacts=artifacts,
            diagnostic=diagnostic,
        )
        if not growth_ok:
            self._logger.warning(
                "[%s] Growth Cluster gate FAILED (%.3fs)",
                cid, time.monotonic() - start,
            )
            return False, diagnostic

        # --- Stage 2: Polish Cluster verification (Systems 16–21) ---
        polish_ok = self._verify_cluster(
            cluster_name=Cluster.POLISH.value,
            systems=POLISH_SYSTEMS,
            artifacts=artifacts,
            diagnostic=diagnostic,
        )
        if not polish_ok:
            self._logger.warning(
                "[%s] Polish Cluster gate FAILED (%.3fs)",
                cid, time.monotonic() - start,
            )
            return False, diagnostic

        # --- Stage 3: Task-type-specific enforcement ---
        specific_ok = self._apply_task_type_rules(
            task_type=task_type,
            code_delta=code_delta,
            diagnostic=diagnostic,
        )
        if not specific_ok:
            self._logger.warning(
                "[%s] Task-type enforcement FAILED for %s (%.3fs)",
                cid, task_type.value, time.monotonic() - start,
            )
            return False, diagnostic

        # --- All gates passed ---
        diagnostic.passed = True
        elapsed = time.monotonic() - start
        self._logger.info(
            "[%s] validate_completion PASSED — task_type=%s (%.3fs)",
            cid, task_type.value, elapsed,
        )

        # Log observability metrics if available
        if _METRICS_AVAILABLE:
            try:
                metrics = get_metrics_report()
                self._logger.info(
                    "[%s] System metrics: queue_depth=%d, requests=%d, success_rate=%.1f%%",
                    cid,
                    metrics.get("metrics", {}).get("queue_depth", 0),
                    metrics.get("metrics", {}).get("global", {}).get("total_requests", 0),
                    metrics.get("metrics", {}).get("global", {}).get("success_rate_pct", 0),
                )
            except Exception as exc:
                self._logger.debug("[%s] Failed to log metrics: %s", cid, exc)

        return True, diagnostic

    # ------------------------------------------------------------------
    # Internal — cluster verification
    # ------------------------------------------------------------------

    def _verify_cluster(
        self,
        *,
        cluster_name: str,
        systems: Dict[int, str],
        artifacts: Dict[int, Dict[str, Any]],
        diagnostic: CompletionDiagnostic,
    ) -> bool:
        """Check that every system in a cluster has a passing artifact.

        For System 16 (BrandConsistencyEngine), when no pre-computed
        artifact is provided, a live ``verify_brand_consistency`` scan
        is executed as a fallback.

        Returns True only when *every* system in the cluster passes.
        """
        all_ok = True
        for sys_id, sys_name in systems.items():
            artifact = artifacts.get(sys_id)

            # Live fallback for Brand Consistency if no artifact supplied
            if artifact is None and sys_id == 16:
                live_result = verify_brand_consistency(
                    root=self._workspace_root,
                )
                artifact = {
                    "status": "passed" if live_result.passed else "failed",
                    "detail": live_result.to_log_block(),
                }

            if artifact is None:
                diagnostic.entries.append(DiagnosticEntry(
                    system_id=sys_id,
                    system_name=sys_name,
                    passed=False,
                    detail=f"No completion artifact provided for {cluster_name} System {sys_id}",
                ))
                all_ok = False
                continue

            status = str(artifact.get("status", "")).lower()
            passed = status in {"passed", "pass", "ok", "completed", "success"}
            detail = artifact.get("detail", f"status={status}")

            diagnostic.entries.append(DiagnosticEntry(
                system_id=sys_id,
                system_name=sys_name,
                passed=passed,
                detail=str(detail)[:200],
            ))

            if not passed:
                all_ok = False

        return all_ok

    # ------------------------------------------------------------------
    # Internal — task-type-specific enforcement
    # ------------------------------------------------------------------

    def _apply_task_type_rules(
        self,
        *,
        task_type: TaskType,
        code_delta: str,
        diagnostic: CompletionDiagnostic,
    ) -> bool:
        """Dispatch task-type-specific validation rules.

        For ``UI_COMPONENT``, a mandatory blocking call to
        ``enforce_spacing_scale`` validates all spacing metrics against
        the strict 8px grid.
        """
        if task_type == TaskType.UI_COMPONENT:
            return self._enforce_ui_component_rules(code_delta, diagnostic)

        # Non-UI task types pass the task-specific gate by default.
        # Additional task-type rules can be added here as the platform
        # matures (e.g. API_ROUTE → OpenAPI schema check).
        return True

    def _enforce_ui_component_rules(
        self,
        code_delta: str,
        diagnostic: CompletionDiagnostic,
    ) -> bool:
        """Mandatory, blocking 8px grid enforcement for UI components.

        Calls ``brand_consistency.enforce_spacing_scale`` and records
        every violation in the diagnostic log.
        """
        spacing_ok, violations = enforce_spacing_scale(code_delta)
        diagnostic.spacing_violations = violations

        if not spacing_ok:
            diagnostic.entries.append(DiagnosticEntry(
                system_id=16,
                system_name="BrandConsistencyEngine (8px grid)",
                passed=False,
                detail=(
                    f"enforce_spacing_scale FAILED with {len(violations)} violation(s). "
                    f"All spacing must conform to the 4px/8px grid system."
                ),
            ))
            return False

        diagnostic.entries.append(DiagnosticEntry(
            system_id=16,
            system_name="BrandConsistencyEngine (8px grid)",
            passed=True,
            detail="enforce_spacing_scale PASSED — all spacing values are grid-compliant.",
        ))
        return True


# ---------------------------------------------------------------------------
# CLI: Observability metrics command
# ---------------------------------------------------------------------------

def main_metrics() -> None:
    """CLI command to display current system observability metrics.

    Usage:
        python main.py metrics
    """
    import json
    import sys

    if not _METRICS_AVAILABLE:
        print("Error: Metrics not available. Ensure ALIEN.py is in the path.", file=sys.stderr)
        sys.exit(1)

    print("="*70)
    print("ALIEN System Observability Report")
    print("="*70)
    print()
    print_metrics_summary()
    print()
    print("="*70)
    print("Detailed JSON Report:")
    print("="*70)
    report = get_metrics_report()
    print(json.dumps(report, indent=2))


def run_cli(argv: list[str]) -> int:
    """CLI entry point for orchestrator handoff tests.

    This function is used by the orchestrator smoke test to verify
    that main.py properly delegates to ALIEN.main.
    """
    import sys
    from ALIEN import main as alien_main

    sys.argv = ["ALIEN.py"] + argv
    try:
        alien_main()
        return 0
    except SystemExit as e:
        return e.code if e.code is not None else 0
    except Exception:
        return 1


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "metrics":
        main_metrics()
    else:
        # Run tests or examples
        print("FinalPolishOrchestrator loaded successfully.")
        print("Usage:")
        print("  python main.py metrics          — Display observability metrics")
        print("  python main.py                  — Run tests (if implemented)")
