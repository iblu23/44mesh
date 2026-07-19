"""
runtime/cro/forms.py
Form optimization system.

System 12: CRO System
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class FormField:
    """Form field specification."""

    field_id: str
    label: str
    field_type: str
    required: bool = True
    validation_rules: List[Dict[str, Any]] = field(default_factory=list)
    placeholder: str = ""
    help_text: str = ""


@dataclass
class FormAnalysis:
    """Form optimization analysis."""

    form_id: str
    field_count: int
    required_fields: int
    estimated_completion_time: int  # seconds
    friction_score: int  # 0-100 (lower is better)
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class FormOptimizer:
    """
    Form optimization for conversion rate improvement.

    Analyzes:
    - Field count and complexity
    - Required vs optional balance
    - Field ordering
    - Validation friction
    - Mobile usability
    """

    def __init__(self) -> None:
        pass

    def analyze_form(
        self,
        form_id: str,
        fields: List[Dict[str, Any]],
        conversion_data: Optional[Dict] = None,
    ) -> Result[FormAnalysis, Exception]:
        """Analyze form for optimization opportunities."""
        try:
            field_objects = [FormField(**f) for f in fields]
            required_count = sum(1 for f in field_objects if f.required)

            # Calculate friction score
            friction = self._calculate_friction(field_objects)

            # Estimate completion time
            estimated_time = self._estimate_completion_time(field_objects)

            # Identify issues
            issues = self._identify_issues(field_objects)

            # Generate recommendations
            recommendations = self._generate_recommendations(
                field_objects, issues, conversion_data or {}
            )

            return Result.ok(
                FormAnalysis(
                    form_id=form_id,
                    field_count=len(field_objects),
                    required_fields=required_count,
                    estimated_completion_time=estimated_time,
                    friction_score=friction,
                    issues=issues,
                    recommendations=recommendations,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _calculate_friction(self, fields: List[FormField]) -> int:
        """Calculate form friction score (0-100)."""
        score = 0

        # More fields = more friction
        score += min(len(fields) * 5, 40)

        # Required fields add friction
        required = sum(1 for f in fields if f.required)
        score += min(required * 3, 30)

        # Complex field types
        complex_types = ["file", "password", "creditcard", "phone"]
        complex_count = sum(1 for f in fields if f.field_type in complex_types)
        score += complex_count * 5

        return min(score, 100)

    def _estimate_completion_time(self, fields: List[FormField]) -> int:
        """Estimate form completion time in seconds."""
        base_time = 5  # Initial engagement

        type_times = {
            "text": 5,
            "email": 5,
            "number": 4,
            "select": 3,
            "checkbox": 2,
            "textarea": 15,
            "password": 8,
            "file": 10,
            "phone": 8,
            "date": 5,
        }

        for field in fields:
            base_time += type_times.get(field.field_type, 5)

            # Add time for validation/thinking
            if field.required:
                base_time += 2

        return base_time

    def _identify_issues(self, fields: List[FormField]) -> List[str]:
        """Identify form usability issues."""
        issues = []

        # Too many fields
        if len(fields) > 10:
            issues.append(f"Form has {len(fields)} fields - consider splitting into multiple steps")

        # All required
        if all(f.required for f in fields) and len(fields) > 3:
            issues.append("All fields are required - reduce friction with optional fields")

        # Sensitive fields early
        sensitive = ["password", "creditcard", "ssn"]
        field_types = [f.field_type for f in fields]
        sensitive_positions = [i for i, t in enumerate(field_types) if t in sensitive]
        if sensitive_positions and min(sensitive_positions) < 2:
            issues.append("Sensitive fields appear early - build trust first")

        # Email validation missing
        email_fields = [f for f in fields if f.field_type == "email"]
        for field in email_fields:
            has_email_validation = any(
                r.get("type") == "email" for r in field.validation_rules
            )
            if not has_email_validation:
                issues.append(f"Email field '{field.label}' lacks validation rule")

        return issues

    def _generate_recommendations(
        self,
        fields: List[FormField],
        issues: List[str],
        conversion_data: Dict[str, Any],
    ) -> List[str]:
        """Generate form optimization recommendations."""
        recommendations = []

        # Field count recommendations
        if len(fields) > 8:
            recommendations.append(
                "Reduce form fields to 5-7 maximum - each field reduces conversion by ~10%"
            )

        # Required field recommendations
        required = [f for f in fields if f.required]
        optional = [f for f in fields if not f.required]
        if len(optional) == 0 and len(fields) > 3:
            recommendations.append(
                "Mark non-essential fields as optional to reduce friction"
            )

        # Progressive profiling
        if len(fields) > 6:
            recommendations.append(
                "Consider progressive profiling - collect data over multiple sessions"
            )

        # Auto-fill friendly
        text_fields = [f for f in fields if f.field_type == "text"]
        for field in text_fields:
            if not any(k in field.field_id.lower() for k in ["name", "address", "city"]):
                continue
            recommendations.append(
                f"Ensure '{field.label}' has autocomplete attribute for faster filling"
            )

        # Mobile optimization
        if any(f.field_type in ["phone", "date"] for f in fields):
            recommendations.append(
                "Use appropriate input types (tel, date) for mobile keyboards"
            )

        # Error handling
        recommendations.append(
            "Implement inline validation with clear, helpful error messages"
        )

        # Submit button
        recommendations.append(
            "Use action-oriented button text (e.g., 'Create Account' not 'Submit')"
        )

        return recommendations

    def optimize_field_order(
        self,
        fields: List[Dict[str, Any]],
    ) -> Result[List[str], Exception]:
        """Suggest optimal field ordering."""
        try:
            field_ids = [f["field_id"] for f in fields]

            # Priority order logic
            priority = {
                "email": 1,
                "name": 2,
                "first_name": 2,
                "last_name": 3,
                "company": 4,
                "phone": 5,
                "password": 10,  # Later for trust
            }

            # Sort by priority
            sorted_fields = sorted(
                field_ids,
                key=lambda x: priority.get(x.lower(), 99)
            )

            return Result.ok(sorted_fields)

        except Exception as e:
            return Result.err(e)
