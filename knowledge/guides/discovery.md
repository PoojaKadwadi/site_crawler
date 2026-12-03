# How Google Discovers Your Website: The Complete Guide
·
This guide keeps every lesson exactly as we learned it in chat, in the same order, step by
step. Extra material that was not in the chat is added and marked Extra, so you can see
what is new. The running example is SweetCrumb Bakery (sweetcrumb.in), a small bakery
website in Bengaluru.

## Part 1: How Google works, the 5 stages
Here's the broad map first. Google's process has 5 stages, and each one is a gate: if your
site fails one, the later stages never happen.
1. Discovery. Google first has to learn that your URL exists, through links from other
sites, internal links, or your XML sitemap. Your lever: site architecture, internal linking,
sitemaps.
2. Crawling. Googlebot fetches the page's raw HTML. It decides how often and how
deeply to crawl based on your server speed and how important the site seems (the
"crawl budget"). Your lever: robots.txt, server response codes, speed, avoiding
duplicate or junk URLs.
3. Rendering. Google runs the JavaScript in a headless Chrome so it can see the page
the way a user does. This often happens later than crawling, sometimes days later.
Your lever: how much of your content depends on JS (SSR vs CSR), and whether CSS
and JS files are blocked.
4. Indexing. Google analyzes the rendered page: what it's about, its main content, and
whether it duplicates another page. It picks one canonical version and stores it in the
index. Not every crawled page gets indexed. Your lever: content quality and
uniqueness, canonical tags, structured data, title and heading signals.
5. Ranking and serving. When someone searches, Google pulls matching pages from the
index and orders them using hundreds of signals: relevance, quality and E-E-A-T, links,
page experience, freshness, intent match, and location. Your lever: content depth,
intent targeting, authority, and Core Web Vitals.
The key insight: stages 1–4 are mostly technical SEO, which decides whether you're even
eligible to compete. Stage 5 is where content and authority win. Many sites lose rankings
because of a silent failure in stages 2–4, not because their content is weak.

### Extra: What each stage needs from your website
Stage Simple meaning What your website SweetCrumb example
must provide
1. Google learns the Links pointing to the The new Eggless Cakes
Discovery page address exists page, and a sitemap page is linked from the
listing it Cakes menu and listed in
sitemap.xml
2. Googlebot visits and Permission to visit, a robots.txt does not block
Crawling downloads the page working page, a fast /cakes/, and the page
server opens with status 200 OK
3. Google runs the page Important content Cake names and prices
Rendering like a browser to see that does not hide are visible in the page
the final content behind JavaScript code, not loaded later
Stage Simple meaning What your website SweetCrumb example
must provide
4. Indexing Google decides to Useful, unique content One clear page for
store the page in its and clear signals about Eggless Cakes, not three
library the main version near-copies
5. Ranking Google orders stored The best answer for For "eggless cake
pages for each search what the searcher Malleshwaram", the page
wants shows location, flavours,
prices and reviews

### Extra: Simple meanings of the technical words above
Word Plain meaning
Headless Chrome A Chrome browser that runs without a screen,
used by Google to open pages automatically
SSR vs CSR Server-side rendering builds the page on the
server before sending it; client-side rendering
builds it in the visitor's browser with JavaScript
Canonical The one main version of a page that Google should
store when copies exist
E-E-A-T Experience, Expertise, Authoritativeness,
Trustworthiness: how much a page and its author
can be trusted
Core Web Vitals Google's measurements of loading speed,
responsiveness and visual stability
Crawl budget How many pages Google is willing and able to visit
on your site in a given time

## Part 2: Stage 1, Discovery (how Google finds your page)

### The simple idea
Imagine you open a new bakery in a small lane in Malleshwaram. It's beautiful and the
cakes are great, but nobody knows it exists. People can only find it in a few ways:
A friend tells them ("There's a new bakery near 8th Cross!")
They're walking down a street that leads to your shop
You put your bakery on a map or a directory
Google works exactly the same way. Before Google can show your website to anyone, it
must first find out that your page exists. That's Discovery.
Google uses a robot called Googlebot. Think of it as a delivery boy who never sleeps. He
walks from one website to another by following links, the way you follow road signs.
Whenever he sees a new link, he notes the address in his diary: "Visit this later."

### The 3 ways Google finds your page
1. Links from other websites ("word of mouth")
Say a popular food blog writes "Try the cakes at SweetCrumb Bakery" and links to your
site. Googlebot is already visiting that blog regularly, sees the link, and follows it to you.
👉
This is why getting mentioned on other sites matters, even for a brand-new website.
2. Links inside your own website ("roads inside your town")
Once Googlebot is on your homepage, it follows your menu and links to reach your other
pages.
Example: your bakery website has these pages:
Home
Cakes → Birthday Cakes, Wedding Cakes
Cookies
Contact
If your homepage links to "Cakes," and "Cakes" links to "Birthday Cakes," Googlebot walks
✅
through all of them easily.
Now suppose you create a page called "Eggless Cakes" but never link to it from
anywhere on your site. Googlebot has no road to reach it. That page is called an orphan
❌
page, like a house with no road leading to it. It may never be found.
3. Sitemap ("giving Google a map")
A sitemap is a simple file that lists every important page on your website, something like:
yoursite.com/
yoursite.com/cakes
yoursite.com/cakes/birthday-cakes
yoursite.com/cakes/eggless-cakes
yoursite.com/contact
You submit this list to Google through a free tool called Google Search Console. That's
like handing the delivery boy a printed list of every house in your colony so he doesn't
miss any.
👉
Website builders like WordPress (with Yoast or RankMath), Wix, and Shopify create this
file automatically.

### Why website structure matters here
Think about how many clicks it takes to reach a page from your homepage:
✅
Good structure (shallow): Home → Cakes → Birthday Cakes (2 clicks)
Bad structure (deep): Home → Products → Bakery → Items → Cakes → Special →
❌
Birthday (6 clicks)
Googlebot, like a busy person, gives more attention to pages that are easy to reach. Pages
buried deep get visited rarely, or never.
Simple rule: every important page should be reachable within 3 clicks from the
homepage.

### Clean, readable addresses (URLs) also help
❌ ✅
Confusing Clear
yoursite.com/p?id=4872&cat=9 yoursite.com/cakes/birthday-cakes
The clear version tells both people and Google what the page is about, and shows where it
sits in your structure (Birthday Cakes is inside Cakes).

### Practical checklist for Stage 1
✅
1. Make sure your homepage menu links to all your main sections
✅
2. Every page should be linked from at least one other page (no orphans)
✅
3. Keep important pages within 3 clicks of the homepage
✅
4. Use simple, readable URLs with words instead of numbers
✅
5. Create a sitemap and submit it in Google Search Console
✅
6. Try to get a few links from other trusted websites (local directories, Google
Business Profile, partners, blogs)
✅
7. When you publish a new page, link to it from an existing page right away

### One-line summary
Discovery = Google finding your page's address. If no road (link) leads to your page and
it's not on the map (sitemap), Google simply doesn't know it exists, no matter how good
the page is.

## Part 3: Practical examples for each checklist item
Let's keep using our bakery, SweetCrumb Bakery (sweetcrumb.in).

### 1. Homepage menu links to all main sections
What to do: Look at the top menu of your homepage.
❌
Bad: The menu only shows Home | About | Contact . Your Cakes and Cookies pages
exist, but they aren't in the menu, so visitors and Google have to hunt for them.
✅
Good:
Home | Cakes | Cookies | Custom Orders | About | Contact
Now every main section is one click from the homepage.
How to check: Open your homepage and ask: "Can I reach every main type of product or
service from this menu?"

