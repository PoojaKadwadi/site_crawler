# SEO Stage 3: Rendering
·

## Overview: Stage 3, Rendering

### First, the big picture
In Stage 2, the delivery boy (Googlebot) knocked on SweetCrumb Bakery's door and
collected the page. But what he carries back isn't the finished page. It's more like a flat-
pack furniture box: the parts and the instruction sheet.
Rendering is Google opening that box and building the furniture, so it can see the page
the way a customer sees it.
What Google downloaded (Stage 2) What rendering does (Stage 3)
HTML: the parts list and words Puts everything in place
CSS: the paint and layout instructions Applies colours, sizes and positions
JavaScript: the "do this after opening" Runs them, so hidden or loaded content
instructions appears
👉
Simple line to remember: Crawling fetches the page. Rendering builds the page.

### Why this stage matters so much
A visitor's browser builds the page in about one second. Google has to do the same work
for billions of pages, so it does it in two steps:
Step 1: the quick read. Google reads the raw HTML right away. Anything already written
there (text, links, title) is seen immediately.
Step 2: the full build. The page waits in a queue. Later, Google opens it in a Chrome-like
browser, runs the JavaScript, and looks again. Usually this happens soon, but it isn't
instant or guaranteed.
🍰
SweetCrumb example:
✅
₹850"
"Chocolate Truffle Cake, is written directly in the HTML. Google sees it in
Step 1. Safe.
⚠
The customer reviews are pulled in by JavaScript after the page opens. Google
sees them only in Step 2, later, if the script works.
❌
More cakes appear only after someone clicks "Show more." Google never clicks, so
those cakes may never be seen on this page.
👉
The rule: the more important the content, the earlier it should exist. Put it in the raw
HTML, not behind a script.

### Extra: The two steps as a picture
The further right a piece of content first appears, the later Google sees it; anything that
needs a click never reaches Google at all.

### What Google's "builder" will and won't do
Google WILL Google WON'T
Run JavaScript (modern Chrome) Click buttons or tabs that load new
content
Apply CSS Scroll endlessly to trigger "infinite scroll"
Load images and fonts it's allowed to fetch Log in, fill forms, or pick a city or pincode
Read content that appears without any action Accept cookie pop-ups or close banners
Google WILL Google WON'T
Use a very tall screen, so content lower down Wait a long time for slow scripts
usually loads
🍰
SweetCrumb example: The page asks "Select your city to see prices." Customers
choose Bengaluru and the prices appear. Google never chooses, so Google sees a cake
page with no prices.

### Two pictures of the same page
Every page has two versions, and SEO lives in the gap between them:
Raw HTML: what the server sends. You see it with right-click → View Page Source.
Rendered HTML: what the page becomes after JavaScript runs. You see it with right-
click → Inspect, or in Search Console → URL Inspection → View crawled page.
✅
Healthy page: the name, price, description and links are in both versions.
❌
Risky page: View Source is nearly empty (just <div id="root"></div> ) and
everything appears only after JavaScript runs.
👉
Quick test anyone can do: turn off JavaScript in your browser and reload the page.
Anything that disappears depends on rendering.

### A common trap carried over from Stage 2
If robots.txt blocks the CSS or JS folders (for example Disallow: /wp-content/ ), Google
downloads the box without the instruction sheet. It can't build the page properly, so the
page may look broken or empty, and may even fail the mobile-friendly check.
✅
Let Google fetch your CSS and JS files.

### Stage 3 at a glance: the checklist
The main content is in the raw HTML (View Source shows it)
Links are real <a href> tags, present without clicking
Prices, names and descriptions don't need a click, city choice or login to appear
CSS and JS files aren't blocked in robots.txt
The title, meta description and canonical aren't changed by JavaScript afterwards
The page still makes sense with JavaScript switched off
URL Inspection → "View crawled page" shows the full content

### How we'll go deeper (same style as before)
1. Raw vs rendered HTML, in detail with SweetCrumb code side by side
2. The 4 ways websites are built: client-side (React apps), server-side, static, and
hybrid. Which one is SEO-safe, and why
3. What breaks rendering: clicks, tabs, infinite scroll, pop-ups, lazy loading, slow scripts
4. JavaScript and SEO tags: titles, canonicals and noindex added by JavaScript
5. Coding level: right and wrong code for each case, plus WordPress, React and Next.js
fixes
6. Testing tools: URL Inspection, Rich Results Test, and the "JavaScript off" check
7. Extras: glossary, common mistakes, and a monthly routine

## Part 1: Raw HTML vs rendered HTML

### The simple idea
Think of SweetCrumb's cake page in two forms:
Raw HTML is the recipe card: what the server sends first, before anything runs.
Rendered HTML is the finished cake: what the page becomes after the browser runs
the JavaScript.
Google reads the recipe card straight away. It sees the finished cake only later, after
rendering. So the question for every important piece of content is:
👉
Is it on the recipe card, or does it only appear in the finished cake?

### Example A: the healthy page
What the server sends (raw HTML), as you'd see it in View Source:
<html>
<head>
<title>Chocolate Truffle Cake – SweetCrumb Bakery, Malleshwaram</title>
<meta name="description" content="Rich Belgian chocolate truffle cake, 1
kg, ₹ 850. Same-day delivery in Bengaluru.">
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
</head>
<body>
<h1>Chocolate Truffle Cake</h1>
<p class="price"> ₹ 850 (1 kg)</p>
<p>Made with Belgian dark chocolate and fresh cream.</p>
<img src="/images/chocolate-truffle-cake.jpg" alt="Chocolate truffle cake
with ganache topping">
<a href="/cakes/">Back to all cakes</a>
<div id="reviews"></div> <!-- empty: filled by JavaScript -->
<script src="/js/reviews.js"></script>
</body>
</html>
What the page becomes (rendered HTML), as you'd see it in Inspect:
...everything above, exactly the same...
<div id="reviews">
<p>⭐⭐⭐⭐⭐
"Best cake in Malleshwaram!" – Priya</p>
<p>⭐⭐⭐⭐
"Fresh and soft." – Ravi</p>
</div>
What Google sees:
Content In raw In rendered Result
HTML? HTML?
✅ ✅
Title, description, Seen immediately
canonical
✅ ✅
Cake name, price, text Seen immediately
✅ ✅
Image and alt text Seen immediately
✅ ✅
Link to /cakes/ Seen immediately
Content In raw In rendered Result
HTML? HTML?
❌ ✅
Reviews Seen later, after
rendering
👉
This is a good setup. Everything important is on the recipe card. Only the "nice extra"
(reviews) depends on JavaScript.

### Example B: the risky page
Many modern sites built with React, Angular or Vue (and some page builders) send this:
Raw HTML (View Source):
<html>
<head>
<title>SweetCrumb</title>
</head>
<body>
<div id="root"></div>
<script src="/static/app.js"></script>
</body>
</html>
That's all. No cake name, no price, no links. An empty plate.
Rendered HTML (Inspect): the full page appears, with the cake, price, images, links and a
proper title, but only after app.js runs.
What happens with Google:
Step 1 (the quick read): Google sees a page called "SweetCrumb" with no content and
no links. It finds nothing to follow.
Step 2 (the full build): if rendering works, Google finally sees the cake. But this
happens later, and it fails if:
app.js is blocked in robots.txt
the script errors out
the script is too slow
the content needs a click or a city choice
🍰
Real effect for SweetCrumb: new cakes take longer to show up in Google, some may
never be indexed, and every page starts with the same weak title ("SweetCrumb") until
rendering fixes it.
👉
Rule: if View Source looks like an empty plate, your SEO depends entirely on rendering
going right. That's a risk worth fixing (Part 2 shows how).

### Example C: the sneaky middle case
The content is in the raw HTML, but JavaScript changes it afterwards.
<!-- Raw HTML -->
<title>Cakes</title>
<link rel="canonical" href="https://sweetcrumb.in/cakes/">
<meta name="robots" content="noindex">
// JavaScript then changes it to:
document.title = "Chocolate Truffle Cake – SweetCrumb";
// changes the canonical to /cakes/chocolate-truffle-cake
// removes the noindex
Now Google gets two different messages from one page. That causes problems:
What changes What can go wrong
Title Google may show the wrong title in search results
Canonical Google gets mixed signals about which address is
the "real" page
❌
noindex in raw HTML Most dangerous. If Google sees noindex on the
recipe card, it may skip rendering entirely. Your
JavaScript never gets the chance to remove it, so
the page stays out of Google.
👉
Rule: title, description, canonical and robots tags should be correct in the raw HTML
and not changed by JavaScript.

