# Internal Linking Strategy for Faster Crawlability and Indexing

## Objective

Create a deterministic internal-linking hierarchy that:

- Pushes crawl discovery from highest-authority routes
- Lowers click depth for strategic pages
- Uses descriptive, keyword-rich anchors for semantic clarity
- Accelerates indexing for newly published content

## 1. Linking hierarchy model

Use a tiered architecture with explicit crawl pathways.

### Tier 0: Authority roots

- Homepage
- Global footer links

Role: distribute crawl equity to hubs and newly updated pages.

### Tier 1: Primary hubs

- Procedures hub
- News hub
- Patient-information hub
- Medical-team hub

Role: link to deep pages and cross-link horizontally to other hubs.

### Tier 2: Established indexed pages

- High-traffic treatment pages
- Strongly indexed educational pages
- Staff profile pages with stable indexation

Role: contextual links to newly published/updated pages in same topic cluster.

### Tier 3: New or updated target pages

- Newly published procedures
- Freshly updated news articles
- New patient guides/checklists
- Updated physician/staff profiles

Role: receive links from Tiers 0–2 until indexing stabilizes.

## 2. URL eligibility before linking

Only promote pages that pass all checks:

- Canonical and indexable
- Published/active
- Not archived/deleted
- Substantial unique content
- Returns 200

Do not promote:

- Duplicates/non-canonical variants
- Thin pages
- noindex pages
- Utility/admin/API pages

## 3. Anchor text framework

Every internal link should communicate intent and topical semantics.

### Anchor patterns

- Procedure pages: "Explore [Procedure Name] procedure details and consultation pathway"
- News pages: "Read expert update: [Article Title]"
- Patient guides: "Review patient guide: [Guide Title]"
- Staff pages: "Meet [Doctor Name] and clinical profile"
- Hub links: "Browse all plastic surgery and aesthetic procedures"

### Rules

- Use natural language, not keyword stuffing
- Keep anchors unique where possible
- Match destination topic exactly
- Avoid generic anchors like "click here"

## 4. Click-depth targets

Target depth from homepage:

- Priority new pages: <= 2 clicks
- Strategic commercial/clinical pages: <= 2 clicks
- Secondary editorial pages: <= 3 clicks

If a page is deeper than target, add links from relevant hubs, persistent navigation routes, and at least one contextual page.

## 5. Implementation baseline

The platform has a full internal linking system spanning AI-generated plans, a React component for contextual links, a link graph engine with orphan detection, and admin APIs for link recommendations.

### 5.1 Internal Linking Engine component (src/features/navigation/components/InternalLinkingEngine.tsx)

React component (System 15) that generates contextual internal links for content-location pages:
- Links to procedure base page (parent) and location page
- Related procedures in same category (up to 3)
- Related staff/physicians (up to 3)
- FAQ anchor links (up to 3)
- Uses locale-aware paths (`zabiegi` for PL, `procedures` for non-PL)
- Renders as `<nav aria-label="Related pages">` with icon-decorated links
- Also exports `generateContentLocationBreadcrumb()` — BreadcrumbList structured data for content-location pages (Home → Procedures → Procedure → Location)
- Exported via `src/features/navigation/index.ts`

### 5.2 Phase 7 AI internal linking plans (src/features/procedures/internalLinkingPhase.ts)

Generates structured hub-and-spoke internal linking plans for procedures (725 lines):
- **Hub pages**: primary + supporting hubs with keywords, max spokes (4–20)
- **Related procedures**: 4 fallback spoke pages with consultation workflow, preparation checklist, recovery timeline, candidacy/safety guides
- **Cluster articles**: 6 fallback blog articles with inbound/outbound link references
- **Anchor text taxonomy**: brand, exact-match, semantic anchors
- **Linking schema**: navigational rules, contextual rules, follow policy (default dofollow)
- **Validation rules**: no orphan pages (min 2 inbound links), no broken internal links, balanced link distribution (max variance 2)
- `normalizeProcedureInternalLinkingPlan()` normalizes AI-generated plans with fallback defaults
- Link density target: 2–20 links per 1000 words (default 5)
- Max spokes per hub: 4–20 (default 8)

### 5.3 AI internal link suggestions (src/lib/contentSeoAi.server.ts)

`suggestInternalLinks()` function uses AI providers (DeepSeek, Gemini, HuggingFace) to:
- Accept content excerpt (max 600 chars) and page index (path, label, keywords)
- Suggest up to 5 internal links with anchor text and rationale
- Return structured `LinkSuggestionsResult` for editorial review

### 5.4 SEO Link Scanner (src/lib/seoLinkScanner.ts)