### 2. No orphan pages
What to do: Make sure every page has at least one link pointing to it.
❌
Bad: You create a new page, "Diwali Special Sweets," and publish it. You share it on
WhatsApp but forget to link it anywhere on the website. Google may never find it.
✅ 🪔
Good: Add a banner on the homepage, " Diwali Specials are here → View now," and
also link it from the Cookies page: "Also see our Diwali Special Sweets."
How to check: For every page, ask: "Which other page on my site links here?" If the
answer is "none," it's an orphan.

### 3. Important pages within 3 clicks
What to do: Count the clicks from the homepage to your money-making pages.
❌
Bad:
Home → Shop → All Products → Bakery Items → Cakes → Birthday → Chocolate
Birthday Cake
(6 clicks)
✅
Good:
Home → Cakes → Chocolate Birthday Cake
(2 clicks)
Shortcut trick: Add a section on the homepage called "Best Sellers" that links directly to
your top 5 products. That makes them just 1 click away.

### 4. Simple, readable URLs
What to do: Look at the address bar when you open each page.
❌ ✅
Page Bad URL Good URL
Birthday cakes sweetcrumb.in/index.php?cat=12 sweetcrumb.in/cakes/birthday-cakes
Eggless cakes sweetcrumb.in/page-47 sweetcrumb.in/cakes/eggless-cakes
Contact sweetcrumb.in/p/xyz123 sweetcrumb.in/contact
Rules to follow:
Use small letters only
Separate words with hyphens (-), not underscores (_) or spaces
Keep it short; avoid dates and random numbers
Show the hierarchy: /cakes/eggless-cakes tells Google "Eggless Cakes is part of
Cakes"
In WordPress: go to Settings → Permalinks and choose "Post name."

### 5. Create and submit a sitemap
Step-by-step (WordPress example):
1. Install the free RankMath or Yoast SEO plugin
2. It creates your sitemap automatically at sweetcrumb.in/sitemap_index.xml
3. Open that link in your browser to confirm you see a list of your pages
4. Go to Google Search Console (search.google.com/search-console) and add your
website
5. In the left menu, click Sitemaps, paste sitemap_index.xml , and click Submit
6. After a few days, it should say "Success" and show how many pages Google found
For Wix or Shopify: the sitemap is already at yoursite.com/sitemap.xml . Just submit it
in Search Console (steps 4–5).

### 6. Get links from other trusted websites
For a new local business, here are easy, practical places to start:
Where What to do
Google Business Profile Create a free listing and add your website link
Justdial, Sulekha, IndiaMART List your bakery with the website link
Zomato / Swiggy Many restaurant pages allow a website link
Instagram & Facebook bio Put your website link in the bio
Local partners Ask the event planner or decorator you work with
to mention "Cakes by SweetCrumb" with a link on
their site
Local blogs A Bengaluru food blogger reviews your cakes and
links to you
👉
Even 5–10 such links help Google discover a new site faster.

### 7. Link new pages from existing pages right away
Example: You write a blog post, "How to Choose the Right Birthday Cake for Kids."
✅
Do these 3 things the same day:
1. Add it to your Blog page list
2. Inside the "Birthday Cakes" page, add a line: "Not sure which cake to pick? Read our
guide → How to Choose the Right Birthday Cake"
3. Inside the blog post, link back to your product: "See our Birthday Cake collection here"
Now Google finds the new post from two roads, and your product page gets support from
the blog too.
Bonus: In Search Console, use the URL Inspection tool. Paste the new page's URL and
click "Request Indexing." That's like calling the delivery boy: "New house here, please
come!"

### Quick self-test for your own website
Take 10 minutes and answer these:
Can I reach every main section from the homepage menu?
Is any page not linked from anywhere?
Are my top pages 3 clicks or less from the homepage?
Do my URLs have readable words instead of numbers?
Have I submitted a sitemap in Search Console?
Is my website listed on at least 3–5 other sites?
Did I link my latest page from an older page?
✅
If you tick all 7, your Discovery stage is in good shape.

## Part 4: Readable URLs and how they help discovery

### First, an honest truth
Google can find and read a page with a number-style URL like sweetcrumb.in/page?
id=47 . Readable words in a URL are not magic, and Google itself says the words in a URL
are only a very small signal.
So why do they matter? Because the way you build URLs can either make Google's job
easy or create confusion that wastes its time. Let's see how.

### What is a URL? (Simple meaning)
A URL is the address of a page, just like a house address.
House address Website address
Bengaluru sweetcrumb.in (your website)
Malleshwaram /cakes (a section)
8th Cross, House No. 12 /birthday-cakes (a specific page)
So sweetcrumb.in/cakes/birthday-cakes is like saying "SweetCrumb → Cakes section →
Birthday Cakes page."

### Reason 1: One page = one address (the biggest benefit)
This is the most important point, so let's go slowly.
Many websites, especially shopping sites, build URLs with settings attached after a ? :
sweetcrumb.in/products?id=12
sweetcrumb.in/products?id=12&sort=price
sweetcrumb.in/products?id=12&sort=price&color=pink
sweetcrumb.in/products?id=12&color=pink&sort=price
sweetcrumb.in/products?id=12&ref=whatsapp
To you, all 5 show the same chocolate cake. But to Googlebot, these are 5 different
addresses.
Real-life example: Imagine the delivery boy has a list of 100 houses to visit today. But your
colony gave him the same house under 50 different addresses. He wastes half his day
knocking on the same door again and again, and never reaches your new houses (your
new pages).
That's exactly what happens with messy URLs. Google spends its limited visiting time
(called crawl budget) on duplicates and may discover your new pages late, or not at all.
✅
With clean URLs:
sweetcrumb.in/cakes/chocolate-cake
One cake, one address. Google visits it once and moves on to discover your other pages.
💡
For a small website with 20–50 pages, this problem is small. For a shop with
hundreds of products and filters (size, colour, price), it can become serious.

### Reason 2: Folders show Google the "map" of your site
Compare these two:
❌
Flat and confusing:
sweetcrumb.in/p47
sweetcrumb.in/p48
sweetcrumb.in/p49
Google can't tell which pages belong together.
✅
Organized like folders:
sweetcrumb.in/cakes/birthday-cakes
sweetcrumb.in/cakes/eggless-cakes
sweetcrumb.in/cookies/butter-cookies
sweetcrumb.in/blog/how-to-choose-a-cake
Now Google can see the structure clearly:
There's a Cakes section with 2 pages
There's a Cookies section
There's a Blog section
Real-life example: In a library, books arranged on shelves by subject (Cooking → Baking →
Cakes) are easy to find. Books thrown in random piles with only numbers are hard to find,
even for the librarian.
Bonus for you: In Google Search Console, you can check reports by folder, such as "How
many of my /cakes/ pages are discovered?" That's impossible with p47 , p48 style
URLs.

### Reason 3: People share and link to readable URLs more
Remember from Stage 1: links from other websites are one of the main ways Google
discovers pages.
Which link would you happily share on WhatsApp or put on your blog?
❌
sweetcrumb.in/index.php?cat=12&item=884&sess=a7f3k
✅
sweetcrumb.in/cakes/eggless-cakes
The second one:
Looks trustworthy (not like spam or a broken link)
Tells people what they'll get before clicking
Is easy to copy, remember, and type
More sharing → more links → more roads for Google to find your page.
Also, when someone pastes your bare link on their site, the words
eggless-cakes
themselves give Google a hint about what the linked page is.

### Reason 4: You can spot problems easily
When you check your own website (in Search Console or with a tool), you'll see a list of
URLs.
❌
A list like p47, p48, p112, p113 tells you nothing. You can't tell if your "Eggless
Cakes" page was discovered or not.
✅
A list like /cakes/eggless-cakes, /cookies/butter-cookies lets you instantly see:
"Oh, my Diwali page is missing!" (an orphan page)
"Why are there two pages for chocolate cake?" (a duplicate)
Clean URLs make it easier for you to fix discovery problems.

### Bonus (beyond discovery)
Readable URLs also help later:
In search results, Google shows a path like
sweetcrumb.in › cakes › eggless-
cakes under your title. People trust it and click more.
Users understand where they are on your site.