### The 10 things to compare: raw vs rendered
When you audit a page (yours or a client's), check that each of these is present and the
same in both versions:
 # Item Why it matters
1 <title> What shows in search results
2 Meta description The snippet under the title
3 Canonical Which address is the "real" page
4 Meta robots (index/noindex) Whether the page may appear at all
5 The page's main topic
<h1>
6 Main text (name, price, description) What the page is about
7 Internal links <a href> How Google finds other pages (Stage 1)
8 Images with alt Image search and context
9 Structured data (schema) Stars, price and other rich results
10 hreflang (if multi-language) Kannada vs English versions
✅
Same in both = safe.
⚠
Only in rendered = works, but slower and riskier.
❌
Different between the two = confusing. Fix it.

### How to check it yourself (step by step)
Check 1: View Source (the recipe card)
1. Open the page in Chrome.
2. Press Ctrl + U (or right-click → View Page Source).
3. Press Ctrl + F and search for the cake name, the price and a link.
✅ ⚠
4. Found = it's in the raw HTML . Not found = it depends on JavaScript .
Check 2: Inspect (the finished cake)
1. Right-click the page → Inspect → the Elements tab.
2. Search (Ctrl + F) for the same things.
👉
3. Reload the page first and don't click anything. Inspect also shows changes caused
by your clicks, and Google doesn't click.
Check 3: Switch JavaScript off (the quickest test)
1. Open Inspect, then press Ctrl + Shift + P.
2. Type "Disable JavaScript" and press Enter.
3. Reload the page. Whatever disappears depends on rendering.
4. Turn it back on the same way ("Enable JavaScript").
Check 4: Ask Google directly (the most reliable)
1. Search Console → URL Inspection → paste the page URL.
2. Click Test Live URL → View Tested Page.
3. The HTML tab shows Google's rendered HTML, and the Screenshot shows what
Google "saw."
4. More info lists any resources Google couldn't load (blocked JS or CSS files).
👉
No Search Console access? (For example, on a client site you haven't been given
access to yet.) Google's Rich Results Test shows the rendered HTML for any public URL.

### Practical exercise: SweetCrumb's cake page
Do these four checks on a real page and fill in this table:
Item View Source Inspect JavaScript Verdict
off
✅
Title "Chocolate Truffle Cake – Same Same
SweetCrumb"
✅
Price ₹850 Found Found Visible
⚠
Reviews Not found Found Gone OK (an
extra)
❌
"More cakes" Not found Found only Gone Fix
links after clicking
✅
Canonical /cakes/chocolate-truffle- Same Same
cake
❌
The row is the one to fix first: those links help Google discover other cakes (Stage 1),
and right now they only exist after a click.

### Part 1 checklist
View Source shows the title, h1, main text, price and links
Title, description, canonical and robots tags are the same before and after JavaScript
runs
There's no noindex in the raw HTML on pages you want in Google
With JavaScript off, the page still makes sense
URL Inspection's screenshot shows the full page, not a blank or half-built one
Only "nice extras" (reviews, chat widgets, animations) depend on JavaScript

## Part 2: The 4 ways websites are built

### The simple idea
Every website has to "build" the page somewhere. The only question is where, and when.
🍰
Think of four ways SweetCrumb could hand a cake to a customer:
Way Bakery version Website version
1. Client-side The customer gets a box of The browser gets an empty
rendering (CSR) ingredients and a recipe, and page plus JavaScript and builds
bakes the cake at home everything itself
2. Server-side The bakery bakes a fresh cake The server builds the full page
rendering (SSR) the moment you order each time someone asks for it
3. Static site The cakes were baked this Pages are built ahead of time
generation (SSG) morning and are waiting on the and handed out ready-made
shelf
4. Hybrid A shelf cake, with candles and a A ready-made page, with
name added at the counter JavaScript adding interactive
extras afterwards
👉
The SEO question from Part 1: in which of these is the content on the recipe card (raw
HTML)? Answer: in 2, 3 and 4. Not in 1.

### Way 1: Client-side rendering (CSR) risky for SEO
How it works: The server sends an almost empty page. The visitor's browser downloads
the JavaScript, asks for the data, and builds the page.
What View Source shows:
<body>
<div id="root"></div>
<script src="/static/js/main.8f3a2c.js"></script>
</body>
What JavaScript does afterwards:
// main.js (React example, simplified)
fetch("/api/cakes/chocolate-truffle-cake") // ask for the data
.then(res => res.json())
.then(cake => {
root.innerHTML = `
<h1>${cake.name}</h1>
<p> ₹ ${cake.price}</p>`; // build the page
});
Who uses it: plain React apps (Create React App, plain Vite + React), Angular and Vue
without a server setup, many "single-page apps."
For Google:
❌
Step 1 (the quick read) sees nothing: no text, no links
⚠
Everything depends on Step 2 (rendering) working
❌
Every page often starts with the same title until JavaScript changes it
❌
It's slower for visitors on a mobile phone, which hurts Core Web Vitals (Stage 5)
Two extra CSR traps:
Trap 1: hash URLs.
❌
https://sweetcrumb.in/#/cakes/chocolate-truffle
✅
https://sweetcrumb.in/cakes/chocolate-truffle
Google ignores everything after # . So to Google, every "page" on a hash-URL site is the
same one page: the homepage. (This links back to Stage 1: one page, one clean address.)
Trap 2: fake "Page not found."
A visitor opens /cakes/blueberry-cake , which doesn't exist. The JavaScript shows
"Sorry, cake not found," but the server already said 200 OK (Stage 2). That's a soft 404:
Google thinks it's a real page with almost nothing on it.
✅
// Fix inside a CSR app: tell Google not to index the missing page
if (!cake) {
const meta = document.createElement("meta");
meta.name = "robots";
meta.content = "noindex";
document.head.appendChild(meta);
}
👉
When CSR is fine: pages Google shouldn't index anyway, such as the cart, checkout,
"My Orders" and admin dashboards.

### Way 2: Server-side rendering (SSR) SEO-safe
How it works: For every visit, the server fetches the data, builds the full HTML and sends
the finished page.
What View Source shows: everything.
<head>
<title>Chocolate Truffle Cake – SweetCrumb Bakery</title>
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
</head>
<body>
<h1>Chocolate Truffle Cake</h1>
<p> ₹ 850 (1 kg)</p>
<a href="/cakes/">Back to all cakes</a>
</body>
How it's built on the server (three common ways):
<!-- PHP / WordPress: the classic way -->
<h1><?php echo $cake['name']; ?></h1>
<p>₹<?php echo $cake['price']; ?></p>
// Next.js (App Router): this runs on the server by default
export default async function CakePage({ params }) {
const cake = await getCake(params.slug); // fetched on the server
✅
if (!cake) notFound(); // sends a real 404
return (
<>
<h1>{cake.name}</h1>
<p> ₹ {cake.price}</p>
</>
);
}
// Node.js + Express
app.get("/cakes/:slug", async (req, res) => {
const cake = await db.getCake(req.params.slug);
✅
if (!cake) return res.status(404).render("404"); // real 404
res.render("cake", { cake }); // full HTML
});
Who uses it: WordPress, WooCommerce, Shopify, Wix, Squarespace (all server-rendered
by nature), Next.js, Nuxt (Vue), Angular SSR, SvelteKit and Remix.
For Google:
✅
Everything is seen in Step 1
✅
Correct status codes (404 really means 404)
✅
Fresh data on every visit (prices and stock are always current)
⚠
The server works harder on every visit, so slow servers mean slow TTFB (Stage 2,
Part 4). Caching fixes this.

### Way 3: Static site generation (SSG) best for speed and SEO
How it works: All pages are built once, ahead of time (when you publish), saved as ready
HTML files and served instantly, often from a CDN.
What View Source shows: everything, exactly like SSR.
// Next.js: build every cake page in advance
export async function generateStaticParams() {
const cakes = await getAllCakes();
return cakes.map(c => ({ slug: c.slug })); // one page per cake
}
Who uses it: Next.js (static export), Astro, Hugo, Gatsby, Eleventy, Jekyll, and WordPress
with a full-page cache (which acts very similar).
For Google:
✅
Everything is seen in Step 1
✅
The fastest possible TTFB, so Google happily crawls more
✅
Very cheap hosting
⚠
When data changes, pages must be rebuilt. A price change from ₹ 850 to ₹ 900
doesn't appear until the next rebuild.
The fix for that: incremental static regeneration (ISR), a "restock the shelf" timer:
// Next.js: rebuild this page at most once every hour
export const revalidate = 3600;
🍰
It's like the morning cakes being replaced with fresh ones every hour, without closing
the shop.

### Way 4: Hybrid (pre-built page plus JavaScript extras) the modern default
How it works: The server (SSR) or build step (SSG) sends the full page. Then JavaScript
"wakes it up" to add the interactive parts. This waking-up is called hydration.
<!-- Raw HTML: the full content is already here -->
<h1>Chocolate Truffle Cake</h1>
<p> ₹ 850</p>
<button>Add to cart</button> <!-- visible, but not clickable yet -->
<script src="/app.js"></script> <!-- hydration: makes the button work -->
✅
For Google: the content is in the raw HTML, and JavaScript only adds behaviour. That's
the ideal split.
⚠
The hybrid trap: a site can use Next.js (SSR) and still load key content in the browser.
Developers sometimes write:
⚠
"use client"; // runs in the browser
useEffect(() => {
❌
fetch("/api/cakes").then(...) // cake list loaded in the browser
}, []);
Now the cake list is missing from View Source, even though the site uses an "SEO-
friendly" framework.
👉
Rule: the framework's name doesn't matter. View Source decides.

### Side by side
CSR SSR SSG Hybrid
❌ ✅ ✅ ✅
Content in No Yes Yes Yes (if
View Source done right)
❌ ✅ ✅ ✅
Google sees
it in Step 1
Speed for Slow first load Good with caching ⚡ Fastest Good
visitors
Server load Low High Very low Medium
✅ ✅ ⚠ ✅
Fresh data Needs a
rebuild/ISR
❌ ✅ ✅ ✅
Real 404 Hard Easy Easy Easy
status codes
Best for Cart, dashboard, Product pages, Blog, About, Most
login areas frequently changing landing pages modern
stock sites

### Which way for which SweetCrumb page?
Page Best way Why
Home, About, Contact SSG Rarely changes, should be fastest
Blog posts SSG Written once, read many times
Cake category pages SSG + ISR (hourly) or New cakes appear sometimes
SSR
Single cake pages SSR or SSG + ISR Prices and stock change
Page Best way Why
Search results ( /search? SSR, plus noindex Useful for visitors, shouldn't be
q= ) indexed
Cart, checkout, My Orders CSR is fine Private, not for Google

### How to tell which way a site uses (in 2 minutes)
1. View Source (Ctrl + U). Is the content there?
Empty <div id="root"> or <app-root> → CSR
✅
Full content → SSR, SSG or Hybrid
2. Look for signs in View Source:
You see It's probably
WordPress (server-rendered)
/wp-content/
cdn.shopify.com Shopify (server-rendered)
__NEXT_DATA__ or /_next/ Next.js
alone A React app (CSR)
<div id="root"></div>
ng-version= Angular
data-v- or __NUXT__ Vue / Nuxt
3. Install the free Wappalyzer extension. It names the framework in one click.

### What to recommend to SkyUp clients
Client's site Recommendation
✅
WordPress / WooCommerce Already server-rendered. Add page caching.
Check that page-builder sliders, tabs and review
widgets don't hide important text.
✅
Shopify / Wix Server-rendered. Watch apps that inject
content with JavaScript (reviews, "related
products").
Client's site Recommendation
❌
Plain React / Vue / Angular app Move public pages to SSR or SSG (Next.js, Nuxt,
Angular SSR). Keep CSR only for logged-in areas.
✅
Next.js / Nuxt Good base. Check that key content isn't
fetched with / "use client."
useEffect
⚠
Can't rebuild right now A short-term prerendering service can serve
built HTML to bots. Google calls this a workaround,
not a long-term fix, so plan the move to SSR/SSG.

### Part 2 checklist
I know which of the 4 ways my site uses (View Source + Wappalyzer)
Public pages (home, categories, products, blog) are SSR, SSG or Hybrid
CSR is only used for private pages (cart, account, dashboard)
There are no #/ hash URLs for real pages
Missing pages return a real 404, not "200 + Not found" text
Key content isn't fetched in the browser even on Next.js / Nuxt sites
Static pages have a rebuild plan (ISR or rebuild-on-publish) so prices stay current

## Part 3: What breaks rendering

### The big idea: Google is a fussy food inspector
Picture an inspector visiting SweetCrumb Bakery with a camera. He photographs the
shop exactly as he finds it. He never opens a drawer, never asks for a sample, never gives
his pincode, never signs up for the loyalty card, and he won't wait forever for the oven.
Googlebot behaves the same way. Remember its 6 habits, because every problem in this
part comes from one of them:
 # Googlebot habit What it means
🚫
1 Doesn't click or tap Buttons, tabs and "Read more" are never
pressed
🚫
2 Doesn't scroll It opens the page on a very tall screen instead
 # Googlebot habit What it means
🚫
3 Doesn't type No pincode, no city choice, no login
🚫
4 Says "No" to every permission Location, notifications and camera are all
refused
🧠
5 Forgets everything after each No cookies or saved choices carry over
visit
⏱
6 Won't wait forever Slow or broken scripts get cut off
👉
Golden rule for this whole part: if content appears only after the visitor does
something, assume Google never sees it.

### Extra: Googlebot's habits and what each one breaks
Read each row left to right: the habit on the left is why the content on the right goes
missing for Google.

### Content behind clicks, tabs and accordions
On SweetCrumb's cake page, the "Ingredients", "Reviews" and "Delivery Info" sections sit
in tabs.
There are two very different ways to build tabs:
Type How it works Google sees it?
✅
A. Hidden with CSS The text is already in the HTML and is just visually Yes
folded away
❌
B. Fetched on click The text is downloaded only when someone clicks No
What visitors see vs what Google sees (Type B):
Visitor Google
Before clicking "Reviews (48)" tab "Reviews (48)" tab
After clicking 48 lovely reviews (never clicks, so it never sees them)
❌
Wrong: reviews load only on click
<button onclick="loadReviews()">Reviews (48)</button>
<div id="reviews"></div>
<script>
function loadReviews() {
fetch('/api/reviews?cake=chocolate-truffle')
.then(r => r.json())
.then(data => { document.getElementById('reviews').innerHTML =
render(data); });
}
</script>
✅
Right: the text is already in the HTML, just folded
<details>
<summary>Ingredients</summary>
<p>Belgian dark chocolate, fresh cream, eggless sponge, cocoa dusting.</p>
</details>
<details>
<summary>Reviews (48)</summary>
<p>"Best truffle cake in Malleshwaram!" – Priya, 5 ★ </p>
<!-- more reviews here -->
</details>
The tag is a built-in accordion, so no JavaScript is needed at all.
<details>
The fix:
✅
Put tab and accordion text in the page HTML, and use the click only to show it.
⚠
With mobile-first indexing, Google treats folded content as normal content. It
doesn't devalue it just for being collapsed.
❌
Don't hide keyword-stuffed text that visitors can never open. That is a trick, and
Google treats it as spam.
👉
Test: Right-click → View Source and search for a review sentence. If you can't find it, it
is Type B.

### "Load more" buttons and infinite scroll
SweetCrumb has 60 cakes. The menu page shows 12 at a time.
Visitor Google
"Load more" Clicks it and sees 24, 36, Never clicks, so it sees only 12 cakes
button 48…
Infinite scroll Scrolls and keeps seeing Never scrolls, so it sees only the first
more batch
As a result, 48 cakes may never get discovered or indexed from this page.
❌
Wrong: a button with no real link
<div id="cake-list"><!-- first 12 cakes --></div>
<button onclick="loadMore()">Load more cakes</button>
✅
Right: a real link that JavaScript can upgrade
<div id="cake-list"><!-- first 12 cakes --></div>
<!-- Google can follow this; JS can intercept it for visitors -->
<a href="/cakes?page=2" id="load-more">Load more cakes</a>
document.getElementById('load-more').addEventListener('click', async (e) => {
e.preventDefault(); // visitors: load in place
const next = e.target.getAttribute('href');
appendCakes(await fetchPage(next));
history.pushState({}, '', next); // URL changes to ?page=2
e.target.href = nextPageUrl(next); // point to page 3
});
Each page must also work on its own when opened directly:
URL Shows Canonical
Cakes 1–12 Itself
/cakes
✅ ❌)
/cakes?page=2 Cakes 13–24 Itself (not page 1
/cakes?page=3 Cakes 25–36 Itself
The fix:
✅
Every "batch" gets its own real URL with an <a href> link to it.
✅
Each paginated page points its canonical to itself.
⚠
Google no longer uses rel="next" / rel="prev" . Plain links do the job.
✅
Also link each cake from category pages and the sitemap, as a backup route.
👉
Test: Open directly in a new tab. If you see cakes 25–
sweetcrumb.in/cakes?page=3
✅ ❌
36, . If you see page 1 again, .

### Pop-ups, cookie banners and interstitials
An interstitial is a pop-up that covers the page, like a shop assistant standing in the
doorway with a pamphlet.
This causes two separate problems:
Problem What happens
A. Indexing If the cake content is only added after someone
closes the pop-up, Google sees an empty page
B. Ranking Big pop-ups that cover content on mobile hurt the
page-experience side of ranking
What visitors see vs what Google sees:
Pop-up type Visitor Google
"Get 10% off! Enter email" Annoyed, closes it Content is fine if it's in the HTML,
(full screen) but the page gets an experience
penalty risk
❌
Content loads only after Clicks accept, sees Never clicks, so it sees no cakes
"Accept cookies" cakes
❌
Redirect to /welcome-offer Sees the offer page Indexes the offer page instead of
first the cake page
❌
Wrong: content waits for consent
document.getElementById('accept-cookies').onclick = () => {
loadMenu(); // cakes only appear after clicking Accept
};
✅
Right: content is always there and the banner just sits on top
<main>
<h1>Chocolate Truffle Cake – 1 kg</h1>
<p>₹850 · Eggless option available · Same-day delivery in Malleshwaram</p>
</main>
<!-- Small banner at the bottom, not covering the content -->
<div class="cookie-bar">
We use cookies. <button>OK</button>
</div>
Pop-up Verdict
✅
Small cookie bar at the bottom Fine
✅
Legally required ones (cookie consent, age Allowed, as long as the content stays in
check) the HTML
✅
Small "Download our app" banner at the top Fine
❌
Full-screen offer popping up the moment the Avoid
page opens on mobile
⚠
Pop-up that appears on exit, or after a delay Safer, but keep it small
The fix: Keep content in the HTML regardless of the pop-up. Make pop-ups small, and
only block content with consent banners where the law requires it, and even then not by
withholding the content itself.

### Lazy-loaded images and content
Lazy loading means "don't bake it until someone orders it": images load only when they're
about to scroll into view. It's great for speed, but done the old way, Google never "scrolls",
so it never triggers.
Visitor Google
Old scroll-based Scrolls, images appear Never scrolls, sees blank boxes
lazy load
✅
Modern lazy load Images appear as they Sees images (its tall screen makes
come near them "near")
Hero image set to Main photo appears late Sees it, but your LCP speed score
lazy suffers
❌
Wrong: an old scroll trick with no real
src
<img data-src="/img/chocolate-truffle.jpg" class="lazy">
<script>
window.addEventListener('scroll', () => {
document.querySelectorAll('img.lazy').forEach(img => {
if (isVisible(img)) img.src = img.dataset.src;
});
});
</script>
The <img> has no src , and the scroll event never fires for Google.
❌
Also wrong: lazy-loading the main cake photo
<img src="/img/chocolate-truffle-hero.jpg" loading="lazy">
✅
Right: built-in lazy loading, with the hero image loaded first
<!-- Main photo (top of page): load immediately, high priority -->
<img src="/img/chocolate-truffle-hero.jpg"
alt="Chocolate Truffle Cake 1 kg from SweetCrumb Bakery"
width="800" height="800" fetchpriority="high">
<!-- Lower photos: native lazy load, real src -->
<img src="/img/truffle-slice.jpg"
alt="Slice of chocolate truffle cake showing layers"
width="400" height="400" loading="lazy">
For lazy content (such as "Similar cakes" loading lower down), use
IntersectionObserver , not scroll events:
const box = document.getElementById('similar-cakes');
new IntersectionObserver((entries, obs) => {
if (entries[0].isIntersecting) { loadSimilarCakes(); obs.disconnect(); }
}).observe(box);
The fix:
✅
Use loading="lazy" with a real src .
✅
Never lazy-load the top-of-page (above-the-fold) image.
✅
Always add width and height , so the layout doesn't jump.
✅
Use IntersectionObserver for lazy sections and never scroll events.
👉
Test: Use URL Inspection → View Tested Page → Screenshot. If you see grey boxes
where cakes should be, lazy loading is broken.

### Slow, failing or timed-out scripts
Back to the inspector: if the oven takes too long, he leaves and photographs an empty
display case.
Google doesn't publish a fixed time limit, but rendering has a budget. Slow or broken
scripts mean missing content.
Common ways it breaks:
Problem Visitor Google
Price comes from a slow API Waits 6 seconds, sees May capture the page before the
₹850 price arrives
❌
One JavaScript error early on Might refresh and it The whole app stops, so the
works page is blank
Third-party script (chat Barely notices Rendering slows, and content
widget, tracker) hangs may be cut off
API is down or returns an error Sees "Something Indexes "Something went wrong"
❌
went wrong"
The browser feature isn't Works in Chrome Usually fine, since Googlebot
supported uses current Chrome
❌
Wrong: price depends on a fragile API with no backup
const res = await fetch('https://pricing-api.example.com/cake/101');
const data = await res.json(); // if this fails, everything below breaks
document.getElementById('price').textContent = '₹' + data.price;
✅
Right: the price is in the HTML from the server, and JS only updates it
<p id="price"> ₹ 850</p> <!-- already in raw HTML -->
<script>
(async () => {
try {
const res = await fetch('/api/price/101');
if (res.ok) {
const data = await res.json();
document.getElementById('price').textContent = ' ₹ ' + data.price;
}
} catch (e) {
// fail quietly – ₹ 850 is already showing
}
})();
</script>
✅
Load third-party scripts so they don't block the cake content
<script src="/js/main.js" defer></script>
<script src="https://chat-widget.example.com/w.js" async></script>
The fix:
✅
Put critical content (name, price, description, links) in the server-rendered HTML
(SSR/SSG from Part 2).
✅
Wrap API calls in try/catch and keep a fallback.
✅
Use / for scripts, and load chat widgets and trackers late.
defer async
✅
Keep the number of API calls per page low.
👉
Test: Use URL Inspection → Test Live URL → View Tested Page → More info. Check
JavaScript console messages for errors and Page resources for files that "couldn't be
loaded".

### CSS/JS files blocked in robots.txt
This is like locking the inspector out of the kitchen and then asking him to judge the cake.
Google needs your CSS and JS files to build the page. If robots.txt blocks them, Google
renders a broken, unstyled page or a blank app.
Blocked What Google sees
CSS files An ugly, unstyled page, possibly judged "not
mobile-friendly"
❌
JS files (for a React/app site) An empty page with no cakes at all
❌
API folder that supplies content A page shell with no content
❌
Wrong robots.txt
User-agent: *
Disallow: /wp-content/ # blocks themes, CSS, JS, images
Disallow: /wp-includes/ # blocks core WordPress JS
Disallow: /assets/ # blocks the site's CSS/JS
Disallow: /api/ # blocks the API that loads the cake menu
✅
Right robots.txt
User-agent: *
Disallow: /wp-admin/
Allow: /wp-admin/admin-ajax.php
Disallow: /cart/
Disallow: /checkout/
Disallow: /my-account/
Sitemap: https://sweetcrumb.in/sitemap.xml
Folder Block?
✅
(dashboard) Block (but allow )
/wp-admin/ admin-ajax.php
✅
/cart/ , /checkout/ , /my-account/ Block, since they're private and useless in
search
❌
, , , Never block
/wp-content/ /assets/ /static/
/_next/
❌
API that loads public content Never block
The fix: Don't block any file the page needs to look or work right.
👉
Test: In URL Inspection → More info → Page resources, look for any file marked
"blocked by robots.txt".

### Content that needs a city/pincode choice or a login
This is the most common problem on Indian food, grocery and delivery sites.
Pincode / city gates:
Visitor Google
❌
"Enter pincode to see Types 560003 and sees the Can't type, so it sees an empty
cakes" menu menu behind a box
❌
"Allow location?" Taps Allow Always says No
Auto-redirect by IP Bengaluru visitor → Googlebot mostly crawls from US
location Bengaluru menu addresses → "Sorry, we don't deliver
❌
here"
❌
Saved city in a cookie Remembers Bengaluru Forgets every time
next time
Result: Google may index "Select your city" on every cake page and treat them as thin
pages or soft 404s.
❌
Wrong: products only appear after a pincode is entered
if (!localStorage.getItem('pincode')) {
showPincodeModal(); // blocks everything
return; // menu never loads
}
loadMenu(localStorage.getItem('pincode'));
✅
Right: show the full menu by default, and check the pincode only at delivery
<h1>Chocolate Truffle Cake – 1 kg</h1>
<p>₹850 · Eggless option available</p>
<!-- Pincode check is optional, not a wall -->
<label>Check delivery: <input id="pin" placeholder="e.g. 560003"></label>
<button onclick="checkDelivery()">Check</button>
✅
For multiple areas, give each area its own real URL
URL Content
sweetcrumb.in/cake-delivery/malleshwaram Delivery info for Malleshwaram
Delivery info for Rajajinagar
sweetcrumb.in/cake-delivery/rajajinagar
sweetcrumb.in/cake-delivery/yeshwanthpur Delivery info for Yeshwanthpur
Link these with normal <a href> links, so both Google and visitors can pick an area
without a pop-up.
⚠
Never auto-redirect by IP. Suggest instead: "Looks like you're in Mysuru, want to see
Mysuru delivery?" Keep it as a banner, not a forced jump.
Login walls:
Content Behind login?
❌
Cake menu, prices, recipes blog Must be public
✅
Order history, saved addresses, loyalty Fine behind login (Google doesn't need
points it)
⚠
Premium baking course (paid) OK, but mark it properly (below)
Googlebot can't log in, and you should never show Google the full content while showing
visitors a login wall unless you mark it properly. Otherwise it looks like cloaking, a serious
violation.
✅
Right way for paid or members-only content
<div class="course-preview">Free intro: how to temper chocolate…</div>
<div class="paywall">Full lesson for members…</div>
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@type": "Article",
"headline": "Chocolate Tempering Masterclass",
"isAccessibleForFree": false,
"hasPart": {
"@type": "WebPageElement",
"isAccessibleForFree": false,
"cssSelector": ".paywall"
}
}
</script>
The fix:
✅
Show public content by default, with no gate.
✅
Ask for the pincode only for the delivery check, not to see products.
✅
Use separate URLs for separate areas.
✅
Keep login only for private, personal pages.

### Summary: the whole part in one table
Problem Googlebot habit Main fix
Tabs/accordions fetched Doesn't click Put the text in the HTML;
on click <details>
Load more / infinite scroll Doesn't click or scroll Real <a href> + ?page=2 URLs
Pop-ups and consent walls Doesn't click Content always in HTML; small
banners
Lazy loading Doesn't scroll + real ; hero
loading="lazy" src
not lazy
Slow or failing scripts Won't wait forever SSR the important stuff; try/catch ;
defer
Problem Googlebot habit Main fix
Blocked CSS/JS Can't enter the Don't block assets in robots.txt
kitchen
Pincode/city/login Doesn't type, says No, Default content visible; area URLs;
forgets mark paywalls

### Part 3 checklist (for any SweetCrumb-type page)
Every tab, accordion and "Read more" text is findable in View Source
"Load more" is a real <a href> link, and ?page=2 opens directly with its own content
Each paginated page has a self-canonical
No content waits for "Accept", "Close" or any click to appear
No full-screen pop-up on mobile when the page first opens
Images use a real src with loading="lazy" , and the hero image is not lazy
Images have , and descriptive
width height alt
Lazy sections use IntersectionObserver , not scroll events
Name, price, description and links exist in the raw HTML
No red errors under URL Inspection → More info → JavaScript console
No "blocked by robots.txt" under Page resources
robots.txt doesn't block /wp-content/ , /assets/ , /_next/ or content APIs
Menu is visible without a pincode, city or location permission
No automatic IP-based redirects
Login only protects private pages, and paid content is marked with
isAccessibleForFree
The URL Inspection screenshot looks like what a visitor sees
👉
One-line takeaway: Build every page so that a visitor who never clicks, never scrolls,
never types and refuses everything still sees the full cake menu.

## Part 4: JavaScript and SEO tags

### The big idea: the printed label vs the sticker
Every SweetCrumb cake box has two kinds of labels:
Printed label: printed at the bakery before the box leaves the kitchen (= raw HTML
from the server)
Sticker: stuck on later at the counter (= tags added or changed by JavaScript in the
browser)
Remember the 2-step process from Part 1:
1. Google reads the printed label first (quick read of the raw HTML)
2. Google sees the stickers later, only if and when it renders
That creates three risks:
Risk What happens
⏳
Delay Google acts on the printed label before it ever sees
the sticker
🚫
Skip If the printed label says "Not for sale" (noindex),
Google may never go to the counter to see the
sticker
🤯
Conflict Printed label says one thing, sticker says another,
and Google has to guess
👉
Golden rule for this part: put every important SEO tag on the printed label (raw
HTML). Use stickers only when you have no choice, and never let the sticker contradict
the label.

### Extra: The skip rule as a picture
Only the "no" path ever reaches the counter, so a sticker can never undo a noindex that
was printed on the label.

### Quick safety table: tags added by JavaScript
Tag Added by JS Changed by JS Best place
works? works?
✅ ✅
Usually Usually Raw HTML
<title>
✅ ✅
Meta description Usually Usually Raw HTML
⚠ ❌
Canonical Risky Don't Raw HTML
only
⚠ ❌
noindex Works, but Removing it Raw HTML
slowly doesn't work only
✅ ✅
Structured data (JSON-LD) Works Works Raw HTML
preferred
⚠ ⚠
Product structured data Less reliable Raw HTML
for Shopping
❌ ❌
Open Graph Doesn't work Raw HTML
(WhatsApp/Facebook preview) only
Tag Added by JS Changed by JS Best place
works? works?
⚠ ⚠
hreflang Works if Raw HTML
rendered
❌ ❌
HTTP status code (404, 301) Impossible Server
from JS

### Titles and meta descriptions
On a React or app-style site, the server often sends one generic title for every page, and
JavaScript replaces it after loading.
Visitor (browser tab) Google, first Google, after rendering
read
Chocolate "Chocolate Truffle Cake 1 "SweetCrumb "Chocolate Truffle Cake 1
Truffle page kg – ₹850 | SweetCrumb" Bakery" kg – ₹850 | SweetCrumb"
Red Velvet "Red Velvet Cake…" "SweetCrumb "Red Velvet Cake…"
page Bakery"
Google usually picks up the JS title after rendering, but until then every page looks
identical, and if rendering fails, they stay identical forever.
❌
Wrong: same title in raw HTML, real title only via JS
<head>
<title>SweetCrumb Bakery</title> <!-- same on all 60 cake pages -->
</head>
<script>
document.title = cake.name + ' – ₹' + cake.price + ' | SweetCrumb';
</script>
✅
Right: the server prints a unique title and description for each page
<head>
<title>Chocolate Truffle Cake 1 kg – ₹ 850 | SweetCrumb Bakery
Malleshwaram</title>
<meta name="description"
content="Rich eggless-option chocolate truffle cake, 1 kg for ₹ 850.
Same-day delivery across Malleshwaram, Bengaluru. Order online from
SweetCrumb.">
</head>
The fix:
✅
Unique title and description in the raw HTML for every page (SSR/SSG from Part 2)
⚠
Changing the title with JS is acceptable as a backup, not the main plan
👉
Google may still rewrite your title in results. That's normal, and a clear, accurate
title gets rewritten less.

### Canonical tags
A canonical says "this is the main copy of this page." It's like the master recipe card: if
there are photocopies, this is the one to trust.
The trap: the printed label says one canonical, and the sticker changes it to another.
A very common mistake comes from app templates that hard-code the homepage
canonical on every page, which can tell Google "all 60 cake pages are copies of the
homepage."
❌
Wrong: template canonical points to the homepage, JS "fixes" it later
<!-- index.html template used for ALL pages -->
<link rel="canonical" href="https://sweetcrumb.in/">
<script>
document.querySelector('link[rel=canonical]').href = location.href;
</script>
❌
Also wrong: canonical copies the URL including tracking junk
canonical.href = location.href; // includes ?
utm_source=instagram&fbclid=...
✅
Right: the server prints the clean canonical
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle">
URL visited Canonical should be
/cakes/chocolate-truffle /cakes/chocolate-truffle
/cakes/chocolate-truffle? /cakes/chocolate-truffle
utm_source=instagram
/cakes?page=2 /cakes?page=2 (self, from Part 3)
The fix:
✅
One canonical, in the raw HTML, with the clean URL
❌
Never let JavaScript change a canonical to a different URL
✅
If you truly can't edit raw HTML, leave the canonical out of the raw HTML and add
it by JS. Missing-then-added is safer than wrong-then-changed.

### noindex and meta robots
noindex means "don't show this page in Google." It's like a "Not for display" sign on a
cake.
This is the most dangerous JS mistake, because of the skip rule:
If the raw HTML says noindex , Google may skip rendering completely. It never runs
your JavaScript, so it never sees that you removed the noindex.
Scenario Raw HTML After JS What Google does
❌
A noindex JS removes it Page stays out of Google
⚠
B JS adds Usually obeyed, but only after rendering
index noindex
✅
C noindex Stays Out of Google, as intended
✅
D No tag No tag Indexed normally
Real-life version of Scenario A: a developer puts noindex in the app shell "until the data
loads", or a staging site is copied to live with still in the template. Every page
noindex
vanishes from Google.
❌
Wrong: noindex by default, removed by JS when the cake loads
<meta name="robots" content="noindex">
<script>
loadCake().then(cake => {
if (cake) document.querySelector('meta[name=robots]').remove();
});
</script>
✅
Right: the server decides before the page is sent
<!-- Normal cake page -->
<!-- (no robots tag needed, or:) -->
<meta name="robots" content="index, follow">
<!-- Cake discontinued / not found -->
<meta name="robots" content="noindex">
✅
Acceptable for app sites (from Part 2's soft 404 lesson): add noindex by JS only
when the cake doesn't exist
if (!cake) {
const m = document.createElement('meta');
m.name = 'robots';
m.content = 'noindex';
document.head.appendChild(m);
}
Page Index?
✅
Cake, category, blog, area pages Index
❌
Cart, checkout, my-account noindex (and robots.txt block from Part 3)
❌
Internal search results ( /search?q=cake ) noindex
❌
Thank-you page after an order noindex
❌
Staging site ( ) noindex plus password-protect it
staging.sweetcrumb.in
⚠
Don't combine a robots.txt block with noindex on the same page. If robots.txt blocks
the page, Google can't read the noindex tag (Stage 2 lesson).

### Structured data added by JavaScript
Structured data (JSON-LD) is a nutrition label for Google: "This is a Product, name
Chocolate Truffle Cake, price ₹850, rating 4.8." It can earn rich results such as stars and
price in search.
Good news: Google does read JSON-LD added by JavaScript after rendering. Many sites
add it through Google Tag Manager. But:
Situation Result
✅
JSON-LD in raw HTML Read on the first pass, most reliable
✅
JSON-LD added by JS Works after rendering
⚠
Product/price data added by JS Google says Shopping may crawl it less often
and less reliably, so prices can go stale
❌
Data says ₹850, page shows ₹950 Mismatch; can lose rich results or count as
spam
❌
JS fails before inserting JSON-LD No rich result at all
❌
Wrong: price in structured data doesn't match the page
<p class="price"> ₹ 950</p> <!-- price updated on the page -->
<script type="application/ld+json">
{ "@type": "Product", "name": "Chocolate Truffle Cake",
"offers": { "price": "850", "priceCurrency": "INR" } } <!-- old price -->
</script>
❌
Risky: built only after an API call
fetch('/api/cake/101').then(r => r.json()).then(cake => {
const s = document.createElement('script');
s.type = 'application/ld+json';
s.text = JSON.stringify(buildSchema(cake));
document.head.appendChild(s); // missing if the API is slow or fails
});
✅
Right: the server prints it from the same data as the visible price
<h1>Chocolate Truffle Cake – 1 kg</h1>
<p class="price"> ₹ 850</p>
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@type": "Product",
"name": "Chocolate Truffle Cake – 1 kg",
"image": "https://sweetcrumb.in/img/chocolate-truffle-hero.jpg",
"description": "Rich chocolate truffle cake with Belgian dark chocolate.
Eggless option available.",
"brand": { "@type": "Brand", "name": "SweetCrumb Bakery" },
"offers": {
"@type": "Offer",
"url": "https://sweetcrumb.in/cakes/chocolate-truffle",
"price": "850",
"priceCurrency": "INR",
"availability": "https://schema.org/InStock"
},
"aggregateRating": {
"@type": "AggregateRating",
"ratingValue": "4.8",
"reviewCount": "48"
}
}
</script>
👉
Notice the of 48 matches the "Reviews (48)" tab from Part 3. Structured
reviewCount
data must describe what's actually on the page.
The fix:
✅
Print JSON-LD from the server, using the same data that shows the visible price
✅
Product, price and stock data belong in raw HTML whenever possible
⚠
GTM-injected schema is OK for simple types (Organization, FAQ, Breadcrumb), but
test it
✅
Always confirm with the Rich Results Test (it renders JS) and compare against
View Source

### Social preview tags (WhatsApp, Facebook, LinkedIn)
This one surprises many people. When Umesha shares
sweetcrumb.in/cakes/chocolate-truffle on WhatsApp, the little preview card (photo,
title, description) comes from Open Graph tags.
WhatsApp, Facebook, LinkedIn and X do not run JavaScript. They read only the printed
label.
Google WhatsApp/Facebook preview
✅ ✅
OG tags in raw HTML Cake photo + title
❌
OG tags added by JS Mostly irrelevant to ranking Blank or generic preview
For a bakery that sells heavily through WhatsApp and Instagram, a blank preview directly
costs orders.
❌
Wrong: React Helmet on a client-only app
<Helmet>
<meta property="og:title" content={cake.name} />
<meta property="og:image" content={cake.image} />
</Helmet>
On a pure CSR app this only appears after JS runs, so WhatsApp never sees it.
✅
Right: in the raw HTML from the server
<meta property="og:type" content="product">
<meta property="og:title" content="Chocolate Truffle Cake 1 kg – ₹ 850 |
SweetCrumb">
<meta property="og:description" content="Same-day delivery in Malleshwaram.
Eggless option available.">
<meta property="og:image" content="https://sweetcrumb.in/img/chocolate-
truffle-og.jpg">
<meta property="og:url" content="https://sweetcrumb.in/cakes/chocolate-
truffle">
👉
Test: Paste the URL into Facebook's Sharing Debugger or LinkedIn's Post Inspector.
They show exactly what the preview bots see. Or simply send the link to yourself on
WhatsApp.

### hreflang and other head tags
If SweetCrumb adds a Kannada version of the site, hreflang tells Google "this page in
English, that page in Kannada."
Tag Via JS? Advice
⚠
hreflang Works after Put in raw HTML or the XML sitemap
rendering
⚠
Raw HTML
<html lang="en">
❌
<meta Must be raw Needed for mobile-friendliness
name="viewport">
❌
<meta charset="utf- Must be raw, and Otherwise ₹ and text can turn into
ಕನಡ
8"> early garbage
✅
Right
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="alternate" hreflang="en-IN"
href="https://sweetcrumb.in/cakes/chocolate-truffle">
<link rel="alternate" hreflang="kn-IN"
href="https://sweetcrumb.in/kn/cakes/chocolate-truffle">
<link rel="alternate" hreflang="x-default"
href="https://sweetcrumb.in/cakes/chocolate-truffle">
</head>
⚠
Reminder: JavaScript cannot change the HTTP status code. A missing cake page that
loads with a "200 OK" and shows "Cake not found" is a soft 404 (Part 2). The real 404 or
301 must come from the server.

### Duplicate and conflicting tags
This is a very common real-world mess: two systems both add the same tag.
Source 1 Source 2 Result
WordPress theme SEO plugin (Yoast/Rank Two <title> tags
adds a title Math) adds a title
🤯
Raw template React Helmet / Next.js adds Two different canonicals
canonical another
SEO plugin adds WooCommerce adds Product Two Product items, possibly with
Product schema schema different prices
Page has GTM adds by Conflicting robots; Google picks
index noindex
mistake the most restrictive (noindex)
❌
Wrong: what the rendered HTML looks like after both run
<title>SweetCrumb Bakery</title>
<title>Chocolate Truffle Cake 1 kg – ₹850 | SweetCrumb</title>
<link rel="canonical" href="https://sweetcrumb.in/">
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle">
✅
Right: exactly one of each
<title>Chocolate Truffle Cake 1 kg – ₹ 850 | SweetCrumb</title>
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle">
The fix:
✅
Choose one owner for each tag (theme, plugin, framework, or GTM) and switch the
others off
✅
Check the rendered HTML, not just the source, because duplicates often appear
only after JS runs
👉
When robots signals conflict, Google follows the most restrictive one. One stray
noindex beats any number of index tags.

### How to check all of this in 2 minutes
Use the same "printed label vs sticker" comparison from Part 1:
Tag View Source Inspect / URL Should match?
(raw) Inspection (rendered)
✍ ✍ ✅
<title> note it note it Yes, and unique
✅
Meta Yes
description
✅
Canonical Yes, and only one
✅
Meta robots Yes; never noindex in raw if
you want it indexed
✅
JSON-LD Same data, matching the
visible price
✅
OG tags (n/a) Must exist in raw
✅
Count of each Exactly 1
tag
👉
Quick trick: in the browser console on the rendered page, run:
document.querySelectorAll('title, link[rel=canonical],
meta[name=robots]').length
On a clean page this returns 2 or 3 (one title, one canonical, an optional robots tag).
Anything higher means duplicates.

### Summary: the whole part in one table
Tag Biggest mistake Fix
Title / description Same generic title in raw HTML Unique, server-printed
on every page
Canonical Template points everything to One clean canonical in raw
the homepage; JS changes it HTML; never change it via JS
noindex In raw HTML, "removed" by JS Decide on the server; JS may
only add noindex
Structured data Built after an API call; price Server-printed from the same
mismatch data as the page
Open Graph Added by JS, so WhatsApp Raw HTML only
shows nothing
hreflang / charset / Left to JS Raw HTML
viewport
Duplicates Theme + plugin + framework + One owner per tag
GTM

### Part 4 checklist
Every page has a unique title and meta description in View Source
Exactly one <title> and one canonical in the rendered HTML
Canonical in raw HTML is the clean URL (no utm_ , fbclid , or homepage-for-
everything)
JavaScript never changes the canonical to a different URL
No in raw HTML on pages you want indexed, especially in app shells and
noindex
templates
Staging sites are noindexed and password-protected; noindex removed when going
live
Missing/discontinued cakes return a real 404 from the server, or get noindex
Private pages (cart, checkout, account, search, thank-you) are noindexed
Product JSON-LD is in raw HTML, and its price and stock match the visible page
Rich Results Test shows the expected items with no errors
Open Graph tags are in raw HTML, and the WhatsApp preview shows the cake photo
charset , viewport , lang and hreflang are in raw HTML
Only one plugin or system owns each tag (theme vs SEO plugin vs GTM vs framework)
Raw and rendered values match for title, description, canonical, robots and JSON-LD
👉
One-line takeaway: print every important label at the bakery (server). Stickers added
at the counter (JavaScript) arrive late, sometimes never get read, and must never
contradict the printed label.

## Part 5: Coding level (WordPress, React, Next.js)

### The big idea: three kinds of bakery kitchens
Platform Bakery analogy Default Typical risk
rendering
(from Part 2)
WordPress A franchise bakery: the Server- Add-ons (plugins, page
✅
oven comes pre- rendered builders, speed tools)
installed and works quietly break things
React (plain, e.g. A DIY kit: the customer Client-side Google gets an empty
❌
Vite / Create React assembles the cake at (CSR) box until JS runs
App) home
Next.js A professional kitchen: SSR / SSG / ISR Developers
✅
it can bake ahead or accidentally turn it
bake to order back into a DIY kit
👉
Golden rule for this part: on every platform, the goal is the same as Parts 3 and 4. The
cake (content), the printed label (SEO tags) and the shop's doors (links) must already
exist in the raw HTML.

### Which problems hit which platform most
Problem (Parts 3–4) WordPress React (CSR) Next.js
⚠ ❌ ⚠
Content behind Some page-builder Common If fetched on the
clicks widgets client
⚠ ❌ ⚠
Load more / infinite Plugins Common
scroll
⚠ ⚠ ✅
Lazy loading Old plugins, hero lazy Handled by
next/image
⚠ ❌ ⚠
Slow or failing "Delay JS" speed Whole page Client
scripts settings depends on it components
⚠ ⚠ ⚠
Blocked CSS/JS Old robots.txt Blocking
/_next/
⚠ ❌ ⚠
Pincode/login gates WooCommerce Middleware
delivery plugins redirects
✅ ❌ ✅
Titles/canonicals by Rare Always If using the
JS Metadata API
❌ ⚠ ⚠
Duplicate tags Very common
(theme + plugins)

### WordPress fixes
WordPress already sends finished HTML, so most problems come from settings and
plugins, not from WordPress itself.
A1. The "Discourage search engines" checkbox
Where: Settings → Reading → Search engine visibility
When ticked, WordPress adds noindex to every page. It's usually left on by mistake after
building the site on staging.
Checkbox Raw HTML Result
☑ ❌
Ticked <meta name='robots' content='noindex, Whole site out of
nofollow'> Google
Checkbox Raw HTML Result
✅
☐ No noindex
Unticked
👉
First thing to check on every new SkyUp WordPress client. View Source and search
for noindex .
A2. "Delay JavaScript" speed settings
Speed plugins (WP Rocket, LiteSpeed Cache, Perfmatters, FlyingPress and others) offer
"Delay JS until user interaction". Scripts wait until a visitor moves the mouse, scrolls or
taps.
But Googlebot never interacts (habit #1 from Part 3), so delayed scripts may never run for
it.
What depends on the delayed Visitor Google
script
✅ ✅
Analytics, chat widget, Facebook Fine Fine (Google doesn't need
pixel them)
❌
Product slider that builds the Sees cakes after Sees no cakes
cake list scrolling
❌
Tabs that load reviews Works No reviews
❌
Price calculator for 1 kg / 2 kg Works No price
✅
Right setup:
Delay only third-party extras (chat, pixels, trackers, YouTube embeds)
Exclude anything that creates content: sliders, tabs, product grids, WooCommerce
scripts
After every speed-plugin change, run URL Inspection and compare the screenshot
A3. Lazy loading and the hero image
WordPress adds native automatically. Recent versions also try to skip
loading="lazy"
the first large image and add fetchpriority="high" . Problems come from:
❌
Old lazy-load plugins that use data-src (the pattern from Part 3)
Page builders (Elementor, Divi) where WordPress can't tell which image is the hero
Background images set in CSS by sliders
❌
Wrong: old lazy plugin output
<img data-src="/wp-content/uploads/chocolate-truffle.jpg"
src="placeholder.gif" class="lazyload">
✅
Right: in your theme template, mark the hero image explicitly
<?php
// single-product hero image
echo wp_get_attachment_image(
get_post_thumbnail_id(),
'large',
false,
[
'loading' => 'eager',
'fetchpriority' => 'high',
'alt' => 'Chocolate Truffle Cake 1 kg from SweetCrumb Bakery',
]
);
?>
👉
Turn off the plugin's own lazy loading if WordPress's native version is active. Two lazy
systems fight each other.
A4. noindex for private and thin pages (the WordPress way)
Most SEO plugins (Yoast, Rank Math) handle this from their settings. If you need code,
WordPress has a built-in wp_robots filter:
✅
Right: in functions.php or a small custom plugin
<?php
add_filter( 'wp_robots', function ( $robots ) {
if ( is_search() ) {
$robots['noindex'] = true; // /?s=cake
$robots['follow'] = true;
}
if ( function_exists( 'is_cart' ) && ( is_cart() || is_checkout() ||
is_account_page() ) ) {
$robots['noindex'] = true;
}
return $robots;
} );
❌
Wrong: hard-coding a robots tag in header.php
<meta name="robots" content="index, follow"> <!-- now there are two robots
tags -->
A5. Duplicate titles, canonicals and schema
This is WordPress's most common rendering-level problem (Part 4, item 7).
Check Who should own it
SEO plugin. The theme must use
<title>
add_theme_support( 'title-tag' ) and no hard-
coded
<title>
Canonical SEO plugin only
Meta description SEO plugin only
Product schema One source: WooCommerce or the SEO plugin's
WooCommerce integration, never both plus the
theme
Open Graph SEO plugin only (switch off the "social" tags in the
theme or Jetpack)
❌
Wrong: old theme header.php
<title><?php bloginfo('name'); ?></title>
✅
Right: functions.php
<?php
add_action( 'after_setup_theme', function () {
add_theme_support( 'title-tag' ); // let WordPress + SEO plugin print
the title
} );
👉
Test: View Source on a product page and use Ctrl+F for <title , rel="canonical"
and "@type": "Product" . Each should appear once.
A6. WooCommerce: pagination, delivery pincodes and discontinued cakes
❌ ✅
Issue Wrong Right
Shop Infinite-scroll plugin, no page links Keep WooCommerce's
pagination built-in
/shop/page/2/
links; if you want "Load
more", use one that
keeps the real links (Part
3)
Pincode Product page hidden until the pincode is Product, price and Add to
plugins entered Cart visible; pincode only
checks delivery
Discontinued Delete the product → 404 with backlinks lost Keep the page marked
cake "Out of stock" with
similar cakes, or 301 to
the category
Category ? Canonical to the clean
filters filter_flavour=chocolate&orderby=price category; don't link
creating thousands of URLs infinite filter
combinations
✅
robots.txt for a WordPress + WooCommerce bakery
User-agent: *
Disallow: /wp-admin/
Allow: /wp-admin/admin-ajax.php
Disallow: /cart/
Disallow: /checkout/
Disallow: /my-account/
Disallow: /*?add-to-cart=
Sitemap: https://sweetcrumb.in/sitemap_index.xml

### React fixes (plain client-side React)
A plain React app (Vite or the older Create React App) sends this to Google:
<body>
<div id="root"></div> <!-- empty box -->
<script src="/assets/index-a1b2c3.js"></script>
</body>
Everything depends on rendering. So the fixes come in two levels:
Level What it means Good for
Level 1: Patch Keep CSR, but fix links, routes, tags and Small sites, dashboards,
404s so rendering works as well as quick wins
possible
Level 2: Proper Pre-render or server-render, so the raw Any site that needs to rank
fix HTML has content
B1. Use real URLs, not hash URLs
❌
Wrong
import { HashRouter } from 'react-router-dom';
// URLs look like sweetcrumb.in/#/cakes/chocolate-truffle → Google ignores
everything after #
✅
Right
import { BrowserRouter } from 'react-router-dom';
// URLs look like sweetcrumb.in/cakes/chocolate-truffle
⚠
With , the host must be configured to serve the app for every path.
BrowserRouter
Otherwise opening /cakes/chocolate-truffle directly gives a host 404.
B2. Links must be <a href> , not click handlers
❌
Wrong
<div onClick={() => navigate('/cakes/chocolate-truffle')}>
Chocolate Truffle Cake
</div>
✅
Right
import { Link } from 'react-router-dom';
<Link to="/cakes/chocolate-truffle">Chocolate Truffle Cake</Link>
// renders <a href="/cakes/chocolate-truffle">
B3. Titles and canonicals: react-helmet-async is only a patch
✅
Level 1 patch
import { Helmet } from 'react-helmet-async';
function CakePage({ cake }) {
return (
<>
<Helmet>
<title>{`${cake.name} 1 kg – ₹${cake.price} | SweetCrumb`}</title>
<meta name="description" content={cake.summary} />
<link rel="canonical" href=
{`https://sweetcrumb.in/cakes/${cake.slug}`} />
</Helmet>
<h1>{cake.name}</h1>
</>
);
}
⚠
This only adds a sticker after JS runs (Part 4). It doesn't fix WhatsApp previews, and
the raw HTML is still empty. Never put a homepage canonical in index.html that Helmet
later "corrects".
✅
Right index.html for a CSR app
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SweetCrumb Bakery – Cakes in Malleshwaram, Bengaluru</title>
<!-- NO canonical here. NO noindex here. Helmet adds per-page tags. -->
</head>
B4. Soft 404s in React
A catch-all route shows "Cake not found" while the server returns 200 OK (Part 2).
✅
Level 1 patch: add noindex on the not-found screen
function NotFound() {
return (
<>
<Helmet>
<title>Page not found | SweetCrumb</title>
<meta name="robots" content="noindex" />
</Helmet>
<h1>Sorry, we couldn't find that cake</h1>
<Link to="/cakes">See all cakes</Link>
</>
);
}
<Route path="*" element={<NotFound />} />
Also handle a cake that doesn't exist in the data, not just unknown routes:
if (!cake) return <NotFound />;
B5. Data fetching: always handle failure and loading
❌
Wrong: a crash wipes the whole page
useEffect(() => {
fetch(`/api/cakes/${slug}`).then(r => r.json()).then(setCake);
}, [slug]);
💥
return <h1>{cake.name}</h1>; // cake is null on first render → crash →
blank page
✅
Right
const [cake, setCake] = useState(null);
const [status, setStatus] = useState('loading');
useEffect(() => {
fetch(`/api/cakes/${slug}`)
.then(r => (r.ok ? r.json() : Promise.reject(r.status)))
.then(data => { setCake(data); setStatus('ok'); })
.catch(() => setStatus('error'));
}, [slug]);
if (status === 'loading') return <p>Loading cake…</p>;
if (status === 'error' || !cake) return <NotFound />;
return <h1>{cake.name}</h1>;
Also add an Error Boundary at the app's top level, so one broken widget doesn't blank the
whole page.
B6. The proper fix: get content into the raw HTML
Option What it does Effort Recommendation
✅
Pre-render at build Builds a finished Low– Small sites with fixed
time (SSG plugins for HTML file for each medium pages
Vite) route
✅
Move to a framework Server sends Medium– Best for SkyUp client
with SSR (Next.js, or finished HTML for high sites that must rank
React Router in every page
framework mode)
Option What it does Effort Recommendation
❌
Dynamic rendering Separate version Medium Google calls this a
(serve bots a pre- for bots temporary workaround, not
rendered copy, users a long-term solution
the app)
👉
SkyUp advice: a marketing or e-commerce site that needs Google traffic should not
be plain CSR React. Keep plain React for admin panels, dashboards and logged-in apps
(like the Friends Bank or CRM-style tools), where SEO doesn't matter.

### Next.js fixes (App Router)
Next.js can do everything right, so the mistakes usually come from using it the wrong
way.
C1. A correct cake page: the complete template
This one file handles nearly everything from Parts 3 and 4.
✅
app/cakes/[slug]/page.tsx
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import Image from 'next/image';
import Link from 'next/link';
import { getCake, getAllCakeSlugs } from '@/lib/cakes';
// SSG + ISR: bake ahead, refresh every hour
export const revalidate = 3600;
export async function generateStaticParams() {
const slugs = await getAllCakeSlugs();
return slugs.map((slug) => ({ slug }));
}
// Printed label: title, description, canonical, robots, OG
export async function generateMetadata(
{ params }: { params: Promise<{ slug: string }> }
): Promise<Metadata> {
const { slug } = await params;
const cake = await getCake(slug);
if (!cake) return { robots: { index: false } };
const url = `https://sweetcrumb.in/cakes/${cake.slug}`;
return {
title: `${cake.name} 1 kg – ₹ ${cake.price} | SweetCrumb Bakery`,
description: cake.summary,
alternates: { canonical: url },
openGraph: {
type: 'website',
url,
title: `${cake.name} – ₹ ${cake.price}`,
description: cake.summary,
images: [{ url: cake.ogImage, width: 1200, height: 630 }],
},
};
}
export default async function CakePage(
{ params }: { params: Promise<{ slug: string }> }
) {
const { slug } = await params;
const cake = await getCake(slug);
if (!cake) notFound(); // real 404 status, not a soft 404
const jsonLd = {
'@context': 'https://schema.org',
'@type': 'Product',
name: `${cake.name} – 1 kg`,
image: cake.image,
description: cake.summary,
brand: { '@type': 'Brand', name: 'SweetCrumb Bakery' },
offers: {
'@type': 'Offer',
url: `https://sweetcrumb.in/cakes/${cake.slug}`,
price: String(cake.price),
priceCurrency: 'INR',
availability: cake.inStock
? 'https://schema.org/InStock'
: 'https://schema.org/OutOfStock',
},
};
return (
<main>
<script
type="application/ld+json"
dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
/>
<Image
src={cake.image}
alt={`${cake.name} 1 kg from SweetCrumb Bakery`}
width={800}
height={800}
priority /* hero: load first, not lazy */
/>
<h1>{cake.name} – 1 kg</h1>
<p> ₹ {cake.price}</p>
<details>
<summary>Ingredients</summary>
<p>{cake.ingredients}</p>
</details>
<details>
<summary>Reviews ({cake.reviews.length})</summary>
{cake.reviews.map((r) => <p key={r.id}>"{r.text}" – {r.name}</p>)}
</details>
<Link href="/cakes">See all cakes</Link>
</main>
);
}
Line in the file Which lesson it solves
generateStaticParams + Part 2: SSG/ISR, content in raw HTML
revalidate
generateMetadata Part 4: title, description, canonical, OG on the
printed label
notFound() Part 2: real 404 instead of a soft 404
JSON-LD in the server component Part 4: structured data from the same data as the
price
Line in the file Which lesson it solves
<Image priority> Part 3: hero not lazy; other next/image images are
lazy by default
<details> reviews Part 3: content in HTML, not fetched on click
Real links
<Link href> <a href>
⚠
Version note: in Next.js 15 and later, params is a Promise (hence await params ).
Newer versions are also renaming the image priority prop, so check your version's
docs.
C2. The "use client" trap (revisited from Part 2)
❌
Wrong: the whole page becomes a client component
'use client';
import { useEffect, useState } from 'react';
export default function CakePage({ params }) {
const [cake, setCake] = useState(null);
useEffect(() => { fetch(`/api/cakes/${params.slug}`).then(r =>
r.json()).then(setCake); }, []);
if (!cake) return <p>Loading…</p>; // ← this is what the raw HTML
contains
return <h1>{cake.name}</h1>;
}
✅
Right: the page stays a server component; only the interactive bit is client
// app/cakes/[slug]/page.tsx (server component — no 'use client')
import WeightPicker from './WeightPicker';
export default async function CakePage({ params }) {
const { slug } = await params;
const cake = await getCake(slug);
return (
<main>
<h1>{cake.name}</h1>
<p> ₹ {cake.price}</p>
<WeightPicker basePrice={cake.price} /> {/* small client island */}
</main>
);
}
// app/cakes/[slug]/WeightPicker.tsx
'use client';
import { useState } from 'react';
export default function WeightPicker({ basePrice }: { basePrice: number }) {
const [kg, setKg] = useState(1);
return (
<div>
{[0.5, 1, 2].map(w => <button key={w} onClick={() => setKg(w)}>{w}
kg</button>)}
<p>Price for {kg} kg: ₹ {Math.round(basePrice * kg)}</p>
</div>
);
}
👉
Rule: keep 'use client' at the leaves (buttons, pickers, carts), never at the page.
C3. Pagination with real URLs
✅
app/cakes/page.tsx
import Link from 'next/link';
export async function generateMetadata({ searchParams }) {
const { page = '1' } = await searchParams;
const url = page === '1'
? 'https://sweetcrumb.in/cakes'
: `https://sweetcrumb.in/cakes?page=${page}`;
return {
title: page === '1' ? 'All Cakes | SweetCrumb' : `All Cakes – Page
${page} | SweetCrumb`,
alternates: { canonical: url }, // self-canonical (Part 3)
};
}
export default async function CakesPage({ searchParams }) {
const { page = '1' } = await searchParams;
const n = Number(page);
const { cakes, hasNext } = await getCakesPage(n, 12);
return (
<main>
{cakes.map(c => <Link key={c.slug} href={`/cakes/${c.slug}`}>{c.name}
</Link>)}
{hasNext && <Link href={`/cakes?page=${n + 1}`}>Load more cakes</Link>}
</main>
);
}
C4. robots.txt and sitemap in Next.js
✅
app/robots.ts
import type { MetadataRoute } from 'next';
export default function robots(): MetadataRoute.Robots {
return {
rules: {
userAgent: '*',
allow: '/',
disallow: ['/cart', '/checkout', '/account', '/api/private/'],
❌
// never disallow '/_next/' — that's your CSS and JS
},
sitemap: 'https://sweetcrumb.in/sitemap.xml',
};
}
✅
app/sitemap.ts
import type { MetadataRoute } from 'next';
import { getAllCakes } from '@/lib/cakes';
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
const cakes = await getAllCakes();
return [
{ url: 'https://sweetcrumb.in/', lastModified: new Date() },
{ url: 'https://sweetcrumb.in/cakes', lastModified: new Date() },
...cakes.map(c => ({
url: `https://sweetcrumb.in/cakes/${c.slug}`,
lastModified: c.updatedAt,
})),
];
}
C5. Middleware: no geo or pincode walls
❌
Wrong: redirect by country (Googlebot mostly crawls from the US)
// middleware.ts
export function middleware(req) {
if (req.headers.get('x-vercel-ip-country') !== 'IN') {
return NextResponse.redirect(new URL('/not-available', req.url));
}
}
✅
Right: no forced redirect; show a suggestion banner in the page instead
// in a client component on the page
{country !== 'IN' && (
<p className="banner">We deliver only in Bengaluru right now.</p>
)}
C6. Staging and preview deployments
Preview URLs (like sweetcrumb-git-feature-xyz.vercel.app ) can get indexed and
create duplicates.
✅
app/layout.tsx
export const metadata = {
metadataBase: new URL('https://sweetcrumb.in'),
robots: process.env.VERCEL_ENV === 'production'
? { index: true, follow: true }
: { index: false, follow: false },
};
⚠
This is a server-side decision (printed label), so it's safe. It isn't the "remove noindex
with JS" trap from Part 4.

