"""
runtime/seo/metadata.py
Meta tag optimization.

System 09: SEO Intelligence Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class MetaTagSet:
    """Complete set of optimized meta tags."""

    title: str
    description: str
    canonical: str = ""
    robots: str = "index, follow"
    og_title: str = ""
    og_description: str = ""
    og_image: str = ""
    og_type: str = "website"
    twitter_card: str = "summary_large_image"
    twitter_title: str = ""
    twitter_description: str = ""
    twitter_image: str = ""
    viewport: str = "width=device-width, initial-scale=1"
    charset: str = "UTF-8"
    extra_tags: Dict[str, str] = field(default_factory=dict)


class MetaTagOptimizer:
    """
    Meta tag optimization for SEO.

    Generates optimized:
    - Title tags
    - Meta descriptions
    - Open Graph tags
    - Twitter Card tags
    - Canonical tags
    - Robots directives
    """

    def __init__(self) -> None:
        self._brand_name = ""

    def set_brand(self, brand: str) -> None:
        """Set brand name for title optimization."""
        self._brand_name = brand

    def optimize_title(
        self,
        page_title: str,
        max_length: int = 60,
        include_brand: bool = True,
    ) -> Result[str, Exception]:
        """
        Optimize page title.

        Best practices:
        - 50-60 characters
        - Brand at end (optional)
        - Primary keyword near start
        """
        try:
            title = page_title.strip()

            # Truncate if too long
            if len(title) > max_length:
                title = title[:max_length - 3].rsplit(" ", 1)[0] + "..."

            # Add brand if space permits
            if include_brand and self._brand_name:
                brand_suffix = f" | {self._brand_name}"
                if len(title) + len(brand_suffix) <= max_length:
                    title += brand_suffix

            return Result.ok(title)

        except Exception as e:
            return Result.err(e)

    def optimize_description(
        self,
        content_summary: str,
        max_length: int = 160,
        call_to_action: Optional[str] = None,
    ) -> Result[str, Exception]:
        """
        Optimize meta description.

        Best practices:
        - 150-160 characters
        - Compelling call-to-action
        - Include primary keyword
        """
        try:
            desc = content_summary.strip()

            # Clean up
            desc = " ".join(desc.split())  # Normalize whitespace

            # Truncate if needed
            if len(desc) > max_length:
                desc = desc[:max_length - 3].rsplit(" ", 1)[0] + "..."

            # Add CTA if space permits
            if call_to_action:
                cta = f" {call_to_action}"
                if len(desc) + len(cta) <= max_length:
                    desc += cta

            return Result.ok(desc)

        except Exception as e:
            return Result.err(e)

    def generate_open_graph(
        self,
        title: str,
        description: str,
        url: str,
        image: str,
        site_name: str = "",
        og_type: str = "website",
    ) -> Result[Dict[str, str], Exception]:
        """Generate Open Graph meta tags."""
        try:
            tags = {
                "og:title": title,
                "og:description": description,
                "og:url": url,
                "og:image": image,
                "og:type": og_type,
            }

            if site_name:
                tags["og:site_name"] = site_name

            return Result.ok(tags)

        except Exception as e:
            return Result.err(e)

    def generate_twitter_cards(
        self,
        title: str,
        description: str,
        image: str,
        card_type: str = "summary_large_image",
        site_handle: str = "",
    ) -> Result[Dict[str, str], Exception]:
        """Generate Twitter Card meta tags."""
        try:
            tags = {
                "twitter:card": card_type,
                "twitter:title": title,
                "twitter:description": description,
                "twitter:image": image,
            }

            if site_handle:
                tags["twitter:site"] = site_handle

            return Result.ok(tags)

        except Exception as e:
            return Result.err(e)

    def generate_canonical(
        self,
        url: str,
        preferred_version: Optional[str] = None,
    ) -> Result[str, Exception]:
        """Generate canonical URL."""
        try:
            canonical = preferred_version or url

            # Remove tracking parameters
            canonical = canonical.split("?")[0]
            canonical = canonical.split("#")[0]

            # Ensure trailing slash consistency
            # (could be configured either way)

            return Result.ok(canonical)

        except Exception as e:
            return Result.err(e)

    def generate_robots_directive(
        self,
        index: bool = True,
        follow: bool = True,
        no_archive: bool = False,
        no_snippet: bool = False,
    ) -> Result[str, Exception]:
        """Generate robots meta directive."""
        try:
            directives = []

            directives.append("index" if index else "noindex")
            directives.append("follow" if follow else "nofollow")

            if no_archive:
                directives.append("noarchive")
            if no_snippet:
                directives.append("nosnippet")

            return Result.ok(", ".join(directives))

        except Exception as e:
            return Result.err(e)

    def generate_complete_set(
        self,
        page_data: Dict[str, Any],
    ) -> Result[MetaTagSet, Exception]:
        """
        Generate complete optimized meta tag set.

        Args:
            page_data: Dictionary with keys:
                - title: Page title
                - description: Content summary
                - url: Page URL
                - image: Featured image URL
                - site_name: Website name
                - brand: Brand name
        """
        try:
            # Set brand if provided
            if "brand" in page_data:
                self.set_brand(page_data["brand"])

            # Optimize title
            title_result = self.optimize_title(page_data.get("title", ""))
            title = title_result.value or page_data.get("title", "")

            # Optimize description
            desc_result = self.optimize_description(
                page_data.get("description", "")
            )
            description = desc_result.value or page_data.get("description", "")

            # Generate canonical
            canonical_result = self.generate_canonical(page_data.get("url", ""))
            canonical = canonical_result.value or page_data.get("url", "")

            # Generate Open Graph
            og_result = self.generate_open_graph(
                title=title,
                description=description,
                url=page_data.get("url", ""),
                image=page_data.get("image", ""),
                site_name=page_data.get("site_name", ""),
            )
            og_tags = og_result.value or {}

            # Generate Twitter Cards
            twitter_result = self.generate_twitter_cards(
                title=title,
                description=description,
                image=page_data.get("image", ""),
            )
            twitter_tags = twitter_result.value or {}

            return Result.ok(
                MetaTagSet(
                    title=title,
                    description=description,
                    canonical=canonical,
                    og_title=og_tags.get("og:title", title),
                    og_description=og_tags.get("og:description", description),
                    og_image=og_tags.get("og:image", ""),
                    og_type=og_tags.get("og:type", "website"),
                    twitter_title=twitter_tags.get("twitter:title", title),
                    twitter_description=twitter_tags.get(
                        "twitter:description", description
                    ),
                    twitter_image=twitter_tags.get("twitter:image", ""),
                    extra_tags={**og_tags, **twitter_tags},
                )
            )

        except Exception as e:
            return Result.err(e)

    def to_html(self, meta_set: MetaTagSet) -> str:
        """Convert MetaTagSet to HTML meta tags."""
        lines = [
            f'<title>{meta_set.title}</title>',
            f'<meta name="description" content="{meta_set.description}">',
            f'<meta charset="{meta_set.charset}">',
            f'<meta name="viewport" content="{meta_set.viewport}">',
            f'<meta name="robots" content="{meta_set.robots}">',
        ]

        if meta_set.canonical:
            lines.append(
                f'<link rel="canonical" href="{meta_set.canonical}">'
            )

        # Open Graph
        if meta_set.og_title:
            lines.append(f'<meta property="og:title" content="{meta_set.og_title}">')
        if meta_set.og_description:
            lines.append(
                f'<meta property="og:description" content="{meta_set.og_description}">'
            )
        if meta_set.og_image:
            lines.append(f'<meta property="og:image" content="{meta_set.og_image}">')
        if meta_set.og_type:
            lines.append(f'<meta property="og:type" content="{meta_set.og_type}">')

        # Twitter
        if meta_set.twitter_card:
            lines.append(
                f'<meta name="twitter:card" content="{meta_set.twitter_card}">'
            )
        if meta_set.twitter_title:
            lines.append(
                f'<meta name="twitter:title" content="{meta_set.twitter_title}">'
            )

        return "\n".join(lines)