### Rules for writing good URLs
✅ ❌
Do Don't
/eggless-cakes /Eggless_Cakes (capitals, underscores)
Use hyphens between words Use spaces (they become %20 )
Keep it short:
/birthday-cakes /best-tasty-yummy-birthday-cakes-in-
bangalore-online-order (keyword stuffing)
✅ ❌
Do Don't
Use the folder structure: /cakes/birthday- Use random IDs: /p?id=47
cakes
Use English words that people search for Use dates if content is evergreen:
/2024/05/birthday-cakes
Keep one URL per page Let filters create endless variations

### Important warning: don't rush to change old URLs
If your website already exists and has ugly URLs, don't just change them overnight.
Here's why:
Other websites, WhatsApp shares, and Google itself know your old address
If you change it, the old address shows "Page Not Found" (404)
You lose the links and Google has to rediscover everything
The right way: If you change a URL, set up a 301 redirect from the old address to the new
one. It's like putting a notice at your old shop: "We've moved to 8th Cross → this way."
Google then transfers the value of the old page to the new one.
👉
For a new website, set clean URLs from day one. For an old website, only change URLs
if they're really bad, and always with redirects.

### Quick check on your own website
1. Open 5 pages of your website and look at the address bar
2. Ask for each one:
Can I understand what the page is about just from the URL?
Does it show which section it belongs to?
Does the same page open under different URLs (with ? settings)?
3. If you use WordPress, check Settings → Permalinks → "Post name"

### One-line summary
Clean URLs give every page one clear address and show Google the map of your site.
That helps Googlebot spend its time discovering new pages instead of getting lost in
duplicates.

## Part 5: Six more things to understand about Discovery
There are 6 more important points about discovery. These are where many websites
quietly fail, so they're worth knowing.

### 1. Google follows only real links
Googlebot can only follow a proper link, the kind written in the website code like this:
<a href="/cakes/eggless-cakes">Eggless Cakes</a>
Some websites make "links" that only look like links: a button that works only when
clicked, using JavaScript.
<span onclick="goTo('eggless')">Eggless Cakes</span>
A person can click it and reach the page. Googlebot doesn't click buttons. It only reads
addresses written in href , so it never finds the page.
Real-life example: A road sign that says "Eggless Cakes →" helps everyone. A shopkeeper
who says "Ask me and I'll take you there" helps only people who ask. Googlebot doesn't
ask.
How to check: On a computer, right-click your menu item → Inspect. If you see <a
href="..."> , it's good. If you see only a button or onclick , ask your developer to
change it.

### 2. "Load More" buttons and endless scrolling hide pages
Suppose your Cakes page shows 12 cakes, and then a "Load More" button shows the next
12. Or new cakes appear as you scroll down.
Googlebot doesn't scroll and doesn't press buttons. It may see only the first 12 cakes.
Cakes 13 to 60 may never be discovered.
✅
Fix: Also add normal page numbers with real links:
sweetcrumb.in/cakes?page=1
sweetcrumb.in/cakes?page=2
sweetcrumb.in/cakes?page=3
Now Googlebot can walk page by page and find every cake. (A ?page= setting is fine
here, because each page shows different products.)

### 3. Broken links are dead-end roads
If your page links to /cakes/rasmalai-cake , but you deleted that page, Googlebot
reaches a "404 – Page Not Found."
A few of these are normal. But many broken links:
Waste Googlebot's time
Break the "road" to other pages beyond it
Also watch for redirect chains. Say A sends to B, B sends to C, and C sends to D. That's
like the delivery boy being told "We moved" four times. He may give up. Always link
directly to the final address.
How to check: Google Search Console → Pages report shows "Not found (404)." Free
tools like Screaming Frog (free up to 500 pages) list all broken links.

### 4. Extra "roads" that help: breadcrumbs, footer, related products
Besides the main menu, these give Google more paths to your pages:
Breadcrumbs: the small path at the top of a page, Home > Cakes > Eggless Cakes .
Each word is a link, so every page links back up to its section.
Footer links: links at the bottom of every page to important sections
"Related products" / "You may also like": a Chocolate Cake page links to Black Forest
and Truffle cakes
Links inside content: in a blog post, "see our eggless birthday cakes" with the words
linked
Simple idea: the more natural roads lead to a page, the faster and more often Google visits
it, and the more important Google thinks it is.

### 5. The sitemap should list only "good" pages
A sitemap is a list you give Google, so it should be clean. Include only pages that:
✅
Open properly (not 404)
✅
Are the final address (not redirected)
✅
You actually want people to find in Google
Don't include:
❌
Thank-you pages, login pages, cart pages
❌
Duplicate versions of the same page
❌
Old deleted pages
Example: If your sitemap has 100 pages and 40 of them are broken or duplicates, Google
starts trusting your sitemap less, like a delivery list where 40% of the addresses are
wrong.
Also know: a sitemap is a suggestion, not an order. Google may still skip pages it thinks
are weak. Internal links are usually a stronger signal than the sitemap.