### What to recommend to SkyUp clients
Client situation Recommendation
Local business, blog or service site (bakery, WordPress with one SEO plugin, careful
clinic, builder) speed-plugin settings, native lazy loading
WooCommerce shop WordPress + WooCommerce, and audit
pincode/delivery and infinite-scroll plugins
Custom product catalogue or SaaS Next.js with server components,
marketing site , SSG/ISR
generateMetadata
Existing plain React site that needs SEO Short term: Level 1 patches (B1–B5). Long
term: move public pages to Next.js
Dashboard, CRM or logged-in app Plain React is fine. Noindex it or keep it
behind login; SEO doesn't matter

### Summary: the whole part in one table
Platform Top 3 fixes
WordPress Untick "Discourage search engines"; don't delay
content-building JS; one owner per tag
React (CSR) BrowserRouter + <Link> ; noindex on not-found +
safe data fetching; move public pages to SSR/SSG
Next.js Server components + generateMetadata ;
for missing items; only
notFound() 'use client'
at the leaves

### Part 5 checklist
WordPress
"Discourage search engines" is unticked on the live site
Speed plugin's "Delay JS" excludes sliders, tabs, product grids and WooCommerce
scripts
Only one lazy-load system; hero image is eager + fetchpriority="high"
Theme uses add_theme_support('title-tag') , with no hard-coded <title> or
robots tags
One owner each for titles, canonicals, OG and Product schema
Search, cart, checkout and account pages are noindexed
Shop pagination uses real /page/2/ links
Pincode plugins don't hide products
React (CSR)
BrowserRouter , not HashRouter ; host serves the app on every path
All navigation uses /
<Link> <a href>
index.html has no canonical and no noindex
Not-found route and missing-data cases add noindex
Data fetching handles loading and errors; an Error Boundary wraps the app
Public, rankable pages are pre-rendered or moved to SSR
Next.js
Pages are server components; 'use client' is only on small interactive parts
generateMetadata sets title, description, canonical and OG per page
notFound() is used for missing cakes (real 404)
JSON-LD is rendered on the server from the same data as the visible price
Hero image uses priority (or its newer name); other images use next/image
defaults
Pagination uses real ?page=N links with self-canonicals
doesn't block ; lists all cakes
robots.ts /_next/ sitemap.ts
No geo or pincode redirects in middleware
Preview/staging deployments are noindexed on the server
👉
One-line takeaway: WordPress usually bakes correctly, so watch the add-ons. Plain
React hands Google an empty box, so pre-bake public pages. Next.js can do everything
right, so long as you don't turn the whole page into 'use client' .

