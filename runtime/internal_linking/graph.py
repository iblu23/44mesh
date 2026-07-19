"""
runtime/internal_linking/graph.py
Link graph analysis for internal linking: flow analysis, anchor diversity, orphan detection.

System 15: Internal Linking Graph Optimizer
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

from runtime.interfaces import Result


@dataclass
class LinkNode:
    """A page in the link graph."""

    url: str
    title: str = ""
    inbound_count: int = 0
    outbound_count: int = 0
    page_rank: float = 0.0
    depth_from_home: int = -1
    cluster_id: int = -1
    is_orphan: bool = False
    is_deep_orphan: bool = False  # > 3 clicks from home
    content_type: str = ""  # procedure, physician, pricing, blog, etc.


@dataclass
class LinkEdge:
    """A link between two pages."""

    source_url: str
    target_url: str
    anchor_text: str
    anchor_context: str = ""  # Surrounding text
    link_type: str = "contextual"  # contextual, navigation, footer, breadcrumb
    is_nofollow: bool = False
    position: str = ""  # header, body, sidebar, footer
    relevance_score: float = 0.0


@dataclass
class LinkFlowMetrics:
    """Link flow analysis metrics."""

    total_pages: int
    total_links: int
    average_inbound: float
    average_outbound: float
    orphan_pages: List[str]
    deep_orphan_pages: List[str]  # > 3 clicks from home
    pages_with_zero_inbound: List[str]
    pages_with_zero_outbound: List[str]
    max_page_rank: float
    min_page_rank: float
    page_rank_distribution: Dict[str, int]  # high, medium, low counts
    link_density: float  # links per page


@dataclass
class AnchorDiversityMetrics:
    """Anchor text diversity analysis."""

    total_anchors: int
    unique_anchors: int
    diversity_ratio: float  # unique / total
    exact_match_ratio: float  # exact keyword matches
    partial_match_ratio: float
    branded_ratio: float
    generic_ratio: float  # "click here", "read more"
    naked_url_ratio: float
    top_anchors: List[Tuple[str, int]]  # (anchor, count)
    anchor_distribution: Dict[str, int]  # category -> count


@dataclass
class OrphanDetectionResult:
    """Orphan page detection results."""

    true_orphans: List[LinkNode]  # No inbound links at all
    soft_orphans: List[LinkNode]  # Only navigation/footer links
    deep_orphans: List[LinkNode]  # > 3 clicks from homepage
    isolated_clusters: List[List[str]]  # Groups of pages only linking to each other
    recommendations: List[str]


@dataclass
class LinkGraphReport:
    """Complete link graph analysis report."""

    nodes: Dict[str, LinkNode]
    edges: List[LinkEdge]
    flow_metrics: LinkFlowMetrics
    anchor_metrics: AnchorDiversityMetrics
    orphan_result: OrphanDetectionResult
    cluster_analysis: Dict[int, List[str]]  # cluster_id -> urls
    recommendations: List[str]
    overall_score: float  # 0-100


class LinkExtractor:
    """Extract links from HTML content."""

    def __init__(self, base_url: str = "") -> None:
        self.base_url = base_url

    def extract_links(
        self,
        html: str,
        source_url: str,
    ) -> List[LinkEdge]:
        """Extract all links from HTML."""
        edges = []

        # Find all anchor tags
        anchor_pattern = re.compile(
            r'<a\s+([^>]*href\s*=\s*["\']([^"\']+)["\'][^>]*)>(.*?)</a>',
            re.IGNORECASE | re.DOTALL
        )

        for match in anchor_pattern.finditer(html):
            full_attrs = match.group(1)
            href = match.group(2)
            anchor_text = match.group(3)

            # Clean anchor text
            anchor_text = re.sub(r'<[^>]+>', '', anchor_text).strip()
            anchor_text = re.sub(r'\s+', ' ', anchor_text)

            # Resolve URL
            target_url = urljoin(source_url, href)

            # Only internal links
            if not self._is_internal(target_url):
                continue

            # Determine link type
            link_type = self._classify_link_type(full_attrs, html, match.start())

            # Check nofollow
            is_nofollow = 'rel=' in full_attrs and 'nofollow' in full_attrs

            # Get position
            position = self._get_link_position(html, match.start())

            # Get context (surrounding text)
            context = self._get_context(html, match.start(), match.end())

            edge = LinkEdge(
                source_url=source_url,
                target_url=target_url,
                anchor_text=anchor_text,
                anchor_context=context,
                link_type=link_type,
                is_nofollow=is_nofollow,
                position=position,
            )
            edges.append(edge)

        return edges

    def _is_internal(self, url: str) -> bool:
        """Check if URL is internal."""
        if not self.base_url:
            return url.startswith('/') or url.startswith('./')
        parsed_base = urlparse(self.base_url)
        parsed_url = urlparse(url)
        return parsed_url.netloc == parsed_base.netloc or not parsed_url.netloc

    def _classify_link_type(
        self,
        attrs: str,
        html: str,
        position: int,
    ) -> str:
        """Classify link type based on attributes and context."""
        attrs_lower = attrs.lower()

        # Check for navigation indicators
        if any(cls in attrs_lower for cls in ['nav', 'menu', 'breadcrumb', 'pagination']):
            return "navigation"

        # Check for footer
        if 'footer' in attrs_lower:
            return "footer"

        # Check for sidebar
        if any(cls in attrs_lower for cls in ['sidebar', 'aside', 'widget']):
            return "sidebar"

        # Check surrounding HTML for structural elements
        context_start = max(0, position - 500)
        context_end = min(len(html), position + 500)
        context = html[context_start:context_end].lower()

        if any(tag in context for tag in ['<nav', '<header', '<footer', '<aside']):
            if '<nav' in context:
                return "navigation"
            elif '<header' in context:
                return "header"
            elif '<footer' in context:
                return "footer"
            elif '<aside' in context:
                return "sidebar"

        return "contextual"

    def _get_link_position(self, html: str, position: int) -> str:
        """Determine link position in page."""
        context_start = max(0, position - 2000)
        context = html[context_start:position].lower()

        # Find last major structural tag
        last_nav = context.rfind('<nav')
        last_header = context.rfind('<header')
        last_main = context.rfind('<main')
        last_aside = context.rfind('<aside')
        last_footer = context.rfind('<footer')

        positions = {
            'header': last_header,
            'navigation': last_nav,
            'main': last_main,
            'sidebar': last_aside,
            'footer': last_footer,
        }

        # Return the most recent structural element
        max_pos = max(positions.values())
        if max_pos >= 0:
            for name, pos in positions.items():
                if pos == max_pos:
                    return name

        return "body"

    def _get_context(self, html: str, start: int, end: int, window: int = 200) -> str:
        """Get surrounding text context."""
        context_start = max(0, start - window)
        context_end = min(len(html), end + window)
        context = html[context_start:context_end]
        # Strip tags
        context = re.sub(r'<[^>]+>', ' ', context)
        context = re.sub(r'\s+', ' ', context).strip()
        return context[:400]


class LinkGraphBuilder:
    """Build and analyze link graph from pages."""

    def __init__(self, base_url: str = "") -> None:
        self.base_url = base_url
        self.extractor = LinkExtractor(base_url)
        self.nodes: Dict[str, LinkNode] = {}
        self.edges: List[LinkEdge] = []
        self.url_to_title: Dict[str, str] = {}

    def add_page(
        self,
        url: str,
        html: str,
        title: str = "",
        content_type: str = "",
    ) -> None:
        """Add a page to the graph."""
        normalized_url = self._normalize_url(url)

        # Extract title from HTML if not provided
        if not title:
            title_match = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else ""

        # Create or update node
        if normalized_url not in self.nodes:
            self.nodes[normalized_url] = LinkNode(
                url=normalized_url,
                title=title,
                content_type=content_type,
            )
        else:
            self.nodes[normalized_url].title = title
            self.nodes[normalized_url].content_type = content_type

        self.url_to_title[normalized_url] = title

        # Extract links
        edges = self.extractor.extract_links(html, normalized_url)
        self.edges.extend(edges)

    def _normalize_url(self, url: str) -> str:
        """Normalize URL for consistent indexing."""
        parsed = urlparse(url)
        path = parsed.path.rstrip('/')
        if not path:
            path = '/'
        return f"{parsed.scheme}://{parsed.netloc}{path}"

    def build_graph(self, homepage_url: str = "") -> None:
        """Build complete graph with computed metrics."""
        homepage_url = self._normalize_url(homepage_url or self.base_url)

        # Calculate inbound/outbound counts
        for edge in self.edges:
            if edge.source_url in self.nodes:
                self.nodes[edge.source_url].outbound_count += 1
            if edge.target_url in self.nodes:
                self.nodes[edge.target_url].inbound_count += 1

        # Calculate PageRank
        self._calculate_pagerank()

        # Calculate depth from homepage
        self._calculate_depths(homepage_url)

        # Detect orphans
        self._detect_orphans()

        # Cluster detection
        self._detect_clusters()

    def _calculate_pagerank(
        self,
        damping: float = 0.85,
        iterations: int = 20,
        tolerance: float = 1e-6,
    ) -> None:
        """Calculate PageRank for all nodes."""
        urls = list(self.nodes.keys())
        n = len(urls)
        if n == 0:
            return

        url_to_idx = {url: i for i, url in enumerate(urls)}

        # Build adjacency matrix
        outbound_counts = [self.nodes[url].outbound_count for url in urls]
        adj_matrix = [[0.0] * n for _ in range(n)]

        for edge in self.edges:
            if edge.source_url in url_to_idx and edge.target_url in url_to_idx:
                i = url_to_idx[edge.source_url]
                j = url_to_idx[edge.target_url]
                if outbound_counts[i] > 0:
                    adj_matrix[j][i] += 1.0 / outbound_counts[i]

        # PageRank iteration
        pr = [1.0 / n] * n

        for _ in range(iterations):
            new_pr = [(1 - damping) / n] * n
            for i in range(n):
                for j in range(n):
                    new_pr[i] += damping * adj_matrix[i][j] * pr[j]

            # Check convergence
            diff = sum(abs(new_pr[i] - pr[i]) for i in range(n))
            pr = new_pr
            if diff < tolerance:
                break

        # Assign PageRank to nodes
        for i, url in enumerate(urls):
            self.nodes[url].page_rank = pr[i]

    def _calculate_depths(self, homepage_url: str) -> None:
        """Calculate click depth from homepage using BFS."""
        if homepage_url not in self.nodes:
            return

        # Build adjacency list
        adj: Dict[str, List[str]] = defaultdict(list)
        for edge in self.edges:
            if not edge.is_nofollow:
                adj[edge.source_url].append(edge.target_url)

        # BFS from homepage
        queue = [(homepage_url, 0)]
        visited = {homepage_url}

        while queue:
            current, depth = queue.pop(0)
            if current in self.nodes:
                self.nodes[current].depth_from_home = depth

            for neighbor in adj.get(current, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, depth + 1))

        # Mark unreachable as deep orphans
        for url, node in self.nodes.items():
            if node.depth_from_home == -1:
                node.is_deep_orphan = True

    def _detect_orphans(self) -> None:
        """Detect orphan pages."""
        for url, node in self.nodes.items():
            # True orphan: no inbound links at all
            if node.inbound_count == 0:
                node.is_orphan = True

    def _detect_clusters(self) -> None:
        """Detect content clusters using connected components."""
        # Build undirected graph for clustering
        adj: Dict[str, Set[str]] = defaultdict(set)
        for edge in self.edges:
            adj[edge.source_url].add(edge.target_url)
            adj[edge.target_url].add(edge.source_url)

        visited = set()
        cluster_id = 0

        for url in self.nodes:
            if url not in visited:
                # DFS to find component
                stack = [url]
                component = []

                while stack:
                    current = stack.pop()
                    if current in visited:
                        continue
                    visited.add(current)
                    component.append(current)
                    stack.extend(adj.get(current, []))

                # Assign cluster ID
                for node_url in component:
                    if node_url in self.nodes:
                        self.nodes[node_url].cluster_id = cluster_id

                cluster_id += 1


class LinkGraphAnalyzer:
    """
    Comprehensive link graph analysis for internal linking optimization.

    Features:
    - Link flow analysis (PageRank, inbound/outbound distribution)
    - Anchor text diversity analysis
    - Orphan page detection (true, soft, deep)
    - Cluster analysis for content silos
    - Actionable recommendations
    """

    def __init__(self, base_url: str = "") -> None:
        self.base_url = base_url
        self.builder = LinkGraphBuilder(base_url)

    def analyze(
        self,
        pages: Dict[str, Dict[str, Any]],  # url -> {html, title, content_type}
        homepage_url: str = "",
    ) -> Result[LinkGraphReport, Exception]:
        """
        Analyze complete link graph.

        Args:
            pages: Dictionary of url -> {html, title, content_type}
            homepage_url: Homepage URL for depth calculation
        """
        try:
            # Build graph
            for url, data in pages.items():
                self.builder.add_page(
                    url=url,
                    html=data.get("html", ""),
                    title=data.get("title", ""),
                    content_type=data.get("content_type", ""),
                )

            self.builder.build_graph(homepage_url)

            # Generate report
            report = self._generate_report()
            return Result.ok(report)

        except Exception as e:
            return Result.err(e)

    def _generate_report(self) -> LinkGraphReport:
        """Generate comprehensive analysis report."""
        nodes = self.builder.nodes
        edges = self.builder.edges

        # Flow metrics
        flow_metrics = self._calculate_flow_metrics(nodes, edges)

        # Anchor diversity
        anchor_metrics = self._calculate_anchor_metrics(edges)

        # Orphan detection
        orphan_result = self._detect_orphans_detailed(nodes, edges)

        # Cluster analysis
        clusters = defaultdict(list)
        for url, node in nodes.items():
            if node.cluster_id >= 0:
                clusters[node.cluster_id].append(url)

        # Overall recommendations
        recommendations = self._generate_recommendations(
            flow_metrics, anchor_metrics, orphan_result, clusters
        )

        # Overall score
        overall_score = self._calculate_overall_score(
            flow_metrics, anchor_metrics, orphan_result
        )

        return LinkGraphReport(
            nodes=nodes,
            edges=edges,
            flow_metrics=flow_metrics,
            anchor_metrics=anchor_metrics,
            orphan_result=orphan_result,
            cluster_analysis=dict(clusters),
            recommendations=recommendations,
            overall_score=overall_score,
        )

    def _calculate_flow_metrics(
        self,
        nodes: Dict[str, LinkNode],
        edges: List[LinkEdge],
    ) -> LinkFlowMetrics:
        """Calculate link flow metrics."""
        total_pages = len(nodes)
        total_links = len(edges)

        if total_pages == 0:
            return LinkFlowMetrics(
                total_pages=0,
                total_links=0,
                average_inbound=0,
                average_outbound=0,
                orphan_pages=[],
                deep_orphan_pages=[],
                pages_with_zero_inbound=[],
                pages_with_zero_outbound=[],
                max_page_rank=0,
                min_page_rank=0,
                page_rank_distribution={},
                link_density=0,
            )

        inbound_counts = [n.inbound_count for n in nodes.values()]
        outbound_counts = [n.outbound_count for n in nodes.values()]
        page_ranks = [n.page_rank for n in nodes.values()]

        avg_inbound = sum(inbound_counts) / total_pages
        avg_outbound = sum(outbound_counts) / total_pages

        orphan_pages = [url for url, n in nodes.items() if n.is_orphan]
        deep_orphan_pages = [url for url, n in nodes.items() if n.is_deep_orphan]
        zero_inbound = [url for url, n in nodes.items() if n.inbound_count == 0]
        zero_outbound = [url for url, n in nodes.items() if n.outbound_count == 0]

        # PageRank distribution
        pr_dist = {"high": 0, "medium": 0, "low": 0}
        max_pr = max(page_ranks) if page_ranks else 0
        min_pr = min(page_ranks) if page_ranks else 0

        for pr in page_ranks:
            if pr > max_pr * 0.7:
                pr_dist["high"] += 1
            elif pr > max_pr * 0.3:
                pr_dist["medium"] += 1
            else:
                pr_dist["low"] += 1

        return LinkFlowMetrics(
            total_pages=total_pages,
            total_links=total_links,
            average_inbound=round(avg_inbound, 2),
            average_outbound=round(avg_outbound, 2),
            orphan_pages=orphan_pages,
            deep_orphan_pages=deep_orphan_pages,
            pages_with_zero_inbound=zero_inbound,
            pages_with_zero_outbound=zero_outbound,
            max_page_rank=round(max_pr, 4),
            min_page_rank=round(min_pr, 4),
            page_rank_distribution=pr_dist,
            link_density=round(total_links / total_pages, 2) if total_pages > 0 else 0,
        )

    def _calculate_anchor_metrics(self, edges: List[LinkEdge]) -> AnchorDiversityMetrics:
        """Calculate anchor text diversity metrics."""
        if not edges:
            return AnchorDiversityMetrics(
                total_anchors=0,
                unique_anchors=0,
                diversity_ratio=0,
                exact_match_ratio=0,
                partial_match_ratio=0,
                branded_ratio=0,
                generic_ratio=0,
                naked_url_ratio=0,
                top_anchors=[],
                anchor_distribution={},
            )

        anchors = [e.anchor_text.lower().strip() for e in edges if e.anchor_text.strip()]
        total = len(anchors)
        unique = len(set(anchors))

        # Categorize anchors
        categories = Counter()
        exact_match = 0
        partial_match = 0
        branded = 0
        generic = 0
        naked_url = 0

        generic_phrases = {
            'click here', 'read more', 'learn more', 'see more', 'view more',
            'more info', 'details', 'here', 'link', 'website', 'page',
            'click', 'tap', 'press', 'continue', 'next', 'previous',
        }

        for anchor in anchors:
            # Check for naked URL
            if re.match(r'^https?://', anchor) or anchor.startswith('www.'):
                categories['naked_url'] += 1
                naked_url += 1
            # Check for generic
            elif anchor in generic_phrases:
                categories['generic'] += 1
                generic += 1
            # Check for branded (contains brand name - simplified)
            elif any(brand in anchor for brand in ['alien', 'clinic', 'medical', 'health']):
                categories['branded'] += 1
                branded += 1
            # Check for keyword-rich (3+ words, not generic)
            elif len(anchor.split()) >= 3:
                categories['partial_match'] += 1
                partial_match += 1
            # Short keyword anchors
            elif len(anchor.split()) <= 2 and len(anchor) > 3:
                categories['exact_match'] += 1
                exact_match += 1
            else:
                categories['other'] += 1

        # Top anchors
        anchor_counts = Counter(anchors)
        top_anchors = anchor_counts.most_common(20)

        return AnchorDiversityMetrics(
            total_anchors=total,
            unique_anchors=unique,
            diversity_ratio=round(unique / total, 3) if total > 0 else 0,
            exact_match_ratio=round(exact_match / total, 3) if total > 0 else 0,
            partial_match_ratio=round(partial_match / total, 3) if total > 0 else 0,
            branded_ratio=round(branded / total, 3) if total > 0 else 0,
            generic_ratio=round(generic / total, 3) if total > 0 else 0,
            naked_url_ratio=round(naked_url / total, 3) if total > 0 else 0,
            top_anchors=top_anchors,
            anchor_distribution=dict(categories),
        )

    def _detect_orphans_detailed(
        self,
        nodes: Dict[str, LinkNode],
        edges: List[LinkEdge],
    ) -> OrphanDetectionResult:
        """Detailed orphan detection with categorization."""
        true_orphans = []
        soft_orphans = []
        deep_orphans = []

        # Build contextual inbound map
        contextual_inbound: Dict[str, int] = defaultdict(int)
        for edge in edges:
            if edge.link_type == "contextual" and not edge.is_nofollow:
                contextual_inbound[edge.target_url] += 1

        for url, node in nodes.items():
            if node.is_orphan:
                true_orphans.append(node)
            elif node.is_deep_orphan:
                deep_orphans.append(node)
            elif contextual_inbound.get(url, 0) == 0 and node.inbound_count > 0:
                # Only navigation/footer links
                soft_orphans.append(node)

        # Find isolated clusters (pages only linking to each other)
        isolated_clusters = self._find_isolated_clusters(nodes, edges)

        # Generate recommendations
        recommendations = []
        if true_orphans:
            recommendations.append(
                f"CRITICAL: {len(true_orphans)} true orphan pages with zero inbound links. "
                "Add contextual links from related content."
            )
        if soft_orphans:
            recommendations.append(
                f"{len(soft_orphans)} soft orphan pages only linked from navigation. "
                "Add contextual in-body links."
            )
        if deep_orphans:
            recommendations.append(
                f"{len(deep_orphans)} deep orphan pages > 3 clicks from homepage. "
                "Improve site architecture or add cross-links."
            )
        if isolated_clusters:
            recommendations.append(
                f"{len(isolated_clusters)} isolated content clusters detected. "
                "Connect clusters with contextual cross-links."
            )

        return OrphanDetectionResult(
            true_orphans=true_orphans,
            soft_orphans=soft_orphans,
            deep_orphans=deep_orphans,
            isolated_clusters=isolated_clusters,
            recommendations=recommendations,
        )

    def _find_isolated_clusters(
        self,
        nodes: Dict[str, LinkNode],
        edges: List[LinkEdge],
    ) -> List[List[str]]:
        """Find clusters that only link internally."""
        # Build contextual link graph
        adj: Dict[str, Set[str]] = defaultdict(set)
        reverse_adj: Dict[str, Set[str]] = defaultdict(set)

        for edge in edges:
            if edge.link_type == "contextual" and not edge.is_nofollow:
                adj[edge.source_url].add(edge.target_url)
                reverse_adj[edge.target_url].add(edge.source_url)

        # Find connected components
        visited = set()
        components = []

        for url in nodes:
            def _find_isolated_clusters(nodes: Dict[str, LinkNode], edges: List[LinkEdge]) -> List[List[str]]:
            """Find clusters of pages that only link to each other (no external contextual links)."""
            # Build adjacency for contextual links only
            adj: Dict[str, Set[str]] = defaultdict(set)
            reverse_adj: Dict[str, Set[str]] = defaultdict(set)

            for edge in edges:
                if edge.link_type == "contextual":
                    adj[edge.source_url].add(edge.target_url)
                    reverse_adj[edge.target_url].add(edge.source_url)

            # Find connected components
            visited = set()
            components = []

            for url in nodes:
                if url not in visited:
                    stack = [url]
                    component = []

                    while stack:
                        current = stack.pop()
                        if current in visited:
                            continue
                        visited.add(current)
                        component.append(current)
                        stack.extend(adj.get(current, []))
                        stack.extend(reverse_adj.get(current, []))

                    if len(component) > 1:
                        components.append(component)

            # Check if component is isolated (no external contextual links)
            isolated = []
            for component in components:
                has_external = False
                for url in component:
                    # Check outbound
                    for target in adj.get(url, []):
                        if target not in component:
                            has_external = True
                            break
                    # Check inbound
                    for source in reverse_adj.get(url, []):
                        if source not in component:
                            has_external = True
                            break

                    if has_external:
                        break

                if not has_external:
                    isolated.append(component)

            return isolated

        return _find_isolated_clusters(self.builder.nodes, self.builder.edges)

    def _generate_recommendations(
        self,
        flow: LinkFlowMetrics,
        anchors: AnchorDiversityMetrics,
        orphans: OrphanDetectionResult,
        clusters: Dict[int, List[str]],
    ) -> List[str]:
        """Generate comprehensive recommendations."""
        recommendations = []

        # Flow recommendations
        if flow.average_inbound < 3:
            recommendations.append(
                f"Low average inbound links ({flow.average_inbound:.1f}). "
                "Target 5+ contextual inbound links per page."
            )

        if flow.pages_with_zero_outbound:
            recommendations.append(
                f"{len(flow.pages_with_zero_outbound)} pages with zero outbound links. "
                "Add relevant internal links to improve crawl depth."
            )

        if flow.link_density < 5:
            recommendations.append(
                f"Low link density ({flow.link_density:.1f} links/page). "
                "Increase contextual linking throughout content."
            )

        # Anchor diversity recommendations
        if anchors.diversity_ratio < 0.3:
            recommendations.append(
                f"Low anchor diversity ({anchors.diversity_ratio:.0%}). "
                "Vary anchor text - avoid repetitive exact-match anchors."
            )

        if anchors.generic_ratio > 0.2:
            recommendations.append(
                f"High generic anchor ratio ({anchors.generic_ratio:.0%}). "
                "Replace 'click here', 'read more' with descriptive anchors."
            )

        if anchors.exact_match_ratio > 0.5:
            recommendations.append(
                f"High exact-match anchor ratio ({anchors.exact_match_ratio:.0%}). "
                "Risk of over-optimization. Use more natural, partial-match anchors."
            )

        # Orphan recommendations (already in orphan_result)
        recommendations.extend(orphans.recommendations)

        # Cluster recommendations
        large_clusters = [c for c in clusters.values() if len(c) > 20]
        if large_clusters:
            recommendations.append(
                f"{len(large_clusters)} large content clusters ({len(large_clusters[0])}+ pages). "
                "Ensure hub pages link to all cluster members."
            )

        # Content type distribution
        content_types = Counter(n.content_type for n in self.builder.nodes.values() if n.content_type)
        if content_types:
            recommendations.append(
                f"Content types: {dict(content_types)}. "
                "Ensure procedure/physician pages have strong cross-linking."
            )

        return recommendations

    def _calculate_overall_score(
        self,
        flow: LinkFlowMetrics,
        anchors: AnchorDiversityMetrics,
        orphans: OrphanDetectionResult,
    ) -> float:
        """Calculate overall link graph health score (0-100)."""
        score = 100

        # Orphan penalty
        total_pages = flow.total_pages
        if total_pages > 0:
            orphan_penalty = (len(orphans.true_orphans) / total_pages) * 30
            soft_orphan_penalty = (len(orphans.soft_orphans) / total_pages) * 10
            deep_orphan_penalty = (len(orphans.deep_orphans) / total_pages) * 15
            score -= orphan_penalty + soft_orphan_penalty + deep_orphan_penalty

        # Flow penalty
        if flow.average_inbound < 3:
            score -= 15
        elif flow.average_inbound < 5:
            score -= 5

        if flow.average_outbound < 2:
            score -= 10

        # Anchor diversity penalty
        if anchors.diversity_ratio < 0.2:
            score -= 15
        elif anchors.diversity_ratio < 0.4:
            score -= 5

        if anchors.generic_ratio > 0.3:
            score -= 10

        # Isolated cluster penalty
        score -= len(orphans.isolated_clusters) * 5

        return max(0, min(100, round(score, 1)))


class InternalLinkSuggester:
    """Suggest internal linking opportunities."""

    def __init__(self, analyzer: LinkGraphAnalyzer) -> None:
        self.analyzer = analyzer

    def suggest_links(
        self,
        target_url: str,
        max_suggestions: int = 10,
    ) -> List[Dict[str, Any]]:
        """Suggest pages that should link to target_url."""
        if target_url not in self.analyzer.builder.nodes:
            return []

        target_node = self.analyzer.builder.nodes[target_url]
        suggestions = []

        # Find pages with related content (same cluster, similar keywords)
        for url, node in self.analyzer.builder.nodes.items():
            if url == target_url:
                continue

            # Same cluster
            if node.cluster_id == target_node.cluster_id and node.cluster_id >= 0:
                # Check if link already exists
                has_link = any(
                    e.source_url == url and e.target_url == target_url
                    for e in self.analyzer.builder.edges
                )
                if not has_link:
                    suggestions.append({
                        "source_url": url,
                        "source_title": node.title,
                        "reason": f"Same content cluster ({node.cluster_id})",
                        "priority": "high",
                        "suggested_anchor": self._generate_anchor(node.title, target_node.title),
                    })

        # Sort by PageRank of source (high authority pages first)
        suggestions.sort(key=lambda x: self.analyzer.builder.nodes.get(x["source_url"], LinkNode(url="")).page_rank, reverse=True)

        return suggestions[:max_suggestions]

    def _generate_anchor(self, source_title: str, target_title: str) -> str:
        """Generate suggested anchor text."""
        # Use target title, shortened
        words = target_title.split()
        if len(words) <= 5:
            return target_title
        return " ".join(words[:5]) + "..."


# Convenience function
def analyze_link_graph(
    pages: Dict[str, Dict[str, Any]],
    base_url: str = "",
    homepage_url: str = "",
) -> Result[LinkGraphReport, Exception]:
    """Analyze link graph from pages dictionary."""
    analyzer = LinkGraphAnalyzer(base_url)
    return analyzer.analyze(pages, homepage_url)