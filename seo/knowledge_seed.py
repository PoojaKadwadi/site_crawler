"""Seed knowledge shipped with SiteCrawler.

Everything here is written as attributed summaries in SiteCrawler's own words, not copies of source text.
The four primary Google documents were read and summarised on 2026-11-04; their "last updated" dates are the
dates shown on the pages at that time. Re-import a document from the Knowledge screen to refresh it.
"""

SEED_VERSION = 5
VERIFIED_ON = "2026-11-04"

# basis labels (how authoritative a statement is)
BASIS = {
    "official_requirement": "Official requirement",
    "official_recommendation": "Official recommendation",
    "official_explanation": "Official explanation",
    "standard": "Technical standard",
    "best_practice": "Industry best practice",
    "expert_opinion": "Expert opinion",
    "heuristic": "SiteCrawler heuristic",
    "experimental": "Experimental",
}

SOURCE_TIERS = {1: "Official search-engine documentation", 2: "Official web standards", 3: "Official framework/browser documentation",
                4: "Reputable technical research/publications", 5: "Industry expert / community"}

# ------------------------------------------------------------------ 24-category taxonomy
TAXONOMY = [
    ("fundamentals", "SEO Fundamentals", ["What is SEO", "How search engines work", "Crawling, rendering, indexing and ranking", "Search engine architecture", "Search intent", "Organic search results", "SERP features", "Search engine bots", "Googlebot and Bingbot", "Ranking principles", "SEO strategies"]),
    ("crawling", "Search Engine Crawling", ["URL discovery", "Internal and external link discovery", "Sitemap-based discovery", "Crawl queues and scheduling", "Crawl budget", "Crawl frequency", "Crawl rate and server capacity", "Robots.txt", "Crawl directives", "HTTP response codes", "Redirects", "DNS and connection failures", "Crawl errors", "Bot identification", "User-agent handling", "Crawl logs", "Crawl traps", "Infinite URL spaces"]),
    ("javascript", "JavaScript SEO and Rendering", ["HTML versus rendered DOM", "Client-side rendering (CSR)", "Server-side rendering (SSR)", "Static site generation (SSG)", "Hydration", "Dynamic rendering", "JavaScript-generated content", "React SEO", "Vike SEO", "Vue SEO", "Angular SEO", "JavaScript navigation", "Dynamic metadata", "API-generated content", "Lazy loading", "Browser rendering", "Google rendering behavior", "Playwright and Chromium", "Rendering failures", "JavaScript console errors", "Failed network requests"]),
    ("indexing", "Indexing and Canonicalization", ["Indexability", "Noindex directives", "Indexing eligibility", "Canonical URLs", "Canonical selection", "Duplicate content", "URL canonicalization", "Canonical conflicts", "Redirect-based canonicalization", "Indexing exclusions", "Alternate pages", "Search Console URL Inspection", "Index coverage", "Index updates", "Removed pages", "Soft 404s"]),
    ("architecture", "URL Architecture and Website Structure", ["SEO-friendly URLs", "URL hierarchy", "URL parameters", "Trailing slashes", "HTTP versus HTTPS", "WWW versus non-WWW", "URL normalization", "Redirect chains", "Redirect loops", "Pagination", "Faceted navigation", "Directory structure", "Click depth", "Orphan pages", "Internal navigation architecture"]),
    ("sitemaps_robots", "Sitemap and Robots Management", ["XML sitemaps", "Sitemap indexes", "Image sitemaps", "Video sitemaps", "News sitemaps", "Dynamic sitemaps", "Sitemap generation", "Sitemap submission", "Sitemap validation", "Lastmod", "Sitemap exclusions", "Robots.txt", "Robots meta tags", "X-Robots-Tag", "Crawl restrictions"]),
    ("onpage", "On-Page SEO", ["Title tags", "Meta descriptions", "H1 to H6", "Heading hierarchy", "Paragraph structure", "Keyword placement", "Anchor text", "Image alt attributes", "Internal links", "External links", "Open Graph metadata", "Twitter metadata", "Canonical tags", "Language declarations", "HTML semantics", "Page-specific metadata"]),
    ("content_quality", "Content Quality and Optimization", ["People-first content", "Original content", "Helpful content principles", "Content relevance", "Content completeness", "Content accuracy", "Content freshness", "Content depth", "Readability", "Trustworthiness", "Experience and expertise", "Author information", "Content credibility", "Thin content", "Generic content", "Repetitive content", "Automatically generated content", "Search-intent satisfaction", "Content improvement strategies"]),
    ("keywords", "Keyword Research", ["Seed keywords", "Primary keywords", "Secondary keywords", "Long-tail keywords", "Related keywords", "Semantic keywords", "Question keywords", "Transactional keywords", "Informational keywords", "Commercial keywords", "Navigational keywords", "Branded keywords", "Search volume", "Keyword difficulty", "CPC", "SERP competition", "Keyword clustering", "Keyword mapping", "Keyword cannibalization", "Keyword gap analysis"]),
    ("semantic", "Semantic SEO and Entity Optimization", ["Semantic relationships", "Entity identification", "Topic relevance", "Topic clusters", "Contextual relationships", "Related concepts", "Search query interpretation", "Content entities", "Knowledge graphs", "Entity consistency", "Topical coverage", "Content silos"]),
    ("duplicates", "Duplicate Content and Cannibalization", ["Exact duplicates", "Near duplicates", "Similarity detection", "Duplicate metadata", "Duplicate descriptions", "Duplicate headings", "Keyword cannibalization", "Similar search intent", "Competing landing pages", "URL variations", "Content consolidation", "Content rewriting", "Canonical recommendations"]),
    ("content_strategy", "Content Planning and Strategy", ["Blog planning", "Blog optimization", "Service-page optimization", "Landing-page optimization", "Location pages", "City pages", "Route pages", "Category pages", "Product pages", "Content briefs", "Editorial calendars", "Content updates", "Missing topic identification", "Competitor content gaps", "Content expansion", "Content refresh strategies"]),
    ("internal_linking", "Internal Linking", ["Internal link architecture", "Contextual links", "Anchor text", "Breadcrumb navigation", "Orphan pages", "Click depth", "Navigation links", "Related article links", "Service-page relationships", "Hub and spoke structures", "Internal link distribution", "Broken internal links", "Nofollow internal links", "Link recommendations"]),
    ("backlinks", "Backlinks and External Authority", ["Backlinks", "Referring domains", "Link quality", "Link relevance", "Anchor distribution", "Follow and nofollow", "Sponsored links", "User-generated links", "Link spam", "Broken backlinks", "Link acquisition principles", "Link earning", "Disavow considerations", "Competitor backlink analysis"]),
    ("structured_data", "Structured Data and Schema.org", ["Organization", "LocalBusiness", "Article", "BlogPosting", "BreadcrumbList", "Product", "Service", "Offer", "Review", "AggregateRating", "FAQPage", "Event", "JobPosting", "VideoObject", "WebSite", "WebPage", "Person", "ImageObject", "ProductGroup", "JSON-LD", "Microdata", "RDFa", "Required properties", "Recommended properties", "Schema validation", "Structured data consistency", "Rich-result eligibility", "Invalid structured data", "Duplicate schema entities"]),
    ("images", "Image SEO", ["Image indexing", "Image filenames", "Alt text", "Image dimensions", "Image compression", "WebP", "AVIF", "Responsive images", "Lazy loading", "Image sitemaps", "Image metadata", "Image accessibility", "Image optimization"]),
    ("video", "Video SEO", ["Video indexing", "Video metadata", "Video thumbnails", "VideoObject schema", "Video sitemaps", "Transcripts", "Video accessibility", "Video loading", "Video content discovery"]),
    ("local", "Local SEO", ["Google Business Profile", "Business information consistency", "NAP consistency", "Local citations", "Local search intent", "Local landing pages", "City pages", "Location-specific services", "Reviews and reputation", "LocalBusiness schema", "Geographic relevance", "Maps visibility"]),
    ("ecommerce", "E-commerce SEO", ["Product pages", "Category pages", "Product variations", "Product availability", "Product pricing", "Product structured data", "Merchant information", "Product images", "Filter URLs", "Faceted navigation", "Product pagination", "Duplicate products", "Out-of-stock products"]),
    ("international", "International SEO", ["Multilingual websites", "Multi-regional websites", "Hreflang", "Language-specific URLs", "Country targeting", "Localized content", "International canonicalization", "Regional sitemaps", "Language declarations"]),
    ("mobile_performance", "Mobile SEO and Page Experience", ["Responsive design", "Mobile-first indexing", "Mobile usability", "Core Web Vitals", "Largest Contentful Paint (LCP)", "Interaction to Next Paint (INP)", "Cumulative Layout Shift (CLS)", "First Contentful Paint (FCP)", "Time to First Byte (TTFB)", "Page loading", "Browser responsiveness", "Performance optimization"]),
    ("accessibility", "Accessibility and Semantic HTML", ["Semantic HTML", "Accessible navigation", "Heading hierarchy", "Image accessibility", "Form labels", "Link descriptions", "Keyboard navigation", "Color contrast", "Mobile accessibility", "ARIA usage", "Screen-reader compatibility"]),
    ("security_migration", "Security and Website Migration SEO", ["HTTPS", "Mixed content", "SSL certificates", "DNS errors", "Server errors", "Domain migration", "URL migration", "Redirect mapping", "Website redesign", "Post-migration audits", "Lost pages", "Lost backlinks", "Redirect validation", "Search performance monitoring"]),
    ("measurement", "SEO Measurement, Compliance and Governance", ["Google Search Console", "Bing Webmaster Tools", "Google Analytics", "Organic impressions", "Organic clicks", "CTR", "Average position", "Search queries", "Indexing reports", "Manual actions", "Security issues", "Spam policies", "Algorithm updates", "SEO reporting", "Audit comparisons", "SEO monitoring", "Change tracking", "Knowledge governance"]),
]