## Part 6: Testing tools

### The big idea: the inspector's toolkit
Every rendering test answers one of three questions, like checking a cake order at three
points:
Question Bakery version Tool family
󾠮
What did the server What's written on the recipe View Source,
curl
send? card
󾠯
What did the browser What the finished cake looks DevTools (Inspect,
build? like at the counter Console, Network)
󾠰
What did Google What the inspector Search Console, Rich
actually see and keep? photographed and filed Results Test
👉
Golden rule for this part: a problem is proven only when you compare at least two of
these. "It looks fine in my browser" answers only question 2.

### Extra: The three views and their tools
When view 1 and view 2 differ, the content depends on JavaScript; when view 2 and view 3
differ, Google rendered the page differently from your browser.

### The tool map
Level Tool Free? Needs site Answers
ownership?
✅ ❌
1. Browser View Source (Ctrl+U) Q1 raw
✅ ❌
DevTools: Elements / Q2 rendered
Inspect
✅ ❌
DevTools: Console Q2 errors, quick
checks
✅ ❌
DevTools: Network Q1 + Q2 status
codes, slow files
✅ ❌
JavaScript switched "What if rendering
off fails?"
✅ ✅
2. Google Search Console: URL Q3 (best single
Inspection tool)
✅ ✅
Search Console: Page Q3 site-wide
indexing report
Level Tool Free? Needs site Answers
ownership?
✅ ✅
Search Console: Crawl Q3 crawling side
stats + robots.txt
report
✅ ❌
Rich Results Test Q3 rendered
HTML for any site
✅ ❌
PageSpeed Insights Speed, lazy
loading, LCP
✅ ❌
site: search with "Is this text in the
quoted text index?"
❌
3. Site Screaming Frog SEO Free up to Raw vs rendered
crawlers Spider 500 URLs across the whole
site
✅ ❌
4. curl Q1 raw, headers,
Command status codes
line
✅ ❌
5. Social Facebook Sharing OG tags (Part 4)
Debugger, LinkedIn
Post Inspector

