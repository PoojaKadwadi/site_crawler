# SiteCrawler 2.0: website crawler and SEO audit platform

A local, free, zero-dependency platform that crawls a whole website, audits technical, on-page and content SEO, researches keywords from first-party data, compares competitors, tracks issues across crawls and produces reports.

Requires Python 3.9+ only. No packages to install, and no paid APIs.

## Quick start

Run `python sitecrawler.py`. Your browser opens on **New audit**: type a website address (e.g. `example.com`) and click **Audit website**. Everything else is automatic: the project is created, every page is found and checked, the results and "what to fix first" appear, and the full report is one click away. A mobile speed test of the homepage also runs in the background and is added to the report (this can be turned off in Settings).

```
python sitecrawler.py                      # web app at http://127.0.0.1:8765
python sitecrawler.py https://example.com  # crawl + audit from the terminal, writes report-example.com/
python sitecrawler.py --help               # all options
```

You can also double-click `start-windows.bat`, or run `./start-mac-linux.sh` on Mac/Linux. Data is stored in `data/sitecrawler.db`, a single SQLite file you can back up by copying it.

To audit a development site on `localhost`, turn on **Settings → Network safety**, or pass `--allow-private` on the command line. Private addresses are blocked by default.

---

## 1. Implementation summary

This build is phase 1 of the master specification. It extends the original single-file crawler into a modular application, keeping its stack: Python standard library plus a no-build HTML/JS UI. The spec says not to switch frameworks without a strong reason, so the stack stays the same. SQLite (bundled with Python) replaces PostgreSQL and needs no server. Background work runs in threads.

Every module listed below is connected to real crawling, analysis and storage. Nothing shows sample data. Features that need an external provider are marked "not implemented yet" in **Settings → Integrations** rather than shown as placeholder screens.

## 2. Implemented modules

| Module | What it does |
|---|---|
| Website projects | Multiple projects, each with URL, description, country, city, language, search engine, industry, competitors, target keywords, brand terms, ownership confirmation, crawl config, schedule and alert thresholds. |
| Crawl engine | Discovers URLs from the start page, internal links, `<link rel=next/prev>` pagination, iframes, robots.txt sitemaps, `/sitemap.xml`, sitemap indexes (incl. gzip) and manual URL lists. Records images and documents as assets. Supports max URLs, depth, delay, concurrency, timeout, retries with exponential backoff and `Retry-After`, user agent choice, include/exclude regex, query-parameter modes, subdomain scope, path scope, external link checking, robots.txt and `Crawl-delay`, meta nofollow, stop (cancellation), and 5 MB response caps. |
| Safety | SSRF protection blocks localhost, private, link-local and reserved IPs, re-checked on every redirect hop. Redirects are followed manually, with loop detection. Only http(s) is allowed. The server binds to 127.0.0.1, checks the Host header (DNS-rebinding defence), requires a custom header on writes (CSRF defence), caps request bodies and sends a CSP header. |
| JavaScript rendering | Optional, via Playwright. It renders during crawls and records raw-vs-rendered word, link and title differences plus a JS-dependence flag. There is also a one-click "Compare raw vs rendered" for any page. |
| Technical SEO (68 original + 5 JavaScript + 29 from your stage guides = 102 checks) | 4xx, 5xx and failed fetches, redirect chains, redirect loops, temporary redirects, links to redirects, soft-404 candidates, robots-blocked URLs, noindex (meta and X-Robots-Tag), missing, multiple or broken canonicals, canonical/noindex conflicts, sitemap URLs that are non-200, redirecting, noindex, non-canonical or blocked, sitemap file errors, missing sitemap or robots.txt, orphan pages, deep pages, trailing-slash and parameter duplicates, insecure internal links, mixed content, URL structure. |
| On-page SEO | Missing, multiple, long, short and duplicate titles. Missing, multiple, long, short and duplicate descriptions. Missing H1, multiple H1 (reported as an observation, not an error), empty headings, skipped heading levels. |
| Content | Thin content (configurable threshold, skips contact and legal pages), exact duplicates (text hash), near-duplicates (SimHash candidates verified by Jaccard similarity, reported with the score), and English readability (Flesch). |
| Mobile & accessibility | Viewport missing, non-responsive or zoom-blocking. Missing `lang`. Images without alt (decorative `alt=""` is respected). Links without accessible text. Unlabelled form fields. |
| Internal linking | Pages linking to broken internal or external URLs, dead-end pages, internal nofollow links, inlink counts per page. |
| Structured data | JSON-LD parsing including `@graph` and nested objects. Required and recommended properties for 25+ Schema.org types and local-business subtypes. Date, URL, price and currency format checks. Missing `@context`, duplicate singleton entities, and headline vs visible title mismatch. Copyable JSON-LD templates with clearly marked placeholders. |
| Page classification | Homepage, about, contact, service, product, category, blog listing, blog article, landing, location, FAQ, pricing, legal, other, using URL patterns, og:type and schema. Users can override the type per URL. |
| Blog analyzer | For each article: author, published and modified dates, section, tags, words, readability, images, internal links in and out, headings and schema. Flags thin or duplicate content, missing metadata, author or date, staleness (over 18 months), missing images or alt text, few internal links, orphaned articles, missing Article schema, and broken outbound citations. |
| Keyword research | Seed expansion from three labelled sources: phrases found on your crawled pages (with page counts), phrases from crawled competitor pages, and seed+modifier templates (marked as not validated demand). Covers questions, long, mid and short tail, local, comparison, brand and seasonal types. Rule-based intent with an explanation and confidence for each keyword. Clustering with same-page or separate-page recommendations, keyword-to-URL mapping with evidence, and target keyword coverage scoring. Saved keyword lists support favourites, tags, filters (intent, words, volume, include/exclude), CSV import (keeps provider volumes and labels their source) and CSV export. |
| Cannibalization | Candidate page groups with the same intent and overlapping titles, H1s and top phrases, plus a recommended primary page and consolidation advice. These are explicitly labelled as not based on ranking data. |
| Competitors | Crawls each competitor domain (up to 300 pages), compares structure, page types, metadata coverage, content depth, internal links, response time and schema usage side by side, and finds content gaps (phrases in competitor titles and headings missing from your site). |
| PageSpeed | Google PageSpeed Insights API v5 (free; a key is optional). Shows category scores, Lighthouse lab metrics, Chrome UX Report field metrics (URL and origin, p75 including INP) shown separately, opportunities with savings and affected resources, and diagnostics. Results are stored per project. |
| Scoring | Separate scores for technical, on-page, content, internal linking, structured data, mobile, accessibility and performance, plus keywords when targets are set, and overall. They follow a documented method and the weights and thresholds are configurable. Each score is shown alongside its previous value and the change. These scores are never presented as Google metrics. |
| Issue management | Each issue has a stable fingerprint ID, project, URL, category, severity, description, evidence, fix, first and last detected dates and crawls, a status (open, in progress, fixed, verified, ignored, false positive), assignee, notes and history. Bulk status changes are supported. When you re-crawl, fixed problems are verified automatically and issues that return are reopened. |
| History & monitoring | Crawl comparison: score changes, new and removed URLs, newly broken and fixed URLs, title and description changes, and new and resolved findings by type. Daily, weekly and monthly scheduled crawls run in-process. After each crawl, alerts are raised for new broken URLs, new and removed URLs, metadata changes, sitemap count changes, new critical issues, and score drops above your threshold. |
| Reports | A self-contained HTML report (print or save as PDF from the browser) with scores and changes, crawl summary, a priority action plan with evidence, blog, duplicate content, keywords, cannibalization, PageSpeed, history, data sources, methodology and limitations. Exports: pages, issues, links, external links and keywords as CSV, plus full JSON. |
| UI | 14 working sections: dashboard, projects, crawler with live progress, issues with evidence drawer, pages with full page report, indexing and sitemaps, structured data, blog and content, keyword research, competitors, PageSpeed, history and alerts, reports, and settings and integrations. Supports light and dark mode and is responsive. |

## 3. Files

| File | Purpose |
|---|---|
| `sitecrawler.py` | Entry point: web app and CLI (replaces the old single-file crawler, same commands) |
| `seo/urls.py` | URL normalisation, tracking and session parameter handling, scope, host validation |
| `seo/http.py` | Fetcher: SSRF guard, manual redirects, retries, backoff, decompression, size caps |
| `seo/extract.py` | HTML extraction, readability, SimHash, shingles, Jaccard |
| `seo/crawler.py` | Crawl engine |
| `seo/render.py` | Optional Playwright rendering |
| `seo/analyzer.py` | Check catalogue, analysis, scoring, classification, blog inventory |
| `seo/schema.py` | JSON-LD validator and templates |
| `seo/keywords.py` | Keyword discovery, intent, clustering, mapping, cannibalization, gaps |
| `seo/pagespeed.py` | PageSpeed Insights client and parser |
| `seo/db.py` | SQLite schema and access layer |
| `seo/service.py` | Orchestration, issue lifecycle, comparisons, alerts, keywords, competitors, scheduler, exports |
| `seo/reports.py` | HTML report |
| `seo/server.py` | REST API and static server |
| `static/index.html` | Web app (replaces the old `index.html`) |
| `tests/` | Fixture website and the unit, integration and end-to-end tests |

## 4. Database

SQLite in WAL mode, with the schema created automatically and its version recorded in the `meta` table. The tables are:

