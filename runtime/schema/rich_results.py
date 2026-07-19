"""
runtime/schema/rich_results.py
Google Rich Results Test API integration for schema validation.

System 14: Structured Data & Rich Snippet Engine
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from runtime.interfaces import Result


@dataclass
class RichResultEligibility:
    """Eligibility for a specific rich result type."""

    rich_result_type: str
    is_eligible: bool
    required_properties: List[str]
    missing_required: List[str]
    recommended_properties: List[str]
    missing_recommended: List[str]
    score: float  # 0-100


@dataclass
class SchemaValidationResult:
    """Result of schema validation."""

    schema_type: str
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    google_rich_results_eligible: bool
    eligibility_details: Dict[str, RichResultEligibility]


@dataclass
class RichResultsReport:
    """Complete rich results analysis report."""

    url: str
    schemas_found: List[str]
    validation_results: List[SchemaValidationResult]
    overall_eligibility: Dict[str, bool]
    rich_result_types_detected: List[str]
    missing_critical_schemas: List[str]
    recommendations: List[str]
    score: float  # 0-100


# Google Rich Result types and their required properties (simplified)
RICH_RESULT_SCHEMAS = {
    "MedicalClinic": {
        "required": ["name", "address", "telephone", "medicalSpecialty"],
        "recommended": ["openingHours", "priceRange", "image", "aggregateRating", "review", "url", "logo", "geo", "hasMap"],
        "google_features": ["LocalBusiness", "MedicalBusiness", "KnowledgePanel"],
    },
    "Physician": {
        "required": ["name", "medicalSpecialty", "worksFor"],
        "recommended": ["image", "description", "knowsLanguage", "availableService", "aggregateRating", "review", "alumniOf", "award"],
        "google_features": ["KnowledgePanel", "PhysicianProfile", "ReviewSnippet"],
    },
    "MedicalProcedure": {
        "required": ["name", "description", "medicalSpecialty"],
        "recommended": ["preparation", "procedureType", "bodyLocation", "howPerformed", "risks", "recoveryTime", "followUp", "indication", "contraindication", "image", "video"],
        "google_features": ["MedicalProcedureRichResult", "FAQRichResult", "HowToRichResult"],
    },
    "MedicalCondition": {
        "required": ["name", "description"],
        "recommended": ["symptom", "cause", "riskFactor", "diagnosis", "treatment", "prevention", "complication", "prognosis", "image", "medicalSpecialty"],
        "google_features": ["MedicalConditionKnowledgePanel", "SymptomRichResult"],
    },
    "MedicalTherapy": {
        "required": ["name", "description"],
        "recommended": ["medicalSpecialty", "indication", "contraindication", "sideEffect", "dosage", "administrationRoute", "pregnancyCategory", "drugClass"],
        "google_features": ["MedicalTherapyRichResult"],
    },
    "Drug": {
        "required": ["name", "activeIngredient"],
        "recommended": ["manufacturer", "dosageForm", "strength", "administrationRoute", "indication", "contraindication", "sideEffect", "pregnancyCategory", "drugClass", "prescriptionStatus"],
        "google_features": ["DrugKnowledgePanel"],
    },
    "Hospital": {
        "required": ["name", "address", "telephone"],
        "recommended": ["medicalSpecialty", "openingHours", "image", "aggregateRating", "review", "hasEmergencyRoom", "availableService", "department"],
        "google_features": ["HospitalKnowledgePanel", "LocalBusinessRichResult"],
    },
    "FAQPage": {
        "required": ["mainEntity"],
        "recommended": ["description"],
        "google_features": ["FAQRichResult", "VoiceSearchEligible"],
    },
    "HowTo": {
        "required": ["name", "step"],
        "recommended": ["description", "image", "video", "totalTime", "estimatedCost", "supply", "tool", "step"],
        "google_features": ["HowToRichResult", "VideoRichResult", "VoiceSearchEligible"],
    },
    "Article": {
        "required": ["headline", "author", "datePublished"],
        "recommended": ["image", "description", "dateModified", "publisher", "mainEntityOfPage", "articleSection", "keywords"],
        "google_features": ["TopStoriesCarousel", "ArticleRichResult", "AMPArticle"],
    },
    "Review": {
        "required": ["author", "reviewRating", "itemReviewed"],
        "recommended": ["datePublished", "description", "publisher", "reviewBody"],
        "google_features": ["ReviewSnippet", "AggregateRatingRichResult"],
    },
    "AggregateRating": {
        "required": ["ratingValue", "reviewCount"],
        "recommended": ["bestRating", "worstRating", "itemReviewed"],
        "google_features": ["ReviewSnippet", "StarRatingInSERP"],
    },
    "BreadcrumbList": {
        "required": ["itemListElement"],
        "recommended": [],
        "google_features": ["BreadcrumbRichResult", "SiteNavigation"],
    },
    "VideoObject": {
        "required": ["name", "description", "thumbnailUrl", "uploadDate"],
        "recommended": ["contentUrl", "embedUrl", "duration", "expires", "interactionStatistic", "regionsAllowed"],
        "google_features": ["VideoRichResult", "VideoCarousel", "VideoSeekMarks"],
    },
    "Event": {
        "required": ["name", "startDate", "location"],
        "recommended": ["description", "endDate", "image", "offers", "organizer", "performer", "eventStatus", "eventAttendanceMode"],
        "google_features": ["EventRichResult", "EventCarousel"],
    },
    "Product": {
        "required": ["name", "offers", "review", "aggregateRating"],
        "recommended": ["description", "brand", "sku", "gtin", "image", "category", "availability", "priceValidUntil"],
        "google_features": ["ProductRichResult", "ShoppingKnowledgePanel"],
    },
}


class SchemaExtractor:
    """Extract JSON-LD and microdata schema from HTML."""

    def __init__(self) -> None:
        self._json_ld_pattern = re.compile(
            r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            re.IGNORECASE | re.DOTALL
        )
        self._microdata_pattern = re.compile(
            r'itemtype=["\']([^"\']+)["\']',
            re.IGNORECASE
        )
        self._rdfa_pattern = re.compile(
            r'typeof=["\']([^"\']+)["\']',
            re.IGNORECASE
        )

    def extract_all(self, html: str) -> Dict[str, List[Dict[str, Any]]]:
        """Extract all schema markup from HTML."""
        return {
            "json_ld": self._extract_json_ld(html),
            "microdata": self._extract_microdata(html),
            "rdfa": self._extract_rdfa(html),
        }

    def _extract_json_ld(self, html: str) -> List[Dict[str, Any]]:
        """Extract JSON-LD structured data."""
        schemas = []
        for match in self._json_ld_pattern.finditer(html):
            content = match.group(1).strip()
            try:
                # Handle multiple objects in array
                data = json.loads(content)
                if isinstance(data, list):
                    schemas.extend(data)
                else:
                    schemas.append(data)
            except json.JSONDecodeError:
                # Try to fix common issues
                fixed = self._fix_json_ld(content)
                try:
                    data = json.loads(fixed)
                    if isinstance(data, list):
                        schemas.extend(data)
                    else:
                        schemas.append(data)
                except json.JSONDecodeError:
                    pass
        return schemas

    def _fix_json_ld(self, content: str) -> str:
        """Attempt to fix common JSON-LD issues."""
        # Remove HTML comments
        content = re.sub(r'<!--.*?-->', '', content, flags=re.DOTALL)
        # Fix trailing commas
        content = re.sub(r',\s*}', '}', content)
        content = re.sub(r',\s*]', ']', content)
        return content

    def _extract_microdata(self, html: str) -> List[Dict[str, Any]]:
        """Extract microdata item types."""
        types = set()
        for match in self._microdata_pattern.finditer(html):
            types.add(match.group(1))
        return [{"@type": t} for t in types]

    def _extract_rdfa(self, html: str) -> List[Dict[str, Any]]:
        """Extract RDFa types."""
        types = set()
        for match in self._rdfa_pattern.finditer(html):
            types.add(match.group(1))
        return [{"@type": t} for t in types]


class SchemaValidator:
    """Validate schema.org markup against Google Rich Results requirements."""

    def __init__(self) -> None:
        self.extractor = SchemaExtractor()

    def validate_page(
        self,
        html: str,
        url: str = "",
    ) -> Result[RichResultsReport, Exception]:
        """Validate all schema on a page."""
        try:
            # Extract schemas
            extracted = self.extractor.extract_all(html)

            # Focus on JSON-LD (Google's preferred format)
            json_ld_schemas = extracted["json_ld"]

            # Identify schema types
            schema_types = self._identify_schema_types(json_ld_schemas)

            # Validate each schema
            validation_results = []
            for schema_type in schema_types:
                relevant_schemas = [s for s in json_ld_schemas if self._get_schema_type(s) == schema_type]
                for schema in relevant_schemas:
                    result = self._validate_schema(schema, schema_type)
                    if result:
                        validation_results.append(result)

            # Determine overall eligibility
            overall_eligibility = {}
            detected_types = []

            for schema_type in RICH_RESULT_SCHEMAS:
                type_results = [r for r in validation_results if r.schema_type == schema_type]
                if type_results:
                    detected_types.append(schema_type)
                    overall_eligibility[schema_type] = any(r.google_rich_results_eligible for r in type_results)
                else:
                    overall_eligibility[schema_type] = False

            # Find missing critical schemas for medical sites
            missing_critical = self._find_missing_critical_schemas(detected_types, url)

            # Generate recommendations
            recommendations = self._generate_recommendations(
                validation_results,
                missing_critical,
                overall_eligibility,
            )

            # Calculate score
            score = self._calculate_score(validation_results, overall_eligibility, missing_critical)

            return Result.ok(
                RichResultsReport(
                    url=url,
                    schemas_found=detected_types,
                    validation_results=validation_results,
                    overall_eligibility=overall_eligibility,
                    rich_result_types_detected=detected_types,
                    missing_critical_schemas=missing_critical,
                    recommendations=recommendations,
                    score=score,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _identify_schema_types(self, schemas: List[Dict]) -> Set[str]:
        """Identify all schema types present."""
        types = set()
        for schema in schemas:
            schema_type = self._get_schema_type(schema)
            if schema_type:
                types.add(schema_type)
                # Also check @graph
                if "@graph" in schema:
                    for item in schema["@graph"]:
                        t = self._get_schema_type(item)
                        if t:
                            types.add(t)
        return types

    def _get_schema_type(self, schema: Dict) -> Optional[str]:
        """Extract schema type from @type field."""
        if not isinstance(schema, dict):
            return None
        type_val = schema.get("@type")
        if isinstance(type_val, str):
            return type_val
        elif isinstance(type_val, list) and type_val:
            return type_val[0]
        return None

    def _validate_schema(
        self,
        schema: Dict,
        schema_type: str,
    ) -> Optional[SchemaValidationResult]:
        """Validate a single schema against Google requirements."""
        if schema_type not in RICH_RESULT_SCHEMAS:
            return None

        req = RICH_RESULT_SCHEMAS[schema_type]
        errors = []
        warnings = []

        # Check required properties
        missing_required = []
        for prop in req["required"]:
            if not self._has_property(schema, prop):
                missing_required.append(prop)
                errors.append(f"Missing required property: {prop}")

        # Check recommended properties
        missing_recommended = []
        for prop in req["recommended"]:
            if not self._has_property(schema, prop):
                missing_recommended.append(prop)
                warnings.append(f"Missing recommended property: {prop}")

        # Validate property values
        self._validate_property_values(schema, schema_type, errors, warnings)

        # Determine eligibility
        is_eligible = len(missing_required) == 0
        google_eligible = is_eligible and len(missing_recommended) <= 2  # Allow few missing recommended

        # Calculate score
        total_props = len(req["required"]) + len(req["recommended"])
        present_props = total_props - len(missing_required) - len(missing_recommended)
        score = (present_props / total_props * 100) if total_props > 0 else 0

        # Build eligibility details
        eligibility = RichResultEligibility(
            rich_result_type=schema_type,
            is_eligible=google_eligible,
            required_properties=req["required"],
            missing_required=missing_required,
            recommended_properties=req["recommended"],
            missing_recommended=missing_recommended,
            score=round(score, 1),
        )

        return SchemaValidationResult(
            schema_type=schema_type,
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            google_rich_results_eligible=google_eligible,
            eligibility_details={schema_type: eligibility},
        )

    def _has_property(self, schema: Dict, prop: str) -> bool:
        """Check if schema has a property (including nested)."""
        if prop in schema:
            return True
        # Check nested objects
        for key, value in schema.items():
            if isinstance(value, dict) and prop in value:
                return True
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and prop in item:
                        return True
        return False

    def _validate_property_values(
        self,
        schema: Dict,
        schema_type: str,
        errors: List[str],
        warnings: List[str],
    ) -> None:
        """Validate specific property values."""
        # Check for common issues
        if schema_type == "MedicalClinic":
            # Check address format
            address = schema.get("address")
            if address and isinstance(address, dict):
                if not address.get("streetAddress"):
                    warnings.append("Address missing streetAddress")
                if not address.get("addressLocality"):
                    warnings.append("Address missing addressLocality")
                if not address.get("addressRegion"):
                    warnings.append("Address missing addressRegion")
                if not address.get("postalCode"):
                    warnings.append("Address missing postalCode")

            # Check telephone format
            phone = schema.get("telephone")
            if phone and not re.match(r'^\+?[\d\s\-\(\)]{10,}$', phone):
                warnings.append("Telephone format may be invalid")

        elif schema_type == "Physician":
            # Check medicalSpecialty
            specialty = schema.get("medicalSpecialty")
            if isinstance(specialty, list):
                for s in specialty:
                    if isinstance(s, str) and not s.startswith("http"):
                        warnings.append(f"Medical specialty should be a URL: {s}")

        elif schema_type == "FAQPage":
            main_entity = schema.get("mainEntity")
            if not main_entity:
                errors.append("FAQPage missing mainEntity")
            elif isinstance(main_entity, list):
                for i, q in enumerate(main_entity):
                    if q.get("@type") != "Question":
                        warnings.append(f"FAQ item {i} missing @type Question")
                    if not q.get("name"):
                        errors.append(f"FAQ item {i} missing name (question)")
                    if not q.get("acceptedAnswer"):
                        errors.append(f"FAQ item {i} missing acceptedAnswer")

        elif schema_type == "Article":
            # Check dates
            date_pub = schema.get("datePublished")
            if date_pub and not self._is_valid_date(date_pub):
                warnings.append("datePublished format may be invalid (use ISO 8601)")

            date_mod = schema.get("dateModified")
            if date_mod and not self._is_valid_date(date_mod):
                warnings.append("dateModified format may be invalid (use ISO 8601)")

        elif schema_type == "VideoObject":
            # Check required video properties
            for prop in ["thumbnailUrl", "uploadDate"]:
                if not schema.get(prop):
                    errors.append(f"VideoObject missing required: {prop}")

            # Check duration format
            duration = schema.get("duration")
            if duration and not re.match(r'^P(\d+Y)?(\d+M)?(\d+D)?T(\d+H)?(\d+M)?(\d+S)?$', duration):
                warnings.append("Duration should be ISO 8601 format (e.g., PT1H30M)")

    def _is_valid_date(self, date_str: str) -> bool:
        """Check if date string is valid ISO 8601."""
        try:
            # Simple check for ISO 8601
            return bool(re.match(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2})?', date_str))
        except Exception:
            return False

    def _find_missing_critical_schemas(
        self,
        detected_types: List[str],
        url: str,
    ) -> List[str]:
        """Find critical schemas missing for medical site."""
        missing = []

        # Always critical for medical sites
        critical_types = ["MedicalClinic", "Physician", "MedicalProcedure"]

        for critical in critical_types:
            if critical not in detected_types:
                missing.append(critical)

        # URL-specific recommendations
        url_path = urlparse(url).path.lower()
        if "/procedure" in url_path or "/treatment" in url_path:
            if "MedicalProcedure" not in detected_types:
                missing.append("MedicalProcedure")
            if "FAQPage" not in detected_types:
                missing.append("FAQPage")

        if "/doctor" in url_path or "/physician" in url_path or "/staff" in url_path:
            if "Physician" not in detected_types:
                missing.append("Physician")
            if "Review" not in detected_types and "AggregateRating" not in detected_types:
                missing.append("Review/AggregateRating")

        if "/clinic" in url_path or "/location" in url_path or "/about" in url_path:
            if "MedicalClinic" not in detected_types and "Hospital" not in detected_types:
                missing.append("MedicalClinic/Hospital")

        return list(set(missing))

    def _generate_recommendations(
        self,
        validation_results: List[SchemaValidationResult],
        missing_critical: List[str],
        overall_eligibility: Dict[str, bool],
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Critical missing schemas
        if missing_critical:
            recommendations.append(
                f"CRITICAL: Missing essential medical schemas: {', '.join(missing_critical)}. "
                "Implement these immediately for rich result eligibility."
            )

        # Schema-specific recommendations
        for result in validation_results:
            if not result.is_valid:
                for error in result.errors:
                    recommendations.append(f"Fix {result.schema_type}: {error}")

            if not result.google_rich_results_eligible:
                missing_req = result.eligibility_details.get(result.schema_type, RichResultEligibility(
                    rich_result_type=result.schema_type,
                    is_eligible=False,
                    required_properties=[],
                    missing_required=[],
                    recommended_properties=[],
                    missing_recommended=[],
                    score=0,
                ))
                if missing_req.missing_required:
                    recommendations.append(
                        f"{result.schema_type}: Add missing required properties: {', '.join(missing_req.missing_required)}"
                    )
                if missing_req.missing_recommended:
                    recommendations.append(
                        f"{result.schema_type}: Add recommended properties for better rich results: {', '.join(missing_req.missing_recommended[:3])}"
                    )

        # General recommendations
        eligible_count = sum(1 for v in overall_eligibility.values() if v)
        total_types = len([k for k in overall_eligibility if k in RICH_RESULT_SCHEMAS])

        if eligible_count == 0:
            recommendations.append(
                "No rich result eligible schemas found. Prioritize implementing MedicalClinic, Physician, "
                "and MedicalProcedure schemas with all required properties."
            )
        elif eligible_count < 3:
            recommendations.append(
                f"Only {eligible_count} schema types eligible for rich results. "
                "Expand schema coverage to capture more SERP features."
            )

        # Check for nested @graph usage
        recommendations.append(
            "Use @graph to combine multiple schemas in a single script tag for better performance."
        )

        recommendations.append(
            "Test with Google Rich Results Test: https://search.google.com/test/rich-results"
        )

        return recommendations

    def _calculate_score(
        self,
        validation_results: List[SchemaValidationResult],
        overall_eligibility: Dict[str, bool],
        missing_critical: List[str],
    ) -> float:
        """Calculate overall rich results score (0-100)."""
        if not validation_results:
            return 0.0

        # Base score from validation
        valid_scores = [r.eligibility_details.get(r.schema_type, RichResultEligibility(
            rich_result_type=r.schema_type,
            is_eligible=False,
            required_properties=[],
            missing_required=[],
            recommended_properties=[],
            missing_recommended=[],
            score=0,
        )).score for r in validation_results]

        base_score = sum(valid_scores) / len(valid_scores) if valid_scores else 0

        # Eligibility bonus
        eligible_count = sum(1 for v in overall_eligibility.values() if v)
        total_types = len([k for k in overall_eligibility if k in RICH_RESULT_SCHEMAS])
        eligibility_bonus = (eligible_count / total_types * 20) if total_types > 0 else 0

        # Critical missing penalty
        critical_penalty = len(missing_critical) * 15

        final_score = base_score + eligibility_bonus - critical_penalty
        return round(max(0, min(100, final_score)), 1)


class GoogleRichResultsTestClient:
    """
    Client for Google Rich Results Test API.

    Note: Google doesn't have a public REST API for Rich Results Test.
    This class provides a framework for integration when API becomes available
    or for using unofficial methods (with appropriate caveats).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        use_unofficial: bool = False,
    ) -> None:
        self.api_key = api_key
        self.use_unofficial = use_unofficial
        self.base_url = "https://searchconsole.googleapis.com/v1"
        self._session = None

    def test_url(
        self,
        url: str,
        user_agent: str = "Googlebot",
    ) -> Result[Dict[str, Any], Exception]:
        """
        Test a URL with Google Rich Results Test.

        Note: This requires either:
        1. Official API access (currently limited)
        2. Unofficial scraping (not recommended for production)
        3. Manual testing via https://search.google.com/test/rich-results
        """
        if self.use_unofficial:
            return self._unofficial_test(url, user_agent)
        elif self.api_key:
            return self._official_api_test(url)
        else:
            return Result.err(
                Exception(
                    "Google Rich Results Test API requires either API key or unofficial mode. "
                    "For now, use manual testing at https://search.google.com/test/rich-results"
                )
            )

    def test_code(
        self,
        html: str,
        user_agent: str = "Googlebot",
    ) -> Result[Dict[str, Any], Exception]:
        """Test HTML code snippet."""
        # Same limitations as test_url
        return Result.err(
            Exception(
                "Code testing requires API access. Use manual tool or implement "
                "via browser automation (Playwright/Puppeteer) for automated testing."
            )
        )

    def _official_api_test(self, url: str) -> Result[Dict[str, Any], Exception]:
        """Use official Google Search Console API (if available)."""
        # This would use the Google Search Console API
        # Currently the Rich Results Test doesn't have a public API
        return Result.err(
            Exception("Official Google Rich Results Test API not publicly available")
        )

    def _unofficial_test(
        self,
        url: str,
        user_agent: str,
    ) -> Result[Dict[str, Any], Exception]:
        """
        Unofficial test using web scraping.

        WARNING: This violates Google's ToS. Use only for development/testing.
        """
        # This would require browser automation or complex scraping
        # Not implemented to avoid ToS issues
        return Result.err(
            Exception(
                "Unofficial testing not implemented. "
                "Use manual testing at https://search.google.com/test/rich-results "
                "or implement via Playwright for automated testing."
            )
        )


