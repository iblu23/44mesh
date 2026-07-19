"""
runtime/performance/resource_hints.py
Resource Hint Orchestrator with Speculation Rules API integration.

Orchestrates preconnect, preload, prefetch, and prerender hints for optimal
resource loading. Integrates with Speculation Rules API for predictive
prefetching/prerendering based on user navigation patterns.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Callable
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


class ResourceHintType(Enum):
    """Types of resource hints."""
    PRECONNECT = "preconnect"
    DNS_PREFETCH = "dns-prefetch"
    PREFETCH = "prefetch"
    PRELOAD = "preload"
    PRERENDER = "prerender"
    MODULEPREFETCH = "moduleprefetch"


class SpeculationEagerness(Enum):
    """Speculation Rules API eagerness levels."""
    IMMEDIATE = "immediate"
    EAGER = "eager"
    MODERATE = "moderate"
    CONSERVATIVE = "conservative"


@dataclass(frozen=True)
class ResourceHint:
    """A single resource hint directive."""
    hint_type: ResourceHintType
    url: str
    as_type: Optional[str] = None  # as="script", as="style", etc.
    crossorigin: Optional[str] = None  # anonymous, use-credentials
    fetchpriority: Optional[str] = None  # high, low, auto
    integrity: Optional[str] = None
    media: Optional[str] = None
    referrerpolicy: Optional[str] = None
    type: Optional[str] = None  # MIME type for preload
    
    def to_link_header(self) -> str:
        """Generate Link header value."""
        parts = [f'<{self.url}>; rel="{self.hint_type.value}"']
        if self.as_type:
            parts.append(f'as="{self.as_type}"')
        if self.crossorigin:
            parts.append(f'crossorigin="{self.crossorigin}"')
        if self.fetchpriority:
            parts.append(f'fetchpriority="{self.fetchpriority}"')
        if self.integrity:
            parts.append(f'integrity="{self.integrity}"')
        if self.media:
            parts.append(f'media="{self.media}"')
        if self.referrerpolicy:
            parts.append(f'referrerpolicy="{self.referrerpolicy}"')
        if self.type:
            parts.append(f'type="{self.type}"')
        return "; ".join(parts)
    
    def to_html_tag(self) -> str:
        """Generate HTML <link> or <script> tag."""
        if self.hint_type == ResourceHintType.MODULEPREFETCH:
            attrs = f'href="{self.url}"'
            if self.as_type:
                attrs += f' as="{self.as_type}"'
            if self.crossorigin:
                attrs += f' crossorigin="{self.crossorigin}"'
            if self.integrity:
                attrs += f' integrity="{self.integrity}"'
            return f'<link rel="moduleprefetch" {attrs}>'
        
        attrs = f'href="{self.url}" rel="{self.hint_type.value}"'
        if self.as_type:
            attrs += f' as="{self.as_type}"'
        if self.crossorigin:
            attrs += f' crossorigin="{self.crossorigin}"'
        if self.fetchpriority:
            attrs += f' fetchpriority="{self.fetchpriority}"'
        if self.integrity:
            attrs += f' integrity="{self.integrity}"'
        if self.media:
            attrs += f' media="{self.media}"'
        if self.referrerpolicy:
            attrs += f' referrerpolicy="{self.referrerpolicy}"'
        if self.type:
            attrs += f' type="{self.type}"'
        return f'<link {attrs}>'


@dataclass
class SpeculationRule:
    """Speculation Rules API rule."""
    source: str  # "document" or "list"
    urls: List[str]
    eagerness: SpeculationEagerness = SpeculationEagerness.MODERATE
    condition: Optional[str] = None  # CSS selector or "hover"
    referrer_policy: str = "no-referrer-when-downgrade"
    requires: List[str] = field(default_factory=list)  # ["prefetch", "prerender"]
    
    def to_json(self) -> Dict[str, Any]:
        """Convert to Speculation Rules JSON format."""
        rule = {
            "source": self.source,
            "eagerness": self.eagerness.value,
            "referrer_policy": self.referrer_policy,
        }
        
        if self.source == "list":
            rule["urls"] = self.urls
        elif self.source == "document":
            rule["where"] = {
                "and": [
                    {"href_matches": "/*"} if not self.condition else {"href_matches": self.condition}
                ]
            }
        
        if self.requires:
            rule["requires"] = self.requires
        
        return rule


@dataclass
class ResourceHintConfig:
    """Configuration for ResourceHintOrchestrator."""
    # Preconnect origins
    preconnect_origins: List[str] = field(default_factory=lambda: [
        "https://fonts.googleapis.com",
        "https://fonts.gstatic.com",
        "https://cdn.jsdelivr.net",
        "https://unpkg.com",
    ])
    
    # DNS prefetch origins
    dns_prefetch_origins: List[str] = field(default_factory=lambda: [
        "https://www.google-analytics.com",
        "https://www.googletagmanager.com",
        "https://fonts.gstatic.com",
    ])
    
    # Critical resources to preload
    critical_resources: List[Dict[str, Any]] = field(default_factory=lambda: [
        {"url": "/fonts/inter-var.woff2", "as_type": "font", "crossorigin": "anonymous", "fetchpriority": "high"},
        {"url": "/scripts/main.js", "as_type": "script", "fetchpriority": "high"},
        {"url": "/styles/critical.css", "as_type": "style", "fetchpriority": "high"},
    ])
    
    # Speculation rules
    speculation_rules: List[SpeculationRule] = field(default_factory=list)
    
    # Enable/disable features
    enable_preconnect: bool = True
    enable_dns_prefetch: bool = True
    enable_prefetch: bool = True
    enable_preload: bool = True
    enable_prerender: bool = False  # Can be aggressive
    enable_speculation_rules: bool = True
    
    # Learning
    learn_from_navigation: bool = True
    navigation_history_size: int = 100


class NavigationTracker:
    """Tracks user navigation patterns for predictive prefetching."""
    
    def __init__(self, max_history: int = 100) -> None:
        self.max_history = max_history
        self._transitions: Dict[str, Dict[str, int]] = {}  # from -> to -> count
        self._page_visits: Dict[str, int] = {}
        self._lock = asyncio.Lock()
    
    async def record_navigation(self, from_url: str, to_url: str) -> None:
        """Record a navigation transition."""
        async with self._lock:
            from_parsed = urlparse(from_url).path
            to_parsed = urlparse(to_url).path
            
            if from_parsed not in self._transitions:
                self._transitions[from_parsed] = {}
            
            self._transitions[from_parsed][to_parsed] = \
                self._transitions[from_parsed].get(to_parsed, 0) + 1
            
            self._page_visits[to_parsed] = self._page_visits.get(to_parsed, 0) + 1
            
            # Trim history if needed
            total = sum(len(v) for v in self._transitions.values())
            if total > self.max_history:
                # Remove oldest/least visited
                for from_url in list(self._transitions.keys()):
                    if len(self._transitions[from_url]) > 5:
                        # Keep top 5 destinations
                        sorted_dest = sorted(
                            self._transitions[from_url].items(),
                            key=lambda x: x[1],
                            reverse=True
                        )
                        self._transitions[from_url] = dict(sorted_dest[:5])
    
    async def get_predictions(self, current_url: str, top_k: int = 5) -> List[tuple[str, float]]:
        """Get predicted next pages based on current URL."""
        async with self._lock:
            current_path = urlparse(current_url).path
            transitions = self._transitions.get(current_path, {})
            
            if not transitions:
                # Fall back to global popular pages
                popular = sorted(
                    self._page_visits.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:top_k]
                total = sum(v for _, v in popular) or 1
                return [(url, count / total) for url, count in popular]
            
            sorted_transitions = sorted(
                transitions.items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_k]
            
            total = sum(count for _, count in sorted_transitions)
            if total == 0:
                return []
            
            return [(url, count / total) for url, count in sorted_transitions]


class ResourceHintOrchestrator:
    """
    Orchestrates resource hints and speculation rules for optimal loading.
    
    Features:
    - Preconnect/DNS-prefetch for critical origins
    - Preload for critical resources
    - Prefetch for predicted navigation targets
    - Speculation Rules API for prerender/prefetch
    - Learning from navigation patterns
    - Integration with Next.js App Router
    """
    
    def __init__(
        self,
        config: Optional[ResourceHintConfig] = None,
        navigation_tracker: Optional[NavigationTracker] = None,
    ) -> None:
        self.config = config or ResourceHintConfig()
        self._tracker = navigation_tracker or NavigationTracker(
            max_history=self.config.navigation_history_size
        )
        self._hints: List[ResourceHint] = []
        self._speculation_rules: List[SpeculationRule] = []
        self._initialized = False
        self._learning_task: Optional[asyncio.Task] = None
    
    async def initialize(self) -> None:
        """Initialize the orchestrator with static hints."""
        if self._initialized:
            return
        
        # Add preconnect hints
        if self.config.enable_preconnect:
            for origin in self.config.preconnect_origins:
                self._hints.append(ResourceHint(
                    hint_type=ResourceHintType.PRECONNECT,
                    url=origin,
                    crossorigin="anonymous",
                ))
        
        # Add DNS prefetch hints
        if self.config.enable_dns_prefetch:
            for origin in self.config.dns_prefetch_origins:
                self._hints.append(ResourceHint(
                    hint_type=ResourceHintType.DNS_PREFETCH,
                    url=origin,
                ))
        
        # Add critical resource preloads
        if self.config.enable_preload:
            for resource in self.config.critical_resources:
                self._hints.append(ResourceHint(
                    hint_type=ResourceHintType.PRELOAD,
                    url=resource["url"],
                    as_type=resource.get("as_type"),
                    crossorigin=resource.get("crossorigin"),
                    fetchpriority=resource.get("fetchpriority"),
                    type=resource.get("type"),
                ))
        
        # Add static speculation rules
        self._speculation_rules.extend(self.config.speculation_rules)
        
        self._initialized = True
        logger.info(f"ResourceHintOrchestrator initialized with {len(self._hints)} hints")
    
    async def add_dynamic_preconnect(self, origin: str, crossorigin: str = "anonymous") -> None:
        """Add a dynamic preconnect hint (e.g., for third-party APIs discovered at runtime)."""
        # Check if already exists
        existing = any(
            h.hint_type == ResourceHintType.PRECONNECT and h.url == origin
            for h in self._hints
        )
        if not existing:
            self._hints.append(ResourceHint(
                hint_type=ResourceHintType.PRECONNECT,
                url=origin,
                crossorigin=crossorigin,
            ))
            logger.debug(f"Added dynamic preconnect for {origin}")
    
    async def add_dynamic_preload(
        self,
        url: str,
        as_type: str,
        fetchpriority: str = "high",
        crossorigin: Optional[str] = None,
    ) -> None:
        """Add a dynamic preload hint."""
        self._hints.append(ResourceHint(
            hint_type=ResourceHintType.PRELOAD,
            url=url,
            as_type=as_type,
            fetchpriority=fetchpriority,
            crossorigin=crossorigin,
        ))
        logger.debug(f"Added dynamic preload for {url} as {as_type}")
    
    async def add_speculation_rule(self, rule: SpeculationRule) -> None:
        """Add a speculation rule."""
        self._speculation_rules.append(rule)
    
    async def predict_and_prefetch(self, current_url: str, max_prefetch: int = 3) -> List[ResourceHint]:
        """Predict next navigations and generate prefetch hints."""
        predictions = await self._tracker.get_predictions(current_url, top_k=max_prefetch)
        
        prefetch_hints = []
        for url, confidence in predictions:
            if confidence < 0.1:  # Minimum confidence threshold
                continue
            
            hint = ResourceHint(
                hint_type=ResourceHintType.PREFETCH,
                url=url,
                fetchpriority="low" if confidence < 0.5 else "auto",
            )
            prefetch_hints.append(hint)
            self._hints.append(hint)
        
        return prefetch_hints
    
    async def generate_speculation_rules_json(self, current_url: str) -> Dict[str, Any]:
        """Generate Speculation Rules JSON for the current page."""
        rules = []
        
        # Static rules
        for rule in self._speculation_rules:
            rules.append(rule.to_json())
        
        # Dynamic rules based on navigation prediction
        if self.config.enable_speculation_rules and self.config.learn_from_navigation:
            predictions = await self._tracker.get_predictions(current_url, top_k=5)
            if predictions:
                urls = [url for url, _ in predictions]
                rules.append(SpeculationRule(
                    source="list",
                    urls=urls,
                    eagerness=SpeculationEagerness.MODERATE,
                    requires=["prefetch"],
                ).to_json())
        
        return {"speculation_rules": rules}
    
    def get_link_headers(self) -> List[str]:
        """Get all hints as Link headers for HTTP response."""
        return [hint.to_link_header() for hint in self._hints]
    
    def get_html_tags(self) -> List[str]:
        """Get all hints as HTML tags for document head."""
        return [hint.to_html_tag() for hint in self._hints]
    
    async def record_navigation(self, from_url: str, to_url: str) -> None:
        """Record navigation for learning."""
        await self._tracker.record_navigation(from_url, to_url)
    
    async def start_learning_loop(self, interval_seconds: float = 60.0) -> None:
        """Start background learning loop to generate speculation rules."""
        if self._learning_task is not None:
            return
        
        async def _learn() -> None:
            while True:
                try:
                    await asyncio.sleep(interval_seconds)
                    # Generate updated speculation rules based on learned patterns
                    await self._update_speculation_rules()
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Error in learning loop: {e}")
        
        self._learning_task = asyncio.create_task(_learn())
    
    async def stop_learning_loop(self) -> None:
        """Stop the background learning loop."""
        if self._learning_task:
            self._learning_task.cancel()
            try:
                await self._learning_task
            except asyncio.CancelledError:
                pass
            self._learning_task = None
    
    async def _update_speculation_rules(self) -> None:
        """Update speculation rules based on learned navigation patterns."""
        # Get most common transitions globally
        async with self._tracker._lock:
            all_transitions: Dict[str, Dict[str, int]] = self._tracker._transitions
        
        if not all_transitions:
            return
        
        # Find high-confidence transitions
        new_rules = []
        for from_url, destinations in all_transitions.items():
            total = sum(destinations.values())
            for to_url, count in destinations.items():
                confidence = count / total if total > 0 else 0
                if confidence > 0.3 and count >= 3:  # Threshold
                    new_rules.append(SpeculationRule(
                        source="list",
                        urls=[to_url],
                        eagerness=SpeculationEagerness.MODERATE,
                        requires=["prefetch"],
                    ))
        
        # Add unique rules
        existing_urls = set()
        for rule in self._speculation_rules:
            existing_urls.update(rule.urls)
        
        for rule in new_rules:
            if rule.urls[0] not in existing_urls:
                self._speculation_rules.append(rule)
                existing_urls.add(rule.urls[0])
        
        logger.debug(f"Updated speculation rules: {len(self._speculation_rules)} total")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator statistics."""
        hint_counts: Dict[str, int] = {}
        for hint in self._hints:
            hint_counts[hint.hint_type.value] = hint_counts.get(hint.hint_type.value, 0) + 1
        
        return {
            "total_hints": len(self._hints),
            "hint_breakdown": hint_counts,
            "speculation_rules": len(self._speculation_rules),
            "initialized": self._initialized,
            "learning_active": self._learning_task is not None,
        }
    
    async def shutdown(self) -> None:
        """Shutdown the orchestrator."""
        await self.stop_learning_loop()
        self._hints.clear()
        self._speculation_rules.clear()


