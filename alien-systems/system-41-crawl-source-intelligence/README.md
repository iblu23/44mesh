# System 41 — Crawl Source Intelligence

**Cluster:** Crawler Capability Wave (S38–S41)
**Implementation:** `runtime/crawler/sources/` (6 files) + `runtime/crawler/sources/registry.py`
**Probe:** `_run_crawl_source_intelligence_probe()` in `ALIEN.py`
**Status:** ✅ Implemented + P9 expanded

## Purpose

Provides 5 source adapters for crawling data from music platforms and
search engines, with a central `SourceRegistry` for capability discovery
and routing. P9 expanded all adapters from scaffolds to full
implementations with search, list, fetch, and tag-browse capabilities.

## Architecture

```
                SourceRegistry (get_registry())
                    │
        ┌───────────┼───────────┬───────────┬───────────┐
        ▼           ▼           ▼           ▼           ▼
  GoogleSearch  RACrawler   Bandcamp   SoundCloud   RSSFeed
  Crawler      Crawler     Crawler    Crawler      Crawler
        │           │           │           │           │
  ┌──────┐  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
  │search│  │list_events│ │fetch_     │ │search_   │ │fetch     │
  │      │  │search_   │ │ release   │ │ tracks   │ │fetch_many│
  │      │  │ events   │ │fetch_     │ │search_   │ │fetch_entry│
  │      │  │fetch_    │ │ artist    │ │ sets     │ │  body    │
  │      │  │ event    │ │list_      │ │fetch_    │ │          │
  │      │  │list_     │ │ discog    │ │ set      │ │          │
  │      │  │ cities   │ │search_    │ │fetch_    │ │          │
  │      │  │          │ │ releases  │ │ artist   │ │          │
  │      │  │          │ │fetch_tag │ │          │ │          │
  │      │  │          │ │ page     │ │          │ │          │
  └──────┘  └──────────┘ └──────────┘ └──────────┘ └──────────┘
```

## Source Adapters

### 1. GoogleSearchCrawler (`google_search.py`, 144 LOC)

Crawl Google Search organic results, top stories, and suggested queries.

| Method | Purpose |
| ------ | ------- |
| `_build_url(query, type, page, locale, country)` | Build SERP URL |
| `search(query, type, page, locale, country)` | Async crawl SERP |
| `_extract(query, result)` | CSS-extract organic + top stories + suggested |
| `to_json(result)` | Serialize result |

**Schemas:** `ORGANIC_SCHEMA`, `TOP_STORIES_SCHEMA`, `SUGGESTED_QUERY_SCHEMA`

### 2. RACrawler (`ra.py`, 175 LOC) — P9 expanded

Crawl Resident Advisor event listings for techno/house events.

| Method | Purpose |
| ------ | ------- |
| `list_cities()` | Return 17 supported cities (P9) |
| `_build_events_url(city, country, date_from, date_to)` | Build events URL (P9) |
| `list_events(city, date_from, date_to, country)` | List events by city |
| `search_events(query, country)` | Keyword search for events (P9) |
| `fetch_event(event_url)` | Fetch event detail page |
| `_extract(city, result)` | CSS-extract event list |

**Schemas:** `EVENT_LIST_SCHEMA`, `EVENT_DETAIL_SCHEMA`, `SEARCH_SCHEMA`
**Supported cities:** Berlin, London, Amsterdam, Paris, Tokyo, New York, Los Angeles, Detroit, Chicago, Barcelona, Madrid, Vienna, Munich, Hamburg, Cologne, Frankfurt, Leipzig

### 3. BandcampCrawler (`bandcamp.py`, 185 LOC) — P9 expanded

Crawl Bandcamp releases, artists, and tag pages.

| Method | Purpose |
| ------ | ------- |
| `fetch_release(release_url)` | Fetch a release page |
| `fetch_artist(artist_url)` | Fetch an artist/band page |
| `list_discography(artist_url)` | List all releases by an artist |
| `search_releases(query)` | Search for releases (P9) |
| `fetch_tag_page(tag, page)` | Browse a tag page with pagination (P9) |

**Schemas:** `RELEASE_SCHEMA`, `ARTIST_SCHEMA`, `DISCOGRAPHY_SCHEMA`, `SEARCH_SCHEMA`, `TAG_PAGE_SCHEMA`

### 4. SoundCloudCrawler (`soundcloud.py`, 192 LOC) — P9 expanded

Crawl SoundCloud tracks, sets, and artist profiles.

