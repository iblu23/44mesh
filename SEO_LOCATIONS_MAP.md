# Mapa ustawień SEO w projekcie ALIEN

> Dokument opisuje, gdzie przechowywane są tytuły, meta opisy, Open Graph, keywords oraz JSON-LD pojawiające się w Google — we wszystkich wspieranych językach (PL / EN / DE).
>
> **Data wygenerowania:** 2026-04-22
> **Stack:** Next.js App Router + next-intl + Drizzle ORM + PostgreSQL

---

## Spis treści

1. [Cztery warstwy SEO](#1-cztery-warstwy-seo)
2. [Mapa stron → źródło meta](#2-mapa-stron--źródło-meta)
3. [Schemat SEO w bazie danych](#3-schemat-seo-w-bazie-danych)
4. [Panel admin — gdzie edytować bez kodu](#4-panel-admin--gdzie-edytować-bez-kodu)
5. [Biblioteki i helpery SEO](#5-biblioteki-i-helpery-seo)
6. [Structured data (JSON-LD)](#6-structured-data-json-ld)
7. [Sitemap i robots.txt](#7-sitemap-i-robotstxt)
8. [TL;DR — gdzie edytować co](#8-tldr--gdzie-edytować-co)
9. [Rekomendacje](#9-rekomendacje)
10. [SEO Command Center (hub admina)](#10-seo-command-center-hub-admina)

---

## 10. SEO Command Center (hub admina)

Superadmin-only zakładka `#seo-command-center` w panelu admina działa jako **single source of truth** dla całego website SEO. Łączy wszystkie warstwy i dane opisane powyżej, z dwustronnym deep-linkowaniem do wyspecjalizowanych edytorów.

### Nowe źródła danych

| Klucz | Tabela / wiersz | Co zawiera |
|---|---|---|
| `page_seo_overrides` | nowa tabela (migracja `drizzle/0024_page_seo_overrides.sql`) | per-page + per-locale overrides: title, meta description, canonical, H1, focus keywords, meta robots, OG/Twitter, schema markup, hreflang, breadcrumbs. |
| `site_settings.global_seo_defaults` | JSON w `site_settings` | OG image, Twitter handle, title template, weryfikacje Google/Bing/Yandex, `Organization` JSON-LD. |
| `site_settings.robots_txt_config` | JSON w `site_settings` | reguły user-agent (allow/disallow/crawl-delay), sitemaps, host, raw body. |
| `site_settings.sitemap_config` | JSON w `site_settings` | włączone segmenty, strategia `lastmod`, nadpisania `priority`. |

### Nowe API (`/api/admin/seo-command-center/*`)

Wszystkie write'y są gated przez `requireSuperAdminOnly`; read'y przez `requireAdminRole`:

- `GET /overview` – agregat (health score, coverage, duplicate titles, entity health).
- `GET|PUT|DELETE /pages/[key]` – CRUD per-page overrides.
- `GET /pages/[key]/audit` – audyt + score per locale.
- `GET|PUT /globals` – `global_seo_defaults`.
- `GET|PUT /robots` – `robots_txt_config` + rendered preview.
- `GET|PUT /sitemap` – `sitemap_config` + live URL counts per segment.
- `GET|PUT /schema-defaults` – Organization/MedicalClinic JSON-LD.
- `POST /bulk` – find-and-replace, noindex drafts, clear-all, revalidate caches.

### Runtime wiring

`src/app/layout.tsx` i `src/app/robots.ts` są teraz async – odczytują konfig z `site_settings` (cache tag `global-seo`). Każda filarowa strona (`home`, `kontakt`, `zespol`, …) wywołuje `loadPageSeoOverride(key, locale)` i mergeuje wynik przez `applyPageSeoOverride()` nad hardcoded fallbackiem.

### Nawigacja admina

- Tab `#seo-command-center` (`SUPERADMIN_ONLY_NAV_IDS`) z sub-hash routingiem (`#seo-command-center/pages/home`, …).
- Cross-links: Local SEO header zawiera przycisk _"Open global SEO Command Center →"_; hub linkuje do `#procedures`, `#staff`, `#news`, `#patient-content`, `#local-seo`, `#prices`.
- 11 paneli: Overview, Basic On-Page, Technical (robots.txt), Mobile & UX, Content, Indexing, Off-Page, Advanced (schema + OG/Twitter), Sitemap, Globals, Bulk Actions.
- Eksport/Import konfiguracji przez JSON prosto z paska nagłówkowego.

---

## 1. Cztery warstwy SEO

W aplikacji metadane pochodzą z **czterech równoległych źródeł**. Każda strona używa jednej lub kilku z nich.

| Warstwa | Gdzie | Języki | Przeznaczenie |
|---|---|---|---|
| **A. Defaulty aplikacji** | `src/app/layout.tsx` + `src/domains/seo/services/seoConfig.ts` (re-eksport: `src/lib/seoConfig.ts`) | globalne | `metadataBase`, `title.template`, OG/Twitter defaults, robots, ikony, weryfikacje |
| **B. Hardcoded w `page.tsx`** | większość pillar/listing pages w `src/app/[locale]/(marketing)/**` | ten sam tekst dla PL/EN/DE (różni się tylko `canonical` + `hreflang`) | statyczne strony marketingowe |
| **C. Tłumaczenia i18n (JSON)** | `src/i18n/locales/{pl,en,de}.json` — **wyłącznie** klucz `seo.consultation.{title,description}` | PL + EN + DE | jedyna strona z prawdziwym per-locale meta w JSON |
| **D. Baza danych (Drizzle)** | tabele `procedures`, `staff`, `news`, `patient_content`, `locations`, `content_locations`, `site_settings`, `content_translations` | zależne od tabeli | treści dynamiczne edytowane z panelu admin |

Centralna konfiguracja (site URL, klinika, mapowania locale → OG locale, statyczna lista `PROCEDURES`/`DOCTORS`) znajduje się w `src/domains/seo/services/seoConfig.ts` i jest re-eksportowana jako `src/lib/seoConfig.ts`.

Składanie `Metadata` odbywa się przez helper `generatePageMetadata()` z `src/lib/generatePageMetadata.ts` — to on dokleja sufiks `| ${SEO_CONFIG.siteName}`, buduje `hreflang` przez `buildHreflangLanguageUrls` oraz ustawia pola `other` (geo/medical).

---

## 2. Mapa stron → źródło meta

### 2.1 Strony statyczne (hardcoded)

Meta są wpisane na sztywno w pliku strony. **Ten sam tekst dla wszystkich locale**, parametr `locale` wpływa tylko na canonical/hreflang.

| Ścieżka | Plik |
|---|---|
| Home | `src/app/[locale]/(marketing)/page.tsx` |
| Zabiegi — listing | `src/app/[locale]/(marketing)/zabiegi/page.tsx` |
| Aktualności — listing | `src/app/[locale]/(marketing)/aktualnosci/page.tsx` |
| Dla pacjentów — listing | `src/app/[locale]/(marketing)/dla-pacjentow/page.tsx` |
| Zespół — listing | `src/app/[locale]/(marketing)/zespol/page.tsx` |
| Galeria | `src/app/[locale]/(marketing)/galeria/page.tsx` |
| Kontakt | `src/app/[locale]/(marketing)/kontakt/page.tsx` |
| Nasze centrum | `src/app/[locale]/(marketing)/nasze-centrum/page.tsx` |
| International PL | `src/app/[locale]/(marketing)/international-plastic-surgery-poland/page.tsx` |
| DE patients | `src/app/[locale]/(marketing)/plastic-surgery-germany-patients/page.tsx` |
| UK patients | `src/app/[locale]/(marketing)/plastic-surgery-uk-patients/page.tsx` |
| USA patients | `src/app/[locale]/(marketing)/plastic-surgery-usa-patients/page.tsx` |
| Medical travel | `src/app/[locale]/(marketing)/medical-travel/page.tsx` |
| Booking | `src/app/[locale]/booking/page.tsx` |
| Polityka prywatności | `src/app/[locale]/(marketing)/polityka-prywatnosci/page.tsx` |
| Regulamin | `src/app/[locale]/(marketing)/regulamin/page.tsx` |
| Polityka cookies | `src/app/[locale]/(marketing)/polityka-cookies/page.tsx` |
| Admin news edit (noindex) | `src/app/[locale]/(admin)/admin/news/[id]/edit/layout.tsx` |

**Jak edytować:** bezpośrednio w odpowiednim `page.tsx` (obiekt przekazywany do `generatePageMetadata()` albo `export const metadata`).

### 2.2 Konsultacja — jedyna strona z prawdziwym i18n

`src/app/[locale]/(marketing)/konsultacja/page.tsx` pobiera przez `getTranslations({ locale, namespace: 'seo.consultation' })`:

- `title` — z `src/i18n/locales/pl.json`, `en.json`, `de.json`
- `description` — jw.
- `keywords` — **nadal hardcoded** w kodzie strony (nie w JSON)

### 2.3 Strony dynamiczne (`[slug]`) — meta z bazy danych

| Ścieżka URL | Plik | Tabela DB | Pola SEO |
|---|---|---|---|
| `/zabiegi/[slug]` | `zabiegi/[slug]/page.tsx` | `procedures` | `seo_title`, `seo_description`, `seo_keywords`, `canonical_url`, `og_title`, `og_description`, `og_image_url`, `og_image_alt`, `image_alt`, `schema_markup`, `seo_data`, `seo_score` |
| `/zabiegi/[slug]/[location]` | `zabiegi/[slug]/[location]/page.tsx` | `content_locations` + `procedures` + `locations` | `title_variant`, `description_variant`, `canonical_url`, `hreflang_overrides`, OG, Twitter, `focus_keywords`, `robots_directives`, `h1_override`, `schema_markup` |
| `/aktualnosci/[slug]` | `aktualnosci/[slug]/page.tsx` | `news` | `seo_metadata` (JSON: `seoTitle`, `metaDescription`, OG, focus keyword) |
| `/dla-pacjentow/[slug]` | `dla-pacjentow/[slug]/page.tsx` | `patient_content` | `seo_metadata` (JSON) |
| `/zespol/[slug]` | `zespol/[slug]/page.tsx` | `staff` | `seo_title`, `seo_description`, `seo_keywords`, `canonical_url`, OG, `seo_data` |
| `/staff/[slug]/[location]` | `staff/[slug]/[location]/page.tsx` | `content_locations` + `staff` | jak wyżej dla `content_locations` |
| `/blog/[slug]/[location]` | `blog/[slug]/[location]/page.tsx` | `content_locations` + `news` | jak wyżej dla `content_locations` |
| `/locations/[slug]` | `locations/[slug]/page.tsx` | `locations` | `meta_title`, `meta_description`, `seo_keywords` |

### 2.4 Cennik — hybryda DB + fallback PL/EN/DE

`src/app/[locale]/(marketing)/cennik/page.tsx` łączy dwa źródła:

1. **Hardcoded fallback** — `PRICE_LIST_METADATA` w pliku strony z trzema blokami dla `pl` / `en` / `de` (title, description, keywords)
2. **Override z bazy** — klucz `price_list_seo_config` w tabeli `site_settings` (JSON per locale + JSON-LD + hreflang overrides)

**Flow edycji:**

```
Admin UI → PUT /api/admin/page-seo/cennik → site_settings.value (JSON)
                                          ↓
                  loadPriceListSeoConfig() ← generateMetadata (runtime)
```

- UI: `src/components/admin/price-manager/PriceListSeoConfig.tsx`
- API: `src/app/api/admin/page-seo/cennik/route.ts` (GET/PUT, `requireAdminRole`, walidacja JSON-LD + hreflang)
- Serwer: `src/lib/priceListSeoConfig.server.ts` (odczyt/zapis Drizzle)
- Typy: `src/lib/priceListSeoConfig.ts`
- Klient: `src/services/adminApi/modules/seo.ts`

### 2.5 Aliasy tras (re-export `generateMetadata`)

| Alias | Oryginał |
|---|---|
| `news/page.tsx` | `aktualnosci/page.tsx` |
| `news/[slug]` | `aktualnosci/[slug]` |
| `procedures/page.tsx` | `zabiegi/page.tsx` |
| `procedures/[slug]` | `zabiegi/[slug]` |
| `patients/*` | `dla-pacjentow/*` |
| `team/*` | `zespol/*` |

### 2.6 Country markets (bez `[locale]` w URL)

Osobne drzewo `src/app/(country-markets)/**` dla rynków międzynarodowych (huby UK / Germany / USA / Poland, miasta, landingi procedur, porównania). Meta **hardcoded w TypeScript**, język przypisany per-rynek (`en-US`, `en-GB`, `de-DE`, `pl-PL`).

- `src/lib/geoAuthority.ts` — `buildCountryHubMetadata`, `buildCityPageMetadata`, `buildProcedureAuthorityMetadata`, `buildComparisonMetadata`
- `src/lib/internationalMarkets.ts` — `buildCountryPageMetadata`, `buildInternationalMetadata`
- Strony: `src/app/(country-markets)/uk/page.tsx`, `germany/page.tsx`, `usa/page.tsx`, `poland/page.tsx`, `international/page.tsx`, `{market}/services/page.tsx`, `{market}/procedures/page.tsx`
- Komponenty współdzielone: `src/app/(country-markets)/_shared/CountryHubAuthorityPage.tsx`, `ProcedureAuthorityPage.tsx`

---

## 3. Schemat SEO w bazie danych

Definicja tabel: **`src/db/schema.ts`**.

### `procedures`

`seo_title`, `seo_description`, `seo_keywords`, `canonical_url`, `og_title`, `og_description`, `og_image_url`, `og_image_alt`, `image_alt`, `seo_score`, `seo_data` (json), `schema_markup` (json — JSON-LD).

### `procedure_seo_metadata`

Osobna tabela rozszerzeń SEO procedur (FK `procedure_id`): `meta_title`, `meta_description`, `seo_keywords`, `canonical_url`, OG, `seo_data`, `seo_score`.

### `staff`

`seo_title`, `seo_description`, `seo_keywords`, `canonical_url`, OG, `seo_score`, `seo_data`.

### `news`

Pole JSON `seo_metadata` zawierające `seoTitle`, `metaDescription`, OG, focus keyword. Typy w `src/features/news/types.ts`.

### `patient_content`

Pole JSON `seo_metadata` — struktura analogiczna do `news`.

### `locations`

`meta_title`, `meta_description`, `seo_keywords` + treść lokalna i dane geo.

### `content_locations` (local SEO — intersekcja encja × miasto)

`title_variant`, `description_variant`, `content_variant`, `canonical_url`, `hreflang_overrides` (json), OG, Twitter, `focus_keywords`, `robots_directives`, `h1_override`, `schema_markup` (json), flagi publikacji.

### `site_settings`

Klucz-wartość. Dla SEO używany klucz **`price_list_seo_config`** (JSON konfiguracji cennika per locale).

### `content_translations`

Tabela tłumaczeń pól: `entity_type`, `entity_id`, `lang`, `field_name`, `value`. Używana m.in. do tłumaczenia **slugów EN/DE** w sitemapach.

---

## 4. Panel admin — gdzie edytować bez kodu

| Obszar SEO | Komponent admin | Tabela docelowa |
|---|---|---|
| Strona `/cennik` | `src/components/admin/price-manager/PriceListSeoConfig.tsx` | `site_settings.price_list_seo_config` |
| Zabiegi | `src/components/admin/ProcedureSeoFields.tsx` + `ProcedureEditor.tsx` | `procedures` (+ `procedure_seo_metadata`) |
| Zespół | `src/components/admin/StaffSeoFields.tsx` + `StaffManager.tsx` | `staff` |
| Aktualności | `src/components/admin/news-editor/SeoScorePanel.tsx` + `NewsArticleEditor.tsx` | `news.seo_metadata` |
| Treści pacjentów | `src/components/admin/PatientContentManager.tsx` | `patient_content.seo_metadata` |
| Local SEO (miasto × encja) | `src/components/admin/local-seo/LocalSeoManagerContainer.tsx` + `useLocalSeoActions.ts` | `content_locations`, `locations` |

**Warstwa klienta API:** `src/services/adminApi/modules/seo.ts` — funkcje `getPriceListSeoConfig`, `updatePriceListSeoConfig`, plus wywołania local SEO, locations, content-locations, AI assist.

**Inne API wpływające na SEO:**

- `src/app/api/content-locations/*` — aktualizacja pól SEO lokalnych stron
- `src/app/api/locations/*` — `meta_title`, `meta_description` dla `locations`
- `src/app/api/ai/local-seo-assist/route.ts` — AI dla local SEO
- `src/app/api/ai/generate-location-content/route.ts` — generowanie treści/meta/schema

---

## 5. Biblioteki i helpery SEO

| Plik | Rola |
|---|---|
| `src/lib/generatePageMetadata.ts` | Składanie obiektu `Metadata` Next.js (title, OG, hreflang, geo) |
| `src/domains/seo/services/seoConfig.ts` | Centralna konfiguracja (URL, klinika, `PROCEDURES`, `DOCTORS`, mapy locale) |
| `src/lib/seoConfig.ts` | Re-eksport domeny |
| `src/lib/priceListSeoConfig.ts` | Typy, normalizacja, parsing JSON-LD/hreflang, default JSON-LD cennika |
| `src/lib/priceListSeoConfig.server.ts` | Odczyt/zapis `site_settings` (Drizzle) |
| `src/lib/geoAuthority.ts` | Meta dla hubów miast/procedur/porównań |
| `src/lib/internationalMarkets.ts` | Meta dla `/international` i `/{market}/*` |
| `src/lib/medicalSchema.ts` | Re-eksport builderów JSON-LD z `src/domains/seo/services/medicalSchema.ts` |
| `src/lib/procedureSeo.ts` | Slug, analiza SEO, `buildProcedureJsonLd`, breadcrumb JSON-LD |
| `src/lib/staffSeo.ts` | `buildStaffJsonLd`, person schema |
| `src/lib/jsonLd.ts` | Serializacja + tag `<script type="application/ld+json">` |
| `src/lib/localSeoOg.ts` | Wyciąganie OG z `schema_markup` local SEO |
| `src/lib/seoQuality.ts` | Ocena jakości / kanibalizacji / kompletności schema |
| `src/lib/seoSentinel.ts` | Walidacja tożsamości geo, raporty sentinel |
| `src/config/seoSentinelProfiles.ts` | Wagi scoringu meta |
| `src/features/news/seo-utils.ts` | Generowanie/sugestie SEO dla newsów |
| `src/features/seo/services/seoSentinel.ts` | Walidacja JSON-LD (`MedicalBusiness`, `MedicalProcedure`) |
| `src/server/services/localSeoGenerationService.ts` | Agregacja danych pod local SEO |

---

## 6. Structured data (JSON-LD)

**Buildery kanoniczne:** `src/domains/seo/services/medicalSchema.ts` (eksponowane przez `src/lib/medicalSchema.ts`) — `MedicalClinic`, `LocalBusiness`, `MedicalProcedure`, `Physician`, `FAQPage`, `BreadcrumbList`, warianty location-aware.

**Komponent renderujący:** `src/components/StructuredData.tsx`.

**Miejsca wstrzykiwania JSON-LD:**

- `src/app/[locale]/(marketing)/page.tsx` — home
- `kontakt/page.tsx`, `cennik/page.tsx`, `zespol/page.tsx`, `galeria/page.tsx`
- `zabiegi/[slug]/page.tsx` (+ wariant `[location]`) — via `schema_markup` z DB
- `staff/[slug]/[location]/page.tsx`, `blog/[slug]/[location]/page.tsx`
- Strony international (`international-plastic-surgery-poland`, UK/USA/DE satellite)
- `src/app/(country-markets)/_shared/CountryHubAuthorityPage.tsx`, `ProcedureAuthorityPage.tsx`
- `src/components/BreadcrumbNav.tsx` — `BreadcrumbList`
- `src/features/procedures/faqSnippets.ts` — FAQPage inline

**Typy schema obecne w kodzie:** `MedicalBusiness`, `LocalBusiness`, `MedicalClinic`, `MedicalProcedure`, `Physician`, `FAQPage`, `CollectionPage`, `NewsArticle`.

**Legacy / deprecated:**

- `src/utils/structuredData.ts` — stary helper DOM `injectStructuredData`
- `src/constants/schemas.ts` — statyczny `MedicalClinic` (zastępowany przez `buildMedicalClinicSchema()`)

---

## 7. Sitemap i robots.txt

### `robots.ts`

`src/app/robots.ts` — `MetadataRoute.Robots` + lista sitemap:

- `sitemap.xml`
- `sitemap-pl.xml`, `sitemap-en.xml`, `sitemap-de.xml`
- `sitemap-international.xml`
- Endpointy `/api/sitemap/*`

### Route handlery sitemap

| Plik | Zakres |
|---|---|
| `src/app/sitemap.xml/route.ts` | Root |
| `src/app/sitemap-pl.xml/route.ts` | PL |
| `src/app/sitemap-en.xml/route.ts` | EN |
| `src/app/sitemap-de.xml/route.ts` | DE |
| `src/app/sitemap-international.xml/route.ts` | Country markets |
| `src/app/sitemap-shared.ts` | Wspólna logika + tłumaczenia slugów z `content_translations` |
| `src/app/api/sitemap/index/route.ts` | Indeks |
| `src/app/api/sitemap/{procedures,staff,news,patients}/route.ts` | Fragmenty |

> **Uwaga:** projekt nie używa default-exportu `src/app/sitemap.ts` Next 13+. Zamiast tego — dedykowane route handlery `*.xml/route.ts`.

---

## 8. TL;DR — gdzie edytować co

| Co edytujesz | Gdzie |
|---|---|
| Title/description **konsultacji** (PL/EN/DE) | `src/i18n/locales/{pl,en,de}.json` → klucz `seo.consultation` |
| Title/description **cennika** (PL/EN/DE) | Admin → `PriceListSeoConfig` (zapis do `site_settings`) **lub** fallback `PRICE_LIST_METADATA` w `cennik/page.tsx` |
| SEO pozostałych stron statycznych (home, zabiegi-listing, kontakt, zespół-listing, galeria, medical-travel, landingi krajowe, legal) | Bezpośrednio w odpowiednim `page.tsx` — **ten sam tekst dla wszystkich locale**, różnią się tylko `canonical` + `hreflang` |
| SEO podstron dynamicznych (zabiegi, staff, news, patient-content, locations) | Panel admin odpowiedniego zasobu → DB |
| Strony lokalne (procedura × miasto, staff × miasto, blog × miasto) | Panel **Local SEO** → tabela `content_locations` |
| Huby country-markets (`/uk`, `/germany`, `/usa`, `/poland`, `/international`, `/{market}/procedures`) | `src/lib/geoAuthority.ts` i `src/lib/internationalMarkets.ts` |
| JSON-LD / structured data | Buildery w `src/domains/seo/services/medicalSchema.ts` + pole `schema_markup` w `procedures` / `content_locations` (edytowalne w adminie) |
| Sitemap + tłumaczone slugi EN/DE | `src/app/sitemap-*.xml/route.ts` + tabela `content_translations` |
| Defaulty globalne (OG image, template tytułu, robots) | `src/app/layout.tsx` + `src/domains/seo/services/seoConfig.ts` |

---

## 9. Rekomendacje

**Kluczowa obserwacja:** poza `/konsultacja` i `/cennik` **żadna strona statyczna nie ma różnych tekstów SEO per język** — mają tylko różne URL-e i `hreflang`. Dla Google oznacza to te same `<title>` i `<meta description>` dla PL/EN/DE na takich stronach jak home, kontakt, zespół, galeria, medical-travel.

### Opcje naprawy (jeżeli potrzebne są zlokalizowane meta)

**Opcja 1 — przez i18n JSON (lekka, bez bazy):**

1. Dodać do `src/i18n/locales/{pl,en,de}.json` sekcję `seo.home`, `seo.kontakt`, `seo.zespol` itd.
2. Przepisać `generateMetadata` w odpowiednich `page.tsx` na `getTranslations({ locale, namespace: 'seo.<page>' })`.
3. Wzorzec analogiczny do obecnej `konsultacja/page.tsx`.

**Opcja 2 — przez `site_settings` + panel admin (elastyczna, edytowalna bez deployu):**

1. Rozszerzyć wzorzec `price_list_seo_config` na kolejne klucze (`home_seo_config`, `contact_seo_config` itd.).
2. Dodać odpowiednie komponenty admin na bazie `PriceListSeoConfig.tsx`.
3. Dodać endpointy `/api/admin/page-seo/<page>` analogiczne do `/cennik`.
4. W `generateMetadata` wołać odpowiednik `loadPriceListSeoConfig()`.

**Opcja 3 — dedykowana tabela `page_seo_overrides`:**

Jedna tabela (`page_key`, `locale`, `title`, `description`, `og_*`, `keywords`) + jeden uniwersalny endpoint + jeden uniwersalny komponent admin. Najczystsza architektonicznie, ale wymaga większego refaktoru.

### Checklist audytu pod Google (sugerowany następny krok)

- [ ] Sprawdzić spójność `<title>` PL vs EN vs DE dla top-10 stron (Search Console)
- [ ] Zweryfikować pokrycie `hreflang` dla wszystkich locale (w tym x-default)
- [ ] Skontrolować długości `title` (≤ 60 znaków) i `description` (≤ 160 znaków) — narzędzie `seoQuality.ts` może to zautomatyzować
- [ ] Sprawdzić, czy `canonical` w `booking/page.tsx` wskazuje prawidłowy URL (zanotowana rozbieżność `/rezerwacja` vs routing)
- [ ] Zweryfikować poprawność JSON-LD `MedicalClinic` / `MedicalProcedure` w Google Rich Results Test
- [ ] Porównać `sitemap-{pl,en,de}.xml` pod kątem kompletności slugów z `content_translations`

---

*Dokument wygenerowany automatycznie na podstawie analizy kodu. W razie rozszerzeń (nowe strony, nowe tabele SEO) należy zaktualizować odpowiednie sekcje.*
