# How Google Crawls Your Website: The Complete Guide
Nov 9, 2026 · @Umesha U S
This guide keeps every lesson exactly as we learned it in chat, in the same order, step by
step. Extra material that was not in the chat is added and marked Extra, so you can see
what is new. It continues the Discovery guide: Discovery put your page's address in
Googlebot's diary, and Crawling is the visit itself. The running example is SweetCrumb
Bakery (sweetcrumb.in), a small bakery website in Bengaluru.

## Part 1: Stage 2, Crawling (how Google visits your page)

### The simple idea
In Discovery, the delivery boy (Googlebot) wrote your shop's address in his diary.
Crawling is the actual visit. He walks to your shop, knocks on the door, and picks up
everything you hand him: the page content, the photos, the design files. Then he carries it
back to Google.
Finding the address and actually visiting are two different things. Many pages are
discovered but visited late, rarely, or never. Crawling is about making the visit easy, fast
and worthwhile.
Extra, Discovery and Crawling side by side:
Stage 1: Discovery Stage 2: Crawling
Question Does Google know this address Can Googlebot fetch what is at this
exists? address?
Bakery The address is written in the The delivery boy knocks and looks
comparison diary inside
What you control Links, sitemap, structure robots.txt, status codes, server
speed
What can go Orphan pages, JavaScript-only A locked gate, wrong answers, a
wrong links slow door

### What happens during one visit (step by step)
Let's follow Googlebot visiting sweetcrumb.in/cakes/eggless-cakes/ :
1. Picks the address from its "visit later" list (built during Discovery)
2. Reads the notice at the gate first: a file called robots.txt . It says which parts of the
shop visitors may enter.
3. Knocks on the door: it asks your server (the computer where your website lives) for
the page
4. The server answers with:
a status code, a short number that means "here you go," "we moved," or "nothing
here"
the page's HTML
5. Reads the HTML, collects all the new <a href> links, and adds them to the list. This is
how Crawling feeds back into Discovery.
6. Also fetches the CSS, JavaScript and images the page needs, so it can see the page
properly later (Stage 3)
7. Decides when to come back, depending on how often your page changes and how
important it seems

### 4 things that can stop or slow the visit
1. The gate is locked (robots.txt)
robots.txt is a notice at your shop gate:
User-agent: *
Disallow: /admin/
This says: "All robots, please don't enter the /admin/ room." That's fine; nobody needs your
admin pages in Google.
❌
The famous mistake:
User-agent: *
Disallow: /
That single / means "don't enter anything." It often happens when a developer blocks
robots while building the site and forgets to remove the block at launch. The whole
website then disappears from Google over time.
2. The door answers wrongly (status codes)
When Googlebot knocks, the server replies with a number. These are the important ones:
Code Meaning Bakery comparison Good or bad?
✅
200 OK, here's the Door opens, the shop is What every real page should
✅
page open return
✅
301 Moved "We've moved to 8th Fine, when you really moved a
permanently Cross" notice page
⚠
302 Moved "Closed today, use the Only for short-term moves
temporarily other branch"
⚠
404 Not found Empty plot, shop is gone Normal for deleted pages,
bad if your links point there
✅
410 Gone forever Shop closed for good Fine for removed products
❌
500 Server error Shop on fire, nobody can Bad, Google slows its visits
open the door
✅
503 Temporarily "Closed for renovation, Right signal during
unavailable come back later" maintenance
👉
The sneaky one, "soft 404": a page shows "Sorry, this cake is out of stock" but the
server still says 200 OK. Google gets confused about whether the page really exists.
3. The shopkeeper is slow (server speed)
If your server takes a long time to answer, or often shows errors, Googlebot thinks: "This
shop is struggling; I'll visit less so I don't overload it."
Example: SweetCrumb is on very cheap shared hosting. Every page takes 6 seconds to
answer. Googlebot visits fewer pages per day, and the new Diwali page waits longer to be
visited.
✅
A fast, reliable server = more visits.
4. Too many "we moved" notices (redirect chains)
A → B → C → D: the delivery boy is told "we moved" three times. Googlebot follows only a
limited number of steps before giving up, and every extra step wastes time.
✅
Always redirect, and link, straight to the final address.

### Crawl budget: the delivery boy's time limit
Google doesn't have unlimited time for each website. Crawl budget = how many pages
Googlebot is willing and able to visit on your site in a given period.
It depends on two things:
How much your server can handle (fast and healthy → more visits)
How much Google wants your pages (popular, fresh, important → more visits)
👉
Honest truth: for a small site like SweetCrumb with 50–500 pages, crawl budget is
rarely a problem. Google can easily visit everything. It becomes serious for big sites with
thousands of pages, especially shops where filters create endless URLs.
What wastes crawl budget:
❌
Duplicate URLs ( ?sort=price , ?color=pink , mixed http/www)
❌
Broken links and redirect chains
❌
Endless filter and calendar pages
❌
Slow or error-prone server

### An important truth: blocking ≠ hiding
Many people think: "If I block a page in robots.txt, it won't appear in Google." Not true.
robots.txt only says "don't enter." If other pages link to that address, Google may still
show the bare address in results, without any description, because it knows the address
exists but couldn't read the page.
You want Use Stage
Google should not visit a section Disallow Crawling
robots.txt
(admin, cart, filter pages)
Google should not show a page in tag on the page (and allow Indexing
noindex
results crawling so Google can see that tag)
👉
This mix-up is one of the most common technical SEO mistakes. We'll learn
noindex
properly in Stage 4.

### Two more things to know
Googlebot mostly visits as a smartphone. That's why your mobile version matters so
much (same as in Discovery).
Googlebot doesn't log in or fill forms, and it doesn't keep cookies like a normal visitor.
Anything behind a login stays private, which is good for member pages.

### How to see Googlebot's visits
Search Console → Settings → Crawl stats: how many requests per day, average
response time, and which status codes Google received
Search Console → URL Inspection → "Test live URL": Google fetches the page right
now and tells you whether it could crawl it
Search Console → Indexing → Pages: shows pages blocked by robots.txt, 404s, server
errors and redirects

### Practical checklist for Stage 2
✅
1. Open and make sure it does not contain
yoursite.com/robots.txt Disallow: /
✅
2. Block only truly useless areas (admin, cart, checkout, internal search results)
✅
3. Every real page returns 200 OK
✅
4. Moved pages use 301, pointing straight to the final address (no chains)
✅
5. Deleted pages return 404 or 410, and none of your own links point to them
✅
6. Out-of-stock or empty pages don't pretend to be normal pages (no soft 404s)
✅
7. Your server answers quickly and rarely shows 5xx errors
✅
8. Use 503 during maintenance, not 404 or 200
✅
9. Don't use robots.txt to hide pages from search results; use noindex (Stage 4)
✅
10. Check Crawl stats in Search Console once a month

### One-line summary
Crawling = Googlebot actually visiting your page. It must be allowed in (robots.txt), get a
correct answer (status codes), and get it quickly (server speed). Only then can it carry
your page back to Google.

## Part 2: robots.txt in detail

### The simple idea
is a notice board at your shop's gate. Before Googlebot enters any page, it
robots.txt
reads this board first:
"Welcome! You may visit the shop. Please don't enter the storeroom or the cash
counter. Here's a map of all our shelves."
It doesn't lock anything. It's a polite request that good robots like Googlebot and Bingbot
follow. Bad robots, such as spam scrapers, can simply ignore it.

### Where it lives
✅ ❌
Rule Correct Wrong
In the root folder sweetcrumb.in/robots.txt sweetcrumb.in/files/robots.txt
Exact name, robots.txt Robots.txt , robot.txt ,
lowercase robots.TXT
A plain text file Saved as .txt A Word file or an HTML page
One file per See below —
website address
Each version of the address needs its own file:
https://sweetcrumb.in/robots.txt → covers sweetcrumb.in
https://shop.sweetcrumb.in/robots.txt → covers shop.sweetcrumb.in
(separate!)
https://blog.sweetcrumb.in/robots.txt → covers blog.sweetcrumb.in
(separate!)
👉
If SweetCrumb opens an online shop at shop.sweetcrumb.in , the main site's
robots.txt does not cover it.

### The format: only 4 rule words
User-agent: *
Disallow: /admin/
Allow: /admin/help/
Sitemap: https://sweetcrumb.in/sitemap.xml
Word Meaning Bakery comparison
User- Which robot this rule is for ( * = all robots) "Notice for all delivery boys"
agent:
Disallow: Don't enter this path "Don't enter the storeroom"
You may enter this path (used for "Except the help desk inside
Allow:
exceptions) it"
Sitemap: Where the map of pages is "Here's our shop map"
 # A comment for humans; robots ignore it A sticky note for staff
Format rules:
One rule per line
Rule word, then a colon : , then the value
A line starts a group; the Allow and Disallow lines under it belong to that
User-agent
group
Leave a blank line between groups (for readability)

### A complete example for SweetCrumb
 # robots.txt for sweetcrumb.in
 # Rules for all search engine robots
User-agent: *
 # Admin area: no use in Google
Disallow: /admin/
 # Shopping cart and checkout: private, personal pages
Disallow: /cart/
Disallow: /checkout/
 # Internal search result pages: endless, low-value duplicates
Disallow: /search
 # Sort and filter versions of the same product lists
