"""System 14: Structured Data & Rich Snippet Engine."""

from runtime.schema.rich_results import (
    SchemaValidator,
    RichResultsReport,
    SchemaValidationResult,
    RichResultEligibility,
    GoogleRichResultsTestClient,
    PlaywrightRichResultsTester,
    validate_rich_results,
    test_with_playwright,
    RICH_RESULT_SCHEMAS,
)

__all__ = [
    "SchemaValidator",
    "RichResultsReport",
    "SchemaValidationResult",
    "RichResultEligibility",
    "GoogleRichResultsTestClient",
    "PlaywrightRichResultsTester",
    "validate_rich_results",
    "test_with_playwright",
    "RICH_RESULT_SCHEMAS",
]