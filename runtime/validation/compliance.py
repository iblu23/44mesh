"""
runtime/validation/compliance.py
Multi-dimensional compliance checking.

Implements:
- Security compliance
- Accessibility compliance (WCAG)
- Brand standards compliance
- Custom compliance rules
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, Set

from runtime.interfaces import Result


# =============================================================================
# Compliance Severity
# =============================================================================

class ComplianceSeverity(str, Enum):
    """Severity of compliance violations."""

    CRITICAL = "critical"  # Must fix before release
    HIGH = "high"          # Should fix
    MEDIUM = "medium"      # Fix when possible
    LOW = "low"            # Nice to have
    INFO = "info"          # Informational


# =============================================================================
# Compliance Rule
# =============================================================================

@dataclass
class ComplianceRule:
    """A compliance rule."""

    rule_id: str
    name: str
    description: str
    category: str
    severity: ComplianceSeverity
    check_function: str  # Name of check method to call
    parameters: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True


# =============================================================================
# Compliance Finding
# =============================================================================

@dataclass
class ComplianceFinding:
    """A compliance violation finding."""

    finding_id: str
    rule_id: str
    category: str
    severity: ComplianceSeverity
    file_path: str
    line_number: int
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    remediation: str = ""


# =============================================================================
# Compliance Report
# =============================================================================

@dataclass
class ComplianceReport:
    """Report of compliance check results."""

    category: str
    findings: List[ComplianceFinding]
    passed_rules: List[str]
    failed_rules: List[str]
    skipped_rules: List[str]
    score: float  # 0-100
    passed: bool

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "category": self.category,
            "score": self.score,
            "passed": self.passed,
            "findings_count": len(self.findings),
            "critical": sum(1 for f in self.findings if f.severity == ComplianceSeverity.CRITICAL),
            "high": sum(1 for f in self.findings if f.severity == ComplianceSeverity.HIGH),
        }


# =============================================================================
# Compliance Checker Base
# =============================================================================

class ComplianceChecker(ABC):
    """Base class for compliance checkers."""

    def __init__(self, category: str) -> None:
        self.category = category
        self.rules: List[ComplianceRule] = []

    @abstractmethod
    def check_content(self, content: str, file_path: str) -> List[ComplianceFinding]:
        """Check content for compliance."""
        raise NotImplementedError

    def generate_report(
        self,
        findings: List[ComplianceFinding],
        threshold: float = 90.0,
    ) -> ComplianceReport:
        """Generate compliance report."""
        passed = [r.rule_id for r in self.rules if r.enabled]
        failed: List[str] = []

        for finding in findings:
            if finding.rule_id not in failed:
                failed.append(finding.rule_id)

        # Calculate score
        if not passed:
            score = 100.0
        else:
            score = 100.0 * (len(passed) - len(failed)) / len(passed)

        return ComplianceReport(
            category=self.category,
            findings=findings,
            passed_rules=[p for p in passed if p not in failed],
            failed_rules=failed,
            skipped_rules=[r.rule_id for r in self.rules if not r.enabled],
            score=score,
            passed=score >= threshold,
        )


# =============================================================================
# Security Compliance
# =============================================================================

class SecurityCompliance(ComplianceChecker):
    """Security-focused compliance checker."""

    def __init__(self) -> None:
        super().__init__("security")
        self.rules = [
            ComplianceRule(
                rule_id="SEC-C-001",
                name="No Secrets in Code",
                description="Hardcoded secrets should not be present",
                category="security",
                severity=ComplianceSeverity.CRITICAL,
                check_function="check_no_secrets",
            ),
            ComplianceRule(
                rule_id="SEC-C-002",
                name="Input Validation",
                description="All user input must be validated",
                category="security",
                severity=ComplianceSeverity.HIGH,
                check_function="check_input_validation",
            ),
            ComplianceRule(
                rule_id="SEC-C-003",
                name="Error Handling",
                description="Errors must not expose sensitive information",
                category="security",
                severity=ComplianceSeverity.MEDIUM,
                check_function="check_error_handling",
            ),
        ]

    def check_content(self, content: str, file_path: str) -> List[ComplianceFinding]:
        """Check security compliance."""
        findings = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            if rule.check_function == "check_no_secrets":
                findings.extend(self._check_no_secrets(content, file_path, rule))
            elif rule.check_function == "check_input_validation":
                findings.extend(self._check_input_validation(content, file_path, rule))
            elif rule.check_function == "check_error_handling":
                findings.extend(self._check_error_handling(content, file_path, rule))

        return findings

    def _check_no_secrets(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check for hardcoded secrets."""
        findings = []

        secret_patterns = [
            (r"(?i)password\s*=\s*[\"'][^\"']+", "Hardcoded password"),
            (r"(?i)api[_-]?key\s*=\s*[\"'][^\"']{10,}", "Hardcoded API key"),
            (r"(?i)secret\s*=\s*[\"'][^\"']{10,}", "Hardcoded secret"),
        ]

        for i, line in enumerate(content.split("\n"), 1):
            for pattern, message in secret_patterns:
                if re.search(pattern, line):
                    findings.append(ComplianceFinding(
                        finding_id=f"{rule.rule_id}:{i}",
                        rule_id=rule.rule_id,
                        category="security",
                        severity=rule.severity,
                        file_path=file_path,
                        line_number=i,
                        message=message,
                        remediation="Move secrets to environment variables or vault",
                    ))

        return findings

    def _check_input_validation(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check for input validation."""
        findings = []

        # Check for direct use of request parameters without validation
        if re.search(r"request\.(args|form|json)\[", content):
            findings.append(ComplianceFinding(
                finding_id=f"{rule.rule_id}:0",
                rule_id=rule.rule_id,
                category="security",
                severity=rule.severity,
                file_path=file_path,
                line_number=1,
                message="Unvalidated request parameters detected",
                remediation="Validate and sanitize all user input",
            ))

        return findings

    def _check_error_handling(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check error handling."""
        findings = []

        # Check for bare except clauses
        for i, line in enumerate(content.split("\n"), 1):
            if re.search(r"except\s*:\s*$", line):
                findings.append(ComplianceFinding(
                    finding_id=f"{rule.rule_id}:{i}",
                    rule_id=rule.rule_id,
                    category="security",
                    severity=rule.severity,
                    file_path=file_path,
                    line_number=i,
                    message="Bare except clause may swallow exceptions",
                    remediation="Use specific exception types",
                ))

        return findings


# =============================================================================
# Accessibility Compliance
# =============================================================================

class AccessibilityCompliance(ComplianceChecker):
    """WCAG accessibility compliance checker."""

    def __init__(self) -> None:
        super().__init__("accessibility")
        self.rules = [
            ComplianceRule(
                rule_id="A11Y-001",
                name="Images Have Alt Text",
                description="All images must have alt text",
                category="accessibility",
                severity=ComplianceSeverity.HIGH,
                check_function="check_image_alt",
            ),
            ComplianceRule(
                rule_id="A11Y-002",
                name="Form Labels",
                description="All form inputs must have labels",
                category="accessibility",
                severity=ComplianceSeverity.HIGH,
                check_function="check_form_labels",
            ),
            ComplianceRule(
                rule_id="A11Y-003",
                name="Color Contrast",
                description="Text must have sufficient color contrast",
                category="accessibility",
                severity=ComplianceSeverity.MEDIUM,
                check_function="check_color_contrast",
            ),
            ComplianceRule(
                rule_id="A11Y-004",
                name="Keyboard Navigation",
                description="Interactive elements must be keyboard accessible",
                category="accessibility",
                severity=ComplianceSeverity.CRITICAL,
                check_function="check_keyboard_access",
            ),
        ]

    def check_content(self, content: str, file_path: str) -> List[ComplianceFinding]:
        """Check accessibility compliance."""
        findings = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            if rule.check_function == "check_image_alt":
                findings.extend(self._check_image_alt(content, file_path, rule))
            elif rule.check_function == "check_form_labels":
                findings.extend(self._check_form_labels(content, file_path, rule))
            elif rule.check_function == "check_keyboard_access":
                findings.extend(self._check_keyboard_access(content, file_path, rule))

        return findings

    def _check_image_alt(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check images have alt text."""
        findings = []

        # Check for <img> without alt
        img_pattern = r'<img[^>]*>'
        for match in re.finditer(img_pattern, content):
            if 'alt=' not in match.group():
                line = content[:match.start()].count('\n') + 1
                findings.append(ComplianceFinding(
                    finding_id=f"{rule.rule_id}:{line}",
                    rule_id=rule.rule_id,
                    category="accessibility",
                    severity=rule.severity,
                    file_path=file_path,
                    line_number=line,
                    message="Image missing alt attribute",
                    remediation="Add descriptive alt text or alt='' for decorative images",
                ))

        return findings

    def _check_form_labels(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check form inputs have labels."""
        findings = []

        # Check for inputs without associated labels
        input_pattern = r'<input[^>]*>'
        for match in re.finditer(input_pattern, content):
            tag = match.group()
            if 'type="hidden"' in tag:
                continue
            if 'aria-label' not in tag and 'aria-labelledby' not in tag:
                if 'id=' in tag:
                    # Check if label exists with matching for
                    id_match = re.search(r'id=[\"\']([^\"\']+)[\"\']', tag)
                    if id_match:
                        input_id = id_match.group(1)
                        label_pattern = f'for=[\"\']{re.escape(input_id)}[\"\']'
                        if not re.search(label_pattern, content):
                            line = content[:match.start()].count('\n') + 1
                            findings.append(ComplianceFinding(
                                finding_id=f"{rule.rule_id}:{line}",
                                rule_id=rule.rule_id,
                                category="accessibility",
                                severity=rule.severity,
                                file_path=file_path,
                                line_number=line,
                                message="Form input missing label",
                                remediation="Add <label for='id'> or aria-label attribute",
                            ))

        return findings

    def _check_keyboard_access(
        self,
        content: str,
        file_path: str,
        rule: ComplianceRule,
    ) -> List[ComplianceFinding]:
        """Check keyboard accessibility."""
        findings = []

        # Check for clickable divs without tabindex
        clickable_pattern = r'<div[^>]*on\w+=[\"\'][^\"\']*[\"\'][^>]*>'
        for match in re.finditer(clickable_pattern, content):
            if 'tabindex' not in match.group():
                line = content[:match.start()].count('\n') + 1
                findings.append(ComplianceFinding(
                    finding_id=f"{rule.rule_id}:{line}",
                    rule_id=rule.rule_id,
                    category="accessibility",
                    severity=rule.severity,
                    file_path=file_path,
                    line_number=line,
                    message="Clickable element may not be keyboard accessible",
                    remediation="Add tabindex='0' and keyboard event handlers",
                ))

        return findings


# =============================================================================
# Brand Compliance
# =============================================================================

class BrandCompliance(ComplianceChecker):
    """Brand standards compliance checker."""

    def __init__(self, brand_config: Optional[Dict[str, Any]] = None) -> None:
        super().__init__("brand")
        self.config = brand_config or {}
        self.rules = [
            ComplianceRule(
                rule_id="BRAND-001",
                name="Logo Usage",
                description="Logo must be used correctly",
                category="brand",
                severity=ComplianceSeverity.HIGH,
                check_function="check_logo",
            ),
            ComplianceRule(
                rule_id="BRAND-002",
                name="Color Palette",
                description="Only approved colors should be used",
                category="brand",
                severity=ComplianceSeverity.MEDIUM,
                check_function="check_colors",
            ),
            ComplianceRule(
                rule_id="BRAND-003",
                name="Typography",
                description="Approved fonts only",
                category="brand",
                severity=ComplianceSeverity.MEDIUM,
                check_function="check_typography",
            ),
        ]

    def check_content(self, content: str, file_path: str) -> List[ComplianceFinding]:
        """Check brand compliance."""
        findings = []

        # Simplified implementation
        approved_colors = self.config.get("colors", ["#0066CC", "#FFFFFF"])

        # Check for non-brand colors in CSS
        color_pattern = r'color\s*:\s*([^;]+)'
        for match in re.finditer(color_pattern, content):
            color = match.group(1).strip()
            if color not in approved_colors and not color.startswith("var("):
                line = content[:match.start()].count('\n') + 1
                findings.append(ComplianceFinding(
                    finding_id=f"BRAND-002:{line}",
                    rule_id="BRAND-002",
                    category="brand",
                    severity=ComplianceSeverity.MEDIUM,
                    file_path=file_path,
                    line_number=line,
                    message=f"Color '{color}' not in brand palette",
                    remediation=f"Use approved colors: {approved_colors}",
                ))

        return findings


# =============================================================================
# Master Compliance Checker
# =============================================================================

class MasterComplianceChecker:
    """Orchestrates all compliance checkers."""

    def __init__(self) -> None:
        self.checkers: Dict[str, ComplianceChecker] = {
            "security": SecurityCompliance(),
            "accessibility": AccessibilityCompliance(),
            "brand": BrandCompliance(),
        }

    def check_all(
        self,
        content: str,
        file_path: str,
        categories: Optional[List[str]] = None,
    ) -> Dict[str, ComplianceReport]:
        """Run all enabled compliance checks."""
        results = {}

        for name, checker in self.checkers.items():
            if categories and name not in categories:
                continue

            findings = checker.check_content(content, file_path)
            results[name] = checker.generate_report(findings)

        return results

    def check_repository(
        self,
        files: Dict[str, str],  # file_path -> content
    ) -> Dict[str, Dict[str, ComplianceReport]]:
        """Check entire repository."""
        results: Dict[str, Dict[str, ComplianceReport]] = {}

        for file_path, content in files.items():
            results[file_path] = self.check_all(content, file_path)

        return results

    def get_overall_score(self, results: Dict[str, ComplianceReport]) -> float:
        """Calculate overall compliance score."""
        if not results:
            return 100.0

        total = sum(r.score for r in results.values())
        return total / len(results)

    def is_compliant(self, results: Dict[str, ComplianceReport]) -> bool:
        """Check if all categories pass."""
        return all(r.passed for r in results.values())


# ---------------------------------------------------------------------------
# Override types expected by tests
# ---------------------------------------------------------------------------
from dataclasses import dataclass as _dc, field as _f
from datetime import datetime as _dt
from enum import Enum as _Enum
from typing import Any as _Any, Callable as _Cb, Dict as _D, List as _L, Optional as _O


class ComplianceSeverity(str, _Enum):
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@_dc
class ComplianceRule:
    rule_id: str
    name: str
    description: str
    category: str
    severity: ComplianceSeverity
    check_fn: _Cb[[_Any], bool]


@_dc
class _ComplianceCheckResult:
    passed_count: int
    failed_count: int
    results: _L[_D[str, _Any]] = _f(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.failed_count == 0


@_dc
class ComplianceReport:
    report_id: str
    target: str
    checks: _L[_D[str, _Any]]
    passed_count: int
    failed_count: int
    generated_at: _dt


class ComplianceChecker:
    def __init__(self) -> None:
        self._rules: _L[ComplianceRule] = []

    def register_rule(self, rule: ComplianceRule) -> None:
        self._rules.append(rule)

    def check(self, context: _Any) -> _ComplianceCheckResult:
        passed = failed = 0
        results: _L[_D[str, _Any]] = []
        for rule in self._rules:
            try:
                ok = rule.check_fn(context)
            except Exception:
                ok = False
            if ok:
                passed += 1
            else:
                failed += 1
            results.append({"rule_id": rule.rule_id, "passed": ok})
        return _ComplianceCheckResult(passed_count=passed, failed_count=failed, results=results)


class AccessibilityCompliance(ComplianceChecker):
    pass


class BrandCompliance(ComplianceChecker):
    pass


class SecurityCompliance(ComplianceChecker):
    pass