Disallow: /*?sort=
Disallow: /*?color=
 # Map of all good pages
Sitemap: https://sweetcrumb.in/sitemap.xml
Why each line:
Line Why we block it
/admin/ Staff-only area, no value to searchers
/cart/ , /checkout/ Every visitor's cart is different; useless in search
results
/search Someone searching "chocolate" on your site
creates /search?q=chocolate . There are endless
versions, all duplicates.
, The same cakes in a different order; wastes crawl
?sort= ?color=
budget
Everything else (home, cakes, cookies, blog, contact) is allowed by default. You don't
need to write for pages you want visited.
Allow:

### How paths match (this is where mistakes happen)
Rule 1: Matching starts from the beginning of the path
Disallow: /cakes blocks every address that starts with /cakes :
Address Blocked by Disallow: /cakes ?
✅
/cakes Blocked
✅
Blocked
/cakes/
Address Blocked by Disallow: /cakes ?
✅
/cakes/eggless-cakes/ Blocked
✅
Blocked (surprise!)
/cakes-offers/
❌
/cupcakes/ Not blocked (doesn't start with /cakes)
👉
The ending slash matters:
Disallow: /cakes also blocks /cakes-offers/
Disallow: /cakes/ blocks only things inside the /cakes/ folder
Rule 2: Matching is case-sensitive
does not block . Capital letters matter, which is another
Disallow: /Admin/ /admin/
reason to keep all URLs lowercase.
Rule 3: Two special symbols
Symbol Meaning Example Blocks
* "any characters" Disallow: /*? /cakes/?sort=price , /cookies/?
sort= sort=new
$ "the address ends Disallow: /menu.pdf , but not /menu.pdf?
here" /*.pdf$ v=2
Practical example: SweetCrumb keeps old printable price lists as PDFs and doesn't want
them crawled:
User-agent: *
Disallow: /*.pdf$

### When Allow and Disallow disagree
Rule: the longest (most specific) matching rule wins. If both are equally long, Allow
wins.
User-agent: *
Disallow: /admin/
Allow: /admin/help/
Address Matching rules Winner Result
❌
/admin/settings/ Disallow: /admin/ Disallow Blocked
✅
Both match; is longer Allow Allowed
/admin/help/faq/ /admin/help/
Real WordPress example, which WordPress creates by default:
User-agent: *
Disallow: /wp-admin/
Allow: /wp-admin/admin-ajax.php
The admin area is blocked, but one file that many themes need for features to work is
allowed.

### User-agent groups: a hidden trap
You can write separate rules for different robots:
User-agent: *
Disallow: /admin/
Disallow: /cart/
User-agent: Googlebot
Disallow: /old-offers/
❓
Does Googlebot follow both groups? No. Googlebot finds the group with its own
name and follows only that group. It ignores the * group completely.
❌
So in this example, Googlebot is allowed into /admin/ and /cart/ !
✅
Fix: repeat the rules in Googlebot's group:
User-agent: *
Disallow: /admin/
Disallow: /cart/
User-agent: Googlebot
Disallow: /admin/
Disallow: /cart/
Disallow: /old-offers/
👉
Simple advice: unless you have a strong reason, use only one group with User-agent:
* .
Common robot names:
Robot Who
Googlebot Google Search (desktop and smartphone)
Google Images
Googlebot-Image
Bingbot Bing
* Every robot

### What to block and what never to block
✅ ❌
Okay to block Never block
Admin, login, account pages Your main pages (home, products, categories, blog)
Cart and checkout CSS and JavaScript files (Google needs them to
see the page in Stage 3)
Internal search results Images you want in Google Images
Sort and filter duplicates Pages you want removed from Google (see the
noindex trap below)
Test or staging folders Your sitemap

### The 8 most common mistakes
❌
1. Blocking the whole site
User-agent: *
Disallow: /
This usually happens at launch, when the developer blocked robots during building and
forgot to remove the block. The site slowly disappears from Google.
👉
WordPress version of this mistake: the box "Discourage search engines from indexing
this site" under Settings → Reading is left ticked after launch. Always check it.
❌
2. Blocking CSS and JavaScript
Disallow: /wp-content/
Disallow: /css/
Disallow: /js/
Google can read the text but can't see the layout. The page may look broken to Google,
and mobile-friendliness can't be judged.
❌
3. Using robots.txt to remove a page from Google
You want to hide an old "Diwali 2024 offer" page, so you block it:
Disallow: /diwali-2024/
Result: Google can't visit the page, but if other pages link to it, Google may still show the
bare address in results. Worse, if you also put a noindex tag on the page, Google can't
see that tag because it isn't allowed in.
✅
Right way: allow crawling, add noindex to the page (Stage 4), or delete it so it returns
404/410.
❌
4. Writing inside robots.txt
noindex
Noindex: /old-page/
Google stopped supporting this in 2019. It's simply ignored.
❌
5. Using robots.txt as security
Disallow: /secret-staff-salary-files/
robots.txt is public. Anyone can open sweetcrumb.in/robots.txt and read it. You've just
told the whole world where your secret folder is. Protect private files with a password or
login instead.
⚠
6. Using Crawl-delay
Crawl-delay: 10
Google ignores this. (Bing follows it.) Google adjusts its speed automatically based on
how your server responds.
❌
7. Wrong capital letters or a missing slash
Disallow: /Cart/ ← doesn't block /cart/
Disallow: cart/ ← missing the starting /, may not work as expected
❌
8. Forgetting subdomains
Rules on sweetcrumb.in/robots.txt don't apply to shop.sweetcrumb.in .

### What if robots.txt is missing or broken?
What Google gets when asking for What Google does
robots.txt
200 OK, with rules Follows the rules
✅
404 Not Found (no file) Assumes everything is allowed (not a
disaster)
5xx server error Assumes everything is blocked for now and
❌
pauses crawling
File bigger than 500 KB Reads only the first 500 KB
👉
Surprising but true: a missing robots.txt is harmless, but a robots.txt that gives a
server error can stop Google crawling your whole site until it's fixed.
Also know: Google keeps a saved copy of your robots.txt for up to about 24 hours.
Changes don't take effect instantly.

### How to check your robots.txt
Check How What you want
The file opens Visit yoursite.com/robots.txt in a Plain text rules, no error page
browser
No full block Look for Disallow: / on its own Not present
Google read it Search Console → Settings → Status "Fetched," no errors or
correctly robots.txt warnings
A specific page is Search Console → URL Inspection → Doesn't say "Blocked by
allowed paste the URL robots.txt"
WordPress Settings → Reading "Discourage search engines"
setting is unticked
Blocked pages Search Console → Indexing → Pages Only pages you meant to
overview block appear under "Blocked
by robots.txt"

### Extra: AI robots
Newer robots collect content for AI tools. You can allow or block them separately:
User-agent: GPTBot # OpenAI
Disallow: /
User-agent: Google-Extended # Controls use in Google's AI models (Gemini)
Disallow: /
👉
Blocking Google-Extended does not affect your normal Google Search ranking.
Googlebot still crawls for Search. For a bakery, there's usually no reason to block these;
it's a business choice.

### Practical checklist
✅
1. File is at the root, named exactly robots.txt , in plain text
✅
2. No Disallow: / that blocks the whole site
✅
3. Block only useless areas: admin, cart, checkout, internal search, sort/filter
duplicates
✅
4. CSS, JavaScript and important images are not blocked
✅
5. Paths have the correct case and a starting
/
✅
6. Use one group unless you really need more
User-agent: *
✅
7. The line is there with the full address
Sitemap:
✅
8. Never use robots.txt to hide pages from results or to protect private files
✅
9. Each subdomain has its own robots.txt
✅
10. Check Search Console's robots.txt report after any change

### One-line summary
robots.txt is a polite notice at your gate: it tells robots which rooms not to enter. It
controls visiting, not showing, so block only what's useless, never your important
pages or design files, and never use it to hide or protect anything.

## Part 3: Status codes and redirects in detail

### The simple idea
When Googlebot knocks on your door (requests a page), your server always answers
with a 3-digit number first, before handing over the page. That number is the status code.
🚪 🏪
Googlebot: "May I have /cakes/eggless-cakes/?" Server: "200, here it is." or "301,
we've moved, go here." or "404, nothing here."
Visitors never see this number. It travels in a hidden part of the reply called the response
header. Google reads it first and decides what to do based on it.
What the hidden conversation looks like
Googlebot asks (the request):
GET /cakes/eggless-cakes/ HTTP/1.1
Host: sweetcrumb.in
User-Agent: Mozilla/5.0 ... Googlebot/2.1
Your server answers (the response header, then the page):
HTTP/1.1 200 OK
Content-Type: text/html; charset=UTF-8
<!DOCTYPE html>
<html> ... the page ... </html>
Or, if the page has moved:
HTTP/1.1 301 Moved Permanently
Location: https://sweetcrumb.in/cakes/eggless/
Part Meaning
HTTP/1.1 The language of the web
/ The status code
200 301
/ The code's name, for humans
OK Moved Permanently
Location: Used with redirects: the new address
Content-Type: What kind of content follows (here, an HTML page)

### The 5 families of status codes
The first digit tells you the family:
Family Meaning Bakery comparison
1xx "Wait, still working" "One minute, I'm coming to the door" (you'll rarely
deal with these)
✅
2xx Success Door opens, here's the shop
↪
3xx Redirect, go elsewhere "We've moved" notice
4xx ❌ Problem with the request Wrong address, or no entry
🔥
5xx Problem with the server Shop is on fire / closed unexpectedly

### The important codes, one by one
✅
200 OK: "Here's the page"
When: every normal, working page
Google does: reads the page and may index it
SweetCrumb example: /cakes/eggless-cakes/ opens normally → 200
👉
Every page in your sitemap should return 200.
↪
301 Moved Permanently: "We've moved for good"
When: a page has a new address forever
Google does: visits the new address, replaces the old one with the new one in its
results, and transfers the old page's value (links and reputation) to the new page
SweetCrumb example: you rename /eggless-cake-collection/ to
/cakes/eggless-cakes/
308 Permanent Redirect is a newer twin of 301. Google treats it the same way. Either is
fine.
↪
302 Found: "Moved for now, coming back"
When: a temporary move only
Google does: keeps the old address in its results, because you said you'll return
SweetCrumb example: during a 2-week Diwali campaign, temporarily
/sweets/
sends visitors to . After Diwali it goes back to normal.
/diwali-sweets/
307 Temporary Redirect is the newer twin of 302.
⚠
Common mistake: using 302 for a permanent move (many plugins and developers
default to 302). Google keeps showing the old address for a long time and is unsure which
one to rank. It may eventually treat a long-running 302 as permanent, but you've lost time.
↩
304 Not Modified: "Nothing changed since your last visit" (Extra)
When: Googlebot asks, "Has this page changed since Monday?" and the server
answers, "No, use your saved copy."
Why it's good: saves time for both sides, so Google can spend its visits on pages that
did change
Usually handled automatically by good hosting and caching
❌
404 Not Found: "Nothing at this address"
When: a page was deleted, or the address was typed wrongly
Google does: after a few checks, removes the page from its results. It may keep
checking occasionally in case it comes back.
SweetCrumb example: /cakes/rasmalai-cake/ was deleted, and there's no similar
cake
👉
404s are normal and don't hurt your whole site. They become a problem only when:
your own links point to them (dead-end roads, from Discovery)
an important page returns 404 by accident
❌
410 Gone: "Removed forever, don't come back"
When: you deleted something on purpose and it will never return
Google does: the same as 404, but it's a slightly clearer and often faster signal
SweetCrumb example: the old /diwali-2024-offer/ page
⚠
Soft 404: the sneaky one
This isn't a real code. It's when a page looks like "not found" to a human, but the server
says 200 OK.
HTTP/1.1 200 OK ← server says "all good"
<h1>Sorry, this cake is no longer available</h1> ← page says "nothing here"
Google gets confused, marks it as a soft 404, and wastes visits on it.
Another common soft 404: redirecting every deleted page to the homepage. Google sees
that the homepage isn't related to "Rasmalai Cake" and treats the redirect as a soft 404.
✅
Fix: a truly deleted page should return a real 404 or 410, or a 301 to a closely related
page.
🔒
401 / 403: "No entry"
401 Unauthorized: login required (member pages)
403 Forbidden: you're not allowed in at all
Google does: doesn't index these pages. That's fine for private areas.
❌
Danger: some security settings or firewalls accidentally return 403 to Googlebot
for the whole site. The site then slowly vanishes from Google.
🐢
429 Too Many Requests: "Slow down"
When: the server is being asked for too much, too fast
Google does: slows down its visits, treating it like a server problem
Occasionally okay; constantly returning 429 means fewer pages get crawled
🔥
500 Internal Server Error: "Something broke"
When: a bug in the website code, a database failure, or a broken plugin
Google does: slows down crawling to avoid overloading you. If errors continue for a
long time, pages can drop out of Google.
SweetCrumb example: a WordPress plugin update breaks the site; every page shows
"There has been a critical error"
🚧
503 Service Unavailable: "Closed for maintenance, come back later"
When: planned maintenance or a short outage
Google does: understands it's temporary and comes back later, without removing
your pages
Best practice: add a Retry-After header telling Google when to return:
HTTP/1.1 503 Service Unavailable
Retry-After: 3600 ← "come back in 3600 seconds (1 hour)"
⚠
Use 503 only for a few hours to a day or two. If it lasts much longer, Google starts
treating the pages as gone.
❌
Wrong during maintenance:
A "We'll be back soon" page with 200 OK: Google may store that message as your
page content!
404: Google thinks your pages are deleted

### Quick summary table
Code Name Use it when What Google does
200 OK Page works normally Reads and may index it
301 / Permanent redirect Page moved for good Moves everything to the new
308 address
302 / Temporary redirect Short-term move Keeps the old address
307
304 Not modified Page unchanged since Uses its saved copy
last visit
404 Not found Page deleted or never Removes it after rechecks
existed
410 Gone Deleted on purpose, Removes it, often faster
forever
401 / Unauthorized / Private or blocked areas Doesn't index
403 Forbidden
429 Too many requests Server overloaded Slows down
500 Server error Something broke Slows down; drops pages if it
continues
503 Unavailable Planned maintenance Comes back later

### Redirects in detail
Rule 1: Choose permanent vs temporary correctly
Situation Use
Renamed a page or URL 301
Moved from to 301
http https
Moved from www to non-www (or 301
reverse)
Merged two similar pages into one 301 from the removed one to the kept one
Moved to a new domain name 301, page by page
Short campaign or A/B test 302
Product temporarily out of stock Neither: keep the page with 200 and show "back
soon"
Rule 2: One hop only (no chains)
❌
Chain:
http://www.sweetcrumb.in/Cakes
→ 301 → https://www.sweetcrumb.in/Cakes
→ 301 → https://sweetcrumb.in/Cakes
→ 301 → https://sweetcrumb.in/cakes/
Three hops. Googlebot follows up to 10 hops before giving up, but every hop wastes time
and slows visitors.
✅
One hop:
http://www.sweetcrumb.in/Cakes
→ 301 → https://sweetcrumb.in/cakes/
✅
How chains happen: you redirect A → B, and a year later redirect B → C. Fix: update
the old rule so A → C directly.
Rule 3: No loops
❌
Loop:
/cakes/ → 301 → /cakes/eggless/ → 301 → /cakes/
The page never loads. Browsers show "Too many redirects," and Google gives up.
Rule 4: Redirect to the most relevant page, not the homepage
❌ ✅
Old page Bad Good
/cakes/rasmalai-cake/ / /cakes/indian-fusion-cakes/
(discontinued) (homepage) (closest match), or 410 if nothing is
similar
/eggless-cake-collection/ /cakes/ /cakes/eggless-cakes/
(renamed)
Rule 5: Update your own links to the final address
The redirect is a safety net for old links on other websites and in Google. On your own
website, change the menu, content links and sitemap to point directly to the new
address.
Rule 6: Keep redirects for a long time
Keep 301 redirects for at least 1 year, and ideally forever if other websites still link to the
old address.

### Server examples: how redirects and status codes are set up
Different websites run on different "server software." The same idea is written differently
for each one.
Option 1: WordPress (easiest, no code)
Use a plugin:
Redirection (free plugin), or
RankMath → Redirections module
Steps (Redirection plugin):
1. Tools → Redirection → Add new
2. Source URL: /eggless-cake-collection/
3. Target URL: /cakes/eggless-cakes/
4. Choose 301 – Moved Permanently
5. Save
It can also log 404 errors, so you see which old addresses people still visit.
Option 2: Hosting panel (cPanel)
cPanel → Domains → Redirects → choose Permanent (301) → enter the old and new
address. This is good for simple, site-wide redirects.
Option 3: Apache server ( file)
.htaccess
Most shared hosting in India (Hostinger, GoDaddy, Bluehost and others) uses Apache. The
rules go in a file named .htaccess in the root folder.
 # ---------- Single page redirects ----------
 # Renamed page: 301 permanent
Redirect 301 /eggless-cake-collection/ https://sweetcrumb.in/cakes/eggless-
cakes/
 # Temporary campaign: 302
Redirect 302 /sweets/ https://sweetcrumb.in/diwali-sweets/
 # Deleted forever: 410 Gone
Redirect gone /diwali-2024-offer/
 # ---------- Site-wide: force https and non-www in ONE hop ----------
RewriteEngine On
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\. [NC]
RewriteRule ^(.*)$ https://sweetcrumb.in/$1 [L,R=301]
 # ---------- Custom 404 page (still returns a real 404 code) ----------
ErrorDocument 404 /404.html
Line Meaning
Redirect 301 old new Send the old address to the new one,
permanently
Answer 410 for this address
Redirect gone /path/
RewriteCond %{HTTPS} off [OR] If the visitor came with http... or
RewriteCond %{HTTP_HOST} ^www\. [NC] ...the address starts with www ( NC =
ignore capitals)
RewriteRule ^(.*)$ ...send them to the https, non-www
version of the same path. keeps the
https://sweetcrumb.in/$1 [L,R=301] $1
rest of the address; R=301 makes it
permanent; means stop here
L
ErrorDocument 404 /404.html Show a friendly "not found" page while
keeping the 404 code
⚠
Be careful: a typo in .htaccess can take the whole site down with a 500 error.
Always keep a backup copy before editing.
Option 4: Nginx server
Used by many VPS and cloud hosts. The rules go in the site's configuration file.
 # Site-wide: http and www → https non-www, in ONE hop
server {
listen 80;
server_name sweetcrumb.in www.sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
server {
listen 443 ssl;
server_name www.sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
server {
listen 443 ssl;
server_name sweetcrumb.in;
 # Renamed page: 301
location = /eggless-cake-collection/ {
return 301 /cakes/eggless-cakes/;
}
 # Deleted forever: 410
location = /diwali-2024-offer/ {
return 410;
}
 # Custom 404 page
error_page 404 /404.html;
}
Part Meaning
listen 80 / listen 443 ssl Handle http (80) / https (443) visits
server_name Which address this block handles
Redirect permanently, keeping the rest of the
return 301 ...$request_uri
address
Rule for this exact address
location = /path/
Option 5: PHP (inside the page code)
<?php
// 301: renamed page
header("Location: https://sweetcrumb.in/cakes/eggless-cakes/", true, 301);
exit;
?>
<?php
// 404: product not found in the database
if (!$cake) {
http_response_code(404);
include '404.html';
exit;
}
?>
<?php
// 503: maintenance mode
http_response_code(503);
header("Retry-After: 3600");
echo "We're updating the site. Back in an hour!";
exit;
?>
👉
exit; is important: it stops the rest of the page from running after the redirect.
Option 6: Node.js with Express
// 301: renamed page
app.get('/eggless-cake-collection/', (req, res) => {
res.redirect(301, '/cakes/eggless-cakes/');
});
// 410: removed forever
app.get('/diwali-2024-offer/', (req, res) => {
res.status(410).send('This offer has ended.');
});
// 404: any address not matched above (keep this rule last)
app.use((req, res) => {
res.status(404).sendFile(__dirname + '/404.html');
});
⚠
Common Node mistake: res.redirect('/new/') without a number gives a 302 by
default. Always write 301 for permanent moves.
Option 7: Meta refresh (inside HTML), a weaker option
When you can't change the server at all:
<meta http-equiv="refresh" content="0;
url=https://sweetcrumb.in/cakes/eggless-cakes/">
content="0" means redirect instantly. Google treats it like a permanent redirect.
A delay like is treated as temporary, and it annoys visitors.
content="5"
Option 8: JavaScript redirect, the last resort
<script>
window.location.replace("https://sweetcrumb.in/cakes/eggless-cakes/");
</script>
Google sees this only after running JavaScript (Stage 3), so it's slower and less reliable.
Ranking: best to worst
Method Strength
✅
Server: Apache, Nginx, hosting panel, WordPress Best
plugin
Code: PHP, Node with a correct status code ✅ Best
⚠
Meta refresh with 0 seconds Okay if there's no other option
❌
JavaScript redirect Last resort

### Practical scenarios for SweetCrumb
Situation Correct answer Wrong answer
Renamed "Eggless Cake 301 to the new page 404, or 302
Collection" page
Site moved from http to https Site-wide 301, one hop No redirect (two versions
of every page)
Rasmalai Cake discontinued, 301 to the closest category 301 to the homepage
similar cakes exist
Situation Correct answer Wrong answer
Diwali 2024 offer ended, 410 (or 404) 200 page saying "offer
nothing similar ended"
Mango cake out of stock, 200, keep the page with 404 (loses its ranking)
returns next summer "Back in season soon" and
links to similar cakes
Two pages "Birthday Cakes" Keep one, 301 the other to it Keep both (they compete
and "Cakes for Birthdays" with each other)
Website down for 1 hour of 503 with Retry-After "Back soon" page with
maintenance 200
Website redesign with new A full old-to-new redirect Launch and let old URLs
URLs map, all 301 break
Extra: Redirect map for a redesign
Before launching a new website, make a sheet like this:
Old URL New URL Code
/index.php?cat=12 /cakes/birthday-cakes/ 301
/page-47 /cakes/eggless-cakes/ 301
/p/xyz123 /contact/ 301
/rasmalai-cake /cakes/indian-fusion-cakes/ 301
— 410
/diwali-2024
👉
Get the old URL list from your old sitemap, Search Console (Indexing → Pages), or a
Screaming Frog crawl before the old site is switched off.

### How to check status codes
1. Chrome DevTools (free, built in)
1. Open the page in Chrome → press F12
2. Click the Network tab
3. Reload the page (F5)
4. Click the first row (your page) → look for Status Code in the Headers section
You'll see something like 301 Moved Permanently followed by the next request with 200
OK .
2. Command line (for the technical team)
curl -I https://sweetcrumb.in/eggless-cake-collection/
Output:
HTTP/2 301
location: https://sweetcrumb.in/cakes/eggless-cakes/
To follow the whole chain:
curl -IL http://www.sweetcrumb.in/Cakes
shows only the headers, and follows every redirect. Count the hops.
-I -L
3. Online checkers
Free websites like httpstatus.io show every hop and code for up to 100 URLs at once.
They're very handy after a redesign.
4. Google Search Console
URL Inspection → shows whether Google found a redirect, 404 or error for that page
Indexing → Pages → lists "Not found (404)," "Page with redirect," "Soft 404," "Server
error (5xx)"
Settings → Crawl stats → By response → what percentage of Google's visits got 200,
301, 404, 5xx
5. Screaming Frog
Crawl the whole site, then check:
Response Codes tab → filter 3xx, 4xx, 5xx
Reports → Redirects → Redirect Chains → finds every chain and loop

### Common mistakes
❌
1. 302 for a permanent move, often a plugin's default
❌
2. Redirecting all deleted pages to the homepage, which Google treats as soft 404s
❌
3. "Not found" or "out of stock" pages returning 200
❌
4. Redirect chains after several redesigns
❌
5. Redirect loops, causing "too many redirects"
❌
6. Maintenance page with 200, which Google may store as your content
❌
7. Launching a redesign without redirects, which can wipe out old rankings
overnight
❌
8. Internal links still pointing to old addresses that redirect
❌
9. Old redirects removed after a few months
❌
10. A firewall returning 403 to Googlebot
❌
11. A broken taking the site down with a 500
.htaccess

### Practical checklist
✅
1. All real pages return 200
✅
2. Permanent moves use 301 (or 308), never 302
✅
3. http → https and www → non-www happen in one hop
✅
4. No redirect chains or loops (check with Screaming Frog or curl)
✅
5. Deleted pages return 404/410, or a 301 to a closely related page
✅
6. No soft 404s; "not found" pages return a real 404
✅
7. Seasonal or out-of-stock products stay at 200 with helpful content
✅
8. Maintenance uses 503 + Retry-After, for a short time only
✅
9. Menu, content links and sitemap point to final addresses
✅
10. Redirects are kept for at least a year
✅
11. Make a redirect map before any redesign or domain change
✅
12. Check Search Console's Pages report and Crawl stats monthly

### One-line summary
The status code is your server's first word to Google: 200 says "here it is," 301 says
"moved for good," 404/410 say "gone," and 5xx says "something's wrong." Give the right
code every time, and send moved pages straight to their closest new home in one hop.

## Part 4: Server speed in detail

### The simple idea
Imagine the delivery boy (Googlebot) has one working day for your colony. How many of
your shops he visits depends on two things:
1. How fast your doors open. If every shop takes 10 minutes to open the door, he can
visit only a few. If doors open in seconds, he can visit many.
2. How much his boss wants your shops visited. Popular shops with fresh stock get
visited often. Old, dusty shops that never change get visited rarely.
The first is server speed. The total number of visits he gives you is your crawl budget.

### What happens when Googlebot knocks
Every visit has 4 small steps. Each takes time:
Step What happens Bakery comparison
1. DNS lookup Finds which computer sweetcrumb.in Looking up the shop's location
lives on on a map
2. Connection Connects to that computer securely Walking to the shop and
(https) ringing the bell
3. Server The server builds the page (runs code, The shopkeeper packs your
thinking reads the database) order
4. Download The page travels back to Googlebot Carrying the parcel home
The time from the knock until the first byte of the page arrives is called TTFB (Time To
First Byte). It's the most important speed number for crawling.
👉
Bakery comparison: TTFB is the time between knocking and the door opening. A
beautiful shop doesn't help if the door takes 8 seconds to open.

### Why a slow server hurts crawling
Google is polite. It doesn't want to crash your website, so it watches how your server
responds:
Your server... Google thinks... Result
✅
Answers fast, no errors "This shop can handle Crawls more pages, more often
more visits"
⚠
Answers slowly "Let me not overload it" Crawls fewer pages
❌
Shows many 5xx errors "This shop is struggling" Crawls much less; pages may
or timeouts drop out over time
SweetCrumb example:
Cheap, overloaded hosting: each page takes 3–4 seconds to start answering. Google
visits slowly, and the new Diwali page takes days to be crawled.
After moving to better hosting with caching: pages answer in a fraction of a second.
Google visits more, and new pages get crawled much sooner.
How fast is "fast"?
TTFB Rating
✅
Under 0.8 seconds Good (Google's web.dev guideline)
⚠
0.8 – 1.8 seconds Needs improvement
❌
Over 1.8 seconds Poor
👉
For a simple website with good caching, the HTML should usually arrive in well under
half a second.

### What makes a server slow
Cause Bakery comparison SweetCrumb example
Cheap, crowded 200 shops sharing one ₹ 99/month plan with thousands
shared hosting shopkeeper of sites on one machine
No caching Baking every cake fresh only WordPress builds every page
after the customer orders from scratch for every visit
Too many or heavy Too many staff in a tiny shop, 45 WordPress plugins, many
plugins bumping into each other unused
Slow database A messy storeroom where Years of spam comments and
finding anything takes ages old revisions piled up
Cause Bakery comparison SweetCrumb example
Old software (old An old, slow oven Site still on PHP 7.2
PHP version)
Server far from Shop in another city Hosting in the USA for a
visitors Bengaluru audience
Huge pages and Heavy parcels take longer to 5 MB cake photos straight from
images carry the phone

### How to make the server faster
1. Caching: keep ready-made cakes on the shelf
Without caching: every visitor (and every Googlebot visit) makes WordPress run its code,
query the database and build the page from scratch. That's slow.
With caching: the server builds the page once, saves the finished HTML, and hands out
the ready copy instantly.
👉
It's like keeping your best-selling cakes ready on the shelf instead of baking each one
only after someone orders.
WordPress caching plugins (pick one, not several):
Plugin When to choose
LiteSpeed Cache (free) If your host uses a LiteSpeed server (Hostinger
and many others)
WP Rocket (paid) Easiest setup, works on most hosts
W3 Total Cache / WP Super Cache Other Apache or Nginx hosts
(free)
⚠
Two caching plugins together often break the site. Use only one.
2. CDN: branches in every city
A CDN (Content Delivery Network) keeps copies of your images, CSS and JS (sometimes
whole pages) on servers around the world. Visitors and Googlebot get them from the
nearest branch.
👉
It's like SweetCrumb opening small counters in every area instead of everyone
travelling to Malleshwaram.
Popular choice: Cloudflare (has a free plan). Basic steps:
1. Create a Cloudflare account and add sweetcrumb.in
2. Change your domain's nameservers (at your domain registrar) to the ones Cloudflare
gives you
3. Turn on Auto Minify, Brotli compression and caching
3. Compression: vacuum-pack the parcel
The server squeezes text files (HTML, CSS, JS) before sending them, often making them
70–80% smaller. The browser and Googlebot unpack them automatically.
4. Modern protocol (HTTP/2 or HTTP/3)
Lets many files travel over one connection at the same time, instead of one after another.
Most good hosts and Cloudflare turn this on automatically. Googlebot can crawl over
HTTP/2.
5. Up-to-date software
Using a current, supported PHP version (ask your host or check the hosting panel) often
makes WordPress noticeably faster for free.
6. Clean the storeroom (database)
Remove spam comments, old post revisions and leftover data from deleted plugins.
Plugins like WP-Optimize do this safely. Take a backup first.
7. Fewer, lighter plugins
Delete plugins you don't use. Replace heavy page builders or sliders with lighter options
where possible.
8. Smaller images
Resize photos to the size actually displayed
Use WebP format
Plugins like ShortPixel or Imagify, or the image tools in LiteSpeed Cache, do this
automatically

### Server examples (code)
Apache ( .htaccess ): compression and browser caching
 # ---------- Compression: squeeze text files before sending ----------
<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css text/plain
AddOutputFilterByType DEFLATE application/javascript application/json
AddOutputFilterByType DEFLATE image/svg+xml
</IfModule>
 # ---------- Browser caching: tell browsers how long to keep files ----------
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType image/webp "access plus 1 year"
ExpiresByType image/jpeg "access plus 1 year"
ExpiresByType text/css "access plus 1 month"
ExpiresByType application/javascript "access plus 1 month"
ExpiresByType text/html "access plus 0 seconds"
</IfModule>
Part Meaning
<IfModule mod_deflate.c> Only run this if the server's compression
feature is installed (prevents errors)
AddOutputFilterByType DEFLATE ... Compress these file types
Browsers may keep images for a year
ExpiresByType image/webp "access plus 1
year" instead of downloading them again
Always fetch the HTML fresh, so updates
text/html "access plus 0 seconds"
show immediately
⚠
As before: back up .htaccess before editing. One typo can cause a 500 error for the
whole site.
Nginx: compression and caching headers
 # Compression
gzip on;
gzip_types text/plain text/css application/javascript application/json
image/svg+xml;
gzip_min_length 1024; # don't bother compressing tiny files
 # Long browser caching for images, CSS and JS
location ~* \.(webp|jpg|jpeg|png|svg|css|js)$ {
expires 30d;
add_header Cache-Control "public";
}
Measuring TTFB from the command line
curl -o /dev/null -s -w "DNS: %{time_namelookup}s\nConnect: %
{time_connect}s\nTTFB: %{time_starttransfer}s\nTotal: %{time_total}s\n"
https://sweetcrumb.in/cakes/
Example output:
DNS: 0.012s
Connect: 0.045s
TTFB: 0.210s ← time until the first byte arrived
Total: 0.260s
👉
Run it 3–4 times. The first visit may be slower before the cache warms up.

### How to measure server speed (no coding)
Tool Where What to look at
Chrome DevTools F12 → Network → reload → click "Waiting for server response"
the page row → Timing = TTFB
PageSpeed pagespeed.web.dev The warning "Reduce initial
Insights server response time", and the
TTFB value
Search Console Settings → Crawl stats Average response time (what
Crawl stats Googlebot actually
experiences)
Uptime monitor UptimeRobot (free) Emails you when the site goes
down

## Part 5: Crawl budget in detail

### What it really is
Crawl budget = how many pages Google is able and willing to crawl on your site in a given
time.
Part Meaning Depends on Bakery comparison
Crawl How much your server Server speed and errors How fast your doors
capacity can handle without open
(can) strain
Crawl How much Google Popularity, freshness, How popular and
demand wants your pages importance, how many fresh your shop is
(want) pages exist
👉
Google crawls the smaller of the two. A super-fast server with nothing new to see still
gets few visits. A popular site on a struggling server gets limited by the server.

### Honest truth: who needs to worry?
Site type Worry about crawl budget?
✅
Small business site (SweetCrumb, under a Rarely. Focus on speed, no errors and
few thousand pages) good links.
⚠
Medium shop (10,000+ pages, changing Yes, keep it clean
daily)
❌
Large site (lakhs or millions of pages, e- Critical
commerce, classifieds, news)
⚠
Any site with many pages stuck at Yes, investigate
"Discovered – currently not indexed"

### What wastes crawl budget
Example: how 60 cakes become thousands of URLs
SweetCrumb has 60 cakes. The cake list page has filters:
Flavour: 6 options
Weight: 4 options
Sort: 4 options
Eggless: yes/no
Every combination creates a new address:
/cakes/?flavour=chocolate
/cakes/?flavour=chocolate&weight=1kg
/cakes/?flavour=chocolate&weight=1kg&sort=price
/cakes/?flavour=chocolate&weight=1kg&sort=price&eggless=yes
/cakes/?weight=1kg&flavour=chocolate ← same as above, different order!
...
6 × 4 × 4 × 2 = 192 combinations, before counting different orders. Googlebot can spend
its visits on hundreds of near-identical list pages instead of your 60 real cake pages.
The full list of crawl budget wasters
Waster SweetCrumb example Fix
Filter and sort URLs ?flavour=&weight=&sort= Block in robots.txt; don't
(faceted navigation) link every combination
Session IDs or Store sessions in cookies;
/cakes/?sessionid=8f7a2
tracking in URLs strip tracking parameters
Endless calendars Booking calendar with "next Block in robots.txt or limit
month" links forever the range
Internal search Block in robots.txt
/search?q=chocolate
results
Duplicate addresses http/https, www/non-www, One format + site-wide 301
capitals
Redirect chains A → B → C Point straight to the final
page
Soft 404s "No cakes found" pages returning Return a real 404
200
Broken internal links Links to deleted cakes Fix the links
Low-value pages in Hundreds of empty tag pages Remove, merge or noindex
bulk ( /tag/cake/ , /tag/cakes/ )
Waster SweetCrumb example Fix
Hacked spam pages Thousands of fake pharma pages Clean the site, update
injected by a hacker everything, return 404/410
Slow server and 5xx Timeouts during traffic peaks Better hosting and caching
errors
Code example: blocking filter URLs in robots.txt
User-agent: *
Disallow: /*?flavour=
Disallow: /*?weight=
Disallow: /*?sort=
Disallow: /*&sort=
Disallow: /search
👉
Keep important category pages, such as /cakes/eggless-cakes/ , as real pages with
clean URLs. That way you don't need the ?eggless=yes filter version to rank.

### How to increase crawl demand (make Google want to visit)
Action Why it works
Publish and update useful content regularly Fresh pages get revisited more often
Strong internal links to important pages Signals importance (from Discovery)
Links from other trusted websites Popular pages get crawled more
Honest dates in the sitemap Tells Google exactly which pages changed
<lastmod>
Remove or merge thin and duplicate pages Google's attention goes to your best pages

### Reading the Crawl Stats report
Search Console → Settings → Crawl stats → Open report
Section What it shows What to look for
Total crawl How many times Google asked for Sudden big drops = a problem
requests something per day
Total download How much data Google A sudden jump may mean huge
size downloaded images or a hack
Section What it shows What to look for
⚠
Average How fast your server answered Rising = server getting slower
response time Googlebot
Host status Problems with robots.txt fetching, Should show no significant
DNS, or server connectivity problems (green)
By response % of 200, 301, 404, 5xx Mostly 200; 5xx close to 0%
By file type HTML, images, CSS, JS... Mostly HTML and the files
needed for pages
By purpose Discovery (new URLs) vs Refresh New pages appearing under
(rechecking known URLs) Discovery
By Googlebot Smartphone, desktop, image... Mostly Smartphone
type
SweetCrumb example reading:
Average response time jumped from 300 ms to 2,000 ms last week, and crawl
requests fell by half → the host had a problem, or a new plugin slowed the site.
"By response" shows 15% 404 → many broken internal links or deleted pages. Fix the
links.
Many requests for ?sort= URLs → add robots.txt rules.

### Extra: Server log files, seeing every real visit
Your server records every visit in a log file. Each line looks like this:
66.249.66.1 - - [05/Nov/2026:10:15:32 +0530] "GET /cakes/eggless-cakes/
HTTP/1.1" 200 15320 "-" "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X
Build/MMB29P) ... (compatible; Googlebot/2.1;
+http://www.google.com/bot.html)"
Part Meaning
Visitor's IP address
66.249.66.1
[05/Nov/2026:10:15:32 +0530] Date and time
GET /cakes/eggless-cakes/ Which page was requested
Status code returned
200
15320 Size of the reply in bytes
Part Meaning
... Android ... Googlebot/2.1 Who visited: Googlebot Smartphone
What logs tell you that Search Console doesn't:
Exactly which pages Googlebot visits, and how often
Pages Googlebot never visits (possibly orphans or weakly linked)
Wasted visits on filter URLs, old redirects, or 404s
Where to find logs: hosting panel → Raw Access Logs or Logs (cPanel), or ask your host.
Tools like Screaming Frog Log File Analyser make them easy to read.
⚠
Fake Googlebots
Spam bots often pretend to be Googlebot by copying its name. To check that a visit is real:
host 66.249.66.1
✅
 # → crawl-66-249-66-1.googlebot.com real Google
host crawl-66-249-66-1.googlebot.com
 # → 66.249.66.1 ✅ matches, confirmed
A real Googlebot's address always ends in googlebot.com or google.com, and looking it up
again gives the same IP.
👉
Why it matters: if your server is overloaded by fake Googlebots, block them with a
firewall or Cloudflare. Just make sure you never block the real one.

### If Google is crawling too much
Rare for small sites, but it can happen during heavy traffic or on weak servers.
Short-term: return 503 or 429 for some requests. Google automatically slows down.
Don't block Googlebot in robots.txt for this. It stops crawling completely, and pages
can drop out.
Google removed the old "crawl rate" setting from Search Console in early 2024.
Server response is now the way to signal "slow down."
Long-term fix: better hosting, caching and a CDN.

### Common mistakes
❌
1. Cheapest possible hosting for a business website
❌
2. No caching on WordPress
❌
3. Two or three caching plugins together, which breaks the site
❌
4. Huge images uploaded straight from the phone
❌
5. Letting filters create thousands of crawlable URLs
❌
6. Ignoring rising "Average response time" in Crawl stats
❌
7. Blocking Googlebot to reduce server load
❌
8. A firewall blocking the real Googlebot while trying to stop fake ones
❌
9. Never checking for hacked spam pages (watch for sudden jumps in crawled
pages)
❌
10. Worrying about crawl budget on a 50-page site instead of fixing speed and
content

### Practical checklist
Server speed
✅
1. TTFB under 0.8 seconds (ideally much lower) in PageSpeed Insights or DevTools
✅
2. Good hosting with SSD, sensible resources, and a server near your audience (India
for SweetCrumb)
✅
3. One caching plugin or server cache turned on
✅
4. CDN (for example, Cloudflare) for images, CSS and JS
✅
5. Compression (gzip or Brotli) enabled
✅
6. HTTP/2 or HTTP/3 enabled
✅
7. Current, supported PHP version
✅
8. Unused plugins removed; database cleaned (after a backup)
✅
9. Images resized and in WebP
✅
10. Uptime monitor set up
Crawl budget
✅
1. Filter, sort, search and session URLs blocked or controlled
✅
2. One URL format with site-wide 301s
✅
3. No redirect chains, soft 404s or broken internal links
✅
4. Thin, empty or duplicate pages removed, merged or noindexed
✅
5. Sitemap with only good pages and honest lastmod
✅
6. Crawl stats checked monthly: response time, 5xx %, host status
✅
7. Never block the real Googlebot; use 503/429 only for short-term relief

### One-line summary
Server speed decides how fast your door opens; crawl budget decides how many doors
Google knocks on. Open quickly, never fail, and stop wasting Google's visits on
duplicate and useless URLs, so its time goes to the pages that matter.

## Part 6: The coding part of Crawling, in detail
Crawling depends on 7 pieces of code and server settings. For each one, we'll cover the
format, where it goes, why it matters and what happens if it's wrong. Then we'll put
everything together as SweetCrumb's complete setup, followed by a "what shouldn't be
there" comparison and the checks.

### How the pieces fit together
When Googlebot knocks, the request passes through several layers before the page
comes back:
👉
A mistake at any layer stops the visit, even if the layers below are perfect.

### Code 1: robots.txt (the gate notice)
You learned this in detail already. Here is SweetCrumb's final version, showing only what
Crawling needs.
Format
 # robots.txt for https://sweetcrumb.in
User-agent: *
 # Private or useless areas
Disallow: /admin/
Disallow: /cart/
Disallow: /checkout/
Disallow: /my-account/
 # Endless duplicates that waste crawl budget
Disallow: /search
Disallow: /*?sort=
Disallow: /*&sort=
Disallow: /*?flavour=
Disallow: /*?weight=
 # Never block CSS, JS or images: no Disallow for /css/, /js/, /images/
Sitemap: https://sweetcrumb.in/sitemap.xml
Where
Root folder → https://sweetcrumb.in/robots.txt
Why
Googlebot reads it before every crawling session. It decides which rooms Google may
enter.
If wrong
Mistake Result
❌
Whole site stops being crawled
Disallow: /
❌
Blocks /css/ or /js/ Google can't see the page properly in Stage 3
❌
The file returns a 5xx error Google pauses crawling of the whole site
✅
No file (404) Everything allowed. Harmless

### Code 2: Firewall and CDN settings (the security guard)
What it is
Security tools sit in front of your website and decide who gets through:
Cloudflare: Security → Bots, WAF rules
WordPress security plugins: Wordfence, Sucuri, iThemes Security
Hosting firewalls: ModSecurity, rate limits
Why it matters
These tools block spam bots, but an over-strict rule can block Googlebot too. Googlebot
then gets 403 Forbidden or a "Verify you are human" challenge page, and can't get in.
Correct example: a Cloudflare custom rule
Rule name: Block bad bots, never verified bots
If: (cf.client.bot eq false) and (http.user_agent contains "bot")
Then: Block
Part Meaning
Only visitors Cloudflare has not verified as real
cf.client.bot eq false
search engine bots
...that call themselves a bot
http.user_agent contains "bot"
Block Stop them
👉
Real Googlebot is a verified bot in Cloudflare, so this rule lets it through and blocks the
fakes.
If wrong
❌
A rule like "Block every user-agent containing 'bot'" blocks real Googlebot too. The site
slowly disappears from Google, and the owner usually notices only weeks later when
traffic drops.
How to check: Search Console → URL Inspection → Test live URL. If it fails with "Blocked"
or 403, check your firewall.

### Code 3: Server settings ( .htaccess for Apache)
This one file handles redirects, removed pages, the 404 page, compression and caching,
all before your website code even runs.
Format: SweetCrumb's complete
.htaccess
 # =========================================================
 # .htaccess for sweetcrumb.in
 # ALWAYS keep a backup before editing this file
 # =========================================================
 # ---------- 1. One URL format: https + non-www, in ONE hop ----------
RewriteEngine On
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\. [NC]
RewriteRule ^(.*)$ https://sweetcrumb.in/$1 [L,R=301]
 # ---------- 2. Renamed pages: 301 straight to the final address ----------
Redirect 301 /eggless-cake-collection/ https://sweetcrumb.in/cakes/eggless-
cakes/
Redirect 301 /birthday-cake/ https://sweetcrumb.in/cakes/birthday-
cakes/
Redirect 301 /cakes/rasmalai-cake/ https://sweetcrumb.in/cakes/indian-
fusion-cakes/
 # ---------- 3. Removed forever: 410 Gone ----------
Redirect gone /diwali-2024-offer/
 # ---------- 4. Friendly 404 page (still returns a real 404 code) ----------
ErrorDocument 404 /404.html
 # ---------- 5. Compression: squeeze text files ----------
<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css text/plain
AddOutputFilterByType DEFLATE application/javascript application/json
image/svg+xml
</IfModule>
 # ---------- 6. Browser caching for files that rarely change ----------
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType image/webp "access plus 1 year"
ExpiresByType image/jpeg "access plus 1 year"
ExpiresByType text/css "access plus 1 month"
ExpiresByType application/javascript "access plus 1 month"
ExpiresByType text/html "access plus 0 seconds"
</IfModule>
 # ---------- 7. WordPress rules (WordPress adds these; leave them LAST) -----
-----
 # BEGIN WordPress
 # ... WordPress's own lines ...
 # END WordPress
Where
Root folder of the website (the same folder as robots.txt ). The file name starts with a
dot, so it may be hidden in the file manager; turn on "Show hidden files."
Why each section
Section Crawling benefit
1. One-hop https + non-www No duplicate addresses; no chains
2. 301 redirects Old addresses pass their value to the new ones in
one step
3. 410 Google drops removed pages quickly and stops
revisiting them
4. ErrorDocument 404 Helpful page for people, correct 404 code for
Google
5. Compression Smaller downloads → faster crawling
6. Caching Faster repeat visits for people; less server load
⚠
Order matters
Put site-wide redirects first and WordPress rules last. If WordPress rules come first, they
can catch the request before your redirects run.
Nginx version (if your server uses Nginx)
 # http and www → https non-www, one hop
server {
listen 80;
server_name sweetcrumb.in www.sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
server {
listen 443 ssl http2;
server_name www.sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
server {
listen 443 ssl http2; # http2 = faster modern protocol
server_name sweetcrumb.in;
 # Renamed pages
location = /eggless-cake-collection/ { return 301 /cakes/eggless-cakes/;
}
location = /birthday-cake/ { return 301 /cakes/birthday-cakes/;
}
 # Removed forever
location = /diwali-2024-offer/ { return 410; }
 # Friendly 404 page with a real 404 code
error_page 404 /404.html;
 # Compression
gzip on;
gzip_types text/plain text/css application/javascript application/json
image/svg+xml;
 # Long caching for images, CSS, JS
location ~* \.(webp|jpg|jpeg|png|svg|css|js)$ {
expires 30d;
add_header Cache-Control "public";
}
}

### Code 4: Website code that decides the status code
Server settings handle fixed addresses. But some answers depend on your database:
does this cake exist? Is it discontinued? Is the shop under maintenance? The website
code must send the right code.
Format: PHP (a custom cake page)
<?php
// cake.php — shows one cake, e.g. /cakes/eggless-cakes/truffle/
// ---------- Maintenance mode: 503 + "come back in 1 hour" ----------
if (MAINTENANCE_MODE) {
http_response_code(503);
header("Retry-After: 3600");
include 'maintenance.html';
exit;
}
$cake = findCakeBySlug($slug); // look it up in the database
// ---------- Cake never existed: real 404 ----------
if (!$cake) {
http_response_code(404);
include '404.html';
exit;
}
// ---------- Discontinued, but a similar cake exists: 301 ----------
if ($cake['status'] === 'discontinued' && $cake['replacement_url']) {
header("Location: " . $cake['replacement_url'], true, 301);
exit;
}
// ---------- Discontinued, nothing similar: 410 ----------
if ($cake['status'] === 'discontinued') {
http_response_code(410);
include '410.html';
exit;
}
// ---------- Out of stock for now: still 200, show helpful content ---------
-
// (no special code needed: the page loads normally with a "Back soon" note)
// ---------- Normal page: 200 OK (the default) ----------
include 'cake-template.php';
?>
Situation Code sent Why
Maintenance 503 + "Come back later," and pages aren't
Retry-After
removed
Cake never existed 404 Honest "not found," no soft 404
Discontinued, similar 301 to the Passes value to the closest page
exists replacement
Discontinued, nothing 410 Clear "gone forever"
similar
Out of stock, coming back 200 Keeps the page and its ranking
Normal 200 Default
Same logic in Node.js (Express)
app.get('/cakes/:category/:slug/', async (req, res) => {
if (process.env.MAINTENANCE === 'on') {
res.set('Retry-After', '3600');
return res.status(503).sendFile(__dirname + '/maintenance.html');
}
const cake = await db.findCake(req.params.slug);
if (!cake) {
return res.status(404).sendFile(__dirname + '/404.html');
}
if (cake.status === 'discontinued' && cake.replacementUrl) {
return res.redirect(301, cake.replacementUrl); // always write 301!
}
if (cake.status === 'discontinued') {
return res.status(410).sendFile(__dirname + '/410.html');
}
res.status(200).render('cake', { cake }); // includes out-of-stock
cakes
});
WordPress / WooCommerce (no code)
Situation How
404 WordPress sends real 404s automatically for
✅
missing pages
301 redirects Redirection plugin or RankMath → Redirections
410 Redirection plugin: choose "410 – Gone" as the
action
Out of stock WooCommerce → Settings → Products → Inventory
→ leave "Hide out of stock items" unticked, so the
pages stay visible (200)
Maintenance A plugin like WP Maintenance Mode (check that it
sends 503, not 200)
If wrong
Mistake Result
❌
"Cake not found" shown with 200 Soft 404, wasted crawls
❌
res.redirect('/new/') with no Sends 302, a temporary move
number
Out-of-stock pages deleted (404) Ranking lost; must start again when the cake
❌
returns
Maintenance page with 200 Google may store "We'll be back soon" as your
❌
content

### Code 5: Response headers (the hidden label on every parcel)
Besides the status code, the server sends extra lines with every page. A few matter for
crawling.
Format: a good response for a cake page
HTTP/2 200
content-type: text/html; charset=UTF-8
content-encoding: br
last-modified: Wed, 04 Nov 2026 09:30:00 GMT
etag: "a7f3k-15320"
cache-control: public, max-age=0, must-revalidate
Header Meaning Crawling benefit
content-type: text/html; "This is a web page in Google reads text correctly
charset=UTF-8 standard text encoding" (Kannada, ₹ and other
symbols too)
"This file is compressed Smaller, faster download
content-encoding: br
with Brotli"
last-modified When the page last Lets Google ask "changed
changed since then?"
etag A fingerprint of this version Same purpose, more precise
of the page
cache-control How long copies may be Controls freshness
kept
How last-modified and etag save crawl budget
Googlebot's next visit:
GET /cakes/eggless-cakes/ HTTP/2
if-modified-since: Wed, 04 Nov 2026 09:30:00 GMT
if-none-match: "a7f3k-15320"
"I have the version from 4th November. Has it changed?"
Server, if nothing changed:
HTTP/2 304
"No change, use your copy." No page is sent, so the visit is very fast, and Google can spend
its time on pages that did change.
👉
Good hosting, caching plugins and CDNs usually add these headers automatically. You
mainly need to check they're there, not write them.
The maintenance response
HTTP/2 503
retry-after: 3600
content-type: text/html; charset=UTF-8
Preview of Stage 4: X-Robots-Tag
A header can also say "don't show this in search results," which is useful for PDFs:
x-robots-tag: noindex
We'll cover it properly in Indexing. For now, know that it exists. It works only if the file is
allowed in robots.txt, because Google must crawl the file to see the header.
How to see headers
Chrome: F12 → Network → reload → click the page → Headers → Response Headers
Command line: curl -I https://sweetcrumb.in/cakes/eggless-cakes/

### Code 6: The 404 page itself
A good 404 page helps people find their way, and gives Google links to follow.
Format:
404.html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | SweetCrumb Bakery</title>
</head>
<body>
<!-- Same main menu as every page: roads back into the site -->
<nav>
<a href="/">Home</a> |
<a href="/cakes/">Cakes</a> |
<a href="/cookies/">Cookies</a> |
<a href="/contact/">Contact</a>
</nav>
<main>
<h1>Sorry, we couldn't find that page</h1>
<p>The cake you're looking for may have moved or sold out for good.</p>
<h2>Popular right now</h2>
<a href="/cakes/eggless-cakes/">Eggless Cakes</a>
<a href="/cakes/birthday-cakes/">Birthday Cakes</a>
<a href="/cakes/eggless-cakes/truffle/">Eggless Chocolate Truffle</a>
<p>Need help? <a href="/contact/">Contact us</a> or order on WhatsApp.
</p>
</main>
</body>
</html>
Rules
✅
Returns a real 404 code: the page shows nice content, but the hidden code still
says 404
✅
Has the main menu and helpful links
❌
No automatic redirect to the homepage. That turns it into a soft 404.
❌
<!-- Don't do this on a 404 page -->
<meta http-equiv="refresh" content="3; url=/">

### Code 7: The HTML page, weight and files
Googlebot downloads the HTML and the files it refers to (CSS, JS, images). Lighter pages
mean faster crawling.
Format: the <head> and images of a crawl-friendly page
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eggless Cakes in Bengaluru | SweetCrumb Bakery</title>
<!-- One combined, compressed CSS file (not 15 separate ones) -->
<link rel="stylesheet" href="/css/style.min.css">
<!-- JavaScript loads without blocking the page; "defer" = run after HTML
is read -->
<script src="/js/main.min.js" defer></script>
</head>
<body>
<!-- Images: compressed WebP, real size, native lazy loading below the fold
-->
<img src="/images/eggless-truffle-cake.webp"
alt="Eggless chocolate truffle cake"
width="600" height="400"
loading="lazy">
<!-- Internal links point straight to FINAL addresses (no redirects) -->
<a href="/cakes/birthday-cakes/">Birthday Cakes</a>
</body>
Code Crawling benefit
style.min.css (minified, combined) Fewer, smaller files to fetch
on scripts The page HTML is read without waiting for JS
defer
.webp , correct width / height Smaller downloads; no layout jumps
loading="lazy" Images further down load only when needed. The
real address stays in , so Google still finds it.
src
Links to final addresses No wasted redirect hops
⚠
Lazy loading done wrong
❌
<!-- The real image address is hidden in data-src; only JavaScript moves
it to src -->
<img data-src="/images/eggless-truffle-cake.webp" src="placeholder.gif">
Google may see only the placeholder. Use the browser's own loading="lazy" instead.
Size limit to know
Googlebot reads only the first 15 MB of an HTML file. Normal pages are nowhere near this,
but pages with huge amounts of code embedded inside the HTML can be cut off.

### What shouldn't be there: wrong code vs right code
❌ ✅
No. Should not be there Why it's wrong Write it like this
1 Disallow: / in robots.txt Blocks the Block only /admin/ , /cart/ ,
whole site etc.
2 Disallow: /css/ or /js/ Google can't see Don't block design files
the page design
3 Firewall rule blocking every Blocks real Block only unverified bots
"bot" Googlebot (403)
4 RewriteRule ... [R] (no Apache's default [R=301]
number) is 302
5 Express's
res.redirect('/new/') res.redirect(301,
default is 302 '/new/')
6 Separate http→https and Creates 2 hops One combined rule, one hop
www→non-www rules
7 Every deleted page → / Treated as soft 301 to the closest page, or
404 404/410
8 "Not found" page sent with 200 Soft 404 http_response_code(404)
9 Maintenance page with 200 Google may 503 + Retry-After
store "Back
soon"
10 <meta http-equiv="refresh" Hides the 404, Plain 404 page with helpful
on the annoys people links
content="3; url=/">
404 page
❌ ✅
No. Should not be there Why it's wrong Write it like this
11 <img data-src="..."> with a Image may be <img src="..."
JS-only swap invisible to loading="lazy">
Google
12 Internal links to old, redirected Extra hop on Link to the final address
addresses every visit
13 Redirect rules after WordPress Your redirects Redirects first, WordPress
rules in .htaccess may never run last
14 Two caching plugins at once Conflicts, errors, Exactly one caching solution
500s
15 Editing .htaccess with no One typo = Back up first, test right after
backup whole site 500

### SweetCrumb's complete crawling setup
sweetcrumb.in (root folder)
│
├── robots.txt ← Code 1: gate notice + sitemap line
├── .htaccess ← Code 3: one-hop redirects, 301s, 410s, 404 page,
compression, caching
├── sitemap.xml ← from Discovery: only 200-OK final addresses
├── 404.html ← Code 6: helpful page, real 404 code
├── 410.html ← "This item is gone for good," with helpful links
├── maintenance.html ← shown with 503 + Retry-After
├── css/style.min.css ← Code 7: one light CSS file (NOT blocked)
├── js/main.min.js ← Code 7: deferred JS (NOT blocked)
├── images/*.webp ← Code 7: compressed images (NOT blocked)
└── cake.php ← Code 4: sends 200 / 301 / 404 / 410 / 503
correctly
In front of the website:
└── Cloudflare ← Code 2: CDN + compression + bot rules that allow
verified bots
Code 5: response headers (last-modified, etag,
br compression)

### How to check everything (step by step)
Check How What you want
robots.txt is Open ; No ; status
sweetcrumb.in/robots.txt Disallow: /
correct Search Console → Settings → robots.txt "Fetched"
Googlebot isn't Search Console → URL Inspection → Test "URL is available to
blocked live URL Google"
One-hop curl -IL One 301 , then 200
redirects http://www.sweetcrumb.in/Cakes
Renamed pages curl -I 301 + correct location:
https://sweetcrumb.in/eggless-cake-
collection/
Removed pages curl -I 410
https://sweetcrumb.in/diwali-2024-
offer/
Real 404 curl -I https://sweetcrumb.in/this- 404 , not 200 or 301
does-not-exist/
Out-of-stock curl -I the cake page 200
cake
Compression or
curl -I -H "Accept-Encoding: br, content-encoding: br
gzip" https://sweetcrumb.in/ gzip
Change headers and/or
curl -I last-modified
https://sweetcrumb.in/cakes/ etag present
Server speed PageSpeed Insights, or curl -w "% TTFB well under 0.8 s
{time_starttransfer}"
Whole-site errors Screaming Frog → Response Codes + No chains, loops, 5xx, or
Redirect Chains report internal links to 404s
Google's view Search Console → Crawl stats + Pages Mostly 200, low response
time, no host problems

### One-line summary
At the code level, crawling is about every layer saying "yes" correctly and quickly:
robots.txt lets Google in, the firewall recognises the real Googlebot, the server and
code send the right status code in one hop, the headers help Google skip unchanged
pages, and the page is light enough to fetch fast.

## Part 7: Extra material
Everything in this part is new, added to complete the Crawling topic.

### Extra: Words you will see in Crawling, in plain language
Word Plain meaning Bakery comparison
Crawl Googlebot visiting a page and The delivery boy knocking and
downloading it picking up the parcel
robots.txt A file telling robots which areas The notice board at the gate
not to enter
User-agent The name a robot gives itself when The delivery boy's name badge
it visits
Status code A 3-digit number the server The shopkeeper's first word at the
answers with door
Redirect An instruction to go to a different A "we have moved" notice
address
301 / 302 Permanent / temporary redirect Moved for good / closed for today
404 / 410 Not found / gone for good An empty plot / a shop closed
forever
Soft 404 A "not found" page that wrongly A "closed" sign on a door that is
says 200 OK open
5xx A server error The shop is on fire
503 Temporarily unavailable, come "Closed for renovation"
back later
TTFB Time from the request until the Time between knocking and the
first byte arrives door opening
Cache A saved, ready-made copy of a Cakes ready on the shelf
page
CDN Servers around the world holding Small counters in every area
copies of your files
Crawl budget How many pages Google will visit How many houses the delivery boy
on your site in a given time can visit in a day
Faceted Filters (flavour, weight, sort) that Every way of rearranging the shelf
navigation create many URLs gets its own address
Word Plain meaning Bakery comparison
Log file The server's record of every visit The shop's visitor register
Conditional "Has this changed since my last Asking "anything new on the shelf
request visit?" since Monday?"

### Extra: Which status code should this page return?
If you are ever unsure what a page should answer with, ask these five questions in order.
The first "yes" gives the answer.

### Extra: Search Console messages that point to a Crawling problem
In Search Console → Indexing → Pages, these messages usually mean the visit itself went
wrong:
Message What it means Fix
Blocked by robots.txt Google was told not to enter If the page should be visible,
remove the matching
Disallow rule
Not found (404) The address returns "not Restore the page, 301 it to the
found" closest match, or fix the links
pointing to it
Message What it means Fix
Soft 404 The page looks empty or "not Return a real 404 or 410, or fill
found" but returns 200 the page with useful content
Server error (5xx) The server failed when Google Check hosting, plugins and
visited errors; see Part 4
Page with redirect The address redirects Normal; make sure your own
elsewhere links and sitemap use the final
address
Redirect error A redirect loop or a chain that Fix the rule so it makes one
is too long hop to a working page
Blocked due to access Google received "no entry" Check the firewall, CDN and
forbidden (403) security plugin for rules that
block Googlebot
Discovered – currently Google knows the address but Better internal links, a faster
not indexed has not visited it yet server, fewer duplicate URLs

### Extra: Crawling mistakes at a glance
Mistake Result Where it is
explained
left in robots.txt The whole site stops being Part 2, mistake 1
Disallow: /
after launch crawled
CSS and JavaScript blocked in Google cannot see the page Part 2, mistake 2
robots.txt properly
Hiding a page with robots.txt The bare address can still appear Part 1, Part 2
instead of noindex in results mistake 3
302 used for a permanent move Google keeps the old address for Part 3
a long time
Every deleted page redirected to Treated as soft 404s Part 3, Rule 4
the homepage
Redirect chains and loops Wasted visits, or the page never Part 3, Rules 2 and
loads 3
Maintenance page sent with 200 Google may store "Back soon" as Part 3, and Part 6
your content Code 4
Mistake Result Where it is
explained
Cheap, slow hosting with no Fewer pages crawled, new pages Part 4
caching found late
Filters creating thousands of Crawl budget spent on Part 5
crawlable URLs duplicates
A firewall blocking the real The site slowly disappears from Part 6, Code 2
Googlebot Google
Editing .htaccess without a One typo takes the whole site Part 6, Code 3
backup down with a 500

### Extra: A simple monthly routine for Crawling
1. Open yoursite.com/robots.txt and confirm there is no Disallow: / and no
blocked CSS or JavaScript.
2. Open Search Console → Settings → Crawl stats and check average response time,
the 5xx percentage and host status.
3. Open Indexing → Pages and look at "Not found (404)," "Soft 404," "Server error (5xx)"
and "Blocked by robots.txt."
4. Run Screaming Frog once to find redirect chains, redirect loops and internal links to
404 pages.
5. Test the live URL of your most important page in URL Inspection to confirm
Googlebot can reach it.
6. After any redesign, plugin change or hosting change, repeat steps 1 to 5 the same
week.

### What comes next: Stage 3, Rendering
Crawling brings the page's code back to Google. Rendering is where Google runs that
code, including JavaScript, in a browser to see the page the way a visitor does. Stage 3
covers what Google can and cannot see after JavaScript runs, client-side vs server-side
rendering, blocked files, lazy-loaded content and how to test it.