### Level 1: Browser tools
󾠮
View Source (raw HTML)
How: Right-click → View page source, or Ctrl+U (Mac: Cmd+Option+U). On mobile, type
view-source: before the URL in Chrome.
What it shows: exactly what the server sent, before any JavaScript ran. This is the recipe
card.
What to search for (Ctrl+F) on the SweetCrumb cake page:
✅ ❌
Search for Good Bad
Found in and Only in , or not at all
Chocolate Truffle <h1> <title>
body
✅ ❌
Search for Good Bad
₹ 850 Found Missing (price added by JS)
(a review Found Missing (reviews fetched on
Best truffle cake
line) click, Part 3)
Appears once, unique Twice, or generic "SweetCrumb
<title
Bakery"
canonical Once, clean URL Homepage URL, or twice
❌
Not found (on pages Found
noindex
to rank)
Found, with price 850 Missing or mismatched
application/ld+json
Found Missing (WhatsApp preview
og:image
blank)
Found Missing ("Load more" is a button
href="/cakes?page=2"
only)
— Present and empty = CSR app
<div id="root"></div>
⚠
⚠
Common confusion: View Source never changes, even after JavaScript runs. That's
exactly why it's useful.
󾠯
DevTools: Elements / Inspect (rendered HTML)
How: Right-click → Inspect, or F12 → Elements tab.
What it shows: the live page after JavaScript has built it. This is the finished cake.
👉
The key test: anything you find in Elements but not in View Source was added by
JavaScript, so Google sees it only after rendering.
Found in View Found in Meaning
Source? Elements?
✅ ✅
Safe: Google sees it on the first read
❌ ✅ ⚠
Added by JS: depends on rendering
Found in View Found in Meaning
Source? Elements?
✅ ❌
JS removed it (watch for removed content or
changed tags)
❌ ❌
Never on the page: visitor must click or type
❌
for it
󾠰
DevTools: Console (errors and quick checks)
How: F12 → Console tab. Red lines are errors.
What to look for:
❌
Red errors such as Uncaught TypeError: Cannot read properties of null
(one error can blank an app, Part 3)
❌
Failed to load resource: 404 for JS/CSS files
⚠
Blocked by CORS policy (an API refusing requests)
Handy copy-paste checks (paste into the Console on any page):
✅
Count SEO tags in the rendered page (Part 4)
['title', 'link[rel=canonical]', 'meta[name=robots]',
'meta[name=description]',
'script[type="application/ld+json"]']
.forEach(s => console.log(s, document.querySelectorAll(s).length));
Expect: title 1, canonical 1, description 1, robots 0 or 1.
✅
Is this text in the RAW HTML or only the rendered page?
const text = 'Best truffle cake'; // change this
fetch(location.href).then(r => r.text()).then(raw => {
console.log('In raw HTML: ', raw.includes(text));
console.log('In rendered page:', document.body.innerText.includes(text));
});
✅
Find images with no real src (old lazy loading, Part 3)
[...document.images]
.filter(img => !img.getAttribute('src') || img.src.includes('placeholder')
|| img.dataset.src)
console.log('⚠',
.forEach(img => img.outerHTML.slice(0, 120)));
✅
List links Google can't follow
document.querySelectorAll('[onclick]:not(a), a:not([href]),
a[href^="javascript:"], a[href^="#"]')
console.log('⚠',
.forEach(el => el.outerHTML.slice(0, 100)));
󾠱
DevTools: Network (status codes and slow files)
How: F12 → Network tab → refresh the page.
Column / check What to look for
Status on the first row (the page for real pages, for missing cakes,
200 404 301
itself) for moved pages
Red rows Files that failed to load
Time column API calls taking several seconds (Part 3, slow
scripts)
Filter Fetch/XHR Shows API calls; if the cake data arrives here,
content is JS-built
Doc filter + Response tab Another way to see raw HTML
👉
Soft 404 test (Part 2): open sweetcrumb.in/cakes/no-such-cake . If the first row
❌
shows 200 but the page says "Not found", that's a soft 404 .
󾠲
Switch JavaScript off
This shows "what Google gets if rendering fails or is delayed".
How (Chrome): F12 → Ctrl+Shift+P → type Disable JavaScript → Enter → refresh.
(Undo with Enable JavaScript , or by closing DevTools.)
Result Meaning
✅
Page looks nearly the same, cakes and prices SSR/SSG, safe
visible
✅
Text is there but no styling or sliders Fine for SEO
❌
Blank white page or "You need to enable CSR, fully dependent on rendering
JavaScript"
⚠
Menu visible but no reviews or prices Partly JS-built
⚠
Google does run JavaScript, so a blank page here isn't automatically fatal. It means the
site has no safety net.

### Level 2: Google's own tools
󾠳
URL Inspection (Search Console): the most important tool
This is the only tool showing what Google itself has for your page. It needs the site
verified in Search Console.
How: Search Console → paste the URL into the top search bar.
It has two views:
View Shows Use it for
Indexed version What Google has stored from its "Why isn't my page
(default) last crawl showing?"
Live test (click Test live What Google sees right now "Did my fix work?"
URL)
What to read, step by step:
Section What to check on the SweetCrumb cake page
✅,
Page indexing "Page is indexed" or the reason it isn't
Crawl → Crawl allowed? Yes (otherwise robots.txt blocks it)
Crawl → Page fetch Successful
Section What to check on the SweetCrumb cake page
Indexing allowed? Yes (otherwise a noindex was found)
User-declared canonical
https://sweetcrumb.in/cakes/chocolate-
truffle
✅
Google-selected canonical Should be the same . If different, Google
disagrees (Part 4)
View crawled page / View tested page The rendered HTML. Ctrl+F for ₹ 850 and a
→ HTML review line
→ Screenshot (live test only) Should look like the real page, not blank or grey
boxes
→ More info → Page resources Any file "Couldn't be loaded" or "Blocked by
robots.txt" (Part 3)
→ More info → JavaScript console Errors Googlebot hit while rendering
messages
→ More info → HTTP response Status code and headers, including any
X-
Robots-Tag: noindex
Enhancements Product / Breadcrumb structured data detected
and valid
👉
After fixing a page, run Test live URL, confirm it looks right, then click Request
indexing. There's a daily limit, so use it for important pages, not all 60 cakes. Use the
sitemap for bulk changes.
⚠
"Page resources couldn't be loaded" sometimes lists minor files (analytics, fonts) that
Google skipped on purpose. Worry only about files that build content or layout.
󾠴
Rich Results Test: rendered HTML for any site
Where: search "Rich Results Test" (search.google.com/test/rich-results)
Why it matters: it uses Google's real rendering, shows the rendered HTML and a
screenshot, and works on any URL, including competitors and client sites you haven't
been given access to yet.
Use How
Check structured data Enter the URL → see Product, Breadcrumb, etc.
✅ ❌
detected / with errors
See rendered HTML View tested page → HTML tab
See the screenshot View tested page → Screenshot
Find JS errors and blocked files View tested page → More info
Mobile vs desktop Toggle the crawler (smartphone is default)
👉
Sales tip for SkyUp: run a prospect's product page through the Rich Results Test
before a pitch. A blank screenshot or "No items detected" is a concrete, visual problem to
show them.
Schema Markup Validator (validator.schema.org) checks if your JSON-LD is valid
Schema.org, but not whether Google will show a rich result. Use the Rich Results Test for
Google eligibility.
󾠵
Page indexing report (Search Console)
Where: Search Console → Indexing → Pages
This shows why pages aren't indexed, across the whole site. Rendering-related reasons:
Reason shown Likely cause (lesson) First check
Excluded by 'noindex' tag noindex in raw HTML, View Source for noindex
template, plugin or staging
leftover (Part 4)
Soft 404 App shows "not found" with Network tab status; URL
200, or an empty JS page Inspection screenshot
(Part 2)
Blocked by robots.txt robots.txt too strict (Part 3) robots.txt report
Duplicate, Google chose Canonical conflicts or JS- URL Inspection canonical
different canonical than changed canonical (Part 4) fields
user
Reason shown Likely cause (lesson) First check
Alternate page with proper Usually fine (e.g. ?utm_ Confirm the canonical is
canonical tag versions) intended
Crawled – currently not Thin or empty rendered Rendered HTML: is the
indexed content, low quality, or content really there?
duplicate
Discovered – currently not Google knows the URL but Internal links, sitemap,
indexed hasn't crawled it yet (Stage server speed
2)
Page with redirect Normal for redirected URLs Make sure redirects point
to the right page
👉
Click any reason → click an example URL → Inspect URL. That moves you from "site-
wide problem" to "proof on one page".
󾠶
Crawl stats and robots.txt report
Where: Search Console → Settings → Crawl stats / robots.txt
Report What to check
(✅
Crawl stats → By file type JavaScript and CSS being fetched means not
blocked)
Crawl stats → By response Spikes in 404, 5xx or "robots.txt not available"
Crawl stats → Average response time Slow server = slower crawling and rendering
robots.txt report The robots.txt Google last fetched, and any errors
🔟
PageSpeed Insights
Where: pagespeed.web.dev
Section Rendering link
Field data (real Chrome users) How real visitors experience the page
LCP (Largest Contentful Paint) Hero image lazy-loaded or slow API? (Part
3)
Section Rendering link
CLS (layout shift) Images missing width / height (Part 3)
Diagnostic: "Largest Contentful Paint image was Remove from the hero
loading="lazy"
✅
lazily loaded"
Diagnostic: "Reduce unused JavaScript" / Heavy JS slows rendering
"Reduce JavaScript execution time"
Diagnostic: "Avoid an excessive DOM size" Huge pages render slowly
󾠮󾠮
site: search with quoted text
A quick, rough check: "Is this exact JS-loaded text in Google's index?"
site:sweetcrumb.in "Best truffle cake in Malleshwaram"
Result Meaning
✅
Your cake page shows up Google indexed the review text
⚠
Nothing found Maybe not indexed, or Google just chose not to
show it. Confirm with URL Inspection
⚠
Treat site: as a hint, not proof. Results counts are rough estimates.

