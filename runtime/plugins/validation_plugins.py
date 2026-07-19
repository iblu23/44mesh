"""
runtime/plugins/validation_plugins.py
Validation pipeline plugins for plugin architecture.
"""

from __future__ import annotations

from typing import Any, Dict, List, Callable
from runtime.plugins.plugin_base import ValidationPlugin, PluginType, PluginMetadata
from runtime.validation.security import SecurityReview
from runtime.validation.compliance import MasterComplianceChecker
from runtime.validation.quality import QualityAssurance
from runtime.validation.pipeline import ValidationPipeline, PipelineConfig, PipelineStage, StageResult, StageStatus


class SecurityValidationPlugin(ValidationPlugin):
    """Security validation plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="security_validation",
            version="1.0.0",
            plugin_type=PluginType.VALIDATION,
            description="Security code review and vulnerability scanning",
            author="ALIEN Team",
            entry_point="runtime.validation.security:SecurityReview",
            config_schema={
                "severity_threshold": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"},
                "check_patterns": {"type": "array", "items": {"type": "string"}, "default": []},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_stages(self) -> List[Callable]:
        def security_stage(context: Dict[str, Any]) -> StageResult:
            review = SecurityReview()
            content = context.get("content", "")
            file_path = context.get("file_path", "")

            findings = review.review_content(content, file_path)
            summary = review.get_summary(findings)

            status = StageStatus.PASSED
            if summary.get("critical", 0) > 0:
                status = StageStatus.FAILED
            elif summary.get("high", 0) > 3:
                status = StageStatus.FAILED

            return StageResult(
                stage_id="security",
                stage_name="Security Review",
                status=status,
                duration_ms=0,
                issues=[f.to_dict() for f in findings],
            )

        return [security_stage]

    def get_dependencies(self) -> List[str]:
        return []


class ComplianceValidationPlugin(ValidationPlugin):
    """Compliance validation plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="compliance_validation",
            version="1.0.0",
            plugin_type=PluginType.VALIDATION,
            description="Multi-dimensional compliance checking",
            author="ALIEN Team",
            entry_point="runtime.validation.compliance:MasterComplianceChecker",
            config_schema={
                "categories": {"type": "array", "items": {"type": "string"}, "default": ["security", "accessibility"]},
                "strict_mode": {"type": "boolean", "default": False},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_stages(self) -> List[Callable]:
        def compliance_stage(context: Dict[str, Any]) -> StageResult:
            checker = MasterComplianceChecker()
            content = context.get("content", "")
            file_path = context.get("file_path", "")
            categories = self.config.get("categories", ["security", "accessibility"])

            results = checker.check_all(content, file_path, categories)
            overall = checker.get_overall_score(results)

            status = StageStatus.PASSED if checker.is_compliant(results) else StageStatus.FAILED

            findings = []
            for category, report in results.items():
                for finding in report.findings:
                    findings.append({
                        "category": category,
                        "rule": finding.rule_id,
                        "severity": finding.severity.value,
                        "message": finding.message,
                        "line": finding.line_number,
                    })

            return StageResult(
                stage_id="compliance",
                stage_name="Compliance Checks",
                status=status,
                duration_ms=0,
                issues=findings,
            )

        return [compliance_stage]

    def get_dependencies(self) -> List[str]:
        return ["security"]


class LintValidationPlugin(ValidationPlugin):
    """Code linting validation plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="lint_validation",
            version="1.0.0",
            plugin_type=PluginType.VALIDATION,
            description="Code style and quality linting",
            author="ALIEN Team",
            config_schema={
                "max_line_length": {"type": "integer", "default": 120},
                "check_trailing_whitespace": {"type": "boolean", "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_stages(self) -> List[Callable]:
        def lint_stage(context: Dict[str, Any]) -> StageResult:
            content = context.get("content", "")
            file_path = context.get("file_path", "")

            findings = []

            # Check line length
            max_len = self.config.get("max_line_length", 120)
            for i, line in enumerate(content.split("\n"), 1):
                if len(line) > max_len:
                    findings.append({
                        "line": i,
                        "message": f"Line too long ({len(line)} > {max_len})",
                        "severity": "warning",
                    })

            # Check trailing whitespace
            if self.config.get("check_trailing_whitespace", True):
                for i, line in enumerate(content.split("\n"), 1):
                    if line.rstrip() != line:
                        findings.append({
                            "line": i,
                            "message": "Trailing whitespace",
                            "severity": "info",
                        })

            status = StageStatus.PASSED
            if any(f.get("severity") == "error" for f in findings):
                status = StageStatus.FAILED

            return StageResult(
                stage_id="lint",
                stage_name="Code Linting",
                status=status,
                duration_ms=0,
                issues=findings,
            )

        return [lint_stage]

    def get_dependencies(self) -> List[str]:
        return []


class TestsValidationPlugin(ValidationPlugin):
    """Test execution validation plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="tests_validation",
            version="1.0.0",
            plugin_type=PluginType.VALIDATION,
            description="Test execution and coverage validation",
            author="ALIEN Team",
            config_schema={
                "test_command": {"type": "string", "default": "npm run test"},
                "coverage_threshold": {"type": "number", "default": 80},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_stages(self) -> List[Callable]:
        def tests_stage(context: Dict[str, Any]) -> StageResult:
            # Placeholder for actual test runner integration
            return StageResult(
                stage_id="tests",
                stage_name="Test Execution",
                status=StageStatus.SKIPPED,
                duration_ms=0,
                issues=[],
                metadata={
                    "tests_run": 0,
                    "passed": 0,
                    "failed": 0,
                    "reason": "Test execution stage not yet integrated with a test runner",
                },
            )

        return [tests_stage]

    def get_dependencies(self) -> List[str]:
        return ["lint", "security"]


class QualityValidationPlugin(ValidationPlugin):
    """Code quality validation plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="quality_validation",
            version="1.0.0",
            plugin_type=PluginType.VALIDATION,
            description="Code quality gates and metrics",
            author="ALIEN Team",
            entry_point="runtime.validation.quality:QualityAssurance",
            config_schema={
                "quality_gates": {"type": "array", "items": {"type": "string"}, "default": ["complexity", "duplication", "documentation"]},
                "max_complexity": {"type": "integer", "default": 10},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_stages(self) -> List[Callable]:
        def quality_stage(context: Dict[str, Any]) -> StageResult:
            qa = QualityAssurance()
            content = context.get("content", "")
            file_path = context.get("file_path", "")

            # Run quality checks
            report = qa.analyze_file(file_path, content)

            findings = []
            for gate in report.gate_results:
                if not gate.passed:
                    findings.append({
                        "gate": gate.gate_name,
                        "message": gate.message,
                        "severity": "error" if gate.required else "warning",
                    })

            status = StageStatus.PASSED
            if any(f.get("severity") == "error" for f in findings):
                status = StageStatus.FAILED

            return StageResult(
                stage_id="quality",
                stage_name="Quality Gates",
                status=status,
                duration_ms=0,
                issues=findings,
                metadata={"overall_score": report.overall_score},
            )

        return [quality_stage]

    def get_dependencies(self) -> List[str]:
        return ["lint", "security"]


# Auto-register when imported
def register_validation_plugins(registry) -> None:
    """Register all validation plugins with the given registry."""
    for plugin_class in [SecurityValidationPlugin, ComplianceValidationPlugin, LintValidationPlugin, TestsValidationPlugin, QualityValidationPlugin]:
        registry.register(plugin_class)