Two-pass internal link health scanner (388 lines):
- **Pass 1 — Broken-link detection**: extracts `<a href>` from HTML content across procedures, staff.bio, news.content, patient_content.content, and content_locations.ai_generated_content. Validates every `/…`-prefixed href against known live slugs from DB.
- **Pass 2 — Orphan-page detection**: for content_locations (generated local-SEO pages), finds published rows with zero inbound references from any other content body.
- Pure DB queries, no HTTP fetches (serverless-safe)
- Upserts results into `seo_link_issues` table; marks stale rows resolved
- Regex matches PL-native paths: `/zabiegi/`, `/aktualnosci/`, `/zespol/`, `/dla-pacjentow/`, `/galeria/`, `/cennik/`, `/nasze-centrum/`, `/rezerwacja/`, `/konsultacja/`, `/lokalizacja/`
- Known paths built from active procedures, staff, news, patient_content, procedure_categories, locations, and content_locations
- Integrated with SEO Command Center via `src/app/api/admin/seo-command-center/link-health/route.ts` and `LinkHealthPanel.tsx`
- Included in weekly digest via `src/app/api/admin/seo-command-center/weekly-digest/route.ts`

### 5.5 Link Graph Engine (System 15 — src/lib/internalLinkGraph.ts)

Full link graph engine with typed nodes, edges, clusters, and recommendations (597 lines):

**Entity types**: procedure, staff, news, location, service, page, landing
**Link types**: contextual, navigational, related, breadcrumb, authoritative, cluster, semantic
**Cluster types**: procedure, location, doctor, topic, service, patient_journey
**Membership types**: pillar, spoke, related, gateway
**Orphan reasons**: no_incoming_links, few_incoming_links, deep_click_depth, low_authority_isolation, broken_all_links
**Recommendation types**: semantic_similarity, authority_boost, cluster_completion, orphan_rescue, user_journey, content_gap

**LinkGraphNode interface** includes: authorityScore (0–100), pagerankScore, clickDepth, wordCount, topicKeywords, semanticVector (384-dim), isOrphan, isHub, isCornerstone, pageviews30d, avgTimeOnPage, bounceRate, lastCrawledAt

### 5.6 Link Graph Service (src/server/services/linkGraphService.ts)

Service layer (867 lines) using Drizzle ORM with full CRUD:
- `createNode()`, `createEdge()`, `queryNodes()` — graph construction and querying
- `getGraphMetrics()` — total nodes, edges, clusters, orphans, hubs, cornerstones, avg authority, breakdown by entity type
- `getOrphanNodes()` — list orphan nodes with click depth and authority score
- `recordOrphanDetection()` — records in `orphan_detection_log` table, marks node as orphan
- `resolveOrphan()` — marks resolved, clears orphan flag if incoming links exist
- `getPendingRecommendations()`, `createLinkRecommendation()`, `updateRecommendationStatus()` — recommendation lifecycle (pending → approved → implemented)
- `queueComputation()` — async jobs: pagerank, clustering, orphan_detection, semantic_indexing, authority_snapshot, recommendation_gen
- `getHubNodes()`, `getCornerstoneNodes()` — authority nodes for link source recommendations
- `getClusterMembers()`, `getNodeClusters()` — cluster membership queries

### 5.7 Link Graph Admin API (src/app/api/link-graph/)

Admin-authenticated API routes (all require `requireAdminRole()`):

**`/api/link-graph`** (route.ts):
- GET: query nodes with filters (entity_type, locale, is_orphan, is_hub, is_cornerstone, min_authority, max_depth, pagination)
- POST: `create_node`, `create_edge`, `queue_computation`

**`/api/link-graph/orphans`** (orphans/route.ts):
- GET: list orphan nodes with optional `include_potential_sources` (hubs, cornerstones, cluster members)
- POST: `resolve` (added_links, promoted_to_hub, merged_content, deprecated, marked_intentional) or `run_detection` (configurable min_incoming_links, max_click_depth, dry_run)

**`/api/link-graph/recommendations`** (recommendations/route.ts):
- GET: fetch pending recommendations with filters (status, source_node_id, target_node_id, min_relevance)
- POST: `create`, `approve`, `reject`, `implement` — full recommendation lifecycle

**`/api/link-graph/clusters`** (clusters/route.ts):
- GET: list clusters by type or get cluster by slug with optional members

### 5.8 Database tables (src/db/schema.ts)

