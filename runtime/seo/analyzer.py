"""
runtime/seo/analyzer.py
SEO Analysis with 20+ checks.

System 09: SEO Intelligence Engine
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class SEOCheck:
    """Individual SEO check result."""

    check_id: str
    name: str
    status: str  # pass, fail, warning
    score: int  # 0-100
    message: str
    recommendation: str = ""


@dataclass
class SEOReport:
    """Complete SEO analysis report."""

    url: str
    overall_score: int
    checks: List[SEOCheck] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_failed_checks(self) -> List[SEOCheck]:
        """Get all failed checks."""
        return [c for c in self.checks if c.status == "fail"]

    def get_warnings(self) -> List[SEOCheck]:
        """Get all warnings."""
        return [c for c in self.checks if c.status == "warning"]


class SEOAnalyzer:
    """
    SEO Analyzer with 20+ automated checks.

    Checks include:
    - Title tag optimization
    - Meta description
    - Heading structure
    - Image alt tags
    - URL structure
    - Internal linking
    - Mobile responsiveness
    - Page speed indicators
    - Content quality signals
    - Schema.org markup
    - Social meta tags
    - Canonical tags
    - Robots meta
    - Sitemap presence
    - SSL/HTTPS
    - Content freshness
    - Keyword usage
    - Duplicate content
    - Broken links
    - Redirect chains
    """

    def __init__(self) -> None:
        self._checks: Dict[str, callable] = {
            "title": self._check_title,
            "meta_description": self._check_meta_description,
            "headings": self._check_headings,
            "image_alt": self._check_image_alt,
            "url_structure": self._check_url_structure,
            "internal_links": self._check_internal_links,
            "mobile_friendly": self._check_mobile_friendly,
            "page_speed": self._check_page_speed,
            "content_quality": self._check_content_quality,
            "schema_markup": self._check_schema_markup,
            "social_tags": self._check_social_tags,
            "canonical": self._check_canonical,
            "robots_meta": self._check_robots_meta,
            "sitemap": self._check_sitemap,
            "ssl": self._check_ssl,
            "freshness": self._check_freshness,
            "keyword_usage": self._check_keyword_usage,
            "duplicate_content": self._check_duplicate_content,
            "broken_links": self._check_broken_links,
            "redirects": self._check_redirects,
        }

    def analyze(
        self,
        url: str,
        html_content: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Result[SEOReport, Exception]:
        """
        Perform comprehensive SEO analysis.

        Args:
            url: The URL being analyzed
            html_content: Raw HTML content
            headers: HTTP response headers

        Returns:
            SEOReport with all check results
        """
        try:
            checks = []

            for check_id, check_fn in self._checks.items():
                try:
                    check = check_fn(url, html_content, headers or {})
                    checks.append(check)
                except Exception:
                    # Failed checks still get reported
                    checks.append(
                        SEOCheck(
                            check_id=check_id,
                            name=check_id.replace("_", " ").title(),
                            status="warning",
                            score=0,
                            message=f"Check failed to execute",
                            recommendation="Manual review required",
                        )
                    )

            # Calculate overall score
            if checks:
                overall_score = sum(c.score for c in checks) // len(checks)
            else:
                overall_score = 0

            report = SEOReport(
                url=url,
                overall_score=overall_score,
                checks=checks,
                metadata={
                    "checks_performed": len(checks),
                    "passed": len([c for c in checks if c.status == "pass"]),
                    "failed": len([c for c in checks if c.status == "fail"]),
                    "warnings": len([c for c in checks if c.status == "warning"]),
                },
            )

            return Result.ok(report)

        except Exception as e:
            return Result.err(e)

    def _check_title(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check title tag optimization."""
        title_match = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE)

        if not title_match:
            return SEOCheck(
                check_id="title",
                name="Title Tag",
                status="fail",
                score=0,
                message="Missing title tag",
                recommendation="Add a descriptive <title> tag (50-60 characters)",
            )

        title = title_match.group(1).strip()
        length = len(title)

        # Improved scoring with partial credit
        if length < 10:
            status, score, msg = "fail", 20, f"Title too short ({length} chars)"
        elif length < 30:
            status, score, msg = "warning", 60, f"Title could be longer ({length} chars)"
        elif length > 70:
            status, score, msg = "warning", 75, f"Title slightly long ({length} chars)"
        else:
            status, score, msg = "pass", 100, f"Title length optimal ({length} chars)"

        return SEOCheck(
            check_id="title",
            name="Title Tag",
            status=status,
            score=score,
            message=msg,
            recommendation="Keep title between 50-60 characters" if status != "pass" else "",
        )

    def _check_meta_description(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check meta description."""
        desc_match = re.search(
            r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']*)["\']',
            html,
            re.IGNORECASE,
        )

        if not desc_match:
            desc_match = re.search(
                r'<meta[^>]*content=["\']([^"\']*)["\'][^>]*name=["\']description["\']',
                html,
                re.IGNORECASE,
            )

        if not desc_match:
            return SEOCheck(
                check_id="meta_description",
                name="Meta Description",
                status="fail",
                score=0,
                message="Missing meta description",
                recommendation="Add a compelling meta description (150-160 characters)",
            )

        desc = desc_match.group(1).strip()
        length = len(desc)

        # Improved scoring with partial credit
        if length < 50:
            status, score, msg = " warning", 50, f"Description too short ({length} chars)"
        elif length < 120:
            status, score, msg = "warning", 75, f"Description could be longer ({length} chars)"
        elif length > 170:
            status, score, msg = "warning", 80, f"Description may be truncated ({length} chars)"
        else:
            status, score, msg = "pass", 100, f"Description length optimal ({length} chars)"

        return SEOCheck(
            check_id="meta_description",
            name="Meta Description",
            status=status,
            score=score,
            message=msg,
            recommendation="",
        )

    def _check_headings(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check heading structure."""
        h1_count = len(re.findall(r"<h1[^>]*>", html, re.IGNORECASE))
        h2_count = len(re.findall(r"<h2[^>]*>", html, re.IGNORECASE))

        issues = []
        if h1_count == 0:
            issues.append("Missing H1 tag")
        elif h1_count > 1:
            issues.append(f"Multiple H1 tags ({h1_count})")

        if h2_count == 0:
            issues.append("No H2 tags for structure")

        if issues:
            return SEOCheck(
                check_id="headings",
                name="Heading Structure",
                status="warning" if h1_count > 0 else "fail",
                score=50 if h1_count > 0 else 20,
                message="; ".join(issues),
                recommendation="Use single H1, logical H2-H6 hierarchy",
            )

        return SEOCheck(
            check_id="headings",
            name="Heading Structure",
            status="pass",
            score=100,
            message=f"Good heading structure (H1: {h1_count}, H2: {h2_count})",
        )

    def _check_image_alt(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check image alt tags."""
        img_tags = re.findall(r"<img[^>]*>", html, re.IGNORECASE)
        images_without_alt = 0

        for img in img_tags:
            if 'alt=""' in img or "alt=''" in img or "alt=" not in img:
                images_without_alt += 1

        if not img_tags:
            return SEOCheck(
                check_id="image_alt",
                name="Image Alt Tags",
                status="pass",
                score=100,
                message="No images on page",
            )

        if images_without_alt == 0:
            return SEOCheck(
                check_id="image_alt",
                name="Image Alt Tags",
                status="pass",
                score=100,
                message=f"All {len(img_tags)} images have alt text",
            )

        percentage = (images_without_alt / len(img_tags)) * 100
        return SEOCheck(
            check_id="image_alt",
            name="Image Alt Tags",
            status="warning" if percentage < 50 else "fail",
            score=int(100 - percentage),
            message=f"{images_without_alt}/{len(img_tags)} images missing alt text",
            recommendation="Add descriptive alt text to all images",
        )

    def _check_url_structure(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check URL structure."""
        issues = []

        if len(url) > 100:
            issues.append("URL too long")
        if "_" in url:
            issues.append("Uses underscores (use hyphens)")
        if url != url.lower():
            issues.append("Contains uppercase letters")
        if len(url.split("/")[-1].split("?")[0]) > 50:
            issues.append("Slug too long")

        if issues:
            return SEOCheck(
                check_id="url_structure",
                name="URL Structure",
                status="warning",
                score=60,
                message="; ".join(issues),
                recommendation="Use short, descriptive, lowercase URLs with hyphens",
            )

        return SEOCheck(
            check_id="url_structure",
            name="URL Structure",
            status="pass",
            score=100,
            message="URL structure is SEO-friendly",
        )

    def _check_internal_links(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check internal linking."""
        internal_links = len(
            re.findall(r'href=["\']/(?!/)[^"\']*["\']', html, re.IGNORECASE)
        )

        # Improved scoring with partial credit
        if internal_links == 0:
            status, score, msg = "warning", 30, f"No internal links found"
        elif internal_links < 3:
            status, score, msg = "warning", 60, f"Only {internal_links} internal links found"
        elif internal_links < 5:
            status, score, msg = "warning", 80, f"{internal_links} internal links (add more for better structure)"
        else:
            status, score, msg = "pass", 100, f"Good internal linking ({internal_links} links)"

        return SEOCheck(
            check_id="internal_links",
            name="Internal Linking",
            status=status,
            score=score,
            message=msg,
            recommendation="Add more internal links (target: 5-10 per page)" if status != "pass" else "",
        )

    def _check_mobile_friendly(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check mobile friendliness signals."""
        viewport = re.search(
            r'<meta[^>]*name=["\']viewport["\']', html, re.IGNORECASE
        )

        if not viewport:
            return SEOCheck(
                check_id="mobile_friendly",
                name="Mobile Friendliness",
                status="fail",
                score=20,
                message="Missing viewport meta tag",
                recommendation="Add: <meta name='viewport' content='width=device-width, initial-scale=1'>",
            )

        return SEOCheck(
            check_id="mobile_friendly",
            name="Mobile Friendliness",
            status="pass",
            score=100,
            message="Viewport meta tag present",
        )

    def _check_page_speed(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check page speed indicators."""
        # Count resource-heavy elements
        scripts = len(re.findall(r"<script", html, re.IGNORECASE))
        styles = len(re.findall(r"<link[^>]*stylesheet", html, re.IGNORECASE))
        images = len(re.findall(r"<img", html, re.IGNORECASE))

        score = 100
        issues = []

        if scripts > 10:
            score -= 20
            issues.append(f"Many scripts ({scripts})")
        if styles > 5:
            score -= 10
            issues.append(f"Many stylesheets ({styles})")
        if images > 20:
            score -= 10
            issues.append(f"Many images ({images})")

        if issues:
            return SEOCheck(
                check_id="page_speed",
                name="Page Speed Indicators",
                status="warning",
                score=score,
                message="; ".join(issues),
                recommendation="Minimize render-blocking resources",
            )

        return SEOCheck(
            check_id="page_speed",
            name="Page Speed Indicators",
            status="pass",
            score=100,
            message="Good resource count (scripts, styles, images)",
        )

    def _check_content_quality(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check content quality signals."""
        # Remove HTML tags to get text content
        text = re.sub(r"<[^>]+>", " ", html)
        word_count = len(text.split())

        # Improved scoring with partial credit
        if word_count < 100:
            status, score, msg = "warning", 30, f"Very low word count ({word_count} words)"
        elif word_count < 300:
            status, score, msg = "warning", 60, f"Low word count ({word_count} words)"
        elif word_count < 500:
            status, score, msg = "warning", 80, f"Moderate content length ({word_count} words)"
        else:
            status, score, msg = "pass", 100, f"Good content length ({word_count} words)"

        return SEOCheck(
            check_id="content_quality",
            name="Content Quality",
            status=status,
            score=score,
            message=msg,
            recommendation="Add more content (target: 500+ words)" if status != "pass" else "",
        )

    def _check_schema_markup(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check Schema.org markup."""
        schema = re.search(
            r'type=["\']application/ld\+json["\']', html, re.IGNORECASE
        ) or re.search(r"@context[^>]*schema\.org", html, re.IGNORECASE)

        if not schema:
            return SEOCheck(
                check_id="schema_markup",
                name="Schema.org Markup",
                status="warning",
                score=70,  # Increased from 60 - not critical but recommended
                message="No Schema.org markup detected",
                recommendation="Add JSON-LD structured data for rich snippets",
            )

        return SEOCheck(
            check_id="schema_markup",
            name="Schema.org Markup",
            status="pass",
            score=100,
            message="Schema.org markup present",
        )

    def _check_social_tags(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check social meta tags (Open Graph, Twitter)."""
        og_tags = len(re.findall(r'<meta[^>]*property=["\']og:', html, re.IGNORECASE))
        twitter_tags = len(
            re.findall(r'<meta[^>]*name=["\']twitter:', html, re.IGNORECASE)
        )

        # Improved scoring with partial credit
        if og_tags == 0 and twitter_tags == 0:
            return SEOCheck(
                check_id="social_tags",
                name="Social Meta Tags",
                status="warning",
                score=60,  # Increased from 50
                message="No Open Graph or Twitter Card tags",
                recommendation="Add social meta tags for better sharing",
            )
        elif og_tags > 0 and twitter_tags == 0:
            return SEOCheck(
                check_id="social_tags",
                name="Social Meta Tags",
                status="warning",
                score=85,
                message=f"Only OG tags present ({og_tags}), missing Twitter",
                recommendation="Add Twitter Card tags for complete social coverage",
            )
        elif og_tags == 0 and twitter_tags > 0:
            return SEOCheck(
                check_id="social_tags",
                name="Social Meta Tags",
                status="warning",
                score=85,
                message=f"Only Twitter tags present ({twitter_tags}), missing OG",
                recommendation="Add Open Graph tags for complete social coverage",
            )

        return SEOCheck(
            check_id="social_tags",
            name="Social Meta Tags",
            status="pass",
            score=100,
            message=f"Social tags present (OG: {og_tags}, Twitter: {twitter_tags})",
        )

    def _check_canonical(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check canonical tag."""
        canonical = re.search(
            r'<link[^>]*rel=["\']canonical["\']', html, re.IGNORECASE
        )

        if not canonical:
            return SEOCheck(
                check_id="canonical",
                name="Canonical Tag",
                status="warning",
                score=70,
                message="No canonical tag found",
                recommendation="Add canonical tag to prevent duplicate content issues",
            )

        return SEOCheck(
            check_id="canonical",
            name="Canonical Tag",
            status="pass",
            score=100,
            message="Canonical tag present",
        )

    def _check_robots_meta(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check robots meta tag."""
        robots = re.search(
            r'<meta[^>]*name=["\']robots["\']', html, re.IGNORECASE
        )

        # Not required but good to note
        if not robots:
            return SEOCheck(
                check_id="robots_meta",
                name="Robots Meta",
                status="pass",
                score=90,
                message="No robots meta tag (defaults to index,follow)",
            )

        return SEOCheck(
            check_id="robots_meta",
            name="Robots Meta",
            status="pass",
            score=100,
            message="Robots meta tag present",
        )

    def _check_sitemap(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check for sitemap reference."""
        sitemap = re.search(r'sitemap\.xml', html, re.IGNORECASE)

        # Can't really detect from single page, assume warning
        return SEOCheck(
            check_id="sitemap",
            name="XML Sitemap",
            status="warning",
            score=70,
            message="Ensure XML sitemap exists at /sitemap.xml",
            recommendation="Submit sitemap to Google Search Console",
        )

    def _check_ssl(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check SSL/HTTPS."""
        if url.startswith("https://"):
            return SEOCheck(
                check_id="ssl",
                name="SSL/HTTPS",
                status="pass",
                score=100,
                message="HTTPS enabled",
            )

        return SEOCheck(
            check_id="ssl",
            name="SSL/HTTPS",
            status="fail",
            score=0,
            message="Not using HTTPS",
            recommendation="Enable SSL certificate and redirect HTTP to HTTPS",
        )

    def _check_freshness(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check content freshness signals."""
        # Look for date indicators
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # ISO date
            r'\d{1,2}/\d{1,2}/\d{4}',  # US date
        ]

        has_date = any(re.search(p, html) for p in date_patterns)

        if has_date:
            return SEOCheck(
                check_id="freshness",
                name="Content Freshness",
                status="pass",
                score=100,
                message="Date indicators found (content appears current)",
            )

        return SEOCheck(
            check_id="freshness",
            name="Content Freshness",
            status="warning",
            score=70,
            message="No date indicators found",
            recommendation="Add last-updated dates to show content freshness",
        )

    def _check_keyword_usage(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check keyword usage in key elements."""
        # Extract text content
        text = re.sub(r"<[^>]+>", " ", html).lower()

        # Get title and h1 for keyword analysis
        title_match = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE)
        title = title_match.group(1).lower() if title_match else ""

        h1_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
        h1 = re.sub(r"<[^>]+>", "", h1_match.group(1)).lower() if h1_match else ""

        # Simple keyword check - look for common words in title, h1, and content
        title_words = set(title.split())
        h1_words = set(h1.split())
        content_words = set(text.split())

        common_words = title_words & h1_words & content_words
        common_words -= {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for"}

        if len(common_words) >= 2:
            return SEOCheck(
                check_id="keyword_usage",
                name="Keyword Usage",
                status="pass",
                score=100,
                message=f"Consistent keyword usage across title, H1, and content",
            )

        return SEOCheck(
            check_id="keyword_usage",
            name="Keyword Usage",
            status="warning",
            score=60,
            message="Limited keyword consistency",
            recommendation="Ensure main keywords appear in title, H1, and body",
        )

    def _check_duplicate_content(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check for duplicate content indicators."""
        canonical = re.search(
            r'<link[^>]*rel=["\']canonical["\'][^>]*href=["\']([^"\']*)["\']',
            html,
            re.IGNORECASE,
        )

        if canonical:
            canonical_url = canonical.group(1)
            if canonical_url != url and canonical_url != url.rstrip("/"):
                return SEOCheck(
                    check_id="duplicate_content",
                    name="Duplicate Content",
                    status="pass",
                    score=100,
                    message=f"Canonical points to: {canonical_url}",
                )

        return SEOCheck(
            check_id="duplicate_content",
            name="Duplicate Content",
            status="warning",
            score=80,
            message="No canonical tag for duplicate prevention",
            recommendation="Add canonical tag if content appears on multiple URLs",
        )

    def _check_broken_links(
        self, url: str, html: str, headers: Dict[str, str]
    ) -> SEOCheck:
        """Check for broken link indicators."""
        # Can't actually check if links are broken without HTTP requests
        # Just check for empty or suspicious links
        empty_links = len(re.findall(r'href=["\']#["\']', html, re.IGNORECASE))
        placeholder_links = len(
            re.findall(r'href=["\']javascript:void\(0\)["\']', html, re.IGNORECASE)
        )

        if empty_links > 5 or placeholder_links > 0:
            return SEOCheck(
                check_id="broken_links",
                name="Link Health",
                status="warning",
                score=70,
                message=f"{empty_links} empty hashes, {placeholder_links} placeholders",
                recommendation="Replace placeholder links with actual URLs",
            )

        return SEOCheck(
            check_id="broken_links",
            name="Link Health",
            status="pass",
            score=100,
            message="No obvious broken link indicators",
        )

    def _check_redirects(self, url: str, html: str, headers: Dict[str, str]) -> SEOCheck:
        """Check redirect indicators in headers."""
        redirect_chain = headers.get("X-Redirect-Count", "0")

        if int(redirect_chain) > 2:
            return SEOCheck(
                check_id="redirects",
                name="Redirect Chain",
                status="warning",
                score=50,
                message=f"Long redirect chain ({redirect_chain} hops)",
                recommendation="Minimize redirects (target: 0-1 hops)",
            )

        return SEOCheck(
            check_id="redirects",
            name="Redirect Chain",
            status="pass",
            score=100,
            message="No redirect chain issues detected",
        )
