"""Detect the technologies a website uses from what it sends to browsers (like Wappalyzer / BuiltWith).

Signals: response headers, cookie names, <meta name="generator">, script and stylesheet URLs, HTML patterns and,
when JavaScript rendering is on, JavaScript globals (exact library versions). Fingerprints are written for SiteCrawler.

Limits: only client-visible clues are used. Databases, most backend languages and hosting behind a CDN are usually
invisible, and sites can hide or strip fingerprints. Each result lists its evidence and a confidence level.
"""
import re

# Categories
CMS, ECOM, FW, JSLIB, UI, ANALYTICS, ADS, TAG, MARKETING, CHAT, CONSENT, SEO, WPPLUGIN, SERVER, LANG, CDN, HOST, PAY, FONTS, MEDIA, SEARCH, SECURITY, BUILDER = (
    "CMS", "E-commerce", "JavaScript framework", "JavaScript library", "UI framework", "Analytics", "Advertising", "Tag manager",
    "Marketing", "Live chat", "Cookie consent", "SEO plugin", "WordPress plugin", "Web server", "Programming language",
    "CDN", "Hosting / PaaS", "Payments", "Fonts", "Video / maps", "Site search", "Security / bot protection", "Page builder")


def T(name, cat, **kw):
    kw.update(name=name, cat=cat)
    return kw


V = r"(?P<v>\d+(?:\.\d+){0,3})"  # version capture