Six tables power the link graph:
- `link_graph_nodes` — pages/content entities with authority, pagerank, click depth, orphan/hub/cornerstone flags, 384-dim semantic vector, analytics
- `link_graph_edges` — relationships between nodes with link type, anchor text, relevance score, auto-generated flag
- `content_clusters` — semantic topic groups with cluster type, parent cluster, keywords
- `cluster_memberships` — node-to-cluster mappings with membership type (pillar/spoke/related/gateway), relevance score
- `auto_link_recommendations` — AI-generated link suggestions with type, anchor texts, relevance, status (pending/approved/rejected/implemented/expired), reviewer
- `orphan_detection_log` — orphan detection records with reason, metrics, resolution action, resolver
- `seo_link_issues` — broken internal links, soft-404s, orphan pages with resolved status

All tables have full Drizzle relations defined for joins.

### 5.9 Static navigation and hub links

- Internal-link discovery also relies on static hub navigation, footer legal/navigation routes, and contextual links inside page content.
- Priority crawl promotion is handled through sitemap freshness, contextual links, and selective hub-link updates.
- Breadcrumb structured data generated by `InternalLinkingEngine.generateContentLocationBreadcrumb()`

## 6. Operational publishing workflow

When new content is published:

1. Confirm page passes index-worthiness checks
2. Confirm it is discoverable from relevant hub routes and sitemap entries
3. Verify at least one contextual link from related hub content
4. Verify footer/hub routes remain accessible and indexable
5. Submit sitemap index in Search Console and request indexing for top-priority pages

## 7. Monitoring and tuning cadence

### Weekly

- Review newly indexed pages vs published pages
- Validate click depth for top-priority URLs
- Check internal link coverage from hubs/footer/contextual pages

### Monthly

- Refresh anchor templates if repetition increases
- Audit pages with low impressions but high business value
- Promote under-discovered pages by adding more Tier 2 contextual links

## 8. KPI targets

Track outcomes by URL segment:

- Time-to-first-crawl after publish
- Time-to-index after publish
- Indexed/Submitted ratio
- Average click depth of priority pages
- Internal link count to priority pages

## 9. Expansion roadmap

Already implemented:

- ✅ Entity-aware related-link modules on procedure and article detail pages (`InternalLinkingEngine.tsx`)
- ✅ Automatic orphan-page detection with link recommendations (`seoLinkScanner.ts`, link-graph API)
- ✅ AI-generated internal linking plans with hub-and-spoke model (`internalLinkingPhase.ts`)
- ✅ Link graph engine with nodes, edges, clusters, and metrics (`internalLinkGraph.ts`, `linkGraphService.ts`)
- ✅ Admin API for link recommendations lifecycle (`/api/link-graph/recommendations`)
- ✅ Admin API for orphan detection and resolution (`/api/link-graph/orphans`)
- ✅ Broken-link detection across all content entities (`seoLinkScanner.ts`)
- ✅ Breadcrumb structured data for content-location pages
- ✅ AI-powered internal link suggestions (`contentSeoAi.server.ts`)

Next iteration can add:

- Internal linking QA in CI (coverage + click-depth budget checks via automated `seoLinkScanner` runs)
- PageRank computation scheduling and authority score refresh automation
- Semantic vector indexing for content similarity-based recommendations
- Integration with Search Console API for indexing status correlation
- Automated link recommendation generation based on content gaps and user journey analysis

## 10. Operational references

**Components:**
- Internal Linking Engine: `src/features/navigation/components/InternalLinkingEngine.tsx`
- Navigation barrel: `src/features/navigation/index.ts`

**AI linking plans:**
- Phase 7 internal linking: `src/features/procedures/internalLinkingPhase.ts`
- AI link suggestions: `src/lib/contentSeoAi.server.ts`

**Link graph engine:**
- Types and constants: `src/lib/internalLinkGraph.ts`
- Service layer: `src/server/services/linkGraphService.ts`

**Link health scanner:**
- SEO Link Scanner: `src/lib/seoLinkScanner.ts`
- Link Health API: `src/app/api/admin/seo-command-center/link-health/route.ts`
- Link Health Panel: `src/features/admin/components/seo-command-center/panels/LinkHealthPanel.tsx`
- Weekly Digest API: `src/app/api/admin/seo-command-center/weekly-digest/route.ts`

**Admin API routes:**
- Link graph: `src/app/api/link-graph/route.ts`
- Orphans: `src/app/api/link-graph/orphans/route.ts`
- Recommendations: `src/app/api/link-graph/recommendations/route.ts`
- Clusters: `src/app/api/link-graph/clusters/route.ts`

**Database tables:**
- `link_graph_nodes`, `link_graph_edges`, `content_clusters`, `cluster_memberships`, `auto_link_recommendations`, `orphan_detection_log`, `seo_link_issues` — all in `src/db/schema.ts`
