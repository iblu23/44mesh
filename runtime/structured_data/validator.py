"""
runtime/structured_data/validator.py
Schema.org structured data validator.

System 14: Structured Data Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.structured_data.types import SchemaTypes


@dataclass
class ValidationIssue:
    """Schema validation issue."""

    severity: str  # error, warning, info
    property_name: str
    message: str
    expected_type: str = ""


@dataclass
class ValidationResult:
    """Schema validation result."""

    is_valid: bool
    schema_type: str
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return len([i for i in self.issues if i.severity == "error"])

    @property
    def warning_count(self) -> int:
        return len([i for i in self.issues if i.severity == "warning"])


class SchemaValidator:
    """
    Schema.org structured data validator.

    Validates:
    - Required properties present
    - Property types correct
    - @context and @type present
    - Schema compliance
    """

    def __init__(self) -> None:
        self._types = SchemaTypes()

    def validate(
        self,
        schema: Dict[str, Any],
    ) -> Result[ValidationResult, Exception]:
        """
        Validate a schema object.

        Returns validation result with any issues found.
        """
        try:
            issues = []

            # Check @context
            context = schema.get("@context", "")
            if not context:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        property_name="@context",
                        message="Missing @context - must be 'https://schema.org'",
                    )
                )
            elif context != "https://schema.org":
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        property_name="@context",
                        message=f"Unexpected @context: {context}",
                    )
                )

            # Check @type
            schema_type = schema.get("@type", "")
            if not schema_type:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        property_name="@type",
                        message="Missing @type - schema type is required",
                    )
                )
                return Result.ok(
                    ValidationResult(
                        is_valid=False, schema_type="unknown", issues=issues
                    )
                )

            # Validate based on type
            type_issues = self._validate_by_type(schema_type, schema)
            issues.extend(type_issues)

            is_valid = not any(i.severity == "error" for i in issues)

            return Result.ok(
                ValidationResult(
                    is_valid=is_valid,
                    schema_type=schema_type,
                    issues=issues,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _validate_by_type(
        self,
        schema_type: str,
        schema: Dict[str, Any],
    ) -> List[ValidationIssue]:
        """Validate schema based on its type."""
        issues = []

        # Get required properties for this type
        required = self._types.get_required_properties(schema_type)

        for prop_name in required:
            if prop_name not in schema:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        property_name=prop_name,
                        message=f"Missing required property: {prop_name}",
                    )
                )

        # Type-specific validations
        validators = {
            "Article": self._validate_article,
            "FAQPage": self._validate_faq,
            "HowTo": self._validate_howto,
            "Product": self._validate_product,
        }

        validator = validators.get(schema_type)
        if validator:
            issues.extend(validator(schema))

        return issues

    def _validate_article(self, schema: Dict[str, Any]) -> List[ValidationIssue]:
        """Article-specific validations."""
        issues = []

        # Validate date format
        date_published = schema.get("datePublished", "")
        if date_published and not self._is_valid_date(date_published):
            issues.append(
                ValidationIssue(
                    severity="warning",
                    property_name="datePublished",
                    message="datePublished should be ISO 8601 format (YYYY-MM-DD)",
                )
            )

        # Check headline length
        headline = schema.get("headline", "")
        if len(headline) > 110:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    property_name="headline",
                    message="Headline should be under 110 characters for optimal display",
                )
            )

        return issues

    def _validate_faq(self, schema: Dict[str, Any]) -> List[ValidationIssue]:
        """FAQ-specific validations."""
        issues = []

        main_entity = schema.get("mainEntity", [])
        if not main_entity:
            issues.append(
                ValidationIssue(
                    severity="error",
                    property_name="mainEntity",
                    message="FAQPage must have at least one Q&A pair in mainEntity",
                )
            )
        elif len(main_entity) > 10:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    property_name="mainEntity",
                    message="More than 10 Q&A pairs may impact performance",
                )
            )

        return issues

    def _validate_howto(self, schema: Dict[str, Any]) -> List[ValidationIssue]:
        """HowTo-specific validations."""
        issues = []

        steps = schema.get("step", [])
        if not steps:
            issues.append(
                ValidationIssue(
                    severity="error",
                    property_name="step",
                    message="HowTo must have at least one step",
                )
            )
        elif len(steps) < 3:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    property_name="step",
                    message="HowTo guides work best with 3+ steps",
                )
            )

        return issues

    def _validate_product(self, schema: Dict[str, Any]) -> List[ValidationIssue]:
        """Product-specific validations."""
        issues = []

        offers = schema.get("offers", {})
        if offers:
            price = offers.get("price", "")
            if price and not self._is_valid_price(price):
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        property_name="offers.price",
                        message="Price should be a number without currency symbol",
                    )
                )

        return issues

    def _is_valid_date(self, date_str: str) -> bool:
        """Check if string is valid ISO date."""
        import re
        pattern = r"^\d{4}-\d{2}-\d{2}"
        return bool(re.match(pattern, date_str))

    def _is_valid_price(self, price: str) -> bool:
        """Check if price is valid (number or decimal)."""
        try:
            float(price)
            return True
        except (ValueError, TypeError):
            return False

    def get_rich_snippet_preview(
        self,
        schema: Dict[str, Any],
    ) -> Result[Dict[str, Any], Exception]:
        """
        Preview how schema might appear in search results.

        Simulates Google rich snippet appearance.
        """
        try:
            schema_type = schema.get("@type", "")
            preview = {
                "type": schema_type,
                "search_appearance": "standard",
            }

            if schema_type == "Article":
                preview.update({
                    "headline": schema.get("headline", ""),
                    "snippet": schema.get("description", "")[:160],
                    "date": schema.get("datePublished", ""),
                    "image": schema.get("image", ""),
                    "search_appearance": "article_rich_snippet",
                })

            elif schema_type == "FAQPage":
                questions = schema.get("mainEntity", [])
                preview.update({
                    "questions": [
                        q.get("name", "") for q in questions[:3]
                    ],
                    "search_appearance": "faq_rich_snippet",
                })

            elif schema_type == "HowTo":
                preview.update({
                    "title": schema.get("name", ""),
                    "steps_count": len(schema.get("step", [])),
                    "search_appearance": "howto_rich_snippet",
                })

            elif schema_type == "Product":
                offers = schema.get("offers", {})
                preview.update({
                    "name": schema.get("name", ""),
                    "price": offers.get("price", ""),
                    "currency": offers.get("priceCurrency", ""),
                    "availability": offers.get("availability", ""),
                    "search_appearance": "product_rich_snippet",
                })

            return Result.ok(preview)

        except Exception as e:
            return Result.err(e)