### Level 3: Site-wide crawler
󾠮󾠯
Screaming Frog SEO Spider (with JavaScript rendering)
URL Inspection checks one page. Screaming Frog checks every page and can compare
raw vs rendered for all of them. The free version covers up to 500 URLs, which is enough
for most small SkyUp clients.
Setup for rendering checks:
1. Configuration → Spider → Rendering → choose JavaScript
2. Configuration → Spider → Crawl → tick Store HTML and Store Rendered HTML
3. Set the user-agent to Googlebot (Smartphone)
4. Enter https://sweetcrumb.in → Start
What to look at:
Tab / column Finds
JavaScript tab Pages where content, links, titles or canonicals
exist only after rendering
Page Titles → Duplicate / Missing Generic JS titles (Part 4)
Canonicals → Canonicalised / Multiple Homepage-for-everything or duplicate canonicals
Directives → Noindex Accidental noindex
Response Codes → Blocked by Blocked CSS/JS/API (Part 3)
robots.txt
Response Codes → Client error (4xx) Broken links
Bottom panel → View Source Side-by-side raw vs rendered for the selected
page
Images → Missing alt text Part 3 lazy-image cleanup
👉
Compare two crawls: run once with Text Only rendering and once with JavaScript. If
the JS crawl finds many more pages, your links are JS-built (Part 3 "Load more" problem).

