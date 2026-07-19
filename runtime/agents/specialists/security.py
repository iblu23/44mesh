"""
runtime/agents/specialists/security.py
Security agent for security analysis and audits.

Capabilities:
- Security analysis
- Vulnerability detection
- Security best practices
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class SecurityAgent(BaseAgent):
    """Agent for security analysis and auditing."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        memory_store: Optional[Any] = None,
    ):
        super().__init__(config, memory_store)
        self._vulnerability_patterns = {
            "sql_injection": ["execute", "raw", "query"],
            "xss": ["innerHTML", "document.write", "eval"],
            "path_traversal": ["../", "..\\", "%2e%2e"],
            "hardcoded_secret": ["password", "secret", "api_key", "token"],
        }

    @property
    def agent_id(self) -> str:
        return "security"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.SECURITY_AUDIT, AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Security Agent",
            version="1.0.0",
            description="Analyzes code for security vulnerabilities",
            capabilities=[
                ManifestCapability(
                    name="security_audit",
                    description="Full security audit",
                    input_schema="security_input.json",
                    output_schema="security_output.json",
                    estimated_tokens_in=1000,
                    estimated_tokens_out=600,
                    average_duration_ms=5000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=2,
            tags={"security", "audit", "vulnerability"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute security task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "audit")
            code = input_data.get("code", "")
            file_path = input_data.get("file_path", "")

            if task == "audit":
                output = self._audit_code(code, file_path)
            elif task == "scan_secrets":
                output = self._scan_secrets(code, file_path)
            else:
                output = {"message": f"Security task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output=output,
                tokens_used=len(code.split()) if code else 100,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _audit_code(self, code: str, file_path: str) -> Dict[str, Any]:
        """Audit code for vulnerabilities."""
        findings = []
        code_lower = code.lower()
        lines = code.split("\n")

        for vuln_type, patterns in self._vulnerability_patterns.items():
            for pattern in patterns:
                for i, line in enumerate(lines, 1):
                    if pattern.lower() in line.lower():
                        findings.append({
                            "type": vuln_type,
                            "severity": "critical" if vuln_type == "sql_injection" else "high",
                            "line": i,
                            "pattern": pattern,
                            "message": f"Potential {vuln_type} vulnerability",
                        })

        return {
            "file_path": file_path,
            "findings": findings,
            "finding_count": len(findings),
            "severity_counts": self._count_severities(findings),
            "risk_level": "critical" if any(f["severity"] == "critical" for f in findings) else "high" if findings else "low",
        }

    def _scan_secrets(self, code: str, file_path: str) -> Dict[str, Any]:
        """Scan for hardcoded secrets."""
        secrets_found = []
        lines = code.split("\n")

        secret_patterns = [
            (r'api[_-]?key\s*[=:]\s*["\'][^"\']+["\']', "API Key"),
            (r'secret\s*[=:]\s*["\'][^"\']+["\']', "Secret"),
            (r'password\s*[=:]\s*["\'][^"\']+["\']', "Password"),
            (r'token\s*[=:]\s*["\'][^"\']+["\']', "Token"),
        ]

        import re
        for pattern, secret_type in secret_patterns:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line, re.IGNORECASE):
                    secrets_found.append({
                        "type": secret_type,
                        "line": i,
                        "severity": "critical",
                    })

        return {
            "secrets_found": secrets_found,
            "secret_count": len(secrets_found),
            "recommendations": [
                "Use environment variables for secrets",
                "Implement secret scanning in CI/CD",
                "Rotate exposed credentials immediately",
            ] if secrets_found else [],
        }

    def _count_severities(self, findings: List[Dict[str, Any]]) -> Dict[str, int]:
        """Count findings by severity."""
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for finding in findings:
            sev = finding.get("severity", "low")
            counts[sev] = counts.get(sev, 0) + 1
        return counts
