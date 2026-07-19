"""
runtime/polish/brand_consistency.py
System 16 — Visual & Brand Consistency Engine.

Design token audit, contrast, typography, icon consistency.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


def compute_contrast_ratio(hex_fg: str, hex_bg: str) -> Optional[float]:
    """Compute WCAG relative luminance contrast ratio between two hex colours.

    Returns a float ≥ 1.0 (e.g. 4.5 for AA normal text) or None on bad input.
    """

    def _srgb_to_linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    def _luminance(hex_color: str) -> float:
        h = hex_color.lstrip("#")
        if len(h) != 6:
            return 0.0
        try:
            r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
        except ValueError:
            return 0.0
        return 0.2126 * _srgb_to_linear(r) + 0.7152 * _srgb_to_linear(g) + 0.0722 * _srgb_to_linear(b)

    l1 = _luminance(hex_fg)
    l2 = _luminance(hex_bg)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    if darker == 0:
        return None
    return (lighter + 0.05) / (darker + 0.05)


def verify_8px_spacing(values: List[int]) -> Dict[str, Any]:
    """Verify that spacing values are multiples of 8px grid."""
    violations = []
    for v in values:
        if v % 8 != 0:
            violations.append({"value": v, "nearest_multiple": round(v / 8) * 8})
    return {
        "total_checked": len(values),
        "violations": violations,
        "passed": len(violations) == 0,
    }


def verify_brand_consistency(
    tokens: Dict[str, Any],
    brand_rules: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Audit a token dict against brand consistency rules.

    Parameters
    ----------
    tokens : dict
        Key-value pairs of design tokens (colours, fonts, spacing, etc.).
    brand_rules : dict, optional
        Expected token values. If None, uses a sensible default for ALIEN branding.

    Returns
    -------
    dict with ``passed``, ``mismatches``, and ``total_checked``.
    """
    if brand_rules is None:
        brand_rules = {
            "primary_colour": "#2E192B",
            "background_colour": "#FFFDFA",
            "font_family_heading": "Inter",
            "font_family_body": "Inter",
            "border_radius": "16px",
        }

    mismatches: List[Dict[str, Any]] = []
    for key, expected in brand_rules.items():
        actual = tokens.get(key)
        if actual is None:
            mismatches.append({"token": key, "expected": expected, "actual": None, "reason": "missing"})
        elif str(actual) != str(expected):
            mismatches.append({"token": key, "expected": expected, "actual": actual, "reason": "mismatch"})

    return {
        "total_checked": len(brand_rules),
        "mismatches": mismatches,
        "passed": len(mismatches) == 0,
    }