* **`projects`:** project settings. Lists and configs are stored as JSON.
* **`crawls`:** one row per crawl, with config, stats, scores and meta (analysis outputs: duplicates, blog inventory, phrases, cannibalization, sitemap data, issue snapshot).
* **`pages`:** one row per URL per crawl, with indexed columns plus full JSON data, stored text, per-page scores and schema result.
* **`links`:** source, target, anchor, nofollow, internal and tag, indexed by source and target.
* **`issues`:** persistent, fingerprinted findings with lifecycle and history.
* **`page_overrides`:** user page-type overrides.
* **`keywords`:** saved keywords with source, intent, types, provider volume and its source, mapping, cluster, tags, list, favourite and history.
* **`pagespeed`:** stored PageSpeed results.
* **`alerts`:** alerts generated after crawls.
* **`settings`:** API key, private-network toggle and scoring settings.
* **`audit_log`:** project, crawl and settings actions.

## 5. API endpoints

All endpoints return JSON. Write requests need the header `X-Requested-With: SiteCrawler`.

| Method & path | Purpose |
|---|---|
| `GET /api/health` | Status and running crawls |
| `GET /api/integrations` | Capability and data-source status |
| `GET/PUT /api/settings` | API key, private networks, scoring weights and thresholds |
| `GET /api/methodology` | Scoring method and full check catalogue |
| `POST /api/quick-audit` | One-step audit: `{url}` → finds or creates the project and starts the crawl |
| `GET/POST /api/projects` | List or create projects |
| `GET/PUT/DELETE /api/projects/{id}` | Read, update or delete a project |
| `GET /api/projects/{id}/dashboard` | Dashboard data |
| `POST /api/projects/{id}/crawl` | Start a crawl (optional `config` overrides) |
| `GET /api/projects/{id}/crawls?kind=` | Crawl history |
| `GET /api/crawls/{id}` | Crawl status, stats, log and summary |
| `POST /api/crawls/{id}/stop` | Cancel a crawl (collected pages are still analysed) |
| `GET /api/crawls/{id}/pages?kind&status&category&q&sort&dir&offset&limit&since_id` | Paginated URL list |
| `GET /api/crawls/{id}/page?url=` | Full page report |
| `GET /api/crawls/{id}/section/{schema\|sitemaps\|blog\|duplicates\|cannibalization\|site_phrases\|keyword_coverage\|assets\|summary}` | Analysis sections |
| `GET /api/crawls/{id}/keywords` | Site phrases, cannibalization and coverage |
| `GET /api/crawls/compare?a=&b=` | Compare two crawls |
| `GET /api/crawls/{id}/report.html[?download=1]` | HTML report |
| `GET /api/crawls/{id}/export/{pages\|issues\|links\|external}.csv`, `GET /api/crawls/{id}/export.json` | Exports |
| `GET /api/projects/{id}/issues?status&severity&category&code&q&url&offset&limit` | Issues with type facets |
| `PATCH /api/issues/{id}` | Status, assignee, notes |
| `POST /api/projects/{id}/issues/bulk` | Bulk status update |
| `PUT /api/projects/{id}/overrides` | Page-type override |
| `POST /api/projects/{id}/keywords/research` | Keyword ideas, clusters and mapping |
| `GET/POST /api/projects/{id}/keywords` | Saved keywords (with filters) or save keywords |
| `POST /api/projects/{id}/keywords/import`, `POST .../keywords/delete`, `GET .../keywords/export.csv` | Keyword import, delete and export |
| `PATCH /api/keywords/{id}` | Favourite, tags, list, mapping, provider volume |
| `GET /api/projects/{id}/competitors`, `POST .../competitors/crawl` | Competitor comparison and crawls |
| `GET/POST /api/projects/{id}/pagespeed` | PageSpeed history or run a test |
| `GET /api/projects/{id}/alerts`, `POST .../alerts/read` | Alerts |
| `POST /api/render-check` | Raw vs rendered comparison (Playwright) |
| `GET /api/schema/template?type=` | JSON-LD template |

## 6. External services

| Service | Needed for | Cost | Status |
|---|---|---|---|
| None | Crawling, all audits, schema, keywords from content, competitors, issues, history, reports | Free | Built in |
| Google PageSpeed Insights API | Lighthouse lab data and CrUX field data | Free; key optional (raises quota) | Implemented |
| Playwright + Chromium | JavaScript rendering | Free, open source | Implemented, optional install |
| Google Search Console API | Queries, clicks, impressions, CTR, position, URL inspection | Free, needs OAuth + verified site | Not implemented yet |
| Google Ads API (Keyword Planner) | Real search volume, CPC, ad competition | Needs an Ads account + developer token | Not implemented; CSV import is supported instead |
| Backlink index provider | Backlinks, referring domains | Usually paid | Not implemented |
| LLM API | Conversational AI assistant, rewrites | Usually paid | Not implemented; rule-based recommendations are built in |

## 7. Free vs provider-dependent

**Fully free and internal:** everything in section 2.

**Provider-dependent, and never fabricated:**

* **Search volume, CPC and ad competition:** shown as "Search volume data unavailable from connected sources." until you import provider data.
* **Keyword difficulty, rankings, SERP features, traffic and backlinks:** not shown.
* **Search Console data:** not shown.
* **Google index status:** only crawl-side indexability (robots, noindex, canonical, sitemap) is reported.

## 8. Testing results

Run the tests with `./run-tests.sh` or `run-tests.bat`. The suite has **130 tests, all passing**:

* **Unit tests (17):** URL normalisation, host validation, tracking and session parameter removal, metadata, heading, link, image and label extraction, malformed HTML, SimHash and Jaccard, schema validation (invalid JSON, required properties, value formats, mismatch, duplicates, `@graph`), intent, seed expansion never inventing volume, clustering, cannibalization, SSRF blocking, scoring arithmetic, PageSpeed parsing, and graceful handling of missing Playwright.
* **Integration and end-to-end tests (15, including the one-step audit):** real crawls of a local fixture site containing broken links, a 410 page, a redirect chain with a 302, a redirect loop, a soft 404, robots.txt restrictions, an orphan page reached only via the sitemap, a noindex page in the sitemap, a canonical pointing to a 404, missing and duplicate titles, multiple H1s, skipped headings, missing alt text, exact and near-duplicate pages, invalid JSON-LD, a slow page, URL parameters with tracking parameters, pagination, and a broken external link.
* **What the end-to-end tests verify:** each finding on the right URL with evidence, blog detection with author and staleness, page-type override, keyword research with mapping, CSV import with provider volume, competitor crawl, reports and exports, a second crawl after "fixing" a page (the issue is auto-verified, an unfixed issue stays open, the title change appears in the comparison, a metadata alert is raised), manual issue workflow, the scheduler, and the API (CRUD, CSRF and Host checks, 404s, validation, SSRF block).

Additional checks were run during development:

* **UI:** all 14 UI screens and the key interactions (page and issue drawers, keyword research, saved and site keywords, crawl comparison, blog tab, schema template, project form) were exercised headlessly with jsdom against a live server with real crawl data. There were zero JavaScript errors.
* **Scale:** a 3,000-page synthetic site was crawled in 20 s with 16 workers and analysed in 12 s, producing 12,011 findings. Paginated page and issue queries ran in 5–10 ms.

## 9. Known limitations

