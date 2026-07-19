"""
runtime/structured_data/types.py
Schema.org type definitions.

System 14: Structured Data Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SchemaProperty:
    """Schema.org property definition."""

    name: str
    expected_types: List[str]
    required: bool = False
    description: str = ""


class SchemaTypes:
    """
    Schema.org structured data types.

    Defines common schema types and their properties
    for rich snippet generation.
    """

    # Article schema properties
    ARTICLE_PROPERTIES = [
        SchemaProperty("headline", ["Text"], True, "Article title"),
        SchemaProperty("description", ["Text"], False, "Article summary"),
        SchemaProperty("author", ["Person", "Organization"], True, "Article author"),
        SchemaProperty("datePublished", ["Date", "DateTime"], True, "Publication date"),
        SchemaProperty("dateModified", ["Date", "DateTime"], False, "Last modified date"),
        SchemaProperty("image", ["URL", "ImageObject"], True, "Featured image"),
        SchemaProperty("publisher", ["Organization"], True, "Publishing organization"),
    ]

    # FAQ schema properties
    FAQ_PROPERTIES = [
        SchemaProperty("mainEntity", ["Question"], True, "List of Q&A pairs"),
    ]

    # HowTo schema properties
    HOWTO_PROPERTIES = [
        SchemaProperty("name", ["Text"], True, "How-to title"),
        SchemaProperty("description", ["Text"], True, "How-to description"),
        SchemaProperty("step", ["HowToStep"], True, "List of steps"),
        SchemaProperty("totalTime", ["Duration"], False, "Total time required"),
        SchemaProperty("estimatedCost", ["MonetaryAmount"], False, "Estimated cost"),
    ]

    # Organization schema properties
    ORGANIZATION_PROPERTIES = [
        SchemaProperty("name", ["Text"], True, "Organization name"),
        SchemaProperty("url", ["URL"], True, "Website URL"),
        SchemaProperty("logo", ["URL", "ImageObject"], True, "Logo URL"),
        SchemaProperty("description", ["Text"], False, "Organization description"),
        SchemaProperty("sameAs", ["URL"], False, "Social media profiles"),
    ]

    # Product schema properties
    PRODUCT_PROPERTIES = [
        SchemaProperty("name", ["Text"], True, "Product name"),
        SchemaProperty("description", ["Text"], False, "Product description"),
        SchemaProperty("image", ["URL", "ImageObject"], False, "Product image"),
        SchemaProperty("brand", ["Brand", "Organization"], False, "Product brand"),
        SchemaProperty("offers", ["Offer"], False, "Pricing and availability"),
    ]

    @classmethod
    def get_properties(cls, schema_type: str) -> List[SchemaProperty]:
        """Get properties for a schema type."""
        type_map = {
            "Article": cls.ARTICLE_PROPERTIES,
            "FAQPage": cls.FAQ_PROPERTIES,
            "HowTo": cls.HOWTO_PROPERTIES,
            "Organization": cls.ORGANIZATION_PROPERTIES,
            "Product": cls.PRODUCT_PROPERTIES,
        }
        return type_map.get(schema_type, [])

    @classmethod
    def get_required_properties(cls, schema_type: str) -> List[str]:
        """Get required property names for a schema type."""
        props = cls.get_properties(schema_type)
        return [p.name for p in props if p.required]

    @classmethod
    def list_available_types(cls) -> List[str]:
        """List all available schema types."""
        return [
            "Article",
            "FAQPage",
            "HowTo",
            "Organization",
            "Product",
            "BreadcrumbList",
            "WebSite",
            "Person",
            "Event",
            "LocalBusiness",
            "Review",
            "AggregateRating",
        ]