| Method | Purpose |
| ------ | ------- |
| `search_tracks(query)` | Search for tracks |
| `search_sets(query)` | Search for sets/playlists (P9) |
| `fetch_set(set_url)` | Fetch a set page (P9: hydration JSON first) |
| `fetch_artist(artist_url)` | Fetch an artist page (P9: hydration JSON first) |
| `extract_hydration_json(html)` | Parse `window.__sc_hydration` JSON (P9) |

**Schemas:** `TRACK_SCHEMA`, `SET_SCHEMA`, `ARTIST_SCHEMA`, `SET_SEARCH_SCHEMA`
**Hydration extraction:** `extract_hydration_json()` parses SoundCloud's embedded JSON blob for robust data access, with CSS selectors as fallback.

### 5. RSSFeedCrawler (`rss.py`, 212 LOC) — fully implemented

Fetch and parse RSS 2.0 and Atom feeds with parallel fetch.

| Method | Purpose |
| ------ | ------- |
| `fetch(feed_url)` | Fetch and parse a single feed |
| `fetch_many(feed_urls, concurrency)` | Parallel fetch multiple feeds |
| `fetch_entry_body(entry)` | Fetch the body of a feed entry |
| `_fetch_text(url)` | HTTP fetch with httpx → urllib fallback |
| `_parse(feed_url, xml_text)` | Parse RSS or Atom |
| `_parse_rss(feed_url, xml_text, root)` | RSS 2.0 parsing |
| `_parse_atom(feed_url, xml_text, root)` | Atom parsing |

## SourceRegistry (`registry.py`, 193 LOC)

Catalogs all 5 adapters with capability metadata for routing.

### `AdapterCapability` enum

| Capability | Description |
| ---------- | ----------- |
| `SEARCH` | Keyword search |
| `LIST` | List items (events, releases, tracks) |
| `FETCH` | Fetch a single item by URL |
| `FETCH_MANY` | Fetch multiple items by URL |
| `FETCH_DETAIL` | Fetch a detail page |
| `TAG_SEARCH` | Browse by tag |
| `DATE_FILTER` | Filter by date range |
| `PAGINATION` | Multi-page results |

### Registered adapters

| Source | Capabilities | Requires JS |
| ------ | ------------ | :---------: |
| `google_search` | search, pagination | No |
| `ra` | list, fetch, fetch_detail, date_filter, search | Yes |
| `bandcamp` | fetch, list, fetch_detail, tag_search | Yes |
| `soundcloud` | search, fetch, fetch_detail | Yes |
| `rss` | fetch, fetch_many | No |

### API

```python
from runtime.crawler.sources import get_registry, AdapterCapability

reg = get_registry()
reg.list_sources()                    # ["google_search", "ra", "bandcamp", "soundcloud", "rss"]
reg.get("ra")                          # AdapterInfo
reg.get_adapter_class("ra")            # RACrawler
reg.list_capabilities("ra")            # ["list", "fetch", "fetch_detail", "date_filter", "search"]
reg.supports("ra", AdapterCapability.SEARCH)  # True
reg.get_stats()                        # {total_adapters: 5, source_types: [...], adapters: {...}}
```

## Probe Output (P9)

```json
{
  "available": true,
  "system_id": 41,
  "source_registry": {"total_adapters": 5, "source_types": ["google_search", "ra", "bandcamp", "soundcloud", "rss"]},
  "components": {
    "google_search_crawler": {"available": true, "capabilities": ["search", "pagination"]},
    "ra_crawler": {"available": true, "sample_events_url_len": 30, "supported_cities": 17, "capabilities": ["list", "fetch", "fetch_detail", "date_filter", "search"]},
    "bandcamp_crawler": {"available": true, "capabilities": ["fetch", "list", "fetch_detail", "tag_search"]},
    "soundcloud_crawler": {"available": true, "hydration_extraction": true, "capabilities": ["search", "fetch", "fetch_detail"]},
    "rss_feed_crawler": {"available": true, "sample_entries": 1, "capabilities": ["fetch", "fetch_many"]}
  }
}
```

## Provenance

- GoogleSearchCrawler — adapted from crawl4ai's `crawlers/google_search/crawler.py`
- RACrawler — P9 expansion of RA.co scaffold (event listings, search, detail)
- BandcampCrawler — P9 expansion of Bandcamp scaffold (releases, tags, search)
- SoundCloudCrawler — P9 expansion with hydration JSON extraction (sets, search)
- RSSFeedCrawler — fully implemented RSS 2.0 + Atom with stdlib ElementTree
- SourceRegistry — P9 new: capability catalog for adapter discovery and routing