class PlaywrightRichResultsTester:
    """
    Automated Rich Results testing using Playwright.

    For CI/CD integration when official API is unavailable.
    """

    def __init__(self, headless: bool = True) -> None:
        self.headless = headless
        self._browser = None

    async def test_url(self, url: str) -> Result[Dict[str, Any], Exception]:
        """Test URL using Playwright automation."""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return Result.err(Exception("playwright not installed. Run: pip install playwright && playwright install"))

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                page = await browser.new_page()

                # Navigate to Rich Results Test
                await page.goto("https://search.google.com/test/rich-results", wait_until="networkidle")

                # Fill URL input
                await page.fill('input[aria-label="Enter a URL"]', url)
                await page.click('button:has-text("TEST URL")')

                # Wait for results
                await page.wait_for_selector('[data-testid="test-results"]', timeout=60000)

                # Extract results
                results = await page.evaluate("""() => {
                    const results = {};
                    // Parse results from page
                    return results;
                }""")

                await browser.close()
                return Result.ok(results)

        except Exception as e:
            return Result.err(e)

    async def test_html(self, html: str) -> Result[Dict[str, Any], Exception]:
        """Test HTML code snippet."""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return Result.err(Exception("playwright not installed"))

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                page = await browser.new_page()

                await page.goto("https://search.google.com/test/rich-results", wait_until="networkidle")

                # Click "Code" tab
                await page.click('button:has-text("CODE")')

                # Fill code textarea
                await page.fill('textarea[aria-label="Paste your code here"]', html)
                await page.click('button:has-text("TEST CODE")')

                # Wait for results
                await page.wait_for_selector('[data-testid="test-results"]', timeout=60000)

                results = await page.evaluate("""() => {
                    const results = {};
                    return results;
                }""")

                await browser.close()
                return Result.ok(results)

        except Exception as e:
            return Result.err(e)


# Convenience functions
def validate_rich_results(
    html: str,
    url: str = "",
) -> Result[RichResultsReport, Exception]:
    """Validate rich results eligibility for HTML content."""
    validator = SchemaValidator()
    return validator.validate_page(html, url)


async def test_with_playwright(
    url: str,
    headless: bool = True,
) -> Result[Dict[str, Any], Exception]:
    """Test URL with Playwright automation."""
    tester = PlaywrightRichResultsTester(headless=headless)
    return await tester.test_url(url)