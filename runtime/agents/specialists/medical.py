"""
runtime/agents/specialists/medical.py
Medical agent for healthcare domain tasks.

Capabilities:
- Medical content review
- HIPAA compliance checks
- Healthcare terminology
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class MedicalAgent(BaseAgent):
    """Agent for medical/healthcare domain tasks."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        memory_store: Optional[Any] = None,
    ):
        super().__init__(config, memory_store)
        self._hipaa_keywords = [
            "phi", "patient", "medical record", "diagnosis",
            "treatment", "medication", "ssn", "dob",
        ]

    @property
    def agent_id(self) -> str:
        return "medical"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.SECURITY_AUDIT, AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Medical Agent",
            version="1.0.0",
            description="Reviews medical content and checks HIPAA compliance",
            capabilities=[
                ManifestCapability(
                    name="medical_review",
                    description="Review medical content for compliance",
                    input_schema="medical_input.json",
                    output_schema="medical_output.json",
                    estimated_tokens_in=500,
                    estimated_tokens_out=600,
                    average_duration_ms=4000,
                ),
                ManifestCapability(
                    name="hipaa_compliance",
                    description="Check HIPAA compliance",
                    input_schema="hipaa_input.json",
                    output_schema="hipaa_output.json",
                    estimated_tokens_in=800,
                    estimated_tokens_out=400,
                    average_duration_ms=3000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=2,
            tags={"medical", "healthcare", "hipaa", "compliance"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute medical task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "compliance_check")
            content = input_data.get("content", "")

            if task == "compliance_check":
                output = self._check_compliance(content)
            elif task == "review_content":
                output = self._review_medical_content(content)
            elif task == "sanitize":
                output = self._suggest_sanitization(content)
            else:
                output = {"message": f"Medical task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output=output,
                tokens_used=len(content.split()) if content else 100,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _check_compliance(self, content: str) -> Dict[str, Any]:
        """Check HIPAA compliance of content."""
        content_lower = content.lower()
        violations = []

        for keyword in self._hipaa_keywords:
            if keyword in content_lower:
                violations.append({
                    "type": "potential_phi",
                    "keyword": keyword,
                    "severity": "high",
                    "message": f"Potential PHI detected: {keyword}",
                })

        return {
            "compliant": len(violations) == 0,
            "violations": violations,
            "violation_count": len(violations),
            "recommendations": [
                "Encrypt PHI at rest and in transit",
                "Implement access controls",
                "Audit all access to medical data",
            ] if violations else [],
        }

    def _review_medical_content(self, content: str) -> Dict[str, Any]:
        """Review medical content quality."""
        return {
            "content_length": len(content),
            "review_points": [
                "Verify medical accuracy with clinical sources",
                "Ensure patient privacy protection",
                "Check for appropriate disclaimers",
            ],
            "suggested_disclaimer": "This content is for informational purposes only.",
        }

    def _suggest_sanitization(self, content: str) -> Dict[str, Any]:
        """Suggest PHI sanitization."""
        suggestions = []
        content_lower = content.lower()

        for keyword in self._hipaa_keywords:
            if keyword in content_lower:
                suggestions.append({
                    "find": keyword,
                    "replace": f"[{keyword.upper()}_REDACTED]",
                    "reason": "Potential PHI",
                })

        return {
            "sanitization_needed": len(suggestions) > 0,
            "suggestions": suggestions,
            "risk_level": "high" if len(suggestions) > 3 else "medium" if suggestions else "low",
        }