FINGERPRINTS = [
    # ---------------------------------------------------------------- CMS & site builders
    T("WordPress", CMS, meta={"generator": r"^WordPress ?" + V + "?"}, scripts=[r"/wp-(?:content|includes)/"], css=[r"/wp-(?:content|includes)/"],
      html=[r"/wp-content/(?:themes|plugins|uploads)/"], cookies=[r"^wordpress_", r"^wp-settings-"], headers={"link": r"api\.w\.org"}, implies=["PHP"]),
    T("Drupal", CMS, meta={"generator": r"^Drupal " + V + "?"}, headers={"x-generator": r"Drupal ?" + V + "?", "x-drupal-cache": r"."},
      scripts=[r"/core/misc/drupal\.js", r"/misc/drupal\.js"], html=[r"data-drupal-(?:selector|link)", r"drupal-settings-json"], implies=["PHP"]),
    T("Joomla", CMS, meta={"generator": r"Joomla!? ?" + V + "?"}, scripts=[r"/media/(?:jui|system)/js/"], implies=["PHP"]),
    T("Shopify", ECOM, scripts=[r"cdn\.shopify\.com", r"/cdn/shop/"], css=[r"cdn\.shopify\.com"], headers={"x-shopid": r".", "x-shopify-stage": r".", "powered-by": r"Shopify"},
      html=[r"Shopify\.theme", r"shopify-section"], cookies=[r"^_shopify_"]),
    T("Wix", BUILDER, meta={"generator": r"Wix\.com"}, headers={"x-wix-request-id": r"."}, html=[r"static\.wixstatic\.com", r"wix-bolt"]),
    T("Squarespace", BUILDER, html=[r"static1\.squarespace\.com", r"Static\.SQUARESPACE_CONTEXT"], scripts=[r"squarespace\.com"]),
    T("Webflow", BUILDER, meta={"generator": r"Webflow"}, html=[r"data-wf-(?:page|site)="], scripts=[r"assets\.website-files\.com|cdn\.prod\.website-files\.com"]),
    T("Ghost", CMS, meta={"generator": r"^Ghost " + V + "?"}, scripts=[r"/ghost/"]),
    T("Magento", ECOM, scripts=[r"/static/version\d+/frontend/", r"mage/(?:cookies|requirejs)"], html=[r"Magento_[A-Za-z]+/", r"Mage\.Cookies"],
      headers={"x-magento-cache-debug": r".", "x-magento-tags": r"."}, implies=["PHP"]),
    T("WooCommerce", ECOM, scripts=[r"/plugins/woocommerce/"], css=[r"/plugins/woocommerce/"], html=[r"woocommerce-(?:page|cart|product|no-js)"], meta={"generator": r"WooCommerce ?" + V + "?"},
      implies=["WordPress"]),
    T("PrestaShop", ECOM, meta={"generator": r"PrestaShop"}, cookies=[r"^PrestaShop-"], html=[r"var prestashop ="], implies=["PHP"]),
    T("OpenCart", ECOM, html=[r"catalog/view/theme/"], cookies=[r"^OCSESSID$"], implies=["PHP"]),
    T("BigCommerce", ECOM, scripts=[r"cdn\d*\.bigcommerce\.com"], html=[r"bigcommerce\.com/s-"]),
    T("Salesforce Commerce Cloud", ECOM, html=[r"demandware\.(?:static|store)"], scripts=[r"demandware\.static"]),
    T("HubSpot CMS", CMS, meta={"generator": r"HubSpot"}, html=[r"hs-sites\.com|hubspotusercontent"]),
    T("Blogger", CMS, meta={"generator": r"^Blogger"}, html=[r"blogger\.com/static/"]),
    T("Weebly", BUILDER, html=[r"editmysite\.com|weebly\.com/weebly/"]),
    T("Sitecore", CMS, cookies=[r"^SC_ANALYTICS_GLOBAL_COOKIE$"], html=[r"/-/media/"], weak=True),
    T("Adobe Experience Manager", CMS, html=[r"/etc\.clientlibs/", r"/content/dam/"]),
    T("Contentful", CMS, html=[r"images\.ctfassets\.net|ctfassets\.net"]),
    T("Sanity", CMS, html=[r"cdn\.sanity\.io"]),
    T("Strapi", CMS, headers={"x-powered-by": r"Strapi"}),
    # ---------------------------------------------------------------- page builders & WordPress plugins
    T("Elementor", BUILDER, meta={"generator": r"Elementor " + V + "?"}, css=[r"/plugins/elementor/"], html=[r"elementor-(?:element|section|widget)"], implies=["WordPress"]),
    T("Divi", BUILDER, css=[r"/themes/Divi/"], html=[r"et_pb_(?:section|row|module)"], implies=["WordPress"]),
    T("WPBakery", BUILDER, meta={"generator": r"WPBakery"}, html=[r"\bvc_row\b"], implies=["WordPress"]),
    T("Beaver Builder", BUILDER, html=[r"fl-builder-content"], implies=["WordPress"]),
    T("Yoast SEO", SEO, html=[r"optimized with the Yoast SEO(?: Premium)? plugin v?" + V + "?", r"yoast-schema-graph"], implies=["WordPress"]),
    T("Rank Math", SEO, html=[r"Search Engine Optimization by Rank Math", r"rank-math-schema"], implies=["WordPress"]),
    T("All in One SEO", SEO, html=[r"All in One SEO(?: Pro)? " + V, r"aioseo-(?:schema|breadcrumb)"], implies=["WordPress"]),
    T("SEOPress", SEO, html=[r"SEOPress"], implies=["WordPress"]),
    T("WP Rocket", WPPLUGIN, html=[r"This website is like a Rocket", r"wp-rocket"], implies=["WordPress"]),
    T("LiteSpeed Cache", WPPLUGIN, html=[r"Page optimized by LiteSpeed Cache"], headers={"x-litespeed-cache": r"."}, implies=["WordPress"]),
    T("W3 Total Cache", WPPLUGIN, html=[r"Performance optimized by W3 Total Cache"], implies=["WordPress"]),
    T("Autoptimize", WPPLUGIN, css=[r"/cache/autoptimize/"], scripts=[r"/cache/autoptimize/"], implies=["WordPress"]),
    T("Contact Form 7", WPPLUGIN, scripts=[r"/plugins/contact-form-7/"], html=[r"wpcf7"], implies=["WordPress"]),
    T("Jetpack", WPPLUGIN, scripts=[r"/plugins/jetpack/|stats\.wp\.com"], implies=["WordPress"]),
    T("WPForms", WPPLUGIN, html=[r"wpforms-form"], implies=["WordPress"]),
    # ---------------------------------------------------------------- JavaScript frameworks
    T("React", FW, html=[r"data-reactroot", r"data-reactid"], scripts=[r"react(?:-dom)?(?:\.production)?(?:\.min)?\.js"], js={"window.React && React.version": None}),
    T("Next.js", FW, html=[r"__NEXT_DATA__", r"/_next/static/"], scripts=[r"/_next/static/"], headers={"x-powered-by": r"Next\.js ?" + V + "?"},
      js={"window.next && window.next.version": None}, implies=["React"]),
    T("Gatsby", FW, meta={"generator": r"^Gatsby " + V + "?"}, html=[r'id="___gatsby"'], implies=["React"]),
    T("Remix", FW, html=[r"__remixContext"], implies=["React"]),
    T("Vue.js", FW, html=[r"data-v-[0-9a-f]{8}", r"data-v-app"], scripts=[r"vue(?:\.runtime)?(?:\.global)?(?:\.prod)?(?:\.min)?\.js"],
      js={"window.Vue && Vue.version": None}),
    T("Nuxt", FW, html=[r"__NUXT__|__NUXT_DATA__", r"/_nuxt/"], scripts=[r"/_nuxt/"], implies=["Vue.js"]),
    T("Angular", FW, html=[r'ng-version="' + V + '"'], scripts=[r"/main\.[0-9a-f]{16,20}\.js"], weak_scripts=True),
    T("AngularJS", FW, html=[r"\bng-app\b", r"\bng-controller\b"], js={"window.angular && angular.version && angular.version.full": None}),
    T("Svelte", FW, html=[r'class="[^"]*\bsvelte-[a-z0-9]{6,}\b']),
    T("SvelteKit", FW, html=[r"__sveltekit_", r"data-sveltekit-"], implies=["Svelte"]),
    T("Astro", FW, meta={"generator": r"^Astro v?" + V + "?"}, html=[r"<astro-island", r"data-astro-cid-"]),
    T("Vike", FW, html=[r'id="vike_pageContext"', r'id="vite-plugin-ssr_pageContext"']),
    T("Ember.js", FW, html=[r"ember-application"], js={"window.Ember && Ember.VERSION": None}),
    T("Alpine.js", FW, html=[r"\bx-data=", r"\bx-show="], js={"window.Alpine && Alpine.version": None}),
    T("htmx", FW, html=[r"\bhx-(?:get|post|swap|target)="], js={"window.htmx && htmx.version": None}),
    T("Preact", FW, js={"window.preact && preact.version": None}),
    # ---------------------------------------------------------------- JS & UI libraries
    T("jQuery", JSLIB, scripts=[r"jquery[.-]" + V + r"(?:\.slim)?(?:\.min)?\.js", r"/jquery(?:\.slim)?(?:\.min)?\.js\?ver=" + V, r"/jquery(?:\.slim)?(?:\.min)?\.js"],
      js={"window.jQuery && jQuery.fn && jQuery.fn.jquery": None}),
    T("jQuery UI", JSLIB, scripts=[r"jquery-ui[.-]?" + V + r"?(?:\.custom)?(?:\.min)?\.js", r"/jquery-ui/"], js={"window.jQuery && jQuery.ui && jQuery.ui.version": None}),
    T("Bootstrap", UI, css=[r"bootstrap(?:@|/)" + V, r"bootstrap(?:\.min)?\.css"], scripts=[r"bootstrap(?:@|/)" + V, r"bootstrap(?:\.bundle)?(?:\.min)?\.js"],
      js={"window.bootstrap && bootstrap.Tooltip && bootstrap.Tooltip.VERSION": None, "window.jQuery && jQuery.fn && jQuery.fn.tooltip && jQuery.fn.tooltip.Constructor && jQuery.fn.tooltip.Constructor.VERSION": None}),
    T("Tailwind CSS", UI, scripts=[r"cdn\.tailwindcss\.com"], css=[r"tailwind(?:\.min)?\.css|tailwindcss@" + V]),
    T("Bulma", UI, css=[r"bulma(?:\.min)?\.css|bulma@" + V]),
    T("Foundation", UI, css=[r"foundation(?:\.min)?\.css"]),
    T("Font Awesome", FONTS, css=[r"font-?awesome(?:[/@]" + V + r")?|fontawesome"], scripts=[r"kit\.fontawesome\.com|fontawesome"]),
    T("Google Fonts", FONTS, css=[r"fonts\.googleapis\.com"], html=[r"fonts\.googleapis\.com|fonts\.gstatic\.com"]),
    T("Adobe Fonts", FONTS, css=[r"use\.typekit\.net"], scripts=[r"use\.typekit\.net"]),
    T("GSAP", JSLIB, scripts=[r"gsap(?:@|/)" + V + r"|gsap(?:\.min)?\.js|TweenMax"], js={"window.gsap && gsap.version": None}),
    T("Swiper", JSLIB, scripts=[r"swiper(?:-bundle)?(?:\.min)?\.js|swiper@" + V], css=[r"swiper(?:-bundle)?(?:\.min)?\.css"]),
    T("Slick", JSLIB, scripts=[r"slick(?:\.min)?\.js"], css=[r"slick(?:-theme)?(?:\.min)?\.css"]),
    T("Lodash", JSLIB, scripts=[r"lodash(?:\.min)?\.js|lodash@" + V], js={"window._ && _.VERSION && _.chunk ? _.VERSION : null": None}),
    T("Moment.js", JSLIB, scripts=[r"moment(?:\.min)?\.js|moment@" + V], js={"window.moment && moment.version": None}),
    T("Modernizr", JSLIB, scripts=[r"modernizr"]),
    T("lazysizes", JSLIB, scripts=[r"lazysizes"]),
    T("core-js", JSLIB, js={"window.__core_js_shared__ && __core_js_shared__.versions && __core_js_shared__.versions[0] && __core_js_shared__.versions[0].version": None}),
    # ---------------------------------------------------------------- analytics & tags
    T("Google Analytics 4", ANALYTICS, scripts=[r"googletagmanager\.com/gtag/js\?id=G-"], html=[r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]G-[A-Z0-9]+"], ids=r"\bG-[A-Z0-9]{6,12}\b"),
    T("Universal Analytics (retired)", ANALYTICS, scripts=[r"google-analytics\.com/(?:analytics|ga)\.js"], html=[r"['\"]UA-\d{4,10}-\d{1,4}['\"]"], ids=r"\bUA-\d{4,10}-\d{1,4}\b"),
    T("Google Tag Manager", TAG, scripts=[r"googletagmanager\.com/gtm\.js"], html=[r"googletagmanager\.com/gtm\.js|GTM-[A-Z0-9]{4,9}"], ids=r"\bGTM-[A-Z0-9]{4,9}\b"),
    T("Google Ads", ADS, scripts=[r"googleadservices\.com|gtag/js\?id=AW-"], html=[r"['\"]AW-\d{6,}['\"]"]),
    T("Google AdSense", ADS, scripts=[r"pagead2\.googlesyndication\.com"]),
    T("Meta Pixel", ADS, html=[r"connect\.facebook\.net/[a-zA-Z_]+/fbevents\.js", r"fbq\(\s*['\"]init['\"]"]),
    T("LinkedIn Insight Tag", ADS, html=[r"snap\.licdn\.com"]),
    T("TikTok Pixel", ADS, html=[r"analytics\.tiktok\.com"]),
    T("Microsoft Advertising (UET)", ADS, html=[r"bat\.bing\.com"]),
    T("Pinterest Tag", ADS, html=[r"s\.pinimg\.com/ct/core\.js"]),
    T("Microsoft Clarity", ANALYTICS, html=[r"clarity\.ms/tag"]),
    T("Hotjar", ANALYTICS, html=[r"static\.hotjar\.com|hotjar\.com/c/hotjar-"]),
    T("Mixpanel", ANALYTICS, html=[r"cdn\.mxpnl\.com|mixpanel\.com/libs"]),
    T("Segment", ANALYTICS, html=[r"cdn\.segment\.(?:com|io)/analytics\.js"]),
    T("Matomo", ANALYTICS, html=[r"matomo\.(?:js|php)|piwik\.(?:js|php)"]),
    T("Plausible", ANALYTICS, html=[r"plausible\.io/js/"]),
    T("Yandex Metrica", ANALYTICS, html=[r"mc\.yandex\.ru/metrika"]),
    T("Adobe Analytics", ANALYTICS, html=[r"AppMeasurement|\.omtrdc\.net|s_code\.js"]),
    T("Heap", ANALYTICS, html=[r"heapanalytics\.com"]),
    T("Amplitude", ANALYTICS, html=[r"cdn\.amplitude\.com|amplitude\.com/libs"]),
    # ---------------------------------------------------------------- marketing, chat, consent
    T("HubSpot", MARKETING, html=[r"js\.hs-scripts\.com|js\.hs-analytics\.net|js\.hsforms\.net"]),
    T("Mailchimp", MARKETING, html=[r"chimpstatic\.com|list-manage\.com"]),
    T("Klaviyo", MARKETING, html=[r"static\.klaviyo\.com"]),
    T("Optimizely", MARKETING, html=[r"cdn\.optimizely\.com"]),
    T("VWO", MARKETING, html=[r"visualwebsiteoptimizer\.com"]),
    T("Intercom", CHAT, html=[r"widget\.intercom\.io|js\.intercomcdn\.com"]),
    T("Zendesk", CHAT, html=[r"static\.zdassets\.com|zopim"]),
    T("Tawk.to", CHAT, html=[r"embed\.tawk\.to"]),
    T("Crisp", CHAT, html=[r"client\.crisp\.chat"]),
    T("Drift", CHAT, html=[r"js\.driftt\.com"]),
    T("Freshchat", CHAT, html=[r"wchat\.freshchat\.com|freshworks\.com/live-chat"]),
    T("LiveChat", CHAT, html=[r"cdn\.livechatinc\.com"]),
    T("OneTrust", CONSENT, html=[r"cdn\.cookielaw\.org|optanon"]),
    T("Cookiebot", CONSENT, html=[r"consent\.cookiebot\.com"]),
    T("CookieYes", CONSENT, html=[r"cdn-cookieyes\.com"]),
    T("Complianz", CONSENT, html=[r"/plugins/complianz-gdpr"], implies=["WordPress"]),
    # ---------------------------------------------------------------- payments, search, media, security
    T("Stripe", PAY, html=[r"js\.stripe\.com"]),
    T("PayPal", PAY, html=[r"paypal\.com/sdk/js|paypalobjects\.com"]),
    T("Razorpay", PAY, html=[r"checkout\.razorpay\.com"]),
    T("Paytm", PAY, html=[r"securegw\.paytm\.in|paytm\.in/merchantpgpui"]),
    T("Cashfree", PAY, html=[r"sdk\.cashfree\.com"]),
    T("Algolia", SEARCH, html=[r"algolia(?:net|search)|\.algolia\.net"]),
    T("YouTube embed", MEDIA, html=[r"youtube(?:-nocookie)?\.com/embed/"]),
    T("Vimeo", MEDIA, html=[r"player\.vimeo\.com"]),
    T("Google Maps", MEDIA, html=[r"maps\.googleapis\.com|google\.com/maps/embed"]),
    T("Google reCAPTCHA", SECURITY, html=[r"google\.com/recaptcha|recaptcha/api\.js"]),
    T("hCaptcha", SECURITY, html=[r"hcaptcha\.com/1/api\.js|js\.hcaptcha\.com"]),
    T("Cloudflare Turnstile", SECURITY, html=[r"challenges\.cloudflare\.com/turnstile"]),
    # ---------------------------------------------------------------- servers, languages, CDN, hosting
    T("Nginx", SERVER, headers={"server": r"^nginx(?:/" + V + ")?"}),
    T("Apache HTTP Server", SERVER, headers={"server": r"^Apache(?:/" + V + ")?"}),
    T("LiteSpeed", SERVER, headers={"server": r"LiteSpeed"}),
    T("Microsoft IIS", SERVER, headers={"server": r"Microsoft-IIS(?:/" + V + ")?"}, implies=["ASP.NET"], weak_implies=True),
    T("OpenResty", SERVER, headers={"server": r"openresty(?:/" + V + ")?"}),
    T("Caddy", SERVER, headers={"server": r"^Caddy"}),
    T("Envoy", SERVER, headers={"server": r"^envoy"}),
    T("PHP", LANG, headers={"x-powered-by": r"PHP(?:/" + V + ")?"}, cookies=[r"^PHPSESSID$"]),
    T("ASP.NET", LANG, headers={"x-powered-by": r"ASP\.NET", "x-aspnet-version": V}, cookies=[r"^ASP\.NET_SessionId$", r"^\.AspNetCore\."], html=[r'name="__VIEWSTATE"']),
    T("Node.js", LANG),
    T("Express", FW, headers={"x-powered-by": r"^Express"}, implies=["Node.js"]),
    T("Ruby on Rails", FW, html=[r'name="csrf-param" content="authenticity_token"'], cookies=[r"^_rails_|_session_id$"], weak=True),
    T("Django", FW, html=[r'name="csrfmiddlewaretoken"'], cookies=[r"^csrftoken$|^django_language$"]),
    T("Laravel", FW, cookies=[r"^laravel_session$"], implies=["PHP"]),
    T("Java", LANG, cookies=[r"^JSESSIONID$"]),
    T("Cloudflare", CDN, headers={"cf-ray": r".", "server": r"^cloudflare"}, cookies=[r"^__cf_bm$|^__cflb$"]),
    T("Amazon CloudFront", CDN, headers={"x-amz-cf-id": r".", "via": r"CloudFront"}),
    T("Amazon S3", HOST, headers={"server": r"AmazonS3"}),
    T("Fastly", CDN, headers={"x-served-by": r"cache-[a-z0-9-]+", "fastly-debug-digest": r"."}),
    T("Akamai", CDN, headers={"x-akamai-transformed": r".", "server": r"AkamaiGHost|AkamaiNetStorage"}),
    T("Varnish", CDN, headers={"x-varnish": r".", "via": r"varnish"}),
    T("Vercel", HOST, headers={"x-vercel-id": r".", "server": r"^Vercel"}),
    T("Netlify", HOST, headers={"x-nf-request-id": r".", "server": r"^Netlify"}),
    T("GitHub Pages", HOST, headers={"server": r"^GitHub\.com"}),
    T("Google Cloud", HOST, headers={"server": r"^Google Frontend"}),
    T("Heroku", HOST, headers={"via": r"vegur"}),
    T("WP Engine", HOST, headers={"x-powered-by": r"WP Engine", "wpe-backend": r"."}),
    T("Kinsta", HOST, headers={"x-kinsta-cache": r"."}),
    T("Hostinger", HOST, headers={"platform": r"hostinger"}),
    T("jsDelivr", CDN, scripts=[r"cdn\.jsdelivr\.net"], css=[r"cdn\.jsdelivr\.net"]),
    T("cdnjs", CDN, scripts=[r"cdnjs\.cloudflare\.com"], css=[r"cdnjs\.cloudflare\.com"]),
    T("unpkg", CDN, scripts=[r"unpkg\.com"], css=[r"unpkg\.com"]),
]

# compile once
for _f in FINGERPRINTS:
    _f["_headers"] = {k: re.compile(v, re.I) for k, v in (_f.get("headers") or {}).items()}
    _f["_meta"] = {k: re.compile(v, re.I) for k, v in (_f.get("meta") or {}).items()}
    for key in ("scripts", "css", "html", "cookies"):
        _f["_" + key] = [re.compile(p, re.I if key != "html" else re.I) for p in (_f.get(key) or [])]
    _f["_ids"] = re.compile(_f["ids"]) if _f.get("ids") else None
BY_NAME = {f["name"]: f for f in FINGERPRINTS}

JS_PROBES = {f["name"]: list((f.get("js") or {}).keys()) for f in FINGERPRINTS if f.get("js")}


def js_probe_script():
    """One browser-side script that returns {technology: version} for JavaScript globals (used during rendering)."""
    parts = []
    for name, exprs in JS_PROBES.items():
        for e in exprs:
            parts.append("try{var v=(" + e + ");if(v){r[" + repr(name).replace("'", '"') + "]=String(v).slice(0,40)}}catch(e){}")
    return "() => { const r = {}; " + "".join(parts) + " return r; }"


def _ver(m):
    if not m:
        return None
    d = m.groupdict() if hasattr(m, "groupdict") else {}
    return d.get("v") or None


def detect(html="", headers=None, cookies=(), scripts=(), stylesheets=(), meta=None, js_globals=None):
    """Return a list of detected technologies with version, confidence and evidence."""
    headers = {k.lower(): (" ".join(v) if isinstance(v, list) else str(v)) for k, v in (headers or {}).items()}
    cookies = [c.split("=")[0].split(";")[0].strip() for c in cookies or []]
    meta = {k.lower(): v for k, v in (meta or {}).items()}
    html_head = (html or "")[:600_000]
    found = {}

    def add(name, kind, detail, version=None, strong=True):
        e = found.setdefault(name, {"name": name, "category": BY_NAME[name]["cat"], "version": None, "evidence": [], "score": 0})
        if version and (not e["version"] or len(version) > len(e["version"])):
            e["version"] = version
        if len(e["evidence"]) < 6:
            e["evidence"].append(f"{kind}: {detail}"[:160])
        e["score"] += 3 if strong else 1

    for f in FINGERPRINTS:
        n = f["name"]
        weak = bool(f.get("weak"))
        for hk, rx in f["_headers"].items():
            if hk in headers:
                m = rx.search(headers[hk])
                if m:
                    add(n, "header", f"{hk}: {headers[hk][:80]}", _ver(m))
        for mk, rx in f["_meta"].items():
            if meta.get(mk):
                m = rx.search(meta[mk])
                if m:
                    add(n, "meta generator", meta[mk][:80], _ver(m))
        for rx in f["_cookies"]:
            for c in cookies:
                if rx.search(c):
                    add(n, "cookie", c, strong=not weak)
                    break
        for key, items in (("script", scripts), ("stylesheet", stylesheets)):
            for rx in f["_scripts" if key == "script" else "_css"]:
                for u in items or []:
                    m = rx.search(u)
                    if m:
                        add(n, key, u[:120], _ver(m), strong=not (weak or f.get("weak_scripts")))
                        break
        for rx in f["_html"]:
            m = rx.search(html_head)
            if m:
                add(n, "html", m.group(0)[:80], _ver(m), strong=not weak)
        if js_globals and n in js_globals:
            add(n, "JavaScript", f"{n} {js_globals[n]}", js_globals[n].split(" ")[0] if re.match(r"^\d", js_globals[n]) else None)
        if f["_ids"] and n in found:
            ids = sorted(set(f["_ids"].findall(html_head)))
            if ids:
                found[n]["ids"] = ids[:10]
    # implied technologies (e.g. WooCommerce -> WordPress -> PHP)
    changed = True
    while changed:
        changed = False
        for name in list(found):
            for imp in BY_NAME[name].get("implies") or []:
                if imp not in found and imp in BY_NAME:
                    found[imp] = {"name": imp, "category": BY_NAME[imp]["cat"], "version": None, "evidence": [f"implied by {name}"],
                                  "score": 1 if BY_NAME[name].get("weak_implies") else 2}
                    changed = True
    out = []
    for e in found.values():
        e["confidence"] = "high" if e["score"] >= 3 else "medium" if e["score"] >= 2 else "low"
        out.append(e)
    return sorted(out, key=lambda e: (e["category"], e["name"]))


# ---------------------------------------------------------------- outdated / end-of-life versions
# Facts checked 26 Nov 2026: PHP supported branches 8.2 (security until 31 Dec 2026), 8.3, 8.4, 8.5 (php.net);
# jQuery < 3.5.0: CVE-2020-11022/11023; jQuery UI < 1.13.0: CVE-2021-41182/41183/41184; Bootstrap 3 and 4 are end of life;
# AngularJS (1.x) end of life since 1 Jan 2022; Universal Analytics stopped processing data (standard properties 1 Jul 2023).
# PHP CVE-2026-109618 / CVE-2026-109619 (critical RCE, published 2026-10-21; fixed in 8.2.35, 8.3.36, 8.4.27, 8.5.12) - checked 30 Nov 2026
# against the CVE record (cveawg.mitre.org), NCSC, CISA and Red Hat.
def _vt(v):
    try:
        return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3])
    except ValueError:
        return ()


