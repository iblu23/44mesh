"""
runtime/structured_data/generator.py
Schema.org JSON-LD generator.

System 14: Structured Data Engine
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.structured_data.types import SchemaTypes


class SchemaGenerator:
    """
    Schema.org JSON-LD structured data generator.

    Generates structured data for:
    - Articles
    - FAQ pages
    - How-to guides
    - Organizations
    - Products
    - Breadcrumbs
    """

    def __init__(self) -> None:
        self._types = SchemaTypes()

    def generate_article(
        self,
        headline: str,
        author: str,
        date_published: str,
        image_url: str,
        description: str = "",
        date_modified: Optional[str] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """Generate Article schema."""
        try:
            article = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": headline,
                "author": {
                    "@type": "Person",
                    "name": author,
                },
                "datePublished": date_published,
                "image": image_url,
            }

            if description:
                article["description"] = description

            if date_modified:
                article["dateModified"] = date_modified

            return Result.ok(article)

        except Exception as e:
            return Result.err(e)

    def generate_faq(
        self,
        questions: List[Dict[str, str]],  # {question, answer}
    ) -> Result[Dict[str, Any], Exception]:
        """Generate FAQPage schema."""
        try:
            main_entity = []
            for qa in questions:
                main_entity.append({
                    "@type": "Question",
                    "name": qa.get("question", ""),
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": qa.get("answer", ""),
                    },
                })

            faq = {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": main_entity,
            }

            return Result.ok(faq)

        except Exception as e:
            return Result.err(e)

    def generate_howto(
        self,
        name: str,
        description: str,
        steps: List[Dict[str, str]],  # {name, text, image (optional)}
        total_time: Optional[str] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """Generate HowTo schema."""
        try:
            step_list = []
            for i, step in enumerate(steps, 1):
                step_obj = {
                    "@type": "HowToStep",
                    "position": i,
                    "name": step.get("name", f"Step {i}"),
                    "text": step.get("text", ""),
                }
                if "image" in step:
                    step_obj["image"] = step["image"]
                step_list.append(step_obj)

            howto = {
                "@context": "https://schema.org",
                "@type": "HowTo",
                "name": name,
                "description": description,
                "step": step_list,
            }

            if total_time:
                howto["totalTime"] = total_time

            return Result.ok(howto)

        except Exception as e:
            return Result.err(e)

    def generate_organization(
        self,
        name: str,
        url: str,
        logo: str,
        description: str = "",
        social_links: Optional[List[str]] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """Generate Organization schema."""
        try:
            org = {
                "@context": "https://schema.org",
                "@type": "Organization",
                "name": name,
                "url": url,
                "logo": logo,
            }

            if description:
                org["description"] = description

            if social_links:
                org["sameAs"] = social_links

            return Result.ok(org)

        except Exception as e:
            return Result.err(e)

    def generate_breadcrumbs(
        self,
        items: List[Dict[str, str]],  # {name, item (URL)}
    ) -> Result[Dict[str, Any], Exception]:
        """Generate BreadcrumbList schema."""
        try:
            item_list = []
            for i, item in enumerate(items, 1):
                item_list.append({
                    "@type": "ListItem",
                    "position": i,
                    "name": item.get("name", ""),
                    "item": item.get("item", ""),
                })

            breadcrumbs = {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": item_list,
            }

            return Result.ok(breadcrumbs)

        except Exception as e:
            return Result.err(e)

    def generate_product(
        self,
        name: str,
        description: str,
        image: str,
        brand: str,
        price: str,
        currency: str,
        availability: str = "InStock",
    ) -> Result[Dict[str, Any], Exception]:
        """Generate Product schema with Offer."""
        try:
            product = {
                "@context": "https://schema.org",
                "@type": "Product",
                "name": name,
                "description": description,
                "image": image,
                "brand": {
                    "@type": "Brand",
                    "name": brand,
                },
                "offers": {
                    "@type": "Offer",
                    "price": price,
                    "priceCurrency": currency,
                    "availability": f"https://schema.org/{availability}",
                },
            }

            return Result.ok(product)

        except Exception as e:
            return Result.err(e)

    def to_json_ld(self, schema: Dict[str, Any]) -> str:
        """Convert schema to JSON-LD string for HTML embedding."""
        return json.dumps(schema, indent=2)

    def wrap_in_script_tag(self, json_ld: str) -> str:
        """Wrap JSON-LD in script tag for HTML."""
        return f'<script type="application/ld+json">\n{json_ld}\n</script>'
