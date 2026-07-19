"""
runtime/agents/core/reviewer.py
Code review agent for quality assurance.

Capabilities:
- Code review
- Quality analysis
- Best practice checking
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class ReviewerAgent(BaseAgent):
    """Agent for code review and quality analysis."""

    @property
    def agent_id(self) -> str:
        return "reviewer"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.CODE_REVIEW, AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Reviewer Agent",
            version="1.0.0",
            description="Reviews code for quality, security, and best practices",
            capabilities=[
                ManifestCapability(
                    name="code_review",
                    description="Comprehensive code review",
                    input_schema="review_input.json",
                    output_schema="review_output.json",
                    estimated_tokens_in=1500,
                    estimated_tokens_out=800,
                    average_duration_ms=5000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=3,
            tags={"review", "quality", "analysis"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute code review."""
        start_time = time.monotonic()

        try:
            code = input_data.get("code", "")
            review_type = input_data.get("review_type", "comprehensive")

            # Perform review checks
            issues = self._check_issues(code, review_type)
            metrics = self._calculate_metrics(code)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "issues": issues,
                    "issue_count": len(issues),
                    "severity_counts": self._count_severities(issues),
                    "metrics": metrics,
                    "review_type": review_type,
                },
                tokens_used=len(code.split()) * 2,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _check_issues(self, code: str, review_type: str) -> List[Dict[str, Any]]:
        """Check for code issues."""
        issues = []
        lines = code.split("\n")

        # Length checks
        if len(lines) > 100:
            issues.append({
                "severity": "warning",
                "type": "complexity",
                "message": f"Function too long ({len(lines)} lines)",
                "line": 1,
            })

        # Check for common patterns
        for i, line in enumerate(lines, 1):
            if "TODO" in line:
                issues.append({
                    "severity": "info",
                    "type": "documentation",
                    "message": "TODO found",
                    "line": i,
                })
            if "FIXME" in line:
                issues.append({
                    "severity": "warning",
                    "type": "maintenance",
                    "message": "FIXME found",
                    "line": i,
                })

        return issues

    def _calculate_metrics(self, code: str) -> Dict[str, Any]:
        """Calculate code metrics."""
        lines = code.split("\n")
        return {
            "total_lines": len(lines),
            "code_lines": len([l for l in lines if l.strip()]),
            "comment_lines": len([l for l in lines if l.strip().startswith("#")]),
            "blank_lines": len([l for l in lines if not l.strip()]),
        }

    def _count_severities(self, issues: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count issues by severity."""
        counts = {"critical": 0, "error": 0, "warning": 0, "info": 0}
        for issue in issues:
            sev = issue.get("severity", "info")
            counts[sev] = counts.get(sev, 0) + 1
        return counts