def outdated(tech):
    """Return a plain-language warning if this detected version is end-of-life or has well-known vulnerabilities."""
    n, v = tech["name"], tech.get("version")
    t = _vt(v)
    if n == "Universal Analytics (retired)":
        return "Universal Analytics has stopped processing data; this tag collects nothing. Remove it and use Google Analytics 4."
    if n == "AngularJS":
        return "AngularJS (1.x) reached end of life on 1 January 2022 and gets no security fixes."
    if not t:
        return None
    if n == "PHP" and t[:2] >= (8, 2):
        fixed = {(8, 2): (8, 2, 35), (8, 3): (8, 3, 36), (8, 4): (8, 4, 27), (8, 5): (8, 5, 12)}.get(t[:2])
        if fixed and len(t) >= 3 and t < fixed:
            return (f"PHP {v} is below the fix for critical remote-code-execution flaws CVE-2026-109618 / CVE-2026-109619 (fixed in 8.2.35, 8.3.36, 8.4.27, 8.5.12; "
                    "published 21 Oct 2026). Likely exposed: confirm with your host, as Linux distributions sometimes backport fixes without changing the version."
                    + (" PHP 8.2's security support also ends on 31 December 2026." if t[:2] == (8, 2) else ""))
    if n == "PHP":
        if t[:2] < (8, 2):
            return f"PHP {v} is end of life (no security fixes). Supported branches: 8.2 (until 31 Dec 2026), 8.3, 8.4, 8.5."
        if t[:2] == (8, 2):
            return f"PHP {v}: security support ends on 31 December 2026. Plan an upgrade to 8.3 or newer."
    if n == "jQuery" and t < (3, 5, 0):
        return f"jQuery {v} has known XSS vulnerabilities (CVE-2020-11022, CVE-2020-11023), fixed in 3.5.0."
    if n == "jQuery UI" and t < (1, 13, 0):
        return f"jQuery UI {v} has known XSS vulnerabilities (CVE-2021-41182/41183/41184), fixed in 1.13.0."
    if n == "Bootstrap" and t and t[0] in (3, 4):
        return f"Bootstrap {v} is end of life (Bootstrap 3 and 4 no longer get fixes)." + (" It also has a known XSS issue (CVE-2019-8331)." if (t[0] == 3 and t < (3, 4, 1)) or (t[0] == 4 and t < (4, 3, 1)) else "")
    if n == "WordPress" and t < (6, 0):
        return f"WordPress {v} is several years old (6.0 was released in May 2022). WordPress recommends always running the latest version."
    return None