# ------------------------------------------------------------------ source registry
GSC = "https://developers.google.com/search/docs"
SOURCES = [
    # (key, name, url, publisher, tier, license)
    ("gsc_how_search_works", "In-depth guide to how Google Search works", f"{GSC}/fundamentals/how-search-works", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_ranking_systems", "A guide to Google Search ranking systems", f"{GSC}/appearance/ranking-systems-guide", "Google Search Central", 1, "CC BY 4.0"),
    ("google_hsw_ranking", "How Google determines ranking results (How Search Works)", "https://www.google.com/search/howsearchworks/how-search-works/ranking-results/", "Google", 1, "Google terms - paraphrased summary only"),
    ("gsc_canonicalization", "What is URL canonicalization", f"{GSC}/crawling-indexing/canonicalization", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_docs", "Google Search Central documentation", GSC, "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_essentials", "Google Search Essentials", f"{GSC}/essentials", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_js_seo", "Understand the JavaScript SEO basics", f"{GSC}/crawling-indexing/javascript/javascript-seo-basics", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_starter", "SEO Starter Guide", f"{GSC}/fundamentals/seo-starter-guide", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_robots", "Introduction to robots.txt", f"{GSC}/crawling-indexing/robots/intro", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_sitemaps", "Learn about sitemaps", f"{GSC}/crawling-indexing/sitemaps/overview", "Google Search Central", 1, "CC BY 4.0"),
    ("gsc_spam", "Spam policies for Google web search", f"{GSC}/essentials/spam-policies", "Google Search Central", 1, "CC BY 4.0"),
    ("webdev_vitals", "Web Vitals", "https://web.dev/articles/vitals", "web.dev (Google)", 1, "CC BY 4.0"),
    ("gsc_tools", "Search Console tools and APIs", "https://developers.google.com/webmaster-tools", "Google", 1, "CC BY 4.0"),
    ("schema_org", "Schema.org", "https://schema.org/", "Schema.org", 2, "CC BY-SA 3.0"),
    ("bing_guidelines", "Bing Webmaster Guidelines", "https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a", "Microsoft Bing", 1, "Microsoft terms - summary only"),
    ("w3c", "W3C", "https://www.w3.org/", "W3C", 2, "W3C document license"),
    ("chrome_devs", "Chrome for Developers documentation", "https://developer.chrome.com/docs/", "Google Chrome", 3, "CC BY 4.0"),
    ("playwright", "Playwright documentation", "https://playwright.dev/docs/intro", "Microsoft Playwright", 3, "Apache 2.0"),
    ("sitecrawler", "SiteCrawler check catalogue", "sitecrawler://rules", "SiteCrawler", 5, "Internal"),
    ("guide_discovery", "How Google Discovers Your Website: The Complete Guide", "sitecrawler://guide/discovery", "Umesha U S (your guide)", 5, "Your own material"),
    ("guide_crawling", "How Google Crawls Your Website: The Complete Guide", "sitecrawler://guide/crawling", "Umesha U S (your guide)", 5, "Your own material"),
    ("guide_rendering", "SEO Stage 3: Rendering", "sitecrawler://guide/rendering", "Umesha U S (your guide)", 5, "Your own material"),
    ("guide_indexing", "SEO Stage 4: Indexing", "sitecrawler://guide/indexing", "Umesha U S (your guide)", 5, "Your own material"),
    ("guide_ranking", "SEO Stage 5: Ranking", "sitecrawler://guide/ranking", "Umesha U S (your guide)", 5, "Your own material"),
]

# Google Search Central pages referenced by rules (seen in the Search Central navigation on 2026-11-04)
R = {
    "http_errors": f"{GSC}/crawling-indexing/http-network-errors",
    "redirects": f"{GSC}/crawling-indexing/301-redirects",
    "robots": f"{GSC}/crawling-indexing/robots/intro",
    "robots_meta": f"{GSC}/crawling-indexing/robots-meta-tag",
    "noindex": f"{GSC}/crawling-indexing/block-indexing",
    "canonical": f"{GSC}/crawling-indexing/canonicalization",
    "canonical_how": f"{GSC}/crawling-indexing/consolidate-duplicate-urls",
    "canonical_fix": f"{GSC}/crawling-indexing/canonicalization-troubleshooting",
    "sitemaps": f"{GSC}/crawling-indexing/sitemaps/overview",
    "build_sitemap": f"{GSC}/crawling-indexing/sitemaps/build-sitemap",
    "links": f"{GSC}/crawling-indexing/links-crawlable",
    "url_structure": f"{GSC}/crawling-indexing/url-structure",
    "rel": f"{GSC}/crawling-indexing/qualify-outbound-links",
    "title": f"{GSC}/appearance/title-link",
    "snippet": f"{GSC}/appearance/snippet",
    "images": f"{GSC}/appearance/google-images",
    "starter": f"{GSC}/fundamentals/seo-starter-guide",
    "helpful": f"{GSC}/fundamentals/creating-helpful-content",
    "spam": f"{GSC}/essentials/spam-policies",
    "mobile": f"{GSC}/crawling-indexing/mobile/mobile-sites-mobile-first-indexing",
    "page_experience": f"{GSC}/appearance/page-experience",
    "cwv": f"{GSC}/appearance/core-web-vitals",
    "sd_intro": f"{GSC}/appearance/structured-data/intro-structured-data",
    "sd_policies": f"{GSC}/appearance/structured-data/sd-policies",
    "sd_gallery": f"{GSC}/appearance/structured-data/search-gallery",
    "js_seo": f"{GSC}/crawling-indexing/javascript/javascript-seo-basics",
    "js_fix": f"{GSC}/crawling-indexing/javascript/fix-search-javascript",
    "lazy": f"{GSC}/crawling-indexing/javascript/lazy-loading",
    "how_search_works": f"{GSC}/fundamentals/how-search-works",
    "wcag": "https://www.w3.org/WAI/standards-guidelines/wcag/",
    "mdn_hsts": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security",
    "mdn_csp": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Security-Policy",
    "mdn_xcto": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options",
    "mdn_xfo": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Frame-Options",
    "mdn_referrer": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy",
    "mdn_cookies": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies",
    "owasp_headers": "https://owasp.org/www-project-secure-headers/",
    "schema_org": "https://schema.org/",
    "webdev_vitals": "https://web.dev/articles/vitals",
}

# ------------------------------------------------------------------ the four primary Google documents
# Each section: (heading, parent, basis, concepts, summary written by SiteCrawler)
PRIMARY_DOCS = [
    {
        "key": "gsc_how_search_works", "category": "fundamentals", "doc_type": "official_guide", "last_updated": "2025-12-18",
        "sections": [
            ("Overview", None, "official_explanation", ["crawling", "indexing", "serving", "googlebot"],
             "Google Search is fully automated. Its crawlers regularly explore the web, and most pages in results are found and added automatically rather than submitted by hand. Google does not accept payment to crawl a site more often or rank it higher, and it does not guarantee that any page will be crawled, indexed or served, even when the page follows Search Essentials."),
            ("The three stages", "Overview", "official_explanation", ["crawling", "indexing", "serving"],
             "Search works in three stages and not every page passes all of them. Crawling downloads text, images and videos from pages Google has found. Indexing analyses that content and stores information about it in the Google index. Serving returns the information judged relevant when someone searches."),
            ("Crawling: URL discovery", "Crawling", "official_explanation", ["url discovery", "sitemaps", "internal links", "crawl budget"],
             "There is no central registry of web pages, so Google continually looks for new and updated URLs, a process it calls URL discovery. Pages become known because Google visited them before, because a known page links to them (for example a category page linking to a new post), or because the site owner submitted them in a sitemap. Practical consequence for audits: pages with no internal links and no sitemap entry are hard for Google to discover."),
            ("Crawling: Googlebot and crawl rate", "Crawling", "official_explanation", ["googlebot", "crawl rate", "server errors", "robots.txt"],
             "Googlebot decides algorithmically which sites to crawl, how often and how many pages to fetch. It tries not to overload a site and slows down based on the site's responses; HTTP 500 errors are treated as a signal to slow down. Pages may be skipped because robots.txt disallows them or because they require a login."),
            ("Crawling: rendering", "Crawling", "official_explanation", ["rendering", "javascript", "chrome"],
             "During crawling Google renders the page and runs its JavaScript with a recent version of Chrome, similar to a normal browser. Rendering matters because many sites add content with JavaScript; without rendering, that content might not be seen. SiteCrawler's optional Playwright rendering uses Chromium for a comparable view, but it is an independent browser and is not identical to Google's renderer."),
            ("Crawling: common access problems", "Crawling", "official_explanation", ["server errors", "dns", "network errors", "robots.txt"],
             "Common reasons Googlebot cannot access a site are problems with the server handling the site, network issues, and robots.txt rules that block access."),
            ("Indexing: understanding the page", "Indexing", "official_explanation", ["indexing", "title", "alt text", "images", "video"],
             "After crawling, Google tries to understand what the page is about by processing its text and key tags and attributes such as the title element and alt attributes, along with images and videos."),
            ("Indexing: duplicates and canonical selection", "Indexing", "official_explanation", ["canonical", "duplicate content", "clustering"],
             "During indexing Google decides whether a page duplicates another page. It groups pages with similar content into a cluster and selects the most representative one as the canonical, which is the page that may be shown in results. Other pages in the cluster are alternates that can be served in specific contexts, such as on mobile or for a very specific query."),
            ("Indexing: signals collected", "Indexing", "official_explanation", ["language", "country", "usability"],
             "Google also collects signals about the canonical page that can be used when serving results, including the page's language, the country the content is local to, and the page's usability. Indexing is not guaranteed: not every processed page is indexed."),
            ("Indexing: common indexing problems", "Indexing", "official_explanation", ["content quality", "noindex", "javascript"],
             "Typical causes of indexing problems are low-quality content, robots meta rules that disallow indexing, and site designs that make indexing difficult (for example content that depends on JavaScript in ways Google cannot process)."),
            ("Serving search results", None, "official_explanation", ["serving", "relevance", "location", "device", "serp features"],
             "Ranking is done programmatically and cannot be bought. For each query Google searches its index and returns results it considers highest quality and most relevant. Relevance depends on hundreds of factors that can include the user's location, language and device; the same query can return different results in different places. Which search features appear (local results, images and so on) also depends on the query."),
            ("Indexed but not appearing", "Serving search results", "official_explanation", ["not ranking", "relevance", "content quality", "noindex"],
             "A page can be reported as indexed in Search Console yet not appear in results. Google lists reasons such as the content being irrelevant to users' queries, low content quality, or robots meta rules that prevent serving."),
        ],
    },
    {
        "key": "gsc_ranking_systems", "category": "fundamentals", "doc_type": "official_guide", "last_updated": "2025-12-10",
        "sections": [
            ("Overview of ranking systems", None, "official_explanation", ["ranking systems", "core ranking", "page level", "site-wide signals"],
             "Google ranks results with automated systems that look at many factors and signals. The guide describes some notable systems, including parts of the core ranking systems and some systems for specific needs. Systems work mainly at page level; site-wide signals and classifiers also contribute, but good site-wide signals do not mean every page ranks well and poor ones do not mean every page ranks badly. Google publishes no ranking weights or formula, and SiteCrawler does not invent any."),
            ("Language understanding systems", "Overview of ranking systems", "official_explanation", ["bert", "neural matching", "rankbrain", "passage ranking", "search intent"],
             "Several AI systems help Google understand language: BERT for how word combinations express meaning and intent; neural matching for matching concepts in queries with concepts in pages; RankBrain for relating words to concepts so relevant pages can rank even without every query word; and passage ranking for judging relevance from individual sections of a page. Practical consequence: clear, specific sections that fully answer sub-questions matter more than repeating exact keywords."),
            ("Content and quality systems", "Overview of ranking systems", "official_explanation", ["original content", "reliable information", "reviews", "freshness", "spam"],
             "Original content systems aim to show original material, including original reporting, ahead of pages that only cite it, and support canonical markup for duplicated content. Reliable information systems aim to surface authoritative pages and demote low-quality content. The reviews system rewards insightful, original, expert review content. Freshness systems show newer content where a query calls for it. Spam detection systems, including SpamBrain, handle content and behaviour that violates the spam policies."),
            ("Result-set systems", "Overview of ranking systems", "official_explanation", ["deduplication", "site diversity", "exact match domain", "link analysis", "pagerank"],
             "Deduplication systems avoid showing many near-identical results and do not repeat a page shown as a featured snippet. The site diversity system generally limits a site to two listings in the top results, usually treating subdomains as the same site. The exact match domain system stops domains built to match a query from getting too much credit. Link analysis systems, including PageRank, use how pages link to each other to understand pages; PageRank has changed a lot since launch and remains part of the core systems."),
            ("Special-purpose systems", "Overview of ranking systems", "official_explanation", ["crisis information", "local news", "removal-based demotion", "mum"],
             "Other systems include crisis information systems (personal crisis and SOS alerts), local news systems, and removal-based demotion systems that can demote sites receiving many valid legal or personal-information removal requests. MUM can understand and generate language but, according to the guide, is not currently used for general ranking, only for specific applications."),
            ("Retired systems", "Overview of ranking systems", "official_explanation", ["helpful content", "panda", "penguin", "hummingbird", "retired"],
             "The guide lists some systems for historical purposes only. The Helpful Content system (announced 2022) became part of the core ranking systems in March 2024. Hummingbird was a major 2013 improvement to overall ranking. Panda (2011, quality and originality) became part of the core systems in 2015. Penguin (2012, link spam) was integrated into the core systems in 2016. These should not be described as separate active systems today."),
        ],
    },
    {
        "key": "google_hsw_ranking", "category": "fundamentals", "doc_type": "official_explainer", "last_updated": None,
        "sections": [
            ("How ranking signals work", None, "official_explanation", ["ranking factors", "query type", "freshness"],
             "Google's algorithms consider many factors, including the words of the query, the relevance and usability of pages, the expertise of sources, and the searcher's location and settings. How much each factor matters changes with the query; for current-news searches, freshness counts for more than it does for dictionary definitions."),
            ("Meaning of the query", "How ranking signals work", "official_explanation", ["search intent", "synonyms", "spelling", "language", "local intent"],
             "Google first works out the intent behind a query using language models, spelling correction and a synonym system, so pages can match even when they use different wording (for example 'adjust' instead of 'change'). Words in the query can signal the kind of result wanted (recipes, images), the query language usually decides result language, many queries have local intent, and some need the latest information."),
            ("Relevance of content", "How ranking signals work", "official_explanation", ["relevance", "keywords in headings", "interaction data", "topical coverage"],
             "The most basic relevance signal is a page containing the query's keywords, for example in headings or body text. Google also uses aggregated, anonymised interaction data to help its machine-learned systems estimate relevance, and looks for relevant content beyond the keyword itself (a page that repeats a word many times is not what people want). Implication for audits: cover the topic properly rather than repeating keywords."),
            ("Quality of content", "How ranking signals work", "official_explanation", ["e-e-a-t", "expertise", "authoritativeness", "trustworthiness", "links"],
             "Among relevant pages, systems try to prioritise the most helpful by identifying signals of expertise, authoritativeness and trustworthiness. One example given is whether other prominent websites link to or reference the content. Feedback from Google's search quality evaluation process helps refine these systems."),
            ("Usability of content", "How ranking signals work", "official_explanation", ["page experience", "mobile friendly", "speed"],
             "When other signals are roughly equal, content that people find more accessible may perform better. Google mentions page experience aspects such as mobile-friendly pages that load quickly."),
            ("Context and settings", "How ranking signals work", "official_explanation", ["personalization", "location", "search history"],
             "Location, past search history and search settings can be used to decide what is most relevant at that moment; the same query can mean different things in different places. Google states these systems are not designed to infer sensitive characteristics and that personalised results can be identified and controlled."),
        ],
    },
    {
        "key": "gsc_canonicalization", "category": "indexing", "doc_type": "official_guide", "last_updated": "2026-08-20",
        "sections": [
            ("What canonicalization is", None, "official_explanation", ["canonical", "deduplication", "duplicate content"],
             "Canonicalization means choosing the representative URL for a piece of content. The canonical URL is the one Google picks as most representative from a set of duplicates, so that only one version appears in results."),
            ("Why duplicates exist", "What canonicalization is", "official_explanation", ["region variants", "device variants", "http https", "faceted navigation", "parameters"],
             "Duplicates commonly come from regional variants in the same language, separate mobile and desktop versions, HTTP and HTTPS versions, site functions such as sorting and filtering, and accidental copies such as a demo site left crawlable. Some duplication is normal and is not a spam-policy violation, but many URLs for the same content can confuse users and make performance harder to track."),
            ("How Google chooses the canonical", None, "official_explanation", ["canonical selection", "clustering", "signals", "crawl frequency"],
             "During indexing Google identifies each page's primary content, clusters pages whose primary content is the same or very similar, and selects as canonical the page it judges most complete and useful based on the signals collected. The canonical is crawled most regularly; duplicates are crawled less often to reduce load."),
            ("Signals that influence canonical selection", "How Google chooses the canonical", "official_explanation", ["https", "redirects", "sitemap", "rel canonical"],
             "Factors include whether the page uses HTTP or HTTPS, redirects, whether the URL is listed in a sitemap, and rel=\"canonical\" link annotations. Site owners can express a preference with these methods, but a declared canonical is a hint, not a rule: Google may select a different URL. SiteCrawler therefore reports the canonical a page declares and checks that it is consistent with redirects, sitemap entries, status codes and noindex, but it cannot know which canonical Google actually selected without Search Console URL Inspection."),
            ("Languages and regional variants", "How Google chooses the canonical", "official_explanation", ["hreflang", "international", "language versions"],
             "Different language versions count as duplicates only when the primary content is in the same language (for example only the header and footer are translated). For same-language regional variants, Google recommends using canonicalization together with hreflang so it can show the right regional URL."),
            ("How the canonical is used", None, "official_explanation", ["canonical", "content evaluation", "mobile"],
             "Google uses the canonical page as the main source for evaluating content and quality. Results usually point to the canonical unless a duplicate suits the searcher better, such as a mobile page for a mobile user."),
        ],
    },
]

# ------------------------------------------------------------------ ranking systems with documented status
RANKING_SYSTEMS = [
    # (name, status, summary)
    ("BERT", "current", "Understands how combinations of words express meaning and intent."),
    ("Crisis information systems", "current", "Show hotlines, trusted content and SOS alerts for personal crises and wide-spread emergencies."),
    ("Deduplication systems", "current", "Avoid showing many near-identical results; featured-snippet pages are not repeated lower on the page."),
    ("Exact match domain system", "current", "Prevents domains built to match a query from receiving too much credit."),
    ("Freshness systems", "current", "Show fresher content for queries where it is expected."),
    ("Link analysis systems and PageRank", "current", "Use links between pages to understand them; PageRank has evolved and remains part of core ranking."),
    ("Local news systems", "current", "Identify and surface local news sources where relevant."),
    ("MUM", "limited use", "Understands and generates language; not used for general ranking, only specific applications."),
    ("Neural matching", "current", "Matches concepts in queries with concepts in pages."),
    ("Original content systems", "current", "Help show original content, including original reporting, ahead of pages that only cite it."),
    ("Removal-based demotion systems", "current", "Demote sites with large volumes of valid legal or personal-information removals."),
    ("Passage ranking system", "current", "Understands relevance using individual sections (passages) of a page."),
    ("RankBrain", "current", "Relates words to concepts so relevant pages can rank without every query word."),
    ("Reliable information systems", "current", "Surface authoritative pages, demote low-quality content and show advisories when reliable information is lacking."),
    ("Reviews system", "current", "Rewards high-quality, insightful, original reviews written by experts or enthusiasts."),
    ("Site diversity system", "current", "Generally shows no more than two listings from one site in top results."),
    ("Spam detection systems (incl. SpamBrain)", "current", "Detect content and behaviour that violate the spam policies."),
    ("Helpful content system", "integrated into core (March 2024)", "Announced 2022; became part of the core ranking systems in March 2024."),
    ("Hummingbird", "historical", "A major 2013 improvement to overall ranking; systems have continued to evolve since."),
    ("Panda", "integrated into core (2015)", "Quality and originality system announced 2011; part of core ranking since 2015."),
    ("Penguin", "integrated into core (2016)", "Link-spam system announced 2012; integrated into core ranking in 2016."),
]


# The user's own stage guides, shipped as Markdown in knowledge/guides/ (converted from the PDFs they supplied).
USER_GUIDES = [
    ("discovery", "guide_discovery", "crawling", "2026-11-03"),
    ("crawling", "guide_crawling", "crawling", None),
    ("rendering", "guide_rendering", "javascript", None),
    ("indexing", "guide_indexing", "indexing", None),
    ("ranking", "guide_ranking", "content_quality", None),
]