### 6. "Discovered" doesn't mean "visited" or "shown in Google"
This is the most misunderstood part. In Google Search Console, you may see:
"Discovered – currently not indexed"
It means: "Google knows this address exists, but hasn't visited it yet (or decided not to)."
Status What it means Bakery example
Discovered Google has the address The delivery boy wrote your address in his
diary
Crawled Google visited the page He knocked and looked inside
Indexed Google stored it to show in He added your shop to the city guidebook
search
Common reasons a page stays stuck at "Discovered":
Too few internal links point to it (Google thinks it's unimportant)
Your site has too many low-value or duplicate pages
Your server is slow, so Google visits less
👉
That leads directly to Stage 2: Crawling.

### Discovery: complete summary
1. Google finds pages through links from other sites, internal links, and sitemaps
2. Keep important pages within 3 clicks and with no orphans
3. Use clean, readable URLs, one address per page
4. Use real <a href> links, not JS-only buttons
5. Avoid relying only on "Load More" or infinite scroll; add numbered pages
6. Fix broken links and redirect chains
7. Add extra roads: breadcrumbs, footer, related items, in-content links
8. Keep the sitemap clean
9. Remember that discovered ≠ crawled ≠ indexed

## Part 6: Is code checking part of Discovery or the next stage?
Both. Code-level checking isn't a separate stage. It runs through every stage, because at
each stage Google reads a different part of your code.
Think of it like a house inspection. One inspector checks the road and gate (can I reach
the house?), another checks the door and locks (can I enter?), and another checks the
rooms inside (what's in here?). They all look at the same house, but for different things.

### Which code checks belong to which stage
Stage What Google looks for in the code Example check
1. Links: are there real <a href> links Menu uses <a href="/cakes"> , not
Discovery to other pages? buttons
onclick
2. Crawling Permission and the door: is Google robots.txt isn't blocking pages; the
allowed in, and does the page open? page returns "200 OK," not 404/500
3. JavaScript: does content appear Product names and prices are in the
Rendering only after JS runs? HTML, not loaded later by JS
4. Indexing Tags in the : title, is present; no accidental
<head> <title>
description, canonical, noindex noindex tag
5. Ranking Quality signals: speed, mobile- Page loads fast; schema for products
friendliness, structured data and reviews

### For Discovery, the code checks are only these few
1. Links are real <a href> links, not JS-only clicks
2. Links are present in the original HTML, not added only after scrolling or clicking
3. No rel="nofollow" on your own internal links (it tells Google "don't follow this
road")
4. Sitemap file is valid: open yoursite.com/sitemap.xml and see the list

### An easy way to check (no coding needed)
1. Open your page in Chrome on a computer
2. Press Ctrl + U. This shows the raw HTML, the page before JavaScript runs
3. Press Ctrl + F and search for a link, for example eggless-cakes
✅
Found → Google can discover it
Not found, but you can see the link on the page → it's being added by JavaScript.
⚠
Google may find it later during Rendering (Stage 3), but it's slower and less reliable
That simple test connects Discovery to Crawling and Rendering. You'll see it again in those
stages.
So: code checking is a tool used in every stage, and we learn the relevant checks with
each one.

### Extra: Ctrl + U vs Inspect, what is the difference?
Tool What it shows Use it to answer
View Source (Ctrl + U) The raw HTML the server Can Google discover this
sends, before JavaScript runs link on its first read?
Inspect (right-click → The live page after JavaScript Is the link a real <a href>
Inspect, or F12) has changed it or a button?
Search Console → URL The HTML Google itself saw Did Google actually see
Inspection → View crawled my links?
page
On a Mac, View Source is Cmd + Option + U.

## Extra: How the webpage you see connects to the code
Everything you see on a webpage, every word, menu, image and button, is written
somewhere in the page's code. The browser reads the code and draws the page for
people; Googlebot reads the same code directly. Once you can match the two, every code
example in this guide becomes easy to place.

### The 3 languages of a webpage
Think of building SweetCrumb's shop:
Language What it does Bakery comparison Does Googlebot read it
for discovery?
✅
HTML The content and The walls, rooms, Yes, this is what
structure: headings, signboards and shelves Google mainly reads
text, links, images
CSS The look: colours, The paint, lighting and Only to understand
fonts, sizes, layout decoration layout; it does not
create links
JavaScript The behaviour: The electricity that Only later, during
(JS) buttons, sliders, Load makes doors slide and Rendering (Stage 3),
More, pop-ups lights blink and not always reliably
👉
For Discovery, HTML is what matters. If a link or a piece of text is in the HTML, Google
can read it on its first visit.

### Practical example: one SweetCrumb product page
The picture shows the Eggless Cakes page on the left, the way a visitor sees it, and the
code behind each part on the right. Each number on the left matches the same number on
the right.
No. What the visitor The code behind it Where in Why it matters
sees the code for SEO
1 "Eggless Cakes | Inside Becomes the
<title>Eggless Cakes |
SweetCrumb" on SweetCrumb</title> <head> blue clickable
the browser tab (invisible title in Google
part) results
2 The menu: Home, Top of Every menu
<nav><a
Cakes, Cookies, href="/cakes/">Cakes</a> <body> word is a road
Contact for Discovery
...</nav>
3 Home › Cakes › <a href="/cakes/">Cakes</a> Below the Links deep
Eggless Cakes menu pages back up
› Eggless Cakes
to their
section
No. What the visitor The code behind it Where in Why it matters
sees the code for SEO
4 The big heading <h1>Eggless Cakes</h1> Start of Tells Google
"Eggless Cakes" the main topic
<main>
of the page
5 A sentence with <p>... <a Inside <p> is normal
an underlined, text; the
href="/cakes/birthday- <main> <a>
clickable phrase cakes/">birthday inside is a link
celebrations</a>.</p> with anchor
text
6 The cake photo Inside Google cannot
<img
src="/images/truffle.jpg" <main> "see" the
alt="Eggless chocolate photo; it reads
truffle cake"> the alt
words
7 The cake name <a href="/cakes/eggless- Inside A road to the
you click to open product page
cakes/truffle/">Eggless <main>
its page Chocolate Truffle</a>
8 About and End of Second set of
<footer><a
Contact at the href="/about/">About</a> <body> roads on every
very bottom page
...</footer>

### The same page as one block of code
Here is the code for the page in the picture, with each part numbered to match:
<!DOCTYPE html>
<html lang="en">
<head>
<!-- 1: shows on the browser tab and as the title in Google results -->
<title>Eggless Cakes | SweetCrumb</title>
<!-- CSS (the paint) is linked here; visitors never see this line -->
<link rel="stylesheet" href="/css/style.css">
</head>
<body>
<!-- 2: the menu bar at the top -->
<nav>
<a href="/">Home</a> |
<a href="/cakes/">Cakes</a> |
<a href="/cookies/">Cookies</a> |
<a href="/contact/">Contact</a>
</nav>
<!-- 3: the small path under the menu -->
<nav aria-label="Breadcrumb">
<a href="/">Home</a> › <a href="/cakes/">Cakes</a> › Eggless Cakes
</nav>
<main>
<!-- 4: the big heading -->
<h1>Eggless Cakes</h1>
<!-- 5: normal text, with one clickable phrase inside -->
<p>Freshly baked, perfect for
<a href="/cakes/birthday-cakes/">birthday celebrations</a>.</p>
<!-- 6: the photo; alt is the description Google reads -->
<img src="/images/truffle.jpg" alt="Eggless chocolate truffle cake">
<!-- 7: the clickable cake name -->
<a href="/cakes/eggless-cakes/truffle/">Eggless Chocolate Truffle</a>
</main>
<!-- 8: the bottom of the page -->
<footer>
<a href="/about/">About</a> |
<a href="/contact/">Contact</a>
</footer>
</body>
</html>

### Reading the code: 4 simple rules
1. Tags come in pairs. <h1> opens and </h1> closes; the words in between are what
people see. Like a gift box: the tags are the box, the words are the gift.
2. is invisible, is visible. The head holds information for browsers and
<head> <body>
Google (title, description, structured data). The body holds everything drawn on
screen.
3. Attributes add details. In <a href="/cakes/"> , href is an attribute that says where
the link goes. In <img alt="..."> , alt describes the image.
4. Tags sit inside tags. <a> inside <p> means the link is part of that sentence. <p>
inside <main> means that sentence is part of the main content.

### Text vs images: an important SEO point
On the page Can Google read the SweetCrumb example
words?
✅
Words typed as text in Yes <h1>Eggless Cakes</h1>
HTML
❌
Words painted inside a No, Google sees only A banner image that says "Diwali
photo or banner an image Sale"
✅
A photo with an It reads the alt words
alt alt="Eggless chocolate truffle
description cake"
❌
A photo without It does not know
alt <img
what the photo shows src="/images/IMG_2045.jpg">
👉
Never put important words, such as offers, product names or a menu, only inside an
image. Write them as real text, and give every meaningful image an alt description. Also
give image files readable names: instead of .
eggless-truffle-cake.jpg IMG_2045.jpg

### Try it yourself: find any part's code in 10 seconds
1. Open any page of your website in Chrome on a computer.
2. Right-click on the part you want, for example the heading or a cake photo.
3. Choose Inspect. A panel opens with that part's code highlighted.
4. Move the mouse over different lines in the panel. Chrome highlights the matching
part on the page, exactly like the numbers in the picture.
This works for every part of every website. It is the quickest way to answer "which code is
drawing this?"

### The CSS part: how each part gets its look
CSS is the paint. It decides colours, sizes, borders, spacing and layout. Each CSS rule
names a part of the HTML and says how it should look. For Discovery, the key fact is
simple: CSS can make things look different or hide them, but it can never create a link.
No. What the CSS rule Meaning in plain Effect on
visitor sees words Discovery
✅
1 Brown menu nav { background: Paint the menu bar None, links
bar #8B4513; padding: brown and add space stay links
inside it
12px; }
✅
2 Big dark Make the main None
h1 { font-size:
heading 32px; color: heading big and dark
brown
 #3E2723; }
✅
3 Box around .card { border: Draw a thin grey None
each cake border around every
1px solid #ddd; }
element marked
class="card"
No. What the CSS rule Meaning in plain Effect on
visitor sees words Discovery
✅
4 Green .btn { Make the button None
rounded green with rounded
background:
button #25D366; border- ends
radius: 20px; }
✅
5 Dropdown Hide the list until the Fine, the links
.dropdown {
that opens on display: none; } mouse is over "Cakes" are still written in
hover and li:hover the HTML
.dropdown {
display: block; }
❌
6 Menu @media (max- On screens narrower Bad if nothing
vanishes on width: 600px) { than 600px, hide the replaces it:
phones nav { display: menu Google browses
none; } } as a phone
How CSS connects to HTML: a rule starting with a tag name ( nav , h1 ) styles every tag
of that type. A rule starting with a dot ( .card , .btn ) styles every element that has that
class, for example <div class="card"> . The CSS usually lives in a separate file linked
from the <head> :
<link rel="stylesheet" href="/css/style.css">
⚠
Watch out: CSS can also hide important text with display: none or by making it the
same colour as the background. Hiding text from visitors while showing it to Google is
treated as a trick by Google. Hide only things that appear on a click or hover, like
dropdowns and tabs.

### The JavaScript part: how things move and react
JavaScript is the electricity. It makes things happen when visitors click, scroll or wait:
sliders, pop-ups, Load More buttons and content fetched later. For Discovery, Googlebot
does not click, scroll or hover, and it runs JavaScript only later, at the Rendering stage,
and not always fully.
Simple rule: let JavaScript make the page nicer, never make it the only way to reach a
page or read important content. A useful test: if a part of the page disappears when
JavaScript is switched off, Google may not see it on its first visit.
Try it: in Chrome, press F12, then Ctrl + Shift + P, type "Disable JavaScript", press Enter,
and reload the page. Whatever is still visible and clickable is safe for Discovery.

### What should not be there: wrong code vs right code
These are the mistakes from our chat, all in one place. The important thing to notice: the
visitor often sees exactly the same page either way. Only the code decides whether
Google can find the page behind it.
Also not in the code: <link rel="next"> and <link rel="prev"> (old, ignored by
Google), and <changefreq> or <priority> in the sitemap (ignored).

### The full example: HTML, CSS and JavaScript together
This is the complete SweetCrumb page with all three languages, written the right way. The
comments show which picture and number each part belongs to.
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- HTML 1: browser tab and Google result title -->
<title>Eggless Cakes | SweetCrumb</title>
<!-- ===== CSS: the paint (usually in /css/style.css) ===== -->
<style>
/* CSS 1: menu bar colour and spacing */
nav { background: #8B4513; padding: 12px; }
nav a { color: #fff; margin-right: 16px; }
/* CSS 2: the big heading */
h1 { font-size: 32px; color: #3E2723; }
/* CSS 3: box around each cake */
.card { border: 1px solid #ddd; border-radius: 8px; padding: 12px; }
/* CSS 4: the WhatsApp button */
.btn { background: #25D366; color: #fff; border-radius: 20px; padding:
8px 16px; }
/* CSS 5: dropdown hidden until hover. OK: links are still in the HTML */
.dropdown { display: none; }
li:hover .dropdown { display: block; }
/* CSS 6 done RIGHT: on phones, show the menu as a stacked list,
never hide it completely */
@media (max-width: 600px) {
nav li { display: block; }
}
</style>
</head>
<body>
<!-- HTML 2: the menu, real <a href> links, same on phone and desktop -->
<nav>
<ul>
<li><a href="/">Home</a></li>
<li><a href="/cakes/">Cakes</a>
<ul class="dropdown">
<li><a href="/cakes/birthday-cakes/">Birthday Cakes</a></li>
<li><a href="/cakes/eggless-cakes/">Eggless Cakes</a></li>
</ul>
</li>
<li><a href="/cookies/">Cookies</a></li>
<li><a href="/contact/">Contact</a></li>
</ul>
</nav>
<!-- HTML 3: breadcrumb -->
<nav aria-label="Breadcrumb">
<a href="/">Home</a> › <a href="/cakes/">Cakes</a> › Eggless Cakes
</nav>
<main>
<!-- HTML 4: main heading -->
<h1>Eggless Cakes</h1>
<!-- Offer written as TEXT, not painted in an image -->
<h2>Diwali Sale on sweets</h2>
<!-- HTML 5: text with a link that has meaningful words -->
<p>Freshly baked, perfect for
<a href="/cakes/birthday-cakes/">birthday celebrations</a>.</p>
<!-- HTML 6 + 7: a product card -->
<div class="card">
<img src="/images/eggless-truffle-cake.jpg" alt="Eggless chocolate
truffle cake">
<a href="/cakes/eggless-cakes/truffle/">Eggless Chocolate Truffle</a>
<a class="btn" href="https://wa.me/91XXXXXXXXXX">Order on WhatsApp</a>
</div>
<!-- Pagination: real links, AND a Load More button for visitors -->
<nav aria-label="Pages">
<a href="/cakes/eggless-cakes/">1</a>
<a href="/cakes/eggless-cakes/?page=2">2</a>
<a href="/cakes/eggless-cakes/?page=2">Next →</a>
</nav>
<button id="loadBtn">Load More</button>
<!-- Reviews written in the HTML by the server, not only fetched later --
>
<section id="reviews">
<h2>Customer reviews</h2>
<p>"Best eggless cake in Malleshwaram!"</p>
</section>
</main>
<!-- HTML 8: footer links on every page -->
<footer>
<a href="/about/">About</a> |
<a href="/contact/">Contact</a>
</footer>
<!-- ===== JavaScript: the electricity (usually in /js/main.js) ===== -->
<script>
// JS 1: Load More is an EXTRA for visitors; the page links above
// already let Google reach every cake
document.getElementById('loadBtn').onclick = () => loadMoreCakes();
// JS 2: photo slider. OK because all slide images are in the HTML
// setInterval(nextSlide, 3000);
// JS 3: pop-up message after adding to cart. No SEO effect
function addToCart() { showToast('Added to cart'); }
// JS 5: extra reviews may load later; the important ones are
// already written in the HTML above
fetch('/api/more-reviews').then(showMoreReviews);
</script>
</body>
</html>

### The same page done wrong (for comparison)
This version looks almost the same to a visitor, but Google discovers very little from it.
❌
Every line marked is something that should not be there.
<head>
❌
<title>Home</title> <!-- same vague title on
every page -->
<style>
@media (max-width: 600px) {
❌
nav { display: none; } /* menu vanishes on
phones */
}
</style>
</head>
<body>
<nav>
❌
<span onclick="goTo('/cakes/')">Cakes</span> <!-- no href -->
❌
<a href="#">Cookies</a> <!-- # is not an
address -->
❌
<a href="http://www.sweetcrumb.in/Contact">Contact</a> <!-- mixed URL
format -->
</nav>
❌
<img src="diwali-sale.jpg"> <!-- offer only inside
an image -->
<p>For birthday cakes <a href="cakes/birthday">click here</a></p>
❌
<!-- no first /, and
"click here" -->
❌
<img src="IMG_2045.jpg"> <!-- no alt,
meaningless name -->
❌
<a href="/cakes/truffle/" rel="nofollow">Truffle</a> <!-- nofollow on
own page -->
❌
<button onclick="loadMore()">Load More</button> <!-- the only way to
see more cakes -->
❌
<div id="reviews"></div> <!-- empty until
JavaScript fills it -->
<script>
fetch('/api/reviews').then(showReviews);
</script>
</body>

### Quick memory aid
Language Think of it as Question to ask for Discovery
HTML The walls and Is every important page's address written in an
<a
signboards href> ?
CSS The paint Is anything important hidden, especially on
phones?
JavaScript The electricity Can every page still be reached and read if the
electricity is off?

## Part 7: The coding part of Discovery, in detail
Discovery depends on 8 pieces of code. For each one, we'll cover the format, where it
goes, why it matters, and what happens if it's wrong, all using SweetCrumb Bakery as the
example. A complete sample page that combines everything comes at the end.

### Code 1: The link tag <a href> (the most important one)
Format
<a href="/cakes/eggless-cakes">Eggless Cakes</a>
Let's break it into parts:
Part Meaning House example
<a "Here starts a link" A road sign
The address the link goes to The address written on
href="/cakes/eggless-
cakes" the sign
Eggless Cakes The visible clickable words The shop name written
(called anchor text) on the sign
</a> "Link ends here" End of the sign
Where it goes
Inside the <body> of the page: in the menu, in the content, in the footer, anywhere visible.
Why
Googlebot reads the page's code and collects every address written inside . It adds
href
those to its "visit later" list. That's literally how discovery works.
What Google can and cannot follow
✅
<!-- GOOD: Google follows these -->
<a href="/cakes/eggless-cakes">Eggless Cakes</a>
<a href="https://sweetcrumb.in/cakes/eggless-cakes">Eggless Cakes</a>
❌
<!-- BAD: Google CANNOT follow these -->
<span onclick="goTo('/cakes/eggless-cakes')">Eggless Cakes</span>
<button onclick="location.href='/cakes/eggless-cakes'">Eggless Cakes</button>
<a onclick="goTo('/cakes/eggless-cakes')">Eggless Cakes</a>
<a href="javascript:goTo('eggless')">Eggless Cakes</a>
<a href="#">Eggless Cakes</a>
Why the bad ones fail: Googlebot doesn't click. It only reads what's written in href . In
the bad examples, either there's no href , or the href contains a JavaScript command
instead of an address.
What happens if wrong: Visitors can click and reach the page, but Google never finds it.
The page becomes invisible to Google (an orphan page) even though it looks linked.
💡
This happens often with websites built in React, Angular, or Vue, where
developers use click handlers for navigation. Always ask your developer: "Do all
navigation links render as <a href> with a real URL?"
Extra: most frameworks have a link component that outputs a proper <a href> , for
example <Link href="/cakes/"> in Next.js or <Link to="/cakes/"> in React Router.
Using these instead of custom click handlers solves the problem.
Two types of address: relative and absolute
<!-- Relative: only the path -->
<a href="/cakes/eggless-cakes">Eggless Cakes</a>
<!-- Absolute: full address -->
<a href="https://sweetcrumb.in/cakes/eggless-cakes">Eggless Cakes</a>
Both work for Google. Relative is shorter and common for internal links.
⚠
One common mistake: forgetting the starting / .
<!-- On page sweetcrumb.in/cakes/ -->
❌
<a href="cakes/eggless-cakes"> becomes
sweetcrumb.in/cakes/cakes/eggless-cakes (wrong!)
✅
<a href="/cakes/eggless-cakes"> becomes sweetcrumb.in/cakes/eggless-cakes
Without / at the start, the browser adds the path to the current folder. That creates
broken, wrong addresses, and Google wastes time on 404 pages.
Anchor text: the words inside the link
❌
<!-- Bad: tells Google nothing -->
To see our eggless cakes, <a href="/cakes/eggless-cakes">click here</a>.
✅
<!-- Good: describes the page -->
Browse our <a href="/cakes/eggless-cakes">eggless cakes</a> for birthdays.
Why: Before Google even visits the page, the anchor text gives it a hint: "The page at this
address is about eggless cakes." It's like a road sign that says "Eggless Cake Shop →"
instead of just "Shop →."
Extra: keep anchor text natural. Using the exact same keyword in every link looks
unnatural; vary it: "eggless cakes", "cakes without eggs", "our eggless range".
Image links need alt text
❌
<!-- No text: Google doesn't know what this link is about -->
<a href="/cakes/eggless-cakes"><img src="eggless.jpg"></a>
✅
<!-- The alt text acts as the anchor text -->
<a href="/cakes/eggless-cakes"><img src="eggless.jpg" alt="Eggless chocolate
cake"></a>

### Code 2: Use one URL format everywhere
The same page can often be opened at several addresses:
https://sweetcrumb.in/cakes
https://www.sweetcrumb.in/cakes
http://sweetcrumb.in/cakes
https://sweetcrumb.in/cakes/
https://sweetcrumb.in/Cakes
For Google, these are 5 different addresses.
Rule
Pick one version and use it in every internal link, menu, and sitemap entry. For example:
✅
https (not http )
✅
Without (or with it; just choose one)
www
✅
Lowercase
✅
With or without the ending / ; choose one
❌
<!-- Mixed: the menu uses one version, the footer another -->
<a href="https://www.sweetcrumb.in/cakes/">Cakes</a> (in menu)
<a href="http://sweetcrumb.in/cakes">Cakes</a> (in footer)
✅
<!-- Consistent -->
<a href="/cakes/">Cakes</a> (everywhere)
What happens if mixed: Google discovers duplicate addresses for the same page, wastes
visits on them, and has to guess which one is the "real" one. (Your server should also
redirect the other versions to the chosen one. That's covered in Stage 2.)

### Code 3: The navigation menu <nav>
Format
<nav>
<ul>
<li><a href="/">Home</a></li>
<li><a href="/cakes/">Cakes</a>
<ul>
<li><a href="/cakes/birthday-cakes/">Birthday Cakes</a></li>
<li><a href="/cakes/eggless-cakes/">Eggless Cakes</a></li>
</ul>
</li>
<li><a href="/cookies/">Cookies</a></li>
<li><a href="/contact/">Contact</a></li>
</ul>
</nav>
Where
At the top of the <body> , on every page (usually through a common header file or
template).
Why
<nav> tells Google, "This block is the main navigation of the site."
<ul> and <li> form a list, and the nested <ul> shows that Birthday Cakes is under
Cakes. That gives Google the hierarchy.
Because the menu appears on every page, every page links to your main sections. No
section can become an orphan.
Important: dropdown menus
Many dropdowns appear only when you hover over them with the mouse. That's fine if
the links already exist in the HTML and are just hidden with CSS.
✅
<!-- Links are in the HTML, just hidden until hover. Google can read them.
-->
<ul class="dropdown" style="display:none">
<li><a href="/cakes/eggless-cakes/">Eggless Cakes</a></li>
</ul>
❌
It's a problem if the dropdown links are loaded by JavaScript only when someone
hovers. Google never hovers, so it never sees them.
❌
<!-- Extra example: the list is empty until JavaScript fills it on hover -
->
<ul class="dropdown" id="cake-menu"></ul>
<script>
menuButton.onmouseover = () => loadMenuItems('cake-menu');
</script>
⚠
Mobile menu (very important)
Google mainly visits your website as a mobile phone (this is called mobile-first indexing).
So it reads your mobile version.
❌
Common mistake: The desktop menu shows 20 links, but the mobile "☰" menu shows
only 5. Google, browsing as mobile, discovers only those 5 sections.
✅
Rule: The mobile menu must contain the same important links as desktop.
Extra, the footer is a second menu: a footer that repeats on every page gives Google a
second set of roads. Put your main sections there too: Cakes, Cookies, About, Contact.

### Code 4: rel attributes on links (nofollow and others)
Format
<a href="https://partnerblog.com" rel="nofollow">Partner Blog</a>
Value Meaning When to use
"I don't vouch for this link" Links you don't trust
rel="nofollow"
rel="sponsored" "This is a paid or ad link" Paid placements, affiliate links
rel="ugc" "User-generated content" Links in comments and forum posts
Where
Only on links to other websites in those situations.
❌
Never use nofollow on your own internal links
❌
<!-- WRONG: you're telling Google not to trust your own page -->
<a href="/cakes/eggless-cakes/" rel="nofollow">Eggless Cakes</a>
What happens: You weaken that road. Google may not use the link for discovery, and the
page gets less importance. Some old SEO advice said to nofollow your "Login" or "Cart"
links. That's no longer useful; those pages should be handled differently (Stage 2 and
Stage 4).
Extra, SweetCrumb examples for each value:
Value SweetCrumb situation
nofollow A blog post mentions a competitor's website
without recommending it
sponsored A paid banner for a cake-decorating supplier
ugc A customer adds their own website link inside a
review
Extra, why it matters: paid links without sponsored can be treated by Google as an
attempt to manipulate rankings. Since 2019 Google treats all three values as hints, not
strict commands.

### Code 5: Breadcrumbs
Format (two parts)
Part A: the visible links (helps discovery)
<nav aria-label="Breadcrumb">
<a href="/">Home</a> ›
<a href="/cakes/">Cakes</a> ›
<span>Eggless Cakes</span>
</nav>
Part B: structured data (helps Google understand the structure and show the path in
search results)
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@type": "BreadcrumbList",
"itemListElement": [
{ "@type": "ListItem", "position": 1, "name": "Home", "item":
"https://sweetcrumb.in/" },
{ "@type": "ListItem", "position": 2, "name": "Cakes", "item":
"https://sweetcrumb.in/cakes/" },
{ "@type": "ListItem", "position": 3, "name": "Eggless Cakes" }
]
}
</script>
Where
Part A: near the top of the content, below the main menu
Part B: anywhere in the page, usually in <head> or at the end of <body>
Why
Every deep page now links back up to its parent section and the homepage. Google gets
an extra road in the reverse direction, and it clearly sees: Eggless Cakes belongs to Cakes,
which belongs to Home.
If missing: Not a disaster, but deep pages have fewer roads, and Google understands your
structure less clearly. (Part B is really an Indexing topic; we'll go deeper in Stage 4.)
Extra, what each line of Part B means:
Line Meaning
I am using the standard vocabulary Google
"@context": "https://schema.org"
understands
"@type": "BreadcrumbList" This block describes a breadcrumb path
The order of the steps, from the homepage down
"position": 1, 2, 3
"name" The label of each step
"item" The full address of each step; the current page can
leave it out
The last visible item (Eggless Cakes) is plain text, not a link, because a page doesn't need
to link to itself. WordPress SEO plugins (RankMath, Yoast) add both parts automatically
when breadcrumbs are switched on.

### Code 6: Pagination (page 1, 2, 3…)
Format
<!-- At the bottom of sweetcrumb.in/cakes/ -->
<nav aria-label="Pages">
<a href="/cakes/">1</a>
<a href="/cakes/?page=2">2</a>
<a href="/cakes/?page=3">3</a>
<a href="/cakes/?page=2">Next →</a>
</nav>
Why
If your Cakes section has 60 cakes and shows 12 per page, Google needs a road to pages 2
to 5 to discover cakes 13 to 60.
❌
What goes wrong
❌
<!-- Only a button. Google never presses it. -->
<button onclick="loadMore()">Load More</button>
Cakes 13 to 60 are never discovered through this page.
✅
Best of both: Keep the "Load More" button for users, but also include the numbered
<a href> links in the HTML.
📌
Old advice you may still see: <link rel="next"> and <link rel="prev"> .
Google stopped using these years ago. Normal <a href> page links are what matter.
Extra: each page in the series should open at its own address when someone visits it
directly, for example sweetcrumb.in/cakes/?page=3 should show cakes 25 to 36 even
without clicking through pages 1 and 2.

### Code 7: The XML sitemap
Format
File name: sitemap.xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url>
<loc>https://sweetcrumb.in/</loc>
<lastmod>2026-11-01</lastmod>
</url>
<url>
<loc>https://sweetcrumb.in/cakes/</loc>
<lastmod>2026-10-28</lastmod>
</url>
<url>
<loc>https://sweetcrumb.in/cakes/eggless-cakes/</loc>
<lastmod>2026-10-30</lastmod>
</url>
</urlset>
Each part explained
Part Meaning Required?
✅
<?xml ... UTF-8?> "This is an XML file in standard text format" Yes, the first line
✅
<urlset ...> "This is a list of pages" Yes
✅
One page entry Yes
<url>
✅
The full page address (with ) Yes
<loc> https://
<lastmod> Date the page content last really changed Optional but useful
Rules
1. Use full addresses in <loc> : https://sweetcrumb.in/cakes/ , not /cakes/
2. Use the same URL format as your internal links (Code 2)
3. Make honest. Update it only when the content actually changes. If you
<lastmod>
set today's date on every page every day, Google learns to ignore it. If it's honest,
Google uses it to revisit updated pages sooner.
4. The & symbol must be written as &amp; inside XML, otherwise the whole file breaks
and Google can't read it:
<loc>https://sweetcrumb.in/cakes/?flavour=chocolate&amp;size=1kg</loc>
5. Limit: maximum 50,000 URLs or 50 MB per sitemap file. Bigger sites use several
sitemaps plus a sitemap index:
<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>https://sweetcrumb.in/sitemap-pages.xml</loc></sitemap>
<sitemap><loc>https://sweetcrumb.in/sitemap-products.xml</loc></sitemap>
<sitemap><loc>https://sweetcrumb.in/sitemap-blog.xml</loc></sitemap>
</sitemapindex>
(WordPress plugins like RankMath and Yoast make it this way automatically.)
📌
Old tags you can skip: <changefreq> and <priority> . Google ignores them.
Where
In the root folder of your website, so it opens at https://sweetcrumb.in/sitemap.xml .
Why the root: A sitemap placed inside a folder, like , is normally
/cakes/sitemap.xml
treated as covering only pages inside /cakes/ . At the root, it covers the whole site.
What to include and exclude
✅ ❌
Include Exclude
Pages that open normally (200 OK) Broken pages (404)
Final addresses Addresses that redirect elsewhere
Pages you want in Google Login, cart, thank-you, admin pages
One version of each page Duplicates, filter/sort variations
What happens if the sitemap is messy: Google trusts it less and depends more on links. If
the file has an error (like a raw & ), Search Console shows "Couldn't fetch" or "Sitemap
could not be read," and Google ignores the whole file.
Extra, splitting helps you too: with separate sitemaps for pages, products and blog,
Search Console shows separately how many product pages and blog pages Google has
found.

### Code 8: The sitemap line in
robots.txt
mainly belongs to Stage 2 (Crawling), where we'll learn it fully. But one line
robots.txt
in it is for discovery:
Format
File name: robots.txt
User-agent: *
Allow: /
Sitemap: https://sweetcrumb.in/sitemap.xml
Extra, what each line means:
Line Meaning
User-agent: * These rules are for every search engine robot
Allow: / Robots may visit the whole site
Here is my map of pages
Sitemap: https://...
Where
Root folder, at exactly https://sweetcrumb.in/robots.txt . The name must be
lowercase and exactly this.
Why
Every search engine (Google, Bing, and others) reads robots.txt first when it visits your
site. The Sitemap: line tells all of them where your map is, even if you never submitted it
in their tools.
Rules
Use the full address, including
https://
You can list more than one sitemap, each on its own line
If missing: Not fatal if you submitted the sitemap in Search Console, but other search
engines may not find it.

### Code 9: Things Google can't use for discovery
Situation Code example Why Google Fix
misses it
Pages reachable <form Google doesn't Link those pages from
only through a action="/search"> type and submit categories or menus
search box forms
Pages behind login Member-only pages Google has no Fine if private; make
password public pages public
Fragment (#) URLs Google treats Use real paths:
<a
as separate pages href="#eggless"> everything after # /cakes/eggless-
as the same page
cakes/
Links inside <iframe The content Put important links
iframes from belongs to another directly in your page
src="...">
another site page
Links added only JS-loaded content Google doesn't Have links present in
after scroll, hover, scroll, hover, or the HTML
or click click
Situation Code example Why Google Fix
misses it
Extra: pages A link sent in a chat Private messages Link the page from
shared only on are invisible; social your own website
WhatsApp or links are weak
social media signals
Extra, a simple test: can a person reach the page from the homepage using only normal
links, without typing, logging in or pressing a button? If not, Google probably can't either.

### The complete example page
Here's a full sample page for https://sweetcrumb.in/cakes/eggless-cakes/ , with every
discovery element in place.
Extra, the page map: this picture shows where each piece of code sits on the page.
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eggless Cakes in Bengaluru | SweetCrumb Bakery</title>
<!-- Code 5B: Breadcrumb structured data -->
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@type": "BreadcrumbList",
"itemListElement": [
{ "@type": "ListItem", "position": 1, "name": "Home", "item":
"https://sweetcrumb.in/" },
{ "@type": "ListItem", "position": 2, "name": "Cakes", "item":
"https://sweetcrumb.in/cakes/" },
{ "@type": "ListItem", "position": 3, "name": "Eggless Cakes" }
]
}
</script>
</head>
<body>
<!-- Code 3: Main navigation (same on desktop and mobile) -->
<nav>
<ul>
<li><a href="/">Home</a></li>
<li><a href="/cakes/">Cakes</a>
<ul>
<li><a href="/cakes/birthday-cakes/">Birthday Cakes</a></li>
<li><a href="/cakes/eggless-cakes/">Eggless Cakes</a></li>
</ul>
</li>
<li><a href="/cookies/">Cookies</a></li>
<li><a href="/blog/">Blog</a></li>
<li><a href="/contact/">Contact</a></li>
</ul>
</nav>
<!-- Code 5A: Visible breadcrumbs -->
<nav aria-label="Breadcrumb">
<a href="/">Home</a> › <a href="/cakes/">Cakes</a> › <span>Eggless
Cakes</span>
</nav>
<main>
<h1>Eggless Cakes</h1>
<p>Freshly baked eggless cakes, perfect for
<a href="/cakes/birthday-cakes/">birthday celebrations</a>.</p>
<!-- Code 1: Product links with proper href + image alt -->
<a href="/cakes/eggless-cakes/chocolate-truffle/">
<img src="/images/eggless-chocolate-truffle.jpg" alt="Eggless chocolate
truffle cake">
Eggless Chocolate Truffle
</a>
<a href="/cakes/eggless-cakes/pineapple/">
<img src="/images/eggless-pineapple.jpg" alt="Eggless pineapple cake">
Eggless Pineapple Cake
</a>
<!-- Code 6: Pagination -->
<nav aria-label="Pages">
<a href="/cakes/eggless-cakes/">1</a>
<a href="/cakes/eggless-cakes/?page=2">2</a>
<a href="/cakes/eggless-cakes/?page=2">Next →</a>
</nav>
<!-- Related links: extra roads -->
<h2>You may also like</h2>
<a href="/cakes/birthday-cakes/">Birthday Cakes</a>
<a href="/blog/how-to-choose-a-birthday-cake/">How to choose the right
birthday cake</a>
</main>
<!-- Footer: links on every page -->
<footer>
<a href="/cakes/">Cakes</a>
<a href="/cookies/">Cookies</a>
<a href="/about/">About</a>
<a href="/contact/">Contact</a>
<!-- Code 4: nofollow/sponsored only on external, untrusted/paid links --
>
<a href="https://example-partner.com" rel="sponsored">Our delivery
partner</a>
</footer>
</body>
</html>
Plus these two files in the root folder:
https://sweetcrumb.in/sitemap.xml (Code 7)
https://sweetcrumb.in/robots.txt with the Sitemap: line (Code 8)

### How to check your own website (step by step)
Check How What you want
Links are real Open page → Ctrl + U → Ctrl + F → You find
<a href="/...">
search for a page name like eggless
No JS-only links In Ctrl + U view, search Not used for navigation
onclick
Mobile menu Chrome → F12 → phone icon → open Same important links as
complete ☰ menu desktop
No internal Ctrl + U → search Only on external links
nofollow
nofollow
Consistent URLs Look at the hrefs in the menu and Same format everywhere
footer
Sitemap works Open yoursite.com/sitemap.xml A clean list of your pages
robots.txt has the Open A line with the full
yoursite.com/robots.txt Sitemap:
sitemap URL
Google sees it Search Console → Sitemaps Status: Success
Google sees links Search Console → URL Inspection → Your links appear in the
on a page View crawled page → HTML HTML Google saw
Extra: pagination Ctrl + U on a category page → search A real to page 2
<a href>
present page=2
Extra: broken links Screaming Frog SEO Spider (free up No 404 links; every page
and orphans to 500 URLs) reachable from the
homepage

### One-line summary
At the code level, discovery is all about one thing: every important page's address must
be written as a real <a href> link, in a consistent format, in HTML that Google can read
without clicking, scrolling, or logging in. The sitemap is your backup map.

## Part 8: Extra material
Everything in this part is new, added to complete the Discovery topic.

### Extra: Words you will see in SEO, in plain language
Word Plain meaning Bakery comparison
URL The address of one page, for example The full postal address of one
sweetcrumb.in/cakes/eggless-cakes/ shop
Link A clickable connection from one page A road sign pointing to a shop
to another
Googlebot Google's robot that visits web pages The delivery boy
Internal link A link from one page of your site to A road inside your own colony
another page of your site
External link A link from another website to yours Someone in another area
(backlink) recommending your shop
Anchor text The clickable words of a link The shop name written on the
sign
Sitemap A file listing all important pages of your A printed map of every shop in
site your colony
Orphan page A page that no link points to A house with no road leading
to it
Click depth How many clicks a page is from the How many turns from the main
homepage road
Crawl budget How many pages Google will visit on How many houses the delivery
your site in a given time boy can visit in a day
Word Plain meaning Bakery comparison
404 "Page not found" error A demolished house at that
address
301 redirect A permanent "moved to" pointer from A "we have moved" notice on
an old address to a new one the old shop
Redirect chain A redirect that leads to another Being told "we moved" four
redirect times in a row
Search Console Google's free tool for website owners The post office counter where
you check your deliveries

### Extra: Why a page stays stuck at "Discovered", and the fix
Reason What it looks like Fix
Too few internal links The Eggless Cakes page is Link it from the menu, the
point to it linked only from one old blog Cakes page and related
post products
Too many low-value or Hundreds of sort and filter Clean URLs (Part 4) and one
duplicate pages URLs compete for Google's URL format (Code 2)
visits
Server is slow or often Pages take many seconds to Faster hosting; covered in
fails load or show errors Stage 2
The site is new with little A one-month-old site with no Earn a few trusted links (Part
reputation outside links 3, item 6) and be patient
Request Indexing in Search Console (URL Inspection) is a request, not a guarantee. Use it
for a few important new pages, not hundreds.

### Extra: Common Discovery mistakes at a glance
Mistake Result Where it is
explained
New page published but never Orphan page, may never be Part 2, Part 3 item
linked found 2
Mistake Result Where it is
explained
Menu built with onclick buttons Google cannot follow the menu Part 5 item 1, Code
1
Mobile menu shorter than desktop Sections missing for Google Code 3
Only a Load More button Products after the first screen Part 5 item 2,
hidden Code 6
Internal links mixing http, www and Duplicate addresses, wasted Part 4, Code 2
slashes visits
nofollow on own pages Weakened internal roads Code 4
Sitemap full of 404s and redirects Google trusts the sitemap less Part 5 item 5,
Code 7
Changing URLs without 301 Lost links and traffic Part 4 warning
redirects
Raw in sitemap Whole sitemap ignored Code 7
&

### Extra: A simple monthly routine
1. Open Search Console → Sitemaps and confirm the status is Success.
2. Open Indexing → Pages and look at pages listed as "Not found (404)" or "Discovered –
currently not indexed".
3. For each page published that month, confirm at least one older page links to it.
4. Run Screaming Frog once to catch broken links, redirect chains and orphan pages.
5. Open the mobile menu and confirm every main section is still there.

### What comes next: Stage 2, Crawling
Discovery gets your address into Googlebot's diary. Crawling is the visit itself: the
delivery boy knocks on your door and reads what's inside. Stage 2 covers robots.txt in full,
server response codes (200, 301, 404, 500), redirects, server speed and crawl budget.