# =============================================================================
# Next.js Integration Helpers
# =============================================================================

def create_nextjs_resource_hints(
    orchestrator: ResourceHintOrchestrator,
    current_pathname: str,
) -> Dict[str, Any]:
    """
    Create resource hints formatted for Next.js App Router.
    
    Returns dict compatible with Next.js metadata/headers APIs.
    """
    return {
        "link_headers": orchestrator.get_link_headers(),
        "html_tags": orchestrator.get_html_tags(),
        "speculation_rules": None,  # Will be injected via script tag
    }


async def inject_speculation_rules_script(
    orchestrator: ResourceHintOrchestrator,
    current_url: str,
) -> str:
    """Generate inline script tag with Speculation Rules JSON."""
    rules_json = await orchestrator.generate_speculation_rules_json(current_url)
    return f'<script type="speculationrules">{json.dumps(rules_json)}</script>'


# =============================================================================
# Factory Function
# =============================================================================

def create_resource_hint_orchestrator(
    config: Optional[ResourceHintConfig] = None,
) -> ResourceHintOrchestrator:
    """Factory function to create a configured ResourceHintOrchestrator."""
    return ResourceHintOrchestrator(config=config)


# =============================================================================
# Default Configuration for ALIEN Medical Platform
# =============================================================================

def get_alien_default_config() -> ResourceHintConfig:
    """Get default configuration for ALIEN medical platform."""
    return ResourceHintConfig(
        preconnect_origins=[
            "https://fonts.googleapis.com",
            "https://fonts.gstatic.com",
            "https://cdn.jsdelivr.net",
            "https://unpkg.com",
            "https://api.mapbox.com",
            "https://events.mapbox.com",
        ],
        dns_prefetch_origins=[
            "https://www.google-analytics.com",
            "https://www.googletagmanager.com",
            "https://fonts.gstatic.com",
            "https://cdn.polyfill.io",
        ],
        critical_resources=[
            {"url": "/fonts/inter-var.woff2", "as_type": "font", "crossorigin": "anonymous", "fetchpriority": "high"},
            {"url": "/fonts/space-grotesk-var.woff2", "as_type": "font", "crossorigin": "anonymous", "fetchpriority": "high"},
            {"url": "/scripts/main.js", "as_type": "script", "fetchpriority": "high"},
            {"url": "/styles/critical.css", "as_type": "style", "fetchpriority": "high"},
        ],
        speculation_rules=[
            SpeculationRule(
                source="document",
                urls=["/*"],
                eagerness=SpeculationEagerness.CONSERVATIVE,
                condition="a[href^='/en/'], a[href^='/pl/'], a[href^='/de/']",
                requires=["prefetch"],
            ),
        ],
        enable_prerender=False,  # Conservative for medical platform
        learn_from_navigation=True,
    )