### Level 4: Command line
󾠮󾠰
curl : the raw truth, including headers
curl fetches a page like a very simple bot: no JavaScript, no cookies. It's available on
Mac, Linux and Windows 10+ (in PowerShell, type curl.exe ).
✅
Check status code and headers (look for X-Robots-Tag )
curl -sI https://sweetcrumb.in/cakes/chocolate-truffle
Expected: HTTP/2 200 and no x-robots-tag: noindex .
✅
Soft 404 test
curl -s -o /dev/null -w "%{http_code}\n" https://sweetcrumb.in/cakes/no-such-
cake
✅ ❌
Expected: 404 . If it says 200 , that's a soft 404.
✅
Follow redirects and see where they land
curl -sL -o /dev/null -w "%{http_code} → %{url_effective}\n"
http://sweetcrumb.in/cakes/choco-truffle
✅
Grab the SEO tags from raw HTML (Mac/Linux)
curl -s https://sweetcrumb.in/cakes/chocolate-truffle \
| grep -iE '<title|rel="canonical"|name="robots"|og:image|ld\+json'
On Windows PowerShell:
curl.exe -s https://sweetcrumb.in/cakes/chocolate-truffle | findstr /i "title
canonical robots og:image ld+json"
✅
Fetch with Googlebot's user-agent (to spot server-side differences)
curl -s -A "Mozilla/5.0 (compatible; Googlebot/2.1;
+http://www.google.com/bot.html)" \
https://sweetcrumb.in/cakes/chocolate-truffle | grep -i '<title'
⚠
This pretends to be Googlebot, but it isn't Google. The request doesn't come from
Google's IP addresses, so firewalls and geo-rules treat it differently. For the real view,
always use URL Inspection.
󾠮󾠱
Social preview debuggers (from Part 4)
Tool Shows
Facebook Sharing Debugger What Facebook and WhatsApp-style previews
read (raw HTML only)
LinkedIn Post Inspector LinkedIn preview
👍
Send the link to yourself on The real-world result
WhatsApp

