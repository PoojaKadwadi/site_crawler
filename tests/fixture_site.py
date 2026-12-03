"""A local test website with deliberate SEO problems (section 25 scenarios).

state["fixed"] = True switches some pages to a corrected version, to test re-crawl verification.
"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

state = {"fixed": False}

LONG = ("Gardening in small spaces is rewarding when you plan carefully. Choose containers with drainage, "
        "use quality potting mix, and water consistently. Herbs such as basil, mint and parsley thrive on sunny "
        "balconies. Tomatoes need support and regular feeding. Rotate crops each season to keep soil healthy. ") * 6


NEAR = ("Composting at home turns kitchen scraps into rich soil for your containers. Start with a small bin that has a lid "
        "and holes for air. Add a mix of green material like vegetable peelings and coffee grounds with brown material "
        "such as dry leaves, shredded paper and cardboard. Keep the pile as damp as a wrung out sponge and turn it every "
        "week so oxygen reaches the middle. Avoid meat, dairy and oily food because they attract pests and smell. In warm "
        "weather finished compost can be ready in about two months, while cooler seasons take longer. Sift the compost "
        "before mixing it into potting soil, and return any large pieces to the bin. Worm farms are another option for "
        "apartments because they are compact and almost odourless when managed well. Feed the worms small amounts often, "
        "keep them out of direct sun, and collect the liquid to dilute as a gentle plant food for herbs and leafy greens.")


def page(title, body, desc=None, extra_head="", lang=True, viewport=True, h1=None):
    head = f"<title>{title}</title>" if title is not None else ""
    if desc is not None:
        head += f'<meta name="description" content="{desc}">'
    if viewport:
        head += '<meta name="viewport" content="width=device-width, initial-scale=1">'
    nav = '<nav><a href="/">Home</a> <a href="/about">About</a> <a href="/blog/">Blog</a> <a href="/contact">Contact</a></nav>'
    h = f"<h1>{h1}</h1>" if h1 else ""
    lang_attr = ' lang="en"' if lang else ""
    return (f'<!doctype html><html{lang_attr}><head>{head}{extra_head}</head>'
            f"<body>{nav}{h}{body}</body></html>")


def routes():
    fixed = state["fixed"]
    r = {
        "/": page("Green Balcony – Small Space Gardening Tips", f"<p>{LONG}</p>"
                  '<a href="/missing-page">Old link</a> <a href="/old-url">Legacy</a> <a href="/products?id=1&utm_source=x">P</a>'
                  '<a href="/products?id=1">P1</a> <a href="/products?id=2">P2</a> <a href="/private/admin">Admin</a>'
                  '<a href="/slow">Slow</a> <a href="/gone">Gone</a> <a href="/dup-a">A</a> <a href="/dup-b">B</a>'
                  '<a href="/near-a">NA</a> <a href="/near-b">NB</a> <a href="/soft404">S</a> <a href="/schema-bad">SB</a>'
                  '<a href="/loop-a">Loop</a> <a href="/canon-broken">CB</a> <a href="/js-page">JS</a> <a href="/robots-conflict">RC</a> <a href="/snippet-limited">SL</a> <a href="/expired-offer">EO</a>'
                  '<a href="/kn/">KN</a> <a href="/en-page">EN</a> <a href="/stuffed">ST</a> <a href="/shop-item">SI</a> <a href="/guide-test">GT</a> <a href="/cakes/deep-item">DI</a> <a href="/cart">Cart</a>'
                  '<a href="/maintenance">M</a> <a href="/app">App</a> <a href="/promo-a">PA</a> <a href="/promo-b">PB</a>'
                  '<a href="/list?page=2">L2</a> <a href="/old-product">Old product</a> <a href="/blog/page/2">More posts</a>'
                  '<img src="/img/hero.jpg"><img src="/img/logo.png" alt="Green Balcony logo">'
                  '<a href="http://127.0.0.1:1/unreachable">dead ext</a>',
                  desc="Practical small space gardening tips for balconies, patios and windowsills from Green Balcony.",
                  h1="Small space gardening",
                  extra_head='<link rel="canonical" href="/"><script type="application/ld+json">'
                             '{"@context":"https://schema.org","@type":"Organization","name":"Green Balcony","url":"https://greenbalcony.example"}</script>'),
        "/about": (page("About Green Balcony | Our gardening story", f"<p>{LONG}</p><h2>Our team</h2>",
                        desc="Who we are and why we started helping people grow food on balconies and patios.", h1="About us")
                   if fixed else page(None, "<p>About us page with little text.</p><h1>About</h1><h1>Team</h1><h4>Skipped</h4>")),
        "/contact": page("Contact", "<p>Email us.</p><form><input type='text' name='n'></form>", h1="Contact"),
        "/blog/": page("Blog", '<a href="/blog/growing-tomatoes">Tomatoes</a> <a href="/blog/growing-basil">Basil</a>'
                               '<a href="/blog/page/2" rel="next">Next</a>', desc="Gardening articles and guides for small spaces.", h1="Blog",
                       extra_head='<link rel="next" href="/blog/page/2">'),
        "/blog/page/2": page("Blog – page 2", '<a href="/blog/old-post">Old post</a>', h1="Blog page 2"),
        "/blog/growing-tomatoes": page("How to grow tomatoes on a balcony", f"<p>{LONG}</p><h2>Containers</h2><h3>Size</h3>",
                                       desc="A step-by-step guide to growing tomatoes in containers on a sunny balcony.",
                                       h1="How to grow tomatoes on a balcony",
                                       extra_head='<meta property="article:published_time" content="2021-03-01">'
                                                  '<meta name="author" content="Asha Rao">'
                                                  '<script type="application/ld+json">{"@context":"https://schema.org","@type":"BlogPosting",'
                                                  '"headline":"How to grow tomatoes on a balcony","datePublished":"2021-03-01","author":{"@type":"Person","name":"Asha Rao"}}</script>'),
        "/blog/growing-basil": page("How to grow tomatoes on a balcony", "<p>Short basil note.</p>", h1="Growing basil"),
        "/blog/old-post": page("Old post", "<p>Short.</p>", h1="Old post", extra_head='<meta name="author" content="admin">'),
        "/products?id=1": page("Product one", f"<p>{LONG}</p>", h1="Product one", desc="Product one description for the shop page here."),
        "/products?id=2": page("Product two", "<p>Different product text here about seeds and soil and pots.</p>", h1="Product two"),
        "/dup-a": page("Duplicate A", f"<p>{LONG}</p>", h1="Dup"),
        "/dup-b": page("Duplicate B", f"<p>{LONG}</p>", h1="Dup"),
        "/near-a": page("Composting guide for small spaces", f"<p>{NEAR}</p>", h1="Composting"),
        "/near-b": page("Home composting basics for balconies", f"<p>{NEAR.replace('two months', 'eight weeks')} Ask us about bins.</p>", h1="Composting basics"),
        "/soft404": page("Page not found", "<p>Sorry.</p>", h1="404 - Page not found"),
        "/schema-bad": page("Schema test page with invalid data", "<p>Schema test.</p>", h1="Schema",
                            extra_head='<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product",'
                                       '"offers":{"@type":"Offer","price":"$10","priceCurrency":"rupees"}}</script>'
                                       '<script type="application/ld+json">{bad json</script>'),
        "/canon-broken": page("Canonical to broken page", "<p>x</p>", h1="Canon", extra_head='<link rel="canonical" href="/missing-page">'),
        "/js-page": page("JS page", '<div id="app"></div><script>document.getElementById("app").innerHTML="<p>Rendered</p>"</script>', h1="JS"),
        "/orphan": page("Orphan page only in sitemap", "<p>Nobody links here.</p>", h1="Orphan"),
        "/noindexed": page("Noindexed page", "<p>x</p>", h1="Noindex", extra_head='<meta name="robots" content="noindex">'),
        "/private/admin": page("Admin", "<p>secret</p>"),
        "/guide-test": page("Discovery guide test page for link checks", f"<p>{NEAR}</p>"
                            '<span onclick="goTo(\'/cakes/hidden/\')">Hidden cakes</span> <a href="#">Cookies</a>'
                            '<a href="/blog/">click here</a> <a href="#/cakes/eggless">Eggless</a> <a href="blog/growing-basil">basil</a>'
                            '<a href="/Blog/">Blog</a> <button onclick="loadMore()">Load More</button>'
                            '<img data-src="/img/lazy.jpg" class="lazy" alt="lazy cake">'
                            '<script src="/assets/app.js"></script>', h1="Guide test",
                            extra_head='<link rel="canonical" href="/guide-test?utm_source=whatsapp">'),
        "/robots-conflict": page("Robots conflict test page for directives", f"<p>{NEAR}</p>", h1="Conflict",
                                 extra_head='<meta name="robots" content="index, follow"><meta name="googlebot" content="noindex">'),
        "/snippet-limited": page("Snippet limited page for directive test", f"<p>{NEAR}</p>", h1="Snippet",
                                 extra_head='<meta name="robots" content="nosnippet, max-image-preview:none">'),
        "/expired-offer": page("Expired Diwali offer page for the test", f"<p>{NEAR}</p>", h1="Offer",
                               extra_head='<meta name="robots" content="unavailable_after: 2020-01-01">'),
        "/kn/": page("Kannada version of the cakes page here", f"<p>{NEAR}</p>", h1="Kannada",
                     extra_head='<link rel="canonical" href="/en-page"><link rel="alternate" hreflang="kn" href="/kn/"><link rel="alternate" hreflang="en" href="/en-page">'),
        "/en-page": page("English version of the cakes page here", f"<p>{LONG}</p>", h1="English",
                         extra_head='<link rel="alternate" hreflang="en-UK" href="/en-page">'),
        "/stuffed": page("Cake cake cake shop near me", "<p>" + "chocolate cake " * 70 + " ".join(f"word{i}" for i in range(40)) + "</p>",
                         h1="Best 100% guaranteed cakes"),
        "/shop-item": page("Eggless truffle cake one kilogram product", f"<p>{NEAR} Now only ₹599 for one kilogram.</p>"
                           '<img src="/img/missing.jpg" alt="missing"><img src="/img/big.jpg" alt="big">', h1="Truffle cake",
                           extra_head='<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Truffle cake",'
                                      '"offers":{"@type":"Offer","price":"499","priceCurrency":"INR"}}</script>'
                                      '<script type="application/ld+json">{"@context":"https://schema.org","@type":"LocalBusiness","name":"Green Balcony",'
                                      '"address":"Bengaluru","telephone":"+91 80 1234 5678","aggregateRating":{"@type":"AggregateRating","ratingValue":"4.9","reviewCount":"120"}}</script>'),
        "/cakes/deep-item": page("Deep cake item without breadcrumbs page", f"<p>{NEAR}</p>", h1="Deep item",
                                 extra_head='<img src="/img/hero.jpg" loading="lazy" alt="hero">'),
        "/cart": page("Your shopping cart at Green Balcony", "<p>Cart is empty.</p>", h1="Cart"),
        "/maintenance": page("Back soon - Green Balcony", "<p>We are updating the site.</p>", h1="Back soon"),
        "/app": '<!doctype html><html lang="en"><head><title>Balcony planner app shell page</title></head><body><div id="root"></div></body></html>',
        "/promo-a": page("Promo A page for canonical test", f"<p>{LONG}</p>", h1="Promo A", extra_head='<link rel="canonical" href="/">'),
        "/promo-b": page("Promo B page for canonical test", f"<p>{NEAR}</p>", h1="Promo B", extra_head='<link rel="canonical" href="/">'),
        "/list?page=2": page("List page two of the products", "<p>Items 13 to 24 of the list.</p>", h1="List page 2", extra_head='<link rel="canonical" href="/list">'),
    }
    return r


REDIRECTS = {"/old-product": ("/", 301), "/old-url": ("/older-url", 301), "/older-url": ("/about", 302), "/loop-a": ("/loop-b", 301), "/loop-b": ("/loop-a", 301)}
ROBOTS = "User-agent: *\nDisallow: /private/\nDisallow: /assets/\n\nUser-agent: GPTBot\nDisallow: /\n\nSitemap: {base}/sitemap.xml\n"
SITEMAP = ('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           "<url><loc>{base}/</loc><changefreq>daily</changefreq><priority>1.0</priority></url><url><loc>{base}/orphan</loc></url><url><loc>{base}/noindexed</loc></url>"
           "<url><loc>{base}/old-url</loc></url><url><loc>{base}/gone</loc></url><url><loc>{base}/private/admin</loc></url>"
           "</urlset>")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        base = f"http://{self.headers.get('Host')}"
        path = self.path
        if path == "/robots.txt":
            return self._send(200, ROBOTS.format(base=base), "text/plain")
        if path == "/sitemap.xml":
            return self._send(200, SITEMAP.format(base=base), "application/xml")
        if path in REDIRECTS:
            loc, code = REDIRECTS[path]
            self.send_response(code)
            self.send_header("Location", loc)
            self.end_headers()
            return
        if path == "/gone":
            return self._send(410, "gone", "text/plain")
        if path == "/slow":
            time.sleep(1.7)
            return self._send(200, page("Slow page loads slowly here", "<p>slow</p>", h1="Slow"), "text/html")
        if path.startswith("/img/"):
            if path == "/img/missing.jpg":
                return self._send(404, "nope", "text/plain")
            if path == "/img/big.jpg":
                return self._send(200, "x" * (300 * 1024), "image/jpeg")
            return self._send(200, "img", "image/jpeg")
        r = routes()
        clean = path.replace("&utm_source=x", "")
        if clean in r:
            return self._send(200, r[clean], "text/html; charset=utf-8")
        return self._send(404, page("Not found", "<p>404</p>"), "text/html")

    def do_HEAD(self):
        self.do_GET()

    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)


def start(port=0):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