* **Not implemented yet:** Search Console, Google Analytics, Keyword Planner, Trends, backlink providers, Google Business Profile, the LLM assistant, user accounts and multi-user authorisation (it is a single-user local app bound to localhost), email notifications (alerts appear in the app), and crawl resumption (stopping keeps and analyses what was collected).
* **Not tested in the development environment:** Playwright rendering (the browser download was blocked) and live PageSpeed calls (Google's API was unreachable). The parser is tested against the documented response shape.
* **Analysis caps:** keyword phrase analysis uses up to 3,000 pages per crawl, and near-duplicate verification compares up to 2,000 candidate pairs.
* **Heuristic rules:** page classification, intent and soft-404 detection are rules, and readability is English-only. Each heuristic result shows the reasoning or evidence behind it.
* **No axe-core:** accessibility checks are HTML-based. PageSpeed's accessibility category score covers Lighthouse's axe checks.
* **DNS rebinding during crawls:** IPs are checked when resolved, but a hostile DNS server could still race the check. This is acceptable for a local tool, and the guard is noted here.
* **Single process:** SQLite and in-process threads suit one machine. A multi-user deployment would need PostgreSQL, a job queue and authentication.

## 10. Deployment

1. Install Python 3.9+ from python.org.
2. Unzip, then run `python sitecrawler.py`.
3. Optionally enable JavaScript rendering with `pip install -r requirements-optional.txt` followed by `playwright install chromium`.
4. Optionally add a PageSpeed API key under **Settings**.
5. For scheduled audits, leave the app running; schedules are checked every minute. Alternatively, run the CLI from cron or Task Scheduler, e.g. `python sitecrawler.py https://example.com -o reports/today`.
6. The server listens on 127.0.0.1 only. Don't expose it to a network without adding authentication.


---

# Phase 2: SEO knowledge library and intelligence engine

This phase extends the existing application; nothing was rebuilt. All earlier features, screens, data and commands keep working. The database upgrades itself on first start.

## What was added

| Area | Delivered |
|---|---|
| Knowledge taxonomy | All 24 categories from the specification with their subtopics (330+), browsable in **SEO knowledge → Browse topics**. |
| Google documentation | The four required documents were read on 2026-11-04 and stored as attributed summaries written by SiteCrawler: How Google Search works (CC BY 4.0, page updated 2025-12-18), Ranking systems guide (CC BY 4.0, 2025-12-10), How Google determines ranking results (Google terms: paraphrased summary only), URL canonicalization (CC BY 4.0, 2026-08-20). Full text is not copied. |
| Ranking systems | 21 systems with their documented status: current, limited use (MUM), integrated into core (Helpful content, Panda, Penguin) or historical (Hummingbird). No weights or formulas are invented. |
| Primer | 41 short articles covering every category, each labelled with its basis and linked to official references. Core Web Vitals thresholds were checked against web.dev (page updated 2024-10-31) and stored with a version. |
| Source hierarchy | 19 registered sources with tier 1–5 (official search engine → community) and licence notes. Every knowledge section carries a basis: official requirement, official recommendation, official explanation, technical standard, best practice, expert opinion, SiteCrawler heuristic, experimental. |
| Rules engine | 73 machine-readable rules (the 68 existing checks + 5 new JavaScript checks). Each has explanation, why it matters, detection method, correct and incorrect examples, framework-specific fixes (HTML, React, Next.js, Vike, Vue/Nuxt, Angular, WordPress, servers), verification steps, official references, version and review date. Heuristics such as title length are labelled as heuristics, not Google rules. |
| Ask the knowledge base | Natural-language questions answered by SQLite FTS5 full-text search (BM25), ranking official sources above heuristics. Answers are extractive (sentences from stored knowledge, no AI generation), cite numbered sources with tier and verification date, show a match-confidence label, and say so when knowledge is missing. |
| Document import | Web URLs, HTML, Markdown, TXT, JSON, CSV, DOCX, and PDF (if the free `pypdf` package is installed). Main content is extracted (navigation, footers and scripts dropped), split by headings with parent headings kept, licence and "last updated" detected, category guessed, duplicates detected. Imports start as **pending review** and are not used in answers until approved. Failures are logged and never silently accepted. Manual entry is supported. |
| Versioning and review | Every change keeps the previous version. An approved document is never overwritten by an import: the new content waits as a pending revision until approved. Documents can be approved, rejected, marked verified or marked outdated, with notes and history. |
| Update monitoring | Reads Google's documentation-updates RSS feed (no key), stores each update once, and flags any stored document it mentions for review. Run it manually or turn on daily checks in Settings. |
| JavaScript rendering | Three audit modes: Fast (HTML only), Balanced (render pages that look JavaScript-built), Deep (render every page). Rendering captures console errors, uncaught page errors and failed network requests, and compares raw versus rendered words, links, headings, title, description, canonical, robots and H1. New checks: content depends on JavaScript, JavaScript changes SEO metadata, JavaScript errors, failed requests, page could not be rendered. Playwright is described as an independent browser, not Google's renderer. |
| Recommendations | The issue panel and the audit report now show why each issue matters, its basis, correct and incorrect examples, framework fixes, verification steps, official references and related knowledge. |

## Changed and new files

| File | Change |
|---|---|
| `seo/knowledge.py` | New: knowledge storage, seeding, FTS search, answers, import engine, parsers, versioning, review, feed monitor |
| `seo/knowledge_seed.py` | New: taxonomy, sources, Google document summaries, ranking-system status |
| `seo/knowledge_primer.py` | New: primer articles and versioned Core Web Vitals thresholds |
| `seo/rules.py` | New: 73 machine-readable rules |
| `seo/analyzer.py` | 5 JavaScript checks added (existing checks unchanged) |
| `seo/crawler.py` | Render modes (selective/full), richer raw-vs-rendered comparison |
| `seo/render.py` | Console errors, page errors, failed requests, metadata diff |
| `seo/service.py` | Knowledge engine wired in; daily feed check option |
| `seo/server.py` | 20 knowledge API endpoints; integration list updated |
| `seo/reports.py` | Why it matters, basis, verification and references in the action plan; new limitations |
| `static/index.html` | SEO knowledge screen (8 tabs), rule knowledge in the issue panel, render-mode setting, knowledge-update setting |
| `tests/test_knowledge.py` | New: 14 acceptance tests |

## Database changes (automatic, backward compatible)

New tables: `seo_categories`, `seo_subcategories`, `seo_sources`, `seo_knowledge_documents`, `seo_knowledge_chunks`, `seo_chunks_fts` (FTS5), `seo_knowledge_versions`, `seo_import_jobs`, `seo_rules`, `seo_algorithm_updates`, `seo_source_changes`, `seo_knowledge_reviews`. Existing tables are untouched. If your SQLite lacks FTS5, search falls back to a slower LIKE search.

## Knowledge API

`GET /api/knowledge` (overview), `GET /api/knowledge/ask?q=` (answer with citations; `&unreviewed=1` to include pending), `GET /api/knowledge/search?q=`, `GET /api/knowledge/categories/{slug}`, `GET /api/knowledge/documents`, `GET /api/knowledge/documents/{id}`, `POST /api/knowledge/documents/{id}/review` (`approve | reject | verified | mark_outdated`), `POST /api/knowledge/documents/{id}/reimport`, `DELETE /api/knowledge/documents/{id}`, `POST /api/knowledge/import/url`, `POST /api/knowledge/import/file` (`filename`, `data_base64`), `POST /api/knowledge/manual`, `GET /api/knowledge/rules`, `GET /api/knowledge/rules/{code}`, `GET /api/knowledge/ranking-systems`, `GET /api/knowledge/sources`, `GET /api/knowledge/jobs`, `GET /api/knowledge/updates`, `POST /api/knowledge/updates/check`, `POST /api/knowledge/updates/{id}`.

## Source ingestion status

| Source | Status |
|---|---|
| How Google Search works | Summarised and verified 2026-11-04 (12 sections) |
| Google ranking systems guide | Summarised and verified 2026-11-04 (6 sections + 21 systems with status) |
| How Google determines ranking results | Summarised 2026-11-04 (6 sections). Not openly licensed, so paraphrase only |
| URL canonicalization | Summarised and verified 2026-11-04 (6 sections) |
| web.dev Web Vitals | Thresholds verified 2026-11-04 |
| Other listed sources (Starter Guide, Essentials, JS SEO, robots, sitemaps, spam policies, Bing, W3C, Chrome, Playwright) | Registered and referenced by rules and primer articles; **not imported in full**. Import them from **SEO knowledge → Import** (one-click buttons for the Google ones). |

## Test results (phase 2)

49 automated tests pass (35 earlier + 14 new). The new tests cover:

* **Knowledge library:** 24 categories, the four Google documents with their tier, licence and verification date, and ranking-system statuses.
* **Answers:** grounded, cited answers, no answer for unknown questions, and official guidance kept distinct from heuristics.
* **Rules:** every check has a complete rule with valid references.
* **URL import:** navigation is excluded, the heading hierarchy kept, licence and date detected, pending documents excluded from answers, an unchanged re-import detected, a pending revision that doesn't overwrite approved content, approval applying the revision, and the previous version preserved.
* **Failed imports:** recorded, never silently accepted.
* **Other formats:** Markdown, JSON, CSV and DOCX imports, duplicate-section detection, and the pypdf requirement message.
* **Manual entry and update feed:** manual knowledge entry works, and the update feed is matched without duplicates.
* **JavaScript checks:** they fire only on real render evidence, and selective rendering and the raw-vs-rendered comparison work with a stub browser.
* **API:** the knowledge endpoints work end to end.

Additionally, all 16 screens and the 8 Knowledge tabs were exercised headlessly against a live server with real crawl data, with no JavaScript errors.

**Not tested in the build environment:**

* **Live Playwright rendering:** the browser download was blocked. The diagnostics code is tested with a stub browser instead.
* **Live imports from Google's servers:** the build sandbox can't reach them. The importer was tested against equivalent local pages and a local RSS feed.

## Still to do (later phases)

* **Search Console OAuth integration:** queries, clicks, URL Inspection.
* **Semantic search:** local embeddings for questions that full-text search misses.
* **Content intelligence:** deeper analysis such as repeated boilerplate paragraphs, unsupported claims, missing subtopics per page, and generated content briefs.
* **Bing Webmaster Tools data.**
* **Full imports of the other listed sources:** these can be done today from the Import tab.

## Windows setup

1. Install Python 3.12 from python.org and tick **Add python.exe to PATH**. Python 3.14 is very new and Playwright may not support it yet.
2. Unzip `site-crawler` to e.g. `C:\site-crawler`, open PowerShell there and run `python sitecrawler.py`.
3. Optional JavaScript rendering: `pip install playwright`, then `python -m playwright install chromium`. Choose **Balanced** or **Deep** under Website projects → Edit → JavaScript rendering.
4. Optional PDF import: `pip install pypdf`.
5. Run the tests: `run-tests.bat`.


---

# Phase 3: your stage guides (Discovery, Crawling, Rendering)

## Guides in the knowledge library

Your three guides by Umesha U S were converted from PDF to structured text (`knowledge/guides/*.md`, diagrams omitted) and load automatically as approved documents labelled "Your guide":

| Guide | Sections |
|---|---|
| How Google Discovers Your Website | 79 |
| How Google Crawls Your Website | 78 |
| SEO Stage 3: Rendering | 90 |

They are searchable in **SEO knowledge → Ask**. When the official Google documentation covers the same point, it is still ranked first. 49 checks link to 62 specific guide sections, and the issue panel shows the matching passage under **From your guides**.

## 29 new checks from the guides

**Discovery:**

* links Google can't follow (`onclick`, `href="#"`, `javascript:`)
* `#/` hash-route links
* vague link text such as "click here"
* relative links without a leading `/`
* internal links in mixed URL formats (http/www/capitals)
* a Load More button with no numbered page links
* deep pages without breadcrumbs
* robots.txt without a `Sitemap:` line
* sitemaps using ignored `changefreq`/`priority` tags
* identical `lastmod` dates on every sitemap URL

**Crawling:**

* robots.txt blocking the whole site
* AI crawlers blocked (informational)
* made-up URLs returning 200 instead of 404 (SiteCrawler probes one random URL)
* http/https or www/non-www versions not redirecting, or redirecting with a temporary code
* old pages redirected to the homepage
* "maintenance / coming soon / back soon" pages served with 200 (added to the soft-404 check)
* a flood of parameter URLs
* no Last-Modified/ETag headers

**Rendering:**

* CSS/JS files blocked by robots.txt
* empty JavaScript app-shell HTML
* canonicals with tracking parameters
* pages canonicalised to the homepage
* paginated pages canonicalised to page 1
* lazy images with no real `src`
* a lazy-loaded first image
* images without width/height
* no Open Graph tags in the raw HTML
* no charset
* private pages (cart, login, search…) left indexable

Discovery link checks always run on the raw HTML, as your guide teaches, even when JavaScript rendering is on. The site probes respect robots.txt. The click-depth default is now 3, following your guide; it's labelled a heuristic and can be changed in Settings.

## Fixes in this phase

* **Redirect link attribution:** a redirecting URL no longer inherits its destination's links. Previously, the homepage's broken links were also reported under URLs that redirect to it.
* **Browser-accurate parsing:** the HTML parser now treats an unclosed `<title>` the way browsers do, and the test was updated to match.


---

# Phase 4: "Why isn't this page ranking?"

A per-page diagnosis that follows the five stages from your guides and stops at the first blocker. Open it from **Pages** (paste any URL or path) or with the **Why isn't this page ranking?** button in any page report.

* **Verdict:** names the stage and issue that blocks the page. If nothing blocks it, it names the biggest weakness, or says no technical blocker was found.
* **Five stage cards:** Discovery, Crawling, Rendering, Indexing and Ranking signals, each marked OK, Weak, Blocked or Not checked, with the evidence behind it. Examples of evidence are internal links, click depth, sitemap presence, status, response time, raw versus rendered words and links, declared canonical, robots directives, and apparent topic.
* **Hard blockers:** some issues stop a page whatever their severity label. These are noindex, a canonical pointing to another URL or to the homepage, robots.txt blocks, 4xx/5xx errors, redirects, soft 404s and exact duplicates. Stages after a Discovery or Crawling block show "Not checked" rather than a misleading OK.
* **Search term check:** optional. It shows whether the term is in the title, H1, URL, meta description and body, its likely intent, and whether your own pages compete for it. A project target keyword mapped to the page is used automatically.
* **Pages not in the crawl:** reported as a Discovery blocker, meaning no link or sitemap entry leads to them.
* **Redirecting URLs:** these offer to diagnose the destination instead.
* **What a crawl can't tell you:** a list on every diagnosis, saying where to check each item in Search Console or elsewhere. This covers indexed status, the canonical Google selected, queries and positions, competitors, backlinks and search demand.

API: `GET /api/crawls/{id}/diagnose?url=<url or path>&keyword=<optional>`


---

# Phase 5: security

## A. Security review of SiteCrawler's own code

**Method:** a focused review using the security-audit plugin's guidance mode and its evidence rules. Every finding needs a real trust boundary, a result shown locally, and the smallest fix. **Coverage is partial:** the plugin's full six-phase, multi-agent audit (with coverage ledger and independent verifiers) could not run in this environment, and there was no prior audit to compare against. This is not a certification.

**Trust boundaries reviewed:**

* every crawled website is attacker-controllable input (HTML, headers, robots.txt, sitemaps, compression);
* the local web server (127.0.0.1) can be reached by other sites open in your browser;
* imported knowledge files and feeds.

| # | Finding | Status | Severity | Evidence | Fix |
|---|---|---|---|---|---|
| 1 | Decompression had no output limit. A 199 KB gzip response from a crawled site expanded to 200 MB in memory, against a 5 MB limit that only counted compressed bytes. A 5 MB bomb could exhaust memory and crash the app. | Confirmed, fixed | Low (local availability) | Reproduced with a local hostile server | `decompress()` stops at the body limit (5 MB pages, 50 MB sitemaps) and marks the body truncated (`seo/http.py`, `seo/crawler.py`) |
| 2 | CSV formula injection. Page titles, link text and error text from crawled sites were written verbatim, so `=HYPERLINK(…)` became a live formula in Excel. | Confirmed, fixed | Low (needs the export to be opened and clicked) | `pages.csv` cell reproduced | Exports prefix cells starting with `= + - @ TAB CR` with `'` (`seo/service.py`) |
| 3 | A site's robots.txt `Sitemap:` line (or a sitemap index) could store a `javascript:` URL that the issue panel rendered as a clickable link. | Source path confirmed. **No impact in Chromium:** the link opens a blank tab and the payload can't reach the app. **Needs validation** in Firefox and Safari (not available here). | None assigned | Real-browser test | Non-http(s) sitemap URLs are discarded at ingestion, and the UI renders links from crawled data only when they are http(s) (`safeHref`) |
| – | Static file serving used a string-prefix path check. No exploit path was found. | Hardening, not a finding | – | – | Exact `os.path.commonpath` containment |

**Checked and found sound:**

* the UI never uses `innerHTML` or `eval`, so crawled text is always inserted as text;
* the report escapes all values;
* SQL is fully parameterised, and dynamic column names come from whitelists;
* full-text search queries are sanitised;
* SSRF protection re-checks every redirect hop;
* write requests need a custom header, which blocks cross-site form posts (there is no CORS or OPTIONS handler);
* the Host header check blocks DNS rebinding;
* XML parsing uses expat with entity-expansion protection and no external entities.

**Known residual risks (not findings):**

* JavaScript rendering in Playwright gives crawled pages the same network reach as your own browser.
* DNS rebinding between the SSRF check and the actual connection is possible in theory.
* The local server has no login, so it relies on binding to 127.0.0.1 only.

## B. Security checks for audited websites (new "Security" score)

| Check | Severity |
|---|---|
| TLS certificate invalid or expired | Critical |
| Certificate expiring within 21 days | Warning |
| Site doesn't work over https / site served over http without redirect | Warning |
| Missing HSTS | Warning |
| Missing security headers (CSP, nosniff, X-Frame-Options/frame-ancestors, Referrer-Policy) | Notice |
| Cookies without Secure/HttpOnly/SameSite (cookie values are never stored) | Warning or notice |
| Password field on an http page | Critical |
| Form posting to http from an https page | Warning, critical with a password field |
| Directory listing ("Index of /") | Warning |
| Software versions in Server/X-Powered-By | Observation |
| **Exposed sensitive files** (`.git/HEAD`, `.env`, `wp-config.php.bak`, `.DS_Store`, `phpinfo.php`, `server-status`) | Critical |

The exposed-files check is **opt-in**. It runs only when the project is marked "I own this website" **and** the option is ticked, never for competitor crawls. A file counts only if its content matches the file's signature, and file contents are never stored.

Security findings appear in **Issues** under the Security category and in the report. They are kept out of the ranking diagnosis, because they aren't Google ranking factors (except HTTPS).


---

# Phase 6: Stage 4 (Indexing) and Stage 5 (Ranking) guides

## The guide series is complete in the knowledge library

| Guide | Sections |
|---|---|
| 1. How Google Discovers Your Website | 79 |
| 2. How Google Crawls Your Website | 78 |
| 3. SEO Stage 3: Rendering | 90 |
| **4. SEO Stage 4: Indexing** | **129** |
| **5. SEO Stage 5: Ranking** | **202** |

That is 578 searchable sections in total, all labelled as your guides by Umesha U S. 98 links connect checks to specific guide sections. Tables in the PDFs are stored as flattened text: searchable, but less readable than in the original. Ask now expands common abbreviations (E-E-A-T, CWV, SSR, CSR, SSG, NAP, GBP, GSC, SERP, LCP, INP, CLS, YMYL) so questions using them find the right sections.

## 17 new checks (131 in total)

**Indexing:**

* homepage set to noindex
* most of the site noindex (staging leftover)
* conflicting robots instructions across meta robots, googlebot and X-Robots-Tag (Google applies the strictest)
* restrictive snippet directives (`nosnippet`, `max-snippet:0`, `max-image-preview:none`)
* `unavailable_after` date in the past
* invalid hreflang codes (e.g. `en-UK`)
* hreflang without a return link
* a language version canonicalised to another language

**Ranking:**

* keyword stuffing (heuristic thresholds, shown in the evidence)
* "near me" used as a keyword
* unverifiable hype claims in the title, description or H1
* blog author shown as "admin"
* no contact or trust details on the homepage
* self-serving review stars in Organization/LocalBusiness markup (Google policy)
* structured-data price, or LocalBusiness phone, not shown on the page
* blog articles that never link to product, service, category or location pages

The ranking diagnosis now treats a noindex homepage, an expired `unavailable_after` and a translated page canonicalised elsewhere as Indexing blockers.

**Left to human review, not automated:** stock photos, generic writing, intent mismatches, unchecked AI content and fake reviews. These need judgment, so they stay as guidance in the knowledge library.


---

# Phase 7: Screaming Frog-style features

| Feature | Where | What it does |
|---|---|---|
| **List mode** | Site crawler → List mode | Checks only the URLs you paste. It shows each URL's own status (e.g. 301), the redirect hops, and the final URL and status, with a redirect-map CSV for migrations. Links aren't followed. List checks don't change your audit scores, issues or history. |
| **Custom search & extraction** | Website projects → Edit (rules), **Custom search** screen | Up to 20 rules per project: *contains* / *doesn't contain* (visible text or HTML), *regex extract*, and *CSS extract*, with `selector @attr` for attributes. The CSS engine supports tag, `#id`, `.class`, attribute selectors (`=`, `^=`, `$=`, `*=`), descendant and child combinators, and groups, and handles HTML the way browsers do (implied end tags). It runs on the rendered page when JavaScript rendering is on. Filter by match or no match, and export to CSV. XPath isn't supported: there's no XML parser for real-world HTML in the standard library. |
| **XML sitemap generator** | Reports & exports | Builds a sitemap from the crawl containing only indexable, self-canonical 200 HTML pages. `lastmod` is included only where the server sent a real Last-Modified date. Over 50,000 URLs it produces a sitemap index plus parts. |
| **Image checks** | Issues, Images CSV | Every image URL (up to 500 per crawl, configurable) is checked once with HEAD for status and size. New checks: **broken images** and **images over the size limit** (default 200 KB; adjust in Settings → Thresholds). |
| **Link Score** | Pages (sortable column), page report | Internal PageRank over followable internal links, scaled 0–100 on a log scale. Redirects pass score to their destination; nofollow links pass none. It shows which pages your internal linking makes strongest. |
| **Google Search Console** | Settings → Google Search Console, **Search Console** screen, ranking diagnosis | Read-only OAuth for desktop apps (PKCE, single-use state, `webmasters.readonly`). It shows pages and queries with clicks, impressions, CTR and position; opportunities (striking distance at positions 8–20, and low CTR); and URL Inspection (index status, Google-selected canonical, last crawl). The diagnosis uses Google's own index status and canonical, and flags a different Google-chosen canonical as a blocker. Results are cached for 24 hours because of quota. Tokens are stored only in your local database. |

## Search Console setup and notes

* **Setup (about 5 minutes):** create a Google Cloud project, enable the Search Console API, configure the OAuth consent screen (External, with you as a test user), and create an OAuth client of type **Desktop app**. Paste its JSON in Settings, then click **Connect**.
* **Testing mode:** Google expires refresh tokens after **7 days** while your OAuth app is in *Testing* status. Either reconnect weekly, or set the consent screen's publishing status to *In production*. For your own use, Google then shows an "unverified app" warning you can click through.
* **Testing in this build:** the integration was tested end to end against a mock Google server implementing the documented endpoints (token exchange with PKCE, refresh, revoke, sites, Search Analytics, URL Inspection). It has **not** been run against Google's real servers, because the build environment can't reach them. Please report any error message you see on first connection.

## Tests

72 automated tests pass. The 8 new ones cover:

* custom rules end to end, including invalid rules being rejected;
* list mode: only listed URLs are checked, 301 then final 200 for redirects, blocked URLs, and no effect on the main audit;
* sitemap contents and exclusions;
* broken and oversized images;
* Link Score on the crawl and on a hand-checked graph;
* Search Console client validation;
* the OAuth flow, including a wrong state, replay rejection, PKCE verification, automatic token refresh and revocation;
* Search Console data parsing, opportunities, caching, and the diagnosis using Google's canonical.


---

# Phase 8: navigation

* **Clickable dashboard:** every card opens its filtered view. Score cards open Issues for that category (Overall opens all issues, Keywords opens Keyword research). "URLs crawled", "HTML pages", "Broken / failed", "Redirected" and "Blocked" open Pages with that filter preselected. "In sitemaps" opens Indexing. Critical, Warnings and Notices open Issues by severity. The score chart opens History, alerts open History & alerts, and the PageSpeed card opens PageSpeed. Cards work with the keyboard (Tab, then Enter) and show an arrow on hover.
* **Back on screens:** after moving from one screen to another inside the app, **← Back** appears above the title and returns to the exact previous view, filters included.
* **Back in side panels:** when one panel opens another (page report → issue → guide, or page report → ranking diagnosis), **← Back** steps back one panel and keeps its state. **Close** closes them all; Escape also closes.
* **"Recommended fix (solution)"** is now the label in the issue panel, the report's action plan and the Settings checks list.


---

# Phase 9: theme toggle

A **☀ Light · ◐ Auto · ☾ Dark** switch is pinned to the bottom of the sidebar, so it's always visible. **Auto** follows your computer's setting. The choice is remembered in the browser and applied before the page draws, so the wrong theme never flashes on load. The downloadable HTML report still follows the system setting.


---

# Phase 10: brand colour #26dfd0

The accent colour is now **#26dfd0** (hue 175°):

* **Dark theme:** #26dfd0 is used for all accents, with text contrast of 9.5:1.
* **Both themes:** primary buttons, progress bars, the score chart, background glows and the logo use #26dfd0. Button text is dark (#04221c, 10:1), because white text on this colour would be only 1.7:1.
* **Light theme:** links, the logo text, focus rings and the active-menu marker use **#106f67**, the same hue deepened to 6:1 contrast, because #26dfd0 text on white would be unreadable at 1.7:1.


---

# Phase 11: dark theme refresh

The dark theme was redesigned around the #26dfd0 accent:

* **Base:** a neutral charcoal (#070c0e → #0c1518) with a slight aqua tint replaces the blue navy that clashed with the aqua accent.
* **Glow:** one soft aqua glow replaces the mixed teal and blue glows, so the background is calm and even, and the crawl-map pattern is quieter.
* **Panels:** charcoal glass with crisper edges and a deeper shadow, so cards separate clearly from the background.
* **Status colours:** "good" scores use a true green (#4ade80) that is clearly different from the aqua accent; amber (#fbbf4b) and red (#ff6b6b) are slightly brighter, and the secondary accent is sky blue (#38bdf8).

The light theme is unchanged.


---

# Phase 12: background styles

**Settings → Background** offers five styles. All are slow, subtle and use the brand colours:

| Style | Motion |
|---|---|
| **Still** (default) | No motion |
| **Aurora drift** | Three aqua glows drift slowly across the screen (38–58 s cycles) |
| **Tide** | A soft band of aqua and sky light shifts diagonally across the background (40 s) |
| **Breathing** | Glows gently brighten and fade (12 s) |
| **Orbit** | Aqua and sky-blue glows circle slowly (36–64 s) |

The choice is remembered and applied before the page draws. Animations only move the background layers (transform and opacity), so they don't slow down the app. Motion switches off automatically when the computer's "reduce motion" setting is on.


---

# Phase 13: local speed test (no API key)

Speed tests can now run **Google Lighthouse on your own computer**, with no API key, no quota and no daily limit.

* **Setup (one time):** install Node.js LTS from nodejs.org, then on the **PageSpeed** screen click **Install local speed test**. This downloads Lighthouse 12 into `site-crawler/tools/` (about 100 MB; not included in the zip). It uses Google Chrome or Microsoft Edge if installed, otherwise the Chromium installed by Playwright.
* **Engine choice:** **Auto** (default) uses local Lighthouse when it's installed and otherwise Google's free keyless PageSpeed service. **Local only** and **Google only** are also available on the PageSpeed screen.
* **Lab data only:** local tests report scores, LCP, CLS, TBT, FCP, Speed Index, TTFB, opportunities and diagnostics. Real-user field data exists only in Google's service.
* **Quota pause:** when Google's shared keyless quota is exhausted (HTTP 429), SiteCrawler explains why, pauses automatic speed tests until the daily reset (midnight Pacific time), and points to the local test.
* **Safety:** `node.exe` is executed directly with an argument list. It never goes through a shell or `npm.cmd`/`npx.cmd`, which avoids the Windows batch-file argument-injection problem. URLs are normalised to http(s), private addresses need the private-network setting, and only one test runs at a time.
* **Bug fixed:** the PageSpeed parser crashed on Lighthouse 12 audits whose `items` are an object rather than a list. This affected Google results too, and was found by running real Lighthouse.

**Tested for real** in the build environment: install (Lighthouse 12.8.2 in 18 s), mobile and desktop tests (about 13 s each), and a run from the UI. 78 automated tests pass, including a real Lighthouse run when it's installed.


---

# Phase 14 (batch 1 of 5): crawling and technical features

| Feature | Where | Details |
|---|---|---|
| **Form login** | Project → Login & access | Fetches the login page, keeps its hidden fields (CSRF tokens) and cookies, posts your credentials, and keeps the session for the crawl. Field names are auto-detected or can be set. The log and crawl meta report whether login succeeded. |
| **Basic auth, custom headers, cookies, proxy, Accept-Language** | Project → Login & access | Credentials, headers and cookies are sent **only to the crawled site**, never to external links (tested with a header-recording external server). Manual cookies merge with login session cookies. With JavaScript rendering on, the browser receives them only for requests to the crawled site. |
| **Limits** | Project → Limits | Max URL length, links per page, page size (MB), redirects and folder depth. |
| **Meta refresh and JavaScript redirects** | Issues | Meta refresh targets are followed and reported. JavaScript redirects are found in inline scripts, and confirmed when rendering shows the browser ending on another URL. |
| **Pixel-width titles and descriptions** | Issues | Approximate Arial widths at Google's sizes (20px titles, 14px descriptions); limits in Settings (580px / 985px). |
| **Link position** | Page report, **Links & anchors** screen | Every link is tagged navigation, header, footer, sidebar, breadcrumb or content, plus an aggregated anchor-text report. New check: pages linked only from menus or footer. |
| **View source** | Page report | Raw and rendered HTML stored gzip-compressed (optional), shown as plain text with search and copy. |
| **CLI for CI** | `sitecrawler.py` | `--list FILE` (list mode), `--fail-on-critical N`, `--fail-on-warning N`, `--fail-below-score S` (exit code 2). |
| **Crawl retention** | Settings | Auto-delete crawls older than N days, always keeping the latest. |
| **Bulk add custom rules** | Project → Custom search → Bulk add… | Paste or upload lines of `name \| type \| pattern \| where`. |

Fixed during testing: login and manual cookies didn't work together, because a manually set Cookie header stopped Python from adding session cookies. They are now merged.


---

# Phase 15 (batch 2 of 5): analysis and reporting

| Feature | Where | Details |
|---|---|---|
| **Site structure visualisations** | Audit → **Site structure** | *Crawl tree*: each page under the page where it was first found. Pages found only via the sitemap or a redirect hang from the homepage on dashed lines; colour = status. *Directory tree*: URL folders with page counts and OK/redirect/broken bars. *Link graph*: a force-directed network of internal links (up to 400 pages), with size = Link Score and colour by status, depth, segment or page type; drag, zoom and click to open a page. No external libraries are used, and the layout is computed without animation when "reduce motion" is set. |
| **Custom segments** | Pages → **Segments…**, Dashboard | Rules on path, URL, title, page type, status, indexability, word count, depth or custom search results, with operators contains, doesn't contain, starts with, equals, regex, greater/less than. Match all or any; the first matching segment wins. **Suggest from folders** builds segments from your top folders. Filters on Pages and Issues, a Dashboard health table per segment, a segment column, a Segments sheet in Excel, and colouring in the link graph. |
| **Excel workbook** | Reports → **Excel workbook (all tabs)** | One .xlsx with Overview, Pages, Issues, Links, External, Images, Custom extraction and Segments sheets, written with the standard library only. Bold, frozen header row, column widths, numbers kept as numbers, and formula injection neutralised. Verified with openpyxl. |
| **Extended change detection** | History & alerts → Compare | Besides added, removed, broken, title and description changes, it now shows changes in H1, canonical, indexability, word count (±20% and 50+ words), page text (content hash), internal link count, structured data types and custom extraction values. |
| **Staging vs live** | History & alerts → Compare, **Match URLs by path** | Compare any two crawls, including from different projects (staging vs live, old domain vs new), matching URLs by path and query. |
| **Redirect suggestions** | Compare → URLs no longer found → **Suggest redirects** | Each removed URL is matched to the best new page by identical path, identical slug, or TF-IDF content similarity (title, URL words, headings, text), with a score, method and alternatives. Downloadable redirect-map CSV. Not AI; review each suggestion before using it. |

Fixed during testing:

* Sitemap-only pages were shown as separate trees. They are now attached under the homepage and marked.
* A misplaced import broke analysis while segments were being added. Caught by tests before release.


---

# Phase 16 (batch 3 of 5): rendering and speed features

| Feature | Where | Details |
|---|---|---|
| **Bulk speed tests** | PageSpeed → **Test all pages** | Tests up to 500 indexable pages, highest Link Score first, optionally limited to a segment. It uses the local Lighthouse engine (no key) or Google's PageSpeed, with live progress and a stop button. It creates issues using Google's Core Web Vitals "poor" thresholds (LCP over 4.0 s, CLS over 0.25) plus TBT over 600 ms and performance score under 50. These issues update only the speed checks of the tested pages, so other issues on those pages are left untouched. It stops cleanly if Google's shared quota runs out. |
| **Carbon footprint** | Speed results, bulk results | Sustainable Web Design Model v4 (operational and embodied energy totalling 0.30 kWh/GB; 494 gCO2e/kWh global grid) applied to Lighthouse's total transfer size. Rated with the official Digital Carbon Ratings (A+ ≤ 0.040 g … F ≥ 0.360 g per view); every boundary was checked against the published table. Clearly labelled as an estimate. |
| **Accessibility (axe-core)** | Project → Browser checks | axe-core 4.x (installed with the local speed test) runs WCAG 2.0/2.1/2.2 A/AA rules on every rendered page. Results appear in the page report with links to fixes and as "Accessibility (WCAG) failures" issues. |
| **Mobile usability** | Project → Browser checks | Pages are rendered on a 390px phone screen and checked for sideways scrolling, text under 12px, and tap targets under 24×24px (WCAG 2.2 target size; links inside sentences excluded). |
| **Screenshots** | Project → Browser checks; page report | A JPEG of each rendered page, stored next to the database and deleted with old crawls. |
| **Custom JavaScript snippets** | Project → Browser checks | Your own code runs in each rendered page with a 5 s timeout; the returned value appears in Custom search, exports and segments. Errors are contained per page. |
| **XPath extraction** | Custom search rule type "XPath extract" | A common subset: `/` and `//`, `*`, `.`, `..`, `@attr`, `text()`, positional `[n]` and `[last()]` (per parent, as XPath defines), `[@a]`, `[@a='v']`, `[@a!='v']`, `contains()`, `starts-with()`, `text()='…'`, `normalize-space()='…'`, and `\|` unions. Unsupported expressions are rejected with a clear message. |
| **Point-and-click extraction** | Project → Custom search → **Pick from a page…** | Shows a crawled page's stored HTML (scripts removed, sandboxed). Click any element to get a CSS selector with its match count and preview, choose text or an attribute, and add it as a rule. |

Rendering every page is turned on automatically when any browser check is enabled.

**Fixed during testing (important):** a page could be silently skipped when a redirect pointing to it was processed first. The redirect's destination was marked "seen" but no longer crawled (a regression from batch 1). It's fixed, with a regression test that starts the crawl at the redirect.

Also fixed: the point-and-click page list included redirect URLs that have no HTML.


---

# Phase 17 (batch 4 of 5): Google Analytics, Sheets, orphan pages, email

| Feature | Where | Details |
|---|---|---|
| **Choose Google permissions** | Settings → Google | Tick Search Console, Google Analytics 4 and/or Google Sheets, then click Connect. Analytics is read-only. Sheets uses Google's `drive.file` permission, which only covers spreadsheets SiteCrawler creates; it can't see your other files. The permissions you granted are shown, connections from before this update keep working, and features that need a missing permission say how to add it. |
| **Google Analytics 4** | Tracking → **Analytics** | Choose the GA4 property. Views, sessions, users, engagement rate and key events per page are matched to crawled URLs by path. It highlights **visitors landing on broken, redirecting or noindex pages**, **healthy pages with no traffic**, and pages with traffic that the crawl didn't reach. |
| **Orphan pages from Google data** | Search Console → **Orphan pages**; Issues | Pages with Search Console impressions or GA4 views that no crawled link reaches. They're checked automatically after each crawl when Google is connected, and appear as "Page known to Google but not linked" issues. Other hosts are ignored. One click checks them all in list mode. |
| **Google Sheets export** | Reports → **Export to Google Sheets** | Creates a new spreadsheet with the same tabs as the Excel workbook. Values are uploaded as RAW, so text from crawled pages can never become a formula. Over 9 million cells, it suggests Excel instead. |
| **Email reports** | Settings → Email reports; Project → Alerts & email reports | Any SMTP server (Gmail app password, Outlook/Microsoft 365, Zoho…). Each project chooses never, after scheduled crawls, or after every crawl, plus its recipients. The email gives the score and change, what changed since the previous crawl (new findings, newly broken URLs, indexability and title changes, new findings by type) and the top open findings, as HTML plus plain text, with the issues CSV attached. Reports → **Email this report** sends one on demand; a test-email button checks the settings. |

**Email security:**

* The password is only sent over STARTTLS or SSL. Plain SMTP is allowed only to a server on this computer.
* Addresses are validated (no header injection).
* The password is never returned to the browser.

**Google APIs to enable in your Cloud project:** Search Console API, Google Analytics Data API, Google Analytics Admin API, Google Sheets API.

**Testing:** as with Search Console, the Google integrations were tested end to end against a mock server implementing the documented endpoints (OAuth with PKCE, Analytics Admin accountSummaries, Analytics Data runReport, Sheets create and values:batchUpdate), not against Google's real servers. Email was tested with real SMTP delivery to a local capture server, including from the UI.


---

# Phase 18 (batch 5 of 5): content and markup

| Feature | Details |
|---|---|
| **PDF crawling** | Linked PDFs on the site (up to 200, configurable) are fetched and read: title, author, page count, word count and the links inside. Links in PDFs are recorded like page links. Uses pypdf if installed (`pip install pypdf`, now in requirements-optional.txt); otherwise a built-in reader gets the title, page count and links. Checks: PDF without a title, PDF with no selectable text (scanned), PDF over 10 MB. Filter Pages by "PDFs". |
| **Twitter/X cards and Open Graph images** | Missing `twitter:card` when Open Graph exists. `og:image` that is relative or doesn't load (Open Graph images are added to the image checks). |
| **Image extras** | Alt text over 125 characters; invalid srcset descriptors; **image sitemap** download (Reports → sitemap generator → "With images"), listing only images that load. |
| **hreflang extras** | Missing x-default, missing self-reference, and hreflang targets that are broken, redirecting or noindex. Works for `<link>` tags and for `xhtml:link` alternates declared in XML sitemaps. hreflang alternates are now **crawled** (as Google does), including those only in sitemaps. |
| **AMP** | `rel=amphtml` versions are crawled. Basic checks: AMP runtime script, custom scripts, canonical, viewport (not the full AMP validator), plus broken AMP links. |
| **Microdata and RDFa** | Parsed into JSON-LD-equivalent objects (nested items, `content`/`href`/`src`/`datetime` precedence) and validated with the same rules as JSON-LD. Findings are labelled [Microdata] or [RDFa], and the page report shows each item's format. |
| **Spelling and grammar** | Grammar suspects (always on): repeated words and a/an mistakes, with common exceptions. Spelling (optional, per project): lowercase words not in the MIT-licensed `an-array-of-english-words` list (installed with the local tools), with word-ending checks. Words unknown on 3+ pages are treated as site vocabulary, and there's an ignore list in Settings. English pages only. A heuristic, not a proofreader. |
| **N-grams** | Content → **N-grams**: the most frequent 1–4 word phrases across the site, a segment or one page, with the number of pages using each. |

## Large-site stress test (20,000 pages)

A synthetic 20,001-page site was served locally and crawled with all standard checks on and HTML stored (no browser rendering), 16 workers.

| Measure | Result |
|---|---|
| Crawl | 89 s (about 225 pages/second locally) |
| Analysis | 17 s |
| Peak memory | 793 MB |
| Database | 291 MB (including compressed HTML) |
| Findings | 167,916 (random word-salad pages trigger duplicate and thin-content checks everywhere: a deliberately heavy case) |
| Pages sorted by Link Score | 41 ms |
| Issues list | 139 ms |
| N-grams (2-word) | 1.0 s |
| Full Excel workbook | 20.5 s |

Real sites crawl more slowly than a local server, because of network latency and politeness delays. Browser checks (rendering) are much slower per page. For very large sites (100,000+ pages), expect memory to grow roughly in proportion during analysis.

## Coverage summary versus Screaming Frog

All the gaps listed in the comparison are now built, except:

* **AI integrations and the MCP server:** excluded at your request.
* **Backlink data:** Ahrefs, Majestic and Moz need paid subscriptions.
* **A translated interface:** not done.


---

# Phase 19: technology detection

**Audit → Technologies.** It shows what a website is built with, like Wappalyzer or BuiltWith, using **150 fingerprints written for SiteCrawler**. Wappalyzer's original open database is no longer openly maintained, so nothing was copied.

* **Signals:** response headers, cookie names, `<meta name="generator">`, script and stylesheet URLs, HTML patterns and, with JavaScript rendering, JavaScript globals that give exact library versions (jQuery, React, Vue, Next.js, Bootstrap…). Implied technologies are added, for example WooCommerce → WordPress → PHP and Next.js → React.
* **Categories:** CMS and site builders, e-commerce, page builders, SEO and WordPress plugins, JavaScript frameworks (React, Next.js, Vue, Nuxt, Angular, Svelte, Astro, **Vike**…), libraries and UI frameworks, analytics and tag managers (with GA4 / UA / GTM IDs), advertising pixels, marketing, live chat, cookie consent, payments (Razorpay, Paytm, Cashfree, Stripe, PayPal), video and maps, bot protection, web servers, languages, CDNs and hosting.
* **Check any website:** paste any URL, a competitor's included, for an instant result without a full audit. Optionally render JavaScript for exact versions.
* **This site:** technologies across the crawl, with versions, the share of pages using each, confidence, IDs and evidence. The first 50 HTML pages of each crawl are analysed. Also shown as a Dashboard card and in each page report.
* **New checks:**
  * **Outdated or end-of-life software** (site-level, security): PHP below 8.2 (end of life) and 8.2 (security support ends 31 Dec 2026), per php.net; jQuery below 3.5.0 (CVE-2020-11022/11023); jQuery UI below 1.13.0 (CVE-2021-41182/3/4); Bootstrap 3 and 4 (end of life, plus CVE-2019-8331 below 3.4.1 / 4.3.1); AngularJS (end of life January 2022); WordPress below 6.0; and leftover Universal Analytics tags (stopped processing data). Facts checked 26 November 2026.
  * **Several GA4 measurement IDs on one page** (possible double counting).
* **Limits:** only client-visible clues are used. Databases, most backend languages and hosting behind a CDN are usually invisible, and sites can hide fingerprints. Every result shows how it was detected and a confidence level.

Also fixed: optional parts of a screen that are absent can no longer appear as the text "null", app-wide. All 23 screens were checked.


---

# Phase 20: clickable anchor text

* **Links & anchors → click any anchor text row** to open a panel listing every link that uses those words: the source page, the target page, the target's status (so broken targets stand out), the position, and nofollow. When the same words point to several pages, it says so. Source and target pages open their page reports, and Back returns to the panel.
* **Crawls made before link positions existed** now show a clear note ("positions weren't recorded for this crawl; run a new crawl") and "not recorded", instead of "unknown links" and empty pills.


---

# Phase 21: Settings fixes

* The integrations table on Settings is now **live**. Search Console, Analytics 4 and Sheets show their real status (not set up / not connected / connected / permission not granted), and email reports are listed. Keyword Planner, Trends, backlinks and AI are described accurately. The old "not implemented yet" entries from the first version are gone.
* The **Google card is now the first card on Settings**, so the connection setup is easy to find.


---

# Phase 22: switch freely between Search Console sites

* **Search Console → Site:** the dropdown lists every site in your Search Console account. Switching shows that site's Pages, Queries, Opportunities and URL Inspection straight away, and **nothing is saved by switching**. The app remembers your last choice per project during the session.
* **"Set as this project's default"** (optional, marked ★) decides which site the automatic features use: the ranking diagnosis, orphan-page checks after each crawl, and email reports. Orphan pages always use the default, because they're compared with the project's crawl.
* Requests for a site that isn't in your Search Console account are refused. The site list is cached for 10 minutes.


---

# Phase 23: link paths and true click depth

* **True shortest click depth:** after each crawl, a breadth-first search over all followable internal links (nofollow ignored, redirects passed through) gives every page its real shortest number of clicks from the start page. This replaces the crawler's discovery depth, which could be higher when pages were found in parallel. It's used by the Pages "Depth" column, the page report and the "Deep page" issue. Pages with **no link path** (found only via the sitemap, list mode, or nofollow links) show depth "–" instead of a misleading number.
* **Path from homepage** (page report): the shortest route as clickable steps, labelled with the link text used, for example *Home → Outstation cabs → Bengaluru to Mysore → this page*. It also shows the number of clicks, how many different shortest routes exist, and how many pages link to it. Pages deeper than the 3-click guide get advice; unreachable pages say how they were found.
* **Click-depth chart** (Dashboard): pages at home / 1 / 2 / 3 / 4+ clicks and "no path", with deep and unlinked bars highlighted. Clicking a bar opens Pages filtered to that depth.
* **Pages → depth filter:** any depth, 0–3, 4+, or not linked.

Run a new crawl to get true depths for existing projects.


---

# Phase 24: Custom search page redesign

* **Edit rules on the Custom search page itself:** name, type (contains, doesn't contain, regex, CSS, XPath), pattern and where to search, plus **Quick add** templates (missing Google Analytics, phone numbers, ₹ prices, email addresses, WhatsApp link, H1 heading, meta description), **Bulk add…** and **Pick from a page…**.
* **Save & run, with no re-crawl:** rules run on the HTML stored from the latest crawl (the rendered HTML when available), so results update in seconds. Custom JavaScript snippet results are kept; they need a browser, so they refresh on the next crawl. Pages without stored HTML are counted and explained.
* **Rule cards** show the rule's type and pattern and "N / total" pages. Clicking a card shows its pages, and clicking again shows the pages that don't match.
* **Filters:** rule, match / no match (shown only when a rule is chosen), and a URL search. Plural text fixed ("1 page").


---

# Phase 25: competitor analysis upgrade

**Content → Competitors** now has four tabs (after crawling your site and at least one competitor):

* **Scorecard:** your site vs each competitor on pages, health score, words per page, titles, meta descriptions, H1s, internal links per page, average clicks from the homepage, pages with no link path, broken pages, server response, **homepage speed and LCP** ("Test homepage speeds" runs local Lighthouse on every homepage), and blog, service, location and product page counts. A green ✓ marks the best on each row, and amber marks where you're behind. It also shows structured data types (orange = they have it, you don't) and main technologies.
* **Content gaps:** topics from competitor titles and headings that your pages don't cover, each with up to 3 clickable competitor pages, **your closest page**, and a suggestion (improve that page, or create a new one). **Compare pages** opens the page-vs-page view already filled in.
* **Page vs page:** any page of yours vs any competitor page. Title, description, words, H1, H2 sections, FAQ-style headings, structured data, images (and missing alt), internal links, clicks from home and response time, with the leader marked. Then: phrases only they use, their sections you don't cover, structured data they have and you don't, shared phrases, and phrases only you use.
* **Changes:** what each competitor changed since their previous crawl: new and removed pages, title changes, structured data changes, and pages with changed or much longer or shorter text.

Phrase analysis (page vs page and N-grams) now builds phrases **within sentences only**, so the end of one sentence never joins the next, and hides one-off phrases when there are enough repeated ones.

Rankings, traffic and backlinks for competitors still need paid data providers.


---

# Phase 26: competitor keyword targeting

**Competitors → Keyword targeting** shows which keywords a site deliberately targets, scored from its strongest on-page signals.

* **Scoring:** for each page where a 2–4 word phrase appears, title counts 5, H1 4, URL slug 3, meta description 2 and H2 1.5. Internal link text pointing to pages and body repetition add to it, along with the number of pages using the phrase. Each keyword gets a strength score and its **main page** (the page targeting it most).
* **Clean keywords:** phrases are built within sentences. Words like *one*, *best*, *near*, *cheap* and *24x7* are kept (they matter in searches: "one way drop", "best taxi near me"), and fragments are absorbed into the fuller keyword. Phrases in most page titles are treated as the brand or site name and left out (listed separately).
* **Compared with your site:** each competitor keyword shows whether you **target it** (in a title, H1 or URL), only mention it (**weak**), or **miss** it entirely, with your main page for it. Summary cards filter to gaps. **Compare pages** opens page vs page for the pair. When Search Console is connected and the project has a default site, your **Google impressions and position** for each keyword are shown.
* **Your own site** can be analysed the same way, to check which keywords your pages actually emphasise.

This shows what a site optimises for on its pages, not what it actually ranks for. Rankings for competitors need paid data.


---

# Phase 26: keyword targeting upgraded with the connected SEO skills

The existing **Competitors → Keyword targeting** tab (which keywords a site deliberately targets, scored from titles, H1s, URLs, internal link text, descriptions and H2s, with brand names left out and your Search Console numbers alongside) now also includes ideas from the connected SEO skills:

* **All competitors (merged)** (with 2+ competitors): keywords several competitors target rise to the top, with a Competitors count.
* **Search intent** for every keyword, from the cluster skill's four intents.
* **Website relevance check** for gaps, from the content-brief skill: "related words on your site" vs "check you offer this".
* **Priority** = targeting strength × competitors ÷ effort for you, after the content-brief skill's impact × advantage ÷ effort. Strengthening a page that mentions it is easy, a new page is more work, and unrelated topics need checking first. A **"Priority first"** sort is available.
* **Add selected to my keywords:** tick keywords to save them to Keyword research (list "From competitors").
* **Each page's main keyword:** for a competitor or your own site.

**Intent classifier improvements** (also used by Keyword research):

* Bare service or product phrases ("outstation taxi", "coorg cab", "one way drop") are now **transactional**, not "informational".
* "near me", "fare" and "tariff" are transactional.
* "recipe", "distance", "places to visit", "itinerary" and similar words are informational.

The DataForSEO skill (actual ranking keywords, volumes, traffic) was reviewed but not used: it's a paid service and its connection isn't installed.

Also removed: a duplicate "Keywords" tab I briefly started before noticing the existing Keyword targeting tab. Its useful parts were merged in.


---

# Phase 27: skill gap review, part 1 (seo-geo and seo-local skills)

SiteCrawler's checks were compared with the connected **seo-geo** (AI search) and **seo-local** skills. The missing pieces were built; **171 checks** in total.

**New screen: Audit → AI search & local**

* **AI crawler access, per crawler and per purpose** (from OpenAI, Anthropic, Google and Apple documentation via the skill):
  * *search crawlers* decide citations: OAI-SearchBot (ChatGPT Search), Claude-SearchBot, PerplexityBot, Googlebot, Applebot, Bingbot;
  * *training crawlers* only govern model training: GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, Bytespider;
  * *user-triggered fetchers* are listed separately.

  Blocking GPTBot no longer looks like a search problem.
* **llms.txt** presence, reported only. Google says it neither helps nor hurts.
* **Citability readiness (heuristic):** question headings, lists or tables, an early direct answer (15–80 words), short paragraphs, publish/update dates, plus pages that need JavaScript (many AI crawlers don't run it). The weakest pages are listed with what's missing.
* **Local profile:** local or not, storefront / service-area / hybrid, service cities, phone numbers on pages and in schema, tap-to-call links, map or Business Profile links, opening-hours text, LocalBusiness schema and its gaps, and sameAs profiles.
* **Manual checklist** for things a website can't show: Google Business Profile, Bing Places, Apple Business Connect, Justdial, Sulekha, social pages and reviews. Ticks are saved in the browser.

**New checks**

* AI search crawlers blocked.
* Training crawlers blocked (now reported separately, as an observation).
* Article without a date.
* No sameAs links.
* Local business without LocalBusiness schema.
* LocalBusiness schema incomplete (telephone, address/areaServed, hours, url, image, geo with 5+ decimals, priceRange length).
* Phone not tap-to-call.
* Different phone numbers in business schema.
* Homepage title without your city.
* **Location pages that only swap the place name** (the skill's doorway "swap test": template titles and 80%+ identical text once place words are removed).

**Also fixed:**

* Phone detection now handles numbers at the end of a sentence (for example "080-4123 4567.").
* The short-paragraph rule no longer lets a single wall of text pass.


---

# Phase 28: skill gap review, part 2 (seo-technical, seo-content, seo-schema, seo-images)

SiteCrawler's checks were compared with the connected **seo-technical, seo-page, seo-content, seo-schema and seo-images** skills. 11 missing checks were built; **182 checks** in total.

**Technical**

* **HTML over Googlebot's 2 MB limit.** Everything after the first 2 MB is ignored.
* **Possible back-button hijacking:** inline scripts that push history entries and listen for Back. This is a spam-policy issue; it's flagged for review, since single-page apps do this legitimately.
* **Intrusive pop-up on mobile:** a fixed overlay covering 40%+ of the phone screen at load (with Mobile usability checks on).
* **Googlebot gets different HTML:** the start page is fetched as Googlebot and as a browser, and a different title or a 1.5× size difference is flagged (dynamic rendering is "a workaround and not a recommended solution").
* **PHP critical vulnerability:** CVE-2026-109618 / CVE-2026-109619 (published 21 Oct 2026; fixed in 8.2.35, 8.3.36, 8.4.27, 8.5.12). Verified against the CVE record, NCSC, CISA and Red Hat. Shown as "likely exposed, confirm with your host", because distributions may backport fixes.

**Content**

* **Hidden text:** text hidden by inline styles or the hidden attribute. Accordions, tabs, menus, dialogs, screen-reader and cookie elements are excluded, and class-based hiding isn't seen.
* **Invisible characters:** zero-width, direction-control and Unicode tag characters. Tag characters, used to smuggle hidden instructions, rank higher.
* **Article not updated for over a year.**

**Structured data**

* **Retired types:** HowTo, SpecialAnnouncement, CourseInfo, EstimatedSalary, LearningVideo, ClaimReview, VehicleListing.
* **FAQ markup:** an observation only. Google retired FAQ rich results for all sites on 7 May 2026, and the markup is harmless.
* **Template generator:** HowTo removed, FAQPage labelled accurately, and a **Service** template added (name, serviceType, provider, areaServed, description, offers).

**Images**

* **Alt text that doesn't describe the image:** filenames, IMG_1234, "image", "photo", "click here"…
* **Large images served as JPEG/PNG:** judged by the format actually served (Content-Type), not the extension, and skipped when the server negotiates format per browser (Vary: Accept). The fetcher now keeps the Vary header.


---

# Phase 29: skill gap review, part 3 (seo-sitemap, seo-hreflang, seo-agentic, seo-sxo, seo-drift)

The final part of the review. 10 checks were added; **192 checks** in total.

**Sitemaps**

* **Over Google's limits:** 50,000 URLs, 50 MB uncompressed, or 1,000 news entries per file (critical).
* **http:// URLs** in an https site's sitemap.
* **lastmod dates in the future.**
* **Deprecated image sitemap tags** (image:caption, title, geo_location, license; deprecated 2022).
* **Indexable pages missing from the sitemap** (reported when at least 5% of crawled pages are missing).

**hreflang**

* **Proper ISO validation** replaces the old pattern check: ISO 639-1 languages, an optional ISO 15924 script, and ISO 3166-1 alpha-2 countries. It now catches `eng` (use `en`), `jp` (use `ja`), `en-uk` (use `en-GB`), `en-EU`, `es-419` (numeric regions aren't supported by Google) and a country code alone such as `in`, and it correctly accepts `zh-Hans-US`.
* **Sets mixing http and https.**
* **More than one x-default.**

**Agent access (seo-agentic)**

* **Bot check / CAPTCHA pages instead of content:** Cloudflare, Incapsula and PerimeterX challenges, including on 403/429/503 responses. The fetcher now reads a small part of those error pages.
* **robots.txt listing private-looking paths:** robots.txt isn't protection, and user-triggered agents may ignore it.
* **Content-Signal** lines from robots.txt, shown on the AI search & local screen.

**Search experience (seo-sxo, heuristic)**

* **A booking or buying keyword written as a blog article:** the keyword is taken from the article title and classified as transactional. Without live search results, this is clearly labelled as a heuristic.

**SEO drift (seo-drift)**

* **The crawl comparison now ranks changes by severity:**
  * *critical:* page became not indexable, page became broken, title removed;
  * *warning:* canonical now points elsewhere, H1 removed, structured data removed, content more than halved;
  * *info:* title, H1 or description changed.
* **New automatic alerts after each crawl:** "pages became not indexable" (critical) and "SEO elements lost" (warning).

**Not built, with reasons**

* **Live search-result analysis (seo-sxo):** needs scraping Google or a paid data provider.
* **Lighthouse "Agentic Browsing" score and WebMCP:** not available in the installed local Lighthouse; WebMCP is optional and Chrome-only.
* **Markdown delivery, ai-catalog.json, A2A/UCP:** only relevant for sites running APIs or agent services.


---

# Phase 30: server mode and deployment

SiteCrawler can now run on a server for live testing. See **DEPLOY.md** for step-by-step instructions.

* **Server mode** turns on with `SITECRAWLER_PUBLIC_URL`. It requires a password (12+ characters, or a scrypt hash from `--hash-password`), and every API route needs a login (each one is checked by a test).
* **Sessions:** HttpOnly, SameSite=Lax and Secure cookies, lasting 7 days. A login screen and a Log out button were added.
* **Protection:**
  * failed logins are rate-limited (5 per 15 minutes per address) and slowed;
  * only your domain is accepted in the Host header;
  * HSTS over https;
  * crawling private/internal addresses is locked off, ignoring the local setting;
  * the app refuses to listen on a public address without server mode.
* **Google sign-in on a server** uses a *Web application* client with redirect `<your domain>/api/gsc/callback`. The JSON is checked for that exact redirect address.
* Email reports link to your domain.
* **Deployment files:**
  * `Dockerfile`: Python, Playwright Chromium, Node.js with Lighthouse, axe-core and the word list pre-installed; runs as a non-root user; data in `/data`;
  * `docker-compose.yml` with **Caddy** (automatic HTTPS certificates; only ports 80/443 open);
  * `.env.example`;
  * `deploy/sitecrawler.service` for running without Docker.

**Testing:**

* 8 new server-mode tests.
* A real-browser test of login, a crawl on the server, a second device and logout.
* The compose file was validated.

The Docker image itself could not be built in the build environment (its network blocks Docker Hub), so the first build happens on your server.