### Which tool for which problem
Problem (Part) Fastest check Proof from Google
Content behind clicks Console "raw vs rendered" URL Inspection → HTML
(3) snippet
Problem (Part) Fastest check Proof from Google
Load more / infinite Open ?page=2 directly; links Screaming Frog JS vs text crawl
scroll (3) snippet
Pop-ups hiding JavaScript off URL Inspection screenshot
content (3)
Lazy images (3) Lazy-image snippet; URL Inspection screenshot
PageSpeed diagnostic
Slow/failing scripts (3) Console errors; Network URL Inspection → More info → JS
time column console
Blocked CSS/JS (3) robots.txt file URL Inspection → Page resources;
robots.txt report
Pincode/login gates JavaScript off; incognito URL Inspection screenshot
(3) window
JS titles / duplicates Tag-count snippet; View Screaming Frog Page Titles
(4) Source
Canonical conflicts View Source vs Elements URL Inspection: user vs Google-
(4) selected canonical
noindex in raw HTML curl -sI + View Source Page indexing → Excluded by
(4) noindex
Structured data (4) View Source for ld+json Rich Results Test
OG tags (4) View Source for og: Sharing Debugger / WhatsApp
Soft 404 (2) status code Page indexing → Soft 404
curl
Hash URLs (2) Look at the address bar for Page indexing (pages missing
 #/ entirely)

### The 15-minute rendering audit (for a new SkyUp client)
Use one homepage, one category page and one product/service page.
Step Minutes Do this Note down
1 2 View Source on all 3 pages Is the main content in raw HTML?
Any noindex ? Title/canonical OK?
2 2 Disable JavaScript and reload Blank, partial or complete?
3 2 Console snippets: tag count + Duplicates? JS-only content?
raw-vs-rendered for one key
sentence
4 2 Network tab + curl on a fake Real 404 or soft 404?
URL
5 3 Rich Results Test on the product Screenshot OK? Structured data
page detected? Errors?
6 2 URL Inspection (if you have Indexed? Canonical agreement?
access) Blocked resources?
7 1 Open robots.txt Any /wp-content/ , /assets/ ,
/_next/ or API blocks?
8 1 Send the product URL to yourself Preview has photo and title?
on WhatsApp
👉 ✅ ⚠ ❌
Turn the notes into a simple / / table per page. That becomes the "Technical
Rendering Check" section of a SkyUp audit or proposal.

### Retired tools (don't follow old tutorials)
Old tool Status Use instead
❌
Mobile-Friendly Test Retired (Dec Lighthouse / PageSpeed Insights,
2023) URL Inspection
❌
cache: operator / Google Removed URL Inspection → View crawled page
cached page (2024)
❌
robots.txt Tester (old Search Retired (2023) robots.txt report in Search Console
Console) settings
❌
Fetch as Google Replaced long URL Inspection
ago
Old tool Status Use instead
❌
Structured Data Testing Tool Replaced Rich Results Test + Schema Markup
Validator

### Summary: the whole part in one table
Question Best free tool
What did the server send? View Source,
curl
What did the browser build? DevTools Elements + Console
Does it survive without JavaScript? Disable JavaScript
What did Google see right now? URL Inspection live test (or Rich Results Test
without access)
What did Google store? URL Inspection indexed version
Why aren't pages indexed? Page indexing report
Is the whole site affected? Screaming Frog with JS rendering
Is it fast enough to render well? PageSpeed Insights

### Part 6 checklist
I can find any key sentence in View Source and know what it means when I can't
I compare View Source vs Elements to spot JS-added content and tags
I run the JavaScript off test on every new client site
I keep the 4 Console snippets handy (tag count, raw vs rendered, lazy images, bad
links)
I check the status code of a fake URL (real 404, not soft 404)
I use URL Inspection: indexed vs live, screenshot, HTML, Page resources, JS console,
both canonicals
I use Request indexing only after a successful live test, and only for key pages
I use the Rich Results Test for sites I don't own and for structured data
I review the Page indexing report monthly and inspect example URLs for each reason
I check Crawl stats to confirm JS/CSS are being fetched
I run Screaming Frog with JavaScript rendering for site-wide comparisons
I use curl -sI to catch X-Robots-Tag headers and redirect chains
I check social previews with the Sharing Debugger or WhatsApp
I ignore tutorials that rely on retired tools
👉
One-line takeaway: View Source shows the recipe card, Inspect shows the finished
cake, and URL Inspection shows what the inspector actually photographed. Always
compare at least two before deciding there's a problem.

## Part 7: Extras (glossary, common mistakes, monthly routine)

### The big idea: the bakery's notebook
A good bakery keeps a small notebook: the words everyone must know, the mistakes that
ruined cakes before, and a routine for checking the ovens. This part is that notebook for
rendering.

### A. Glossary
Grouped so related words sit together.
Core rendering words
Term Simple meaning Bakery analogy
Rendering Running the page's code to build Baking the cake from the
what people actually see recipe
Raw HTML What the server sends, before The recipe card
JavaScript runs
Rendered HTML The page after JavaScript has The finished cake on the
(DOM) built it counter
DOM The browser's live "tree" of The cake as it stands now,
everything on the page layer by layer
Web Rendering Google's system that renders Google's own test kitchen
Service (WRS) pages using a current version of
Chrome
Term Simple meaning Bakery analogy
Two-step indexing Google reads raw HTML first, Reading the recipe now,
then renders later baking it later
Render queue The waiting line of pages waiting Orders waiting for the oven
to be rendered
Hydration JavaScript "waking up" server- Adding candles to a cake
sent HTML so buttons work that's already baked
Ways sites are built (Part 2)
Term Simple meaning Bakery analogy
CSR (Client-Side Browser builds the page from A DIY kit: the customer
Rendering) an empty shell assembles it at home
SSR (Server-Side Server builds full HTML for Baked fresh to order
Rendering) every request
SSG (Static Site Pages built once, ahead of Baked in the morning, sitting
Generation) time in the display
ISR (Incremental Static Pre-built pages that refresh Display cakes replaced every
Regeneration) on a timer hour
SPA (Single Page One page that swaps content One counter where the cake
Application) with JS instead of loading new changes in front of you
pages
Server component / Next.js parts that run on the Kitchen work vs counter work
client component server vs in the browser
"use client" Marks a Next.js file to run in Sending that job to the
the browser counter
Hash URL ( /#/cakes ) URL where everything after All orders written on one
is ignored by Google ticket
 #
Problem words (Parts 2–4)
Term Simple meaning Bakery analogy
Soft 404 Page says "not found" but the server An empty box labelled "Chocolate
says "200 OK" Truffle"
Interstitial Pop-up covering the page content A staff member blocking the door
with a pamphlet
Lazy loading Loading images or content only Bringing out cakes only when
when they're about to be seen someone walks up
Infinite scroll More content loads automatically as A conveyor belt that only moves
you scroll when you walk along it
Cloaking Showing Google different content Showing the inspector a different
than visitors (a violation) cake than customers get
Timeout The renderer gives up waiting The inspector leaves before the
oven finishes
Error React code that catches crashes so A tray that catches one fallen cake
Boundary one broken part doesn't blank the so the shelf survives
page
Tag and signal words (Part 4)
Term Simple meaning Bakery analogy
Canonical "This URL is the main copy" The master recipe card
Meta robots / Instructions not to index a page A "Not for display" sign
noindex
X-Robots-Tag Same as meta robots, but sent in The sign stuck on the delivery
the HTTP header van, not the box
Structured data Machine-readable facts about The nutrition label
(JSON-LD) the page
Rich result A search result with extras like A cake shown in a glass case
stars or price instead of a shelf
Term Simple meaning Bakery analogy
Open Graph (OG) Tags for social media and The photo in your WhatsApp
tags WhatsApp previews catalogue
hreflang Tells Google which language English and Kannada menus
version is which
HTTP status code The server's reply number: 200 The counter's answer: "here it is"
OK, 301 moved, 404 not found / "moved" / "we don't have it"
Speed words (Parts 3 & 6)
Term Simple meaning Bakery analogy
LCP (Largest Contentful Time until the biggest thing Time until the main cake is
Paint) (often the hero image) visible
appears
CLS (Cumulative Layout How much the page jumps Cakes sliding around on the
Shift) while loading shelf
INP (Interaction to Next How fast the page reacts to How fast staff respond when
Paint) taps and clicks you point at a cake
/ Ways to load scripts without Preparing decorations
defer async
blocking the page without stopping the oven
fetchpriority="high" "Load this image first" Putting the star cake in the
window first
Tool words (Part 6)
Term Simple meaning
URL Inspection Search Console tool showing Google's view of
one URL
Live test vs indexed version What Google sees now vs what it has stored
User-declared vs Google-selected Your choice vs Google's choice
canonical
Term Simple meaning
Rich Results Test Google's renderer for any public URL, plus
structured data checks
Page indexing report Search Console list of indexed / not-indexed
pages and reasons
Screaming Frog Desktop crawler that can compare raw vs
rendered across a site
curl Command-line tool to fetch raw HTML and
headers

### B. The 20 most common rendering mistakes
Grouped by how much damage they do.
🔴
Critical: can wipe pages or the whole site out of Google
❌ ✅
 # Mistake Where it happens Fix Spot it with
1 "Discourage search WordPress Untick it in Settings View Source →
engines" left ticked → Reading noindex
after launch
2 noindex in raw Apps, templates Decide on the curl , View
HTML, "removed" server Source
by JS
3 Staging copied to Any Launch checklist Page indexing
live with noindex or (below) report
robots.txt
Disallow: /
4 Homepage App templates Per-page canonical URL
canonical on every from the server Inspection
page canonical
fields
5 CSS/JS/API blocked Old WordPress, Allow all assets URL
in robots.txt custom sites Inspection →
Page
resources
❌ ✅
 # Mistake Where it happens Fix Spot it with
6 Whole public site is React/Vue/Angular SSR/SSG for public JavaScript off
plain CSR pages → blank
7 Hash URLs Old SPAs BrowserRouter , Address bar
( ) real paths
/#/cakes
🟠
Serious: content or pages Google misses
❌ ✅
 # Mistake Fix Spot it with
8 Reviews or details fetched Put text in HTML; Raw-vs-rendered
only on click <details> snippet
9 "Load more" with no real + Open directly
<a href="?page=2"> ?page=2
URLs self-canonical
10 Products hidden until a Show by default; pincode JavaScript off; URL
pincode or city is entered only for delivery Inspection screenshot
11 Geo-IP redirects Suggest, don't force curl from outside India
/ URL Inspection
12 "Delay JS until interaction" Delay only third-party URL Inspection
delaying content scripts extras screenshot
13 Soft 404s (200 status on "not Real 404 or noindex status code
curl
found")
14 One JS error blanks the page , Error Console; URL Inspection
try/catch
Boundary, SSR JS messages
🟡
Moderate: weaker results, lost rich snippets or traffic
❌ ✅
 # Mistake Fix Spot it with
15 Same title on every page (set Unique server-printed titles Screaming Frog
by JS later) duplicate titles
16 Two titles / canonicals / One owner per tag Tag-count snippet
Product schemas
❌ ✅
 # Mistake Fix Spot it with
17 Structured data price ≠ Generate both from the Rich Results Test
visible price same data
18 OG tags added by JS (blank Raw HTML WhatsApp / Sharing
WhatsApp preview) Debugger
19 Hero image lazy-loaded eager + PageSpeed
diagnostic
fetchpriority="high"
20 Full-screen mobile pop-up on Small banner, or delay it Your phone
page load
👉
Pattern behind all 20: something important was left for JavaScript, a click, or a later
moment instead of being in the raw HTML from the start.

### C. The rendering-health routine
A bakery checks its oven temperature every day, cleans it weekly, and services it every
few months. Do the same for each SkyUp client site.
Weekly (5 minutes per site)
Check Tool Looking for
Page indexing Search Console → Sudden drop in indexed pages, spike in
overview Pages "Excluded by noindex" or "Soft 404"
Email alerts Search Console New indexing or structured-data issues
messages
One key page Rich Results Test Screenshot still looks right; Product still
detected
Monthly (20–30 minutes per site)
 # Task Tool Pass condition
1 Review every "not Page indexing report No unexpected noindex,
indexed" reason soft 404, robots block or
canonical disagreement
 # Task Tool Pass condition
2 Inspect 3 important URLs URL Inspection live test Indexed, canonicals agree,
(home, top category, top screenshot OK, no blocked
product) key resources
3 Check structured data Search Console → No new errors; valid item
reports Enhancements / counts stable
Shopping
4 Crawl stats Settings → Crawl stats JS/CSS fetched; no 5xx
spikes; response time
steady
5 robots.txt robots.txt report + open No new blocks on assets or
the file content APIs
6 Speed PageSpeed Insights / LCP and CLS not getting
Core Web Vitals report worse
7 Raw vs rendered on 1 View Source + Console Price, reviews, title,
product page snippets canonical, JSON-LD all in
raw HTML; one of each tag
8 Soft 404 test a fake URL Returns 404
curl
9 Social preview WhatsApp a product link Photo + title appear
Quarterly (1–2 hours per site)
Task Tool
Full-site crawl with JavaScript rendering Screaming Frog
Compare text-only crawl vs JS crawl page counts Screaming Frog
Review all plugins / dependencies added since last WordPress plugins list /
quarter package.json
Re-run the 15-minute audit from Part 6 Browser + Google tools
✅/⚠/❌
Update the client's rendering scorecard Your report template
After every release, redesign or plugin change (the most important one)
Most rendering disasters happen on launch day, not slowly.
✅
Release-day check Why
View Source: no noindex on live pages Staging leftovers
robots.txt isn't Disallow: / Staging leftovers
Canonicals point to the live domain, not staging Copied config
Title and canonical appear once each New plugin or component duplicates
JavaScript off: key content still visible New code moved content to the client
Console: no red errors New script broke the page
Fake URL returns 404 New routing setup
URL Inspection live test on 3 key pages Google's real view
Rich Results Test on a product page Schema still valid
WhatsApp preview OG tags survived
Resubmit sitemap if URLs changed Faster rediscovery
👉
SkyUp process tip: make this release-day table a mandatory sign-off step before any
client site goes live or gets a major update. It costs 15 minutes and prevents the most
expensive mistakes.

### D. Stage 3 on one page
Part Core lesson One-line rule
Overview Google builds pages like a Rendering is extra work Google
browser, but later and with limits may delay
1. Raw vs rendered Recipe card vs finished cake; the Important things belong in the
two-step process raw HTML
2. How sites are CSR, SSR, SSG, hydration, ISR; Public pages should be SSR or
built hash URLs; soft 404s SSG
Part Core lesson One-line rule
3. What breaks Clicks, scroll, pop-ups, lazy Google never clicks, scrolls,
rendering loading, slow scripts, blocks, types, waits forever or says yes
gates
4. JS and SEO tags Printed label vs sticker SEO tags on the printed label;
never contradict it
5. Coding level WordPress add-ons, React shells, Fix the platform's typical trap
Next.js misuse
6. Testing tools Server sent → browser built → Compare at least two views
Google saw before deciding
7. Extras Glossary, mistakes, routine Check monthly, and always on
release day

### Part 7 checklist (Stage 3 completion)
I can explain every glossary term in one sentence with an analogy
I can name the 7 critical mistakes and how to spot each one in under a minute
I know which mistakes are critical vs serious vs moderate, so I can prioritise client
fixes
I have a weekly 5-minute check set up for each client site
I have a monthly 9-step routine and a quarterly full crawl planned
The release-day checklist is part of SkyUp's launch sign-off
I can summarise all of Stage 3 using the one-page table
✅ ⚠ ❌
I can run the 15-minute audit (Part 6) and turn it into a / / scorecard for a
proposal
👉
One-line takeaway for all of Stage 3: Google is a fussy inspector who reads the recipe
first, bakes it later, and never clicks, scrolls, types or waits. Put everything that matters on
the recipe card.
