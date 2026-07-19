"""
runtime/plugins/seo_plugins.py
SEO analysis plugins.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from runtime.plugins.plugin_base import PluginType, SEOPlugin, PluginMetadata, register_plugin
from runtime.interfaces import Result


class CoreSEOPlugin(SEOPlugin):
    """Core SEO analysis plugin with 20+ checks."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="core_seo_analyzer",
            version="1.0.0",
            plugin_type=PluginType.SEO,
            description="Core SEO analysis with 20+ automated checks",
            author="ALIEN",
            dependencies=[],
            config_schema={
                "checks_to_run": {"type": "array", "items": {"type": "string"}, "required": False},
                "min_score": {"type": "integer", "required": False, "default": 70},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_checks(self) -> Dict[str, Callable]:
        from runtime.seo.analyzer import SEOAnalyzer
        analyzer = SEOAnalyzer()
        return analyzer._checks

    def get_dependencies(self) -> List[str]:
        return []


class MedicalSEOPlugin(SEOPlugin):
    """Medical/healthcare specific SEO plugin for YMYL compliance."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="medical_seo_analyzer",
            version="1.0.0",
            plugin_type=PluginType.SEO,
            description="Medical/healthcare YMYL SEO compliance checks",
            author="ALIEN",
            dependencies=["core_seo_analyzer"],
            config_schema={
                "require_author_credentials": {"type": "boolean", "required": False, "default": True},
                "require_medical_disclaimer": {"type": "boolean", "required": False, "default": True},
                "require_citations": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_checks(self) -> Dict[str, Callable]:
        import re

        def check_medical_author(html: str, **kwargs) -> Result[Dict, Exception]:
            author_patterns = [
                r'class=["\']author["\']',
                r'itemprop=["\']author["\']',
                r'rel=["\']author["\']',
            ]
            has_author = any(re.search(p, html, re.IGNORECASE) for p in author_patterns)

            return Result.ok({
                "check_id": "medical_author",
                "name": "Medical Author Credentials",
                "status": "pass" if has_author else "warning",
                "score": 100 if has_author else 50,
                "message": "Author credentials found" if has_author else "No author credentials detected",
                "recommendation": "Add author markup with medical credentials" if not has_author else "",
            })

        def check_medical_disclaimer(html: str, **kwargs) -> Result[Dict, Exception]:
            disclaimer_patterns = [
                r'medical disclaimer',
                r'not a substitute for professional',
                r'consult.*healthcare',
                r'educational purposes only',
            ]
            has_disclaimer = any(re.search(p, html, re.IGNORECASE) for p in disclaimer_patterns)

            return Result.ok({
                "check_id": "medical_disclaimer",
                "name": "Medical Disclaimer",
                "status": "pass" if has_disclaimer else "fail",
                "score": 100 if has_disclaimer else 0,
                "message": "Medical disclaimer present" if has_disclaimer else "Missing medical disclaimer",
                "recommendation": "Add medical disclaimer for YMYL content" if not has_disclaimer else "",
            })

        def check_medical_citations(html: str, **kwargs) -> Result[Dict, Exception]:
            citation_patterns = [
                r'\[[\d,\s]+\]',
                r'doi:',
                r'pubmed',
                r'clinicaltrials\.gov',
            ]
            has_citations = any(re.search(p, html, re.IGNORECASE) for p in citation_patterns)

            return Result.ok({
                "check_id": "medical_citations",
                "name": "Medical Citations",
                "status": "pass" if has_citations else "warning",
                "score": 100 if has_citations else 60,
                "message": "Citations found" if has_citations else "No medical citations detected",
                "recommendation": "Add citations to peer-reviewed sources" if not has_citations else "",
            })

        return {
            "medical_author": check_medical_author,
            "medical_disclaimer": check_medical_disclaimer,
            "medical_citations": check_medical_citations,
        }

    def get_dependencies(self) -> List[str]:
        return ["core_seo_analyzer"]


class LocalSEOPlugin(SEOPlugin):
    """Local SEO plugin for medical clinics."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="local_seo_analyzer",
            version="1.0.0",
            plugin_type=PluginType.SEO,
            description="Local SEO analysis for medical clinics",
            author="ALIEN",
            dependencies=["core_seo_analyzer"],
            config_schema={
                "require_nap": {"type": "boolean", "required": False, "default": True},
                "require_google_business": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_checks(self) -> Dict[str, Callable]:
        import re

        def check_nap_consistency(html: str, **kwargs) -> Result[Dict, Exception]:
            phone_pattern = r'[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[(]?[0-9]{1,3}[)]?[-\s\.]?[0-9]{4,6}'
            address_pattern = r'\d+\s+[A-Za-z\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr)'

            has_phone = bool(re.search(phone_pattern, html))
            has_address = bool(re.search(address_pattern, html, re.IGNORECASE))

            return Result.ok({
                "check_id": "local_nap",
                "name": "NAP Consistency",
                "status": "pass" if has_phone and has_address else "warning",
                "score": 100 if has_phone and has_address else 60,
                "message": f"Phone: {'Yes' if has_phone else 'No'}, Address: {'Yes' if has_address else 'No'}",
                "recommendation": "Ensure consistent NAP across all pages" if not (has_phone and has_address) else "",
            })

        def check_local_business_schema(html: str, **kwargs) -> Result[Dict, Exception]:
            local_business = bool(re.search(r'LocalBusiness|MedicalBusiness|Physician', html, re.IGNORECASE))

            return Result.ok({
                "check_id": "local_business_schema",
                "name": "LocalBusiness Schema",
                "status": "pass" if local_business else "warning",
                "score": 100 if local_business else 50,
                "message": "LocalBusiness schema present" if local_business else "Missing LocalBusiness schema",
                "recommendation": "Add LocalBusiness/MedicalBusiness schema markup" if not local_business else "",
            })

        return {
            "local_nap": check_nap_consistency,
            "local_business_schema": check_local_business_schema,
        }

    def get_dependencies(self) -> List[str]:
        return ["core_seo_analyzer"]


class TechnicalSEOPlugin(SEOPlugin):
    """Technical SEO plugin for crawlability and indexing."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="technical_seo_analyzer",
            version="1.0.0",
            plugin_type=PluginType.SEO,
            description="Technical SEO checks for crawlability and indexing",
            author="ALIEN",
            dependencies=["core_seo_analyzer"],
            config_schema={
                "check_sitemap": {"type": "boolean", "required": False, "default": True},
                "check_robots": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_checks(self) -> Dict[str, Callable]:
        import re

        def check_crawlability(html: str, **kwargs) -> Result[Dict, Exception]:
            # Check for noindex
            noindex = bool(re.search(r'<meta[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', html, re.IGNORECASE))

            # Check for canonical
            canonical = bool(re.search(r'<link[^>]*rel=["\']canonical["\']', html, re.IGNORECASE))

            return Result.ok({
                "check_id": "crawlability",
                "name": "Crawlability",
                "status": "fail" if noindex else "pass",
                "score": 0 if noindex else 100,
                "message": "Page marked as noindex" if noindex else "Page is crawlable",
                "recommendation": "Remove noindex meta tag" if noindex else "",
            })

        def check_sitemap(html: str, **kwargs) -> Result[Dict, Exception]:
            # This would typically be checked via separate HTTP request
            return Result.ok({
                "check_id": "sitemap",
                "name": "XML Sitemap",
                "status": "warning",
                "score": 50,
                "message": "Sitemap check requires HTTP request",
                "recommendation": "Ensure sitemap.xml exists and is submitted to search consoles",
            })

        def check_robots_txt(html: str, **kwargs) -> Result[Dict, Exception]:
            return Result.ok({
                "check_id": "robots_txt",
                "name": "Robots.txt",
                "status": "warning",
                "score": 50,
                "message": "Robots.txt check requires HTTP request",
                "recommendation": "Ensure robots.txt allows crawling of important pages",
            })

        return {
            "crawlability": check_crawlability,
            "sitemap": check_sitemap,
            "robots_txt": check_robots_txt,
        }

    def get_dependencies(self) -> List[str]:
        return ["core_seo_analyzer"]


def register_seo_plugins(registry) -> int:
    """Register all SEO plugins."""
    count = 0
    for plugin_class in [CoreSEOPlugin, MedicalSEOPlugin, LocalSEOPlugin, TechnicalSEOPlugin]:
        if registry.register(plugin_class):
            count += 1
    return count


# Auto-register
register_plugin(CoreSEOPlugin)
register_plugin(MedicalSEOPlugin)
register_plugin(LocalSEOPlugin)
register_plugin(TechnicalSEOPlugin)