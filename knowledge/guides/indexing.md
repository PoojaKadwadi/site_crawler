# SEO Stage 4: Indexing
Nov 24, 2026 · @Umesha U S

## Overview: Stage 4, Indexing

### First, the big picture
So far, Googlebot has found SweetCrumb's page (Stage 1), collected it (Stage 2) and built
it like a browser would (Stage 3).
Now comes the big decision: will Google keep this page in its library?
🍰
Think of Bengaluru's official food guidebook. The inspector has visited SweetCrumb,
photographed the Chocolate Truffle Cake and handed in his report. Now the guidebook
editor reads it and decides:
Should this shop go in the guidebook at all?
Is this the main listing, or a copy of one we already have?
What should it be listed under: "Chocolate cakes"? "Malleshwaram bakeries"?
"Eggless cakes"?
That editor is indexing. The guidebook is Google's index, a giant catalogue of the pages
Google has chosen to keep.
Stage Simple meaning Bakery version
1. Discovery Google learns the address exists The inspector hears about your shop
2. Crawling Google collects the page He visits and collects your menu
3. Google builds the page He sets out the cakes to see them
Rendering properly
4. Indexing Google decides whether to keep The editor decides whether you go
the page, and files it in the guidebook, and under what
5. Ranking Google orders pages for each search The guidebook decides who appears
first on the page
👉
Simple line to remember: Rendering builds the page. Indexing decides whether to
keep it.

### Why this stage matters so much
Many people think: "Google visited my page, so it's on Google." Not true.
What happened Is it on Google?
❌
Discovered Not yet
❌
Crawled Not necessarily
❌
Rendered Not necessarily
✅
Indexed Yes, now it can appear in search
Google crawls far more pages than it keeps. If a page isn't indexed, it cannot rank for
anything, however good the content is. It's like baking the best cake in Malleshwaram and
leaving it in the kitchen.
👉
Indexing is the entry ticket. Ranking (Stage 5) only decides your seat once you're
inside.

### The 4 decisions Google makes during indexing
For every page, Google's editor asks four questions in order:
 # Question Bakery version What decides it
1 May I keep it? Did the shop say "don't list noindex tag or header
us"?
2 Which copy is the Is this the same menu we Duplicates, canonical tag,
main one? already have from another redirects
address?
3 Is it worth Is there anything useful here, Content quality, thin pages,
keeping? or just an empty display? soft 404s
4 What is it about? Which section of the Title, headings, main text,
guidebook does it belong in? images, structured data
If a page fails question 1, 2 or 3, it stays out. Question 4 decides which searches it can
appear for.

### Extra: The 4 decisions as a picture
Read down the left column: a page only reaches "Indexed" if it passes the first three
checks; the fourth decides which shelves it is filed on.

### SweetCrumb examples
Page What Google decides Why
✅
Indexed Unique content: name,
/cakes/chocolate-truffle-
cake ₹850, 1 kg, description,
reviews
⚠
/cakes/chocolate-truffle- Grouped with the main Same page, different
page, not indexed address. Google keeps
cake?utm_source=instagram
separately one copy
⚠
http:// and https:// One chosen, the others Four addresses, one page
versions, www and non- www grouped under it
Page What Google decides Why
✅
/thank-you (after an order) Not indexed, on purpose It has noindex . Good,
nobody searches for it
❌
/cakes/eggless-blueberry- Not indexed Nothing useful yet:
that just says "Coming treated like a soft 404 or
cake
soon" thin page
❌
40 "Cake delivery in [area]" Most left out Near-copies with no real
pages with only the area name local value
changed
❌
A page with noindex left over Not indexed Google obeys it, even if it
from the staging site was a mistake
👉
The rule: one useful page, one clean address, one clear topic, and no accidental "don't
list me" sign.

### What Google's editor will and won't do
Google WILL Google WON'T
Obey Index a page just because it was crawled
noindex
Group duplicate pages and keep one Keep every copy of the same content
Treat your canonical tag as a strong hint Always follow your canonical if other signals
disagree
Read the mobile version of your page Use desktop-only content that's hidden on
mobile
Understand topics, places and products (not Keep thin, empty or "coming soon" pages
just keywords)
Use structured data to understand the page Reward content copied from other sites
better

### Two important ideas to keep in mind
Idea 1: Google indexes the mobile version
Google looks at your page as a phone sees it. This is called mobile-first indexing.
🍰
SweetCrumb example: On desktop, the cake page shows ingredients, delivery areas
and reviews. On mobile, the theme hides the delivery areas to save space. Google indexes
the mobile page, so "cake delivery Rajajinagar" may never connect to this page.
✅
The mobile page should have the same important content as the desktop page.
Idea 2: robots.txt and noindex do different jobs
This one confuses many people, and it links straight back to Stage 2.
Tool What it says Effect on indexing
robots.txt "Don't visit this Google can't read the page, but the address
Disallow page" can still appear in Google if other sites link to
it
noindex "Don't list this Google visits, reads the sign, and keeps it out
page"
⚠
The trap: blocking a page in robots.txt and adding noindex . Google can't visit, so it
never sees the noindex , and the page can still show up as a bare link.
✅
To keep a page out of Google: allow crawling, and add noindex .

### How to check if a page is indexed
Method How Reliability
✅
URL Inspection Paste the URL. Look for "URL is on Google" Most reliable
(Search Console)
✅
Page indexing Search Console → Indexing → Pages Shows every
report reason pages are left
out
Method How Reliability
⚠
site: search Search Rough hint only
site:sweetcrumb.in/cakes/chocolate-
truffle-cake

### Stage 4 at a glance: the checklist
Important pages show "URL is on Google" in URL Inspection
No accidental on pages you want in Google
noindex
Private or useless pages (cart, thank-you, internal search) are noindex
Each page has one clean address; duplicates point to it with a canonical or redirect
The Google-selected canonical matches the one you chose
Every indexed page has useful, unique content, with no empty or "coming soon" pages
The mobile version shows the same important content as desktop
Pages you want out of Google are not blocked in robots.txt (so Google can see the
noindex )
The Page indexing report has no unexpected spikes in "Excluded" reasons

### How we'll go deeper (same style as before)
1. How Google reads and understands a page: titles, headings, main content, images,
"₹850")
entities ("Chocolate Truffle Cake" + "Malleshwaram" +
2. Indexing controls: noindex , X-Robots-Tag , nosnippet , max-image-preview , and
when to use each
3. Duplicates and canonicals: how Google groups copies, how it picks the main one, and
why it sometimes ignores your choice
4. Mobile-first indexing: making mobile and desktop say the same thing
5. Why pages get left out: thin content, soft 404s, doorway pages, "Crawled – currently
not indexed" and "Discovered – currently not indexed"
6. Coding level: right and wrong code, plus WordPress, React and Next.js fixes
7. Testing tools: URL Inspection, the Page indexing report and sitemap reports in detail
8. Extras: glossary, common mistakes and a monthly routine

## Part 1: How Google reads and understands a page

### The big idea: the editor fills in an index card
Back to the guidebook editor. For every page he keeps, he fills in an index card: what the
page is about, what it sells, where it is, and which searches it fits.
He doesn't read every word equally. Like any busy editor, he looks at the most important
places first: the name on the box, the big heading, the main description. He skims past the
parts that are the same on every page, like the shop's footer or menu bar.
🍰
For SweetCrumb's Chocolate Truffle Cake page, a good index card looks like this:
Field on the card What Google picks up
Main topic Chocolate Truffle Cake
Type of page A product page (one cake, with a price)
Business SweetCrumb Bakery
Place Malleshwaram, Bengaluru
Key facts ₹850, 1 kg, Belgian chocolate, eggless option
Related topics Birthday cakes, chocolate cakes, cake delivery
Language English (India)
Main version https://sweetcrumb.in/cakes/chocolate-
truffle-cake
👉
The goal of this part: make every important field on that card easy to fill in correctly,
straight from your HTML.

### How Google stores what it reads
Google's index works like the index at the back of a cookbook. Instead of reading every
page each time someone searches, it looks up the word and jumps to the pages listed
under it:
Word or thing Pages listed under it
chocolate truffle cake sweetcrumb.in/cakes/chocolate-truffle-cake, and
many other bakeries
eggless sweetcrumb.in/cakes/eggless-cakes,
sweetcrumb.in/cakes/chocolate-truffle-cake…
Malleshwaram sweetcrumb.in, sweetcrumb.in/contact…
This is called an inverted index. The better Google understands your page, the more
correct "shelves" it gets filed under.

### Words vs things: how Google really understands
Google doesn't just match words any more. It understands things (called entities) and
how they connect.
On the page Google understands it as
"SweetCrumb Bakery" A business, a type of bakery
"Malleshwaram, Bengaluru" A real place, a neighbourhood in a city
"Chocolate Truffle Cake" A product, a kind of chocolate cake
"₹850" A price in Indian rupees
"eggless" Same meaning as "without egg" or "no egg"
🍰
So a search for "cake without egg near Malleshwaram" can match SweetCrumb's
page, even though the page says "eggless" and never says "without egg."
👉
What this means for you: write naturally and clearly, and state the facts plainly. You
don't need to repeat every variation of a keyword. Google connects them.

### Where Google looks, in order of importance
 # Place How much it helps Bakery version
understanding
🔥
1 <title> Very high The name printed on the
cake box
🔥
2 <h1> main heading Very high The big sign above the
display
🔥
3 Main content (the body Very high The description card next to
text) the cake
4 , High Section labels:
<h2> <h3>
subheadings "Ingredients", "Delivery"
5 Images: alt , file name, Medium–high The photo and its label
caption, nearby text
6 Links pointing in, and Medium–high Other shops saying "great
their words truffle cake at
SweetCrumb"
7 Structured data Medium–high The nutrition label (exact
facts)
8 URL words Low The shelf number
9 Meta description Low for understanding, The leaflet handed out at
used for the snippet the door
❌
10 Meta keywords Ignored completely A note nobody reads

### The title tag
The title is the single strongest clue about the page's topic. It also usually becomes the
blue clickable line in search results.
❌
Wrong
<title>Home</title>
<title>Product Page</title>
<title>Cake, Cakes, Best Cake, Cake Bangalore, Cake Shop, Cheap Cake, Cake
Delivery</title>
Mistake Problem
"Home" / "Product Page" Says nothing about the topic
Same title on every page Google can't tell pages apart
Keyword stuffing Looks spammy; Google will likely rewrite it
✅
Right
<title>Chocolate Truffle Cake 1 kg – ₹ 850 | SweetCrumb Bakery,
Malleshwaram</title>
Formula: Main topic + key detail | Brand, place
Page type Good title
Home SweetCrumb Bakery – Fresh Cakes & Eggless
Cakes in Malleshwaram, Bengaluru
Category Eggless Cakes in Bengaluru – 25 Flavours |
SweetCrumb Bakery
Product Chocolate Truffle Cake 1 kg – ₹850 | SweetCrumb
Bakery
Blog post How to Store a Cream Cake Overnight |
SweetCrumb Blog
Contact Contact SweetCrumb Bakery – 8th Cross,
Malleshwaram, Bengaluru
👉
Tips:
Put the most important words first. Long titles get cut off in results (roughly after 55–
60 characters on desktop).
Every page gets a unique title.
If your title is vague or stuffed, Google may rewrite it using your H1 or other text.

### The main heading ( <h1> )
The <h1> tells Google (and visitors) "this is what this page is about."
❌
Wrong
<!-- The logo image is the only h1 -->
<h1><img src="/logo.png"></h1>
<!-- A greeting, not a topic -->
<h1>Welcome to our website!</h1>
<!-- The real topic is just bold text -->
<p><b>Chocolate Truffle Cake</b></p>
✅
Right
<h1>Chocolate Truffle Cake (1 kg)</h1>
Rule Why
One clear <h1> per page, naming the The clearest "this page is about…" signal
topic
It should match the title's main topic Title and H1 agreeing = confident
understanding
Real text, not an image Google reads text reliably
⚠
Note: more than one <h1> isn't a penalty, but one clear main heading makes the topic
obvious. Keep it simple.

### Subheadings ( <h2> , <h3> ): the page's structure
Subheadings split the page into sections, like labels on a bakery counter. They help
Google understand what's covered and can help your page match more specific
searches.
❌
Wrong: headings used just to make text big
<h2>Order now!!!</h2>
<h3> ₹ 850</h3>
<h2>Best quality</h2>
❌
Also wrong: no headings, one giant block of text
<p>Our chocolate truffle cake is made with Belgian chocolate and it weighs 1
kg and we deliver in Malleshwaram Rajajinagar Yeshwanthpur and it is
available eggless and it stays fresh for 2 days in the fridge and...</p>
✅
Right: a clear outline
<h1>Chocolate Truffle Cake (1 kg)</h1>
<h2>What's inside</h2>
<h2>Eggless option</h2>
<h2>Delivery areas and timing</h2>
<h3>Same-day delivery</h3>
<h3>Midnight delivery</h3>
<h2>How to store it</h2>
<h2>Customer reviews</h2>
👉
Test: read only your headings, top to bottom. If they make sense on their own, like a
table of contents, the structure is good.

### The main content
This is where most of the understanding comes from. Google tries to separate the main
content (unique to this page) from the boilerplate (menu, header, footer, sidebar,
repeated on every page).
Part of the page How Google treats it
🔥
Main content: description, details, The core of the index card
reviews
Header and menu Repeated everywhere, so little weight for this
page's topic
Footer Same, repeated
Sidebar ("Popular cakes") Mostly boilerplate
What makes main content understandable
❌
Weak: thin and vague
<h1>Chocolate Truffle Cake</h1>
<p>Delicious cake. Order now!</p>
Google learns almost nothing: no price, no size, no ingredients, no place.
❌
Copied: the same text as 50 other bakeries
<p>Indulge in our rich and decadent chocolate truffle cake, perfect for every
occasion.</p>
This text appears on many sites, so it tells Google nothing unique about SweetCrumb.
✅
Strong: specific facts, written for people
<main>
<h1>Chocolate Truffle Cake (1 kg)</h1>
<p class="price"> ₹ 850 · Serves 8–10 · Eggless option available</p>
<p>Our best-selling cake: three layers of soft chocolate sponge, filled and
covered with ganache made from Belgian dark chocolate and fresh cream.
Baked every morning at our Malleshwaram kitchen.</p>
<h2>Eggless option</h2>
<p>Choose "Eggless" at checkout. We bake it in a separate batch with the
same
Belgian chocolate. Most customers can't tell the difference.</p>
<h2>Delivery areas and timing</h2>
<p>Same-day delivery in Malleshwaram, Rajajinagar, Sadashivanagar and
Yeshwanthpur for orders placed before 4 pm.</p>
<h2>How to store it</h2>
<p>Keep it in the fridge and eat within 2 days. Take it out 20 minutes
before serving for the softest texture.</p>
</main>
Fact on the page Search it can help with
₹850, 1 kg, serves 8–10 "chocolate cake 1 kg price"
Belgian dark chocolate, ganache "belgian chocolate truffle cake"
Eggless option "eggless chocolate truffle cake"
Fact on the page Search it can help with
Malleshwaram, Rajajinagar… "cake delivery Rajajinagar"
Same-day before 4 pm "same day cake delivery Bengaluru"
Store in fridge, 2 days "how long does truffle cake last"
👉
Rule: every useful fact you write is another "shelf" Google can file your page under.
Text Google can't read reliably
❌ ✅
Where the text is Problem Fix
Inside an image (menu card Google may not read it Write the text in HTML too
photo, offer banner) reliably
Inside a PDF menu only Indexed separately, not as Put the menu on the page
part of the page itself
Inside an <iframe> from May be credited to the other Put important text
another site site, not yours directly on your page
Only after a click or city choice Google never clicks (Stage Show it in the HTML
3)
⚠
Watch out: keyword stuffing
❌
<!-- Don't do this -->
<p>Best cake Malleshwaram, cake shop Malleshwaram, cake delivery
Malleshwaram,
cheap cake Malleshwaram, birthday cake Malleshwaram, online cake
Malleshwaram</p>
Google understands topics without repetition. Stuffing makes the page read badly and
can count as spam.

### Images: how Google understands a photo
Google uses several clues together to understand an image:
❌ ✅
Clue Weak Strong
File name IMG_20261102_1534.jpg chocolate-truffle-cake-1kg.jpg
text or missing
alt alt="image" alt="Chocolate truffle cake with ganache
and chocolate curls"
Caption None "Our 1 kg Chocolate Truffle Cake, serves 8–10"
Nearby Unrelated Sits right next to the cake description
text
❌
Wrong
<img src="/uploads/IMG_20261102_1534.jpg">
<img src="/uploads/cake.jpg" alt="cake cake best cake malleshwaram cake
shop">
✅
Right
<figure>
<img src="/images/chocolate-truffle-cake-1kg.jpg"
alt="Chocolate truffle cake with dark ganache and chocolate curls on
top"
width="800" height="800">
<figcaption>Chocolate Truffle Cake, 1 kg (serves 8–10)</figcaption>
</figure>
👉
Alt text test: close your eyes and imagine someone reading the alt text aloud. Would
you know what the photo shows? Then it's good.

### Links and their words (anchor text)
The words inside a link tell Google what the linked page is about. This works for your own
internal links and for links from other sites.
❌
Wrong
<p>For eggless options, <a href="/cakes/eggless-cakes/">click here</a>.</p>
<a href="/cakes/chocolate-truffle-cake">Read more</a>
"Click here" and "Read more" tell Google nothing about the target page.
✅
Right
<p>Also see our full range of <a href="/cakes/eggless-cakes/">eggless
cakes</a>.</p>
<a href="/cakes/chocolate-truffle-cake">Chocolate Truffle Cake</a>
🍰
When a Bengaluru food blogger writes "the best truffle cake in Malleshwaram is at
SweetCrumb" and links to your page, that link text helps Google understand your page
too.
👉
Rule: link text should describe where the link goes, in a few natural words.

### Structured data: the exact facts
Structured data (JSON-LD, from Stage 3 Part 4) gives Google the facts in a format it can't
misread. We'll go deeper later; here's the "understanding" side.
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@type": "Bakery",
"name": "SweetCrumb Bakery",
"url": "https://sweetcrumb.in/",
"telephone": "+91-80-XXXX-XXXX",
"address": {
"@type": "PostalAddress",
"streetAddress": "8th Cross, Malleshwaram",
"addressLocality": "Bengaluru",
"addressRegion": "Karnataka",
"postalCode": "560003",
"addressCountry": "IN"
},
"servesCuisine": "Cakes and bakery",
"priceRange": "₹₹"
}
</script>
What the text says What structured data adds
✅
"SweetCrumb Bakery, 8th Cross, This is a Bakery (a business type), at this
Malleshwaram" exact address
What the text says What structured data adds
✅
" ₹ 850" This is a price in INR for a Product
⚠
Structured data must match the visible page. It confirms what the page says; it
doesn't replace it.

### Language and location signals
❌ ✅
Signal Wrong Right
Page with no
<html> lang <html lang="en-IN">
language
Kannada Kannada text with (and hreflang,
lang="en" <html lang="kn">
page Stage 3)
Address Only inside a map image Written as text: "8th Cross,
Malleshwaram, Bengaluru 560003"
Phone Only in a banner image Written as text, the same
everywhere
Business "SweetCrumb" on one page, "Sweet The same name everywhere
name Crumb Cakes" on another
👉
Tip: your name, address and phone (NAP) should match exactly across your website,
Google Business Profile, Swiggy/Zomato listings and directories. Consistency helps
Google trust that they're all the same bakery.

### The URL and meta description
Smaller signals, but worth getting right.
❌ ✅
Signal Weak Strong Effect
URL Small help for
/product? /cakes/chocolate-
id=4471 truffle-cake understanding, and
clearer for people
❌ ✅
Signal Weak Strong Effect
Meta Missing, or the A unique one-line Mostly used as the
description same on every summary snippet under your title,
page which affects clicks
<meta name="description" content="Rich Belgian chocolate truffle cake, 1 kg
for ₹ 850. Eggless option and same-day delivery across Malleshwaram,
Bengaluru.">
❌
Ignored completely:
<meta name="keywords" content="cake, cakes, best cake, bangalore">
Google stopped using meta keywords many years ago. You can delete it.

### Semantic HTML: helping Google find the main content
Using the right container tags helps Google separate main content from boilerplate.
❌
Everything in <div> s
<div class="top">...menu...</div>
<div class="content">...cake details...</div>
<div class="bottom">...footer...</div>
✅
Meaningful tags
<header>
<nav>...menu...</nav>
</header>
<main>
<article>
<h1>Chocolate Truffle Cake (1 kg)</h1>
...cake details...
</article>
</main>
<footer>...address, phone, links...</footer>
Tag Meaning
<header> Top of the page (logo, menu)
Navigation links
<nav>
<main> The main, unique content (one per page)
<article> A self-contained piece (a product, a blog post)
Side content ("Popular cakes")
<aside>
Bottom of the page
<footer>

### Putting it together: weak page vs strong page
❌
Weak page: Google's index card stays almost empty
<html>
<head>
<title>Product</title>
<meta name="keywords" content="cake, best cake">
</head>
<body>
<div class="top"><img src="/logo.png"></div>
<div>
<img src="/uploads/IMG_4471.jpg">
<b>Chocolate Truffle</b>
<p>Delicious! Order now!</p>
<a href="/eggless">Click here</a> for eggless.
</div>
<div class="bottom"><img src="/address-banner.png"></div>
</body>
</html>
✅
Strong page: every field of the index card is easy to fill
<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<title>Chocolate Truffle Cake 1 kg – ₹ 850 | SweetCrumb Bakery,
Malleshwaram</title>
<meta name="description" content="Rich Belgian chocolate truffle cake, 1 kg
for ₹ 850. Eggless option and same-day delivery across Malleshwaram,
Bengaluru.">
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
</head>
<body>
<header>
<a href="/"><img src="/logo.png" alt="SweetCrumb Bakery"></a>
<nav>
<a href="/cakes/">Cakes</a>
<a href="/cakes/eggless-cakes/">Eggless Cakes</a>
<a href="/contact/">Contact</a>
</nav>
</header>
<main>
<article>
<h1>Chocolate Truffle Cake (1 kg)</h1>
<figure>
<img src="/images/chocolate-truffle-cake-1kg.jpg"
alt="Chocolate truffle cake with dark ganache and chocolate
curls on top"
width="800" height="800">
<figcaption>Chocolate Truffle Cake, 1 kg (serves 8–10)</figcaption>
</figure>
<p class="price"> ₹ 850 · Serves 8–10 · Eggless option available</p>
<p>Three layers of soft chocolate sponge, filled and covered with
ganache
made from Belgian dark chocolate and fresh cream. Baked every
morning
at our Malleshwaram kitchen.</p>
<h2>Eggless option</h2>
<p>Choose "Eggless" at checkout. See all our
<a href="/cakes/eggless-cakes/">eggless cakes</a>.</p>
<h2>Delivery areas and timing</h2>
<p>Same-day delivery in Malleshwaram, Rajajinagar, Sadashivanagar and
Yeshwanthpur for orders placed before 4 pm.</p>
<h2>How to store it</h2>
<p>Keep it in the fridge and eat within 2 days.</p>
</article>
</main>
<footer>
<p>SweetCrumb Bakery, 8th Cross, Malleshwaram, Bengaluru 560003 ·
Phone: +91-80-XXXX-XXXX</p>
</footer>
</body>
</html>
Index card Weak page Strong page
field
❓ ✅
Main topic "Product" Chocolate Truffle Cake
❌ ✅
Key facts None ₹850, 1 kg, serves 8–10, Belgian
chocolate
⚠ ✅
Eggless "Click here" link only Section + descriptive link
❌ ✅
Place Address in an image Written in text, in content and footer
❌ ✅
Image IMG_4471.jpg, no alt File name, alt and caption
meaning
❓ ✅
Main content Mixed with everything Clearly inside <main>
else
❓ ✅
Language Unknown en-IN

### How to check what Google understood
Check How What to look for
Headings outline Install a free "headings map" browser One clear H1, a sensible H2/H3
extension, or search <h in View outline
Source
Read like Google Turn off CSS (or use Reader mode in The main content reads
Chrome/Safari) clearly on its own
Check How What to look for
Text in images Try to select the text with your mouse If you can't select it, Google
may not read it
What Google URL Inspection → View crawled page Your title, H1 and main text are
stored → HTML there
How Google Search site:sweetcrumb.in Is the title/snippet sensible, or
shows it rewritten?
chocolate truffle
Which searches Search Console → Performance → The searches Google
match filter by the page → Queries connects to this page
👉
The Performance report is the best "did Google understand me?" test. If your
Chocolate Truffle page gets impressions for "chocolate truffle cake", "eggless chocolate
cake" and "cake delivery Rajajinagar", Google has filled in the index card well. If it only
shows up for "sweetcrumb", the card is nearly empty.

### Part 1 checklist
Every page has a unique, descriptive title with the main topic first
One clear <h1> naming the topic, matching the title
<h2> / <h3> subheadings form a sensible outline
Main content has specific facts (price, size, ingredients, places, timing)
Content is original, not copied from suppliers or other sites
No important text only in images, PDFs or iframes
Images have descriptive file names, alt text and captions where useful
Link text describes the target ("eggless cakes", not "click here")
Structured data matches the visible page
<html lang> is set; name, address and phone are written as text and consistent
everywhere
Clean, readable URLs and a unique meta description per page
Meta keywords removed (they do nothing)
Main content sits inside , separate from header, nav and footer
<main>
The Performance report shows the page appearing for the searches you expect
👉
One-line takeaway: Google fills an index card for every page. Make the title, H1, main
text, images and links say the same clear thing, and the card fills itself correctly.

## Part 2: Indexing controls

### The big idea: signs on the cake box
The guidebook editor (Google) normally lists every useful shop it finds. But you can put
signs on your page that tell him what to do:
Sign on the box What it tells the editor Technical name
"Don't list this cake" Keep this page out of the noindex
guidebook
"Don't follow the arrows on Don't use the links on this nofollow
this card" page
"List us, but don't quote our Show the page, but no text
nosnippet
menu" snippet
"Only quote 100 letters" Keep the snippet short
max-snippet:100
"Show our photo large" Allow big image previews max-image-
preview:large
"List us only until 31 Drop the page after a date
unavailable_after
December"
👉
Simple line to remember: with no sign at all, Google assumes "list it and follow the
links." You only add a sign when you want something different.

### Two places to put the sign
Method Where it goes Works for Bakery version
Meta robots Inside the page's HTML pages only A label printed on the cake
tag <head> box
X-Robots-Tag Sent by the server Any file: HTML, PDFs, A note on the delivery slip,
header with the file images, videos for things that have no box
to print on
The meta robots tag
<head>
<meta name="robots" content="noindex">
</head>
name="robots" speaks to all search engines
speaks to Google only
name="googlebot"
<!-- All search engines: list it -->
<!-- Google only: no snippet -->
<meta name="googlebot" content="nosnippet">
The X-Robots-Tag header
A PDF menu or an image has no <head> , so the instruction travels in the server's reply
instead:
HTTP/2 200
content-type: application/pdf
x-robots-tag: noindex
🍰
SweetCrumb example: the old keeps showing up in Google with
menu-2023.pdf
wrong prices. You can't add a meta tag to a PDF, so you send X-Robots-Tag: noindex
with it.

### All the directives in one table
Directive What it does When SweetCrumb would
use it
(no tag) Same as , Every normal page: cakes,
index, follow
the default categories, blog
Keep the page out of Thank-you, cart, checkout,
noindex
search results internal search results
nofollow Don't follow the links on Rarely; almost never
this page needed on your own pages
none Same as noindex, Rarely
nofollow
Directive What it does When SweetCrumb would
use it
nosnippet No text snippet or video Pages where you don't
preview in results want text quoted (rare)
Limit the snippet length Rarely needed
max-snippet:[number]
( -1 = no limit, 0 = none)
✅
How big your image Use so cake
max-image-preview:[none / large
standard / large] previews may be photos can show big (helps
Google Discover)
max-video-preview:[seconds] Limit video previews ( -1 Cake decorating videos
= no limit)
Don't index the images on Rarely; usually you want
noimageindex
this page images found
Don't offer a translation in Rarely
notranslate
results
Drop the page after this Diwali offer page ending
unavailable_after:[date]
date 2026-11-30
indexifembedded Used with noindex : allow Rare, niche cases
the content when it's
embedded elsewhere in
an iframe
⚠
noarchive Used to hide Google's Google no longer shows
cached copy cached pages, so it does
nothing in Google (other
engines may still use it)
Combining directives
Separate them with commas:
<meta name="robots" content="noindex, nofollow">
<meta name="robots" content="max-snippet:160, max-image-preview:large">
A good default for SweetCrumb's normal pages
<meta name="robots" content="max-image-preview:large">
This keeps the default index, follow and allows large cake photos in results.
👉
You don't need to write . It's the default. Writing it does no harm, but it
index, follow
adds nothing.

### Hiding part of a page from the snippet
Sometimes you want a page listed, but one bit kept out of the snippet. Use data-
:
nosnippet
<p>Chocolate Truffle Cake, 1 kg, ₹ 850. Eggless option available.</p>
<div data-nosnippet>
Staff note: wholesale price for partner cafés is ₹ 620.
</div>
Works on Doesn't work on
, , Other tags
<span> <div> <section>
⚠
data-nosnippet only keeps text out of the snippet. The text is still on a public page,
readable by anyone. Never put real secrets on a public page.

### When rules conflict: the strictest one wins
If a page has several instructions, Google combines them, and the most restrictive one
wins.
Page has Result
❌
<meta name="robots" content="index"> + noindex
<meta name="robots" content="noindex">
❌
Meta tag index + header X-Robots-Tag: noindex
noindex
name="robots" content="max-snippet:200" + Google: no snippet
name="googlebot" content="nosnippet"
🍰
Real SweetCrumb story: the SEO plugin prints index, follow . A forgotten line in
header.php prints noindex . The page vanishes from Google, because one stray sign
beats any number of "please list us" signs (Stage 3 Part 4).

### The rules that make noindex work
Rule 1: Google must be allowed to visit
❌
Wrong: blocked and noindexed
 # robots.txt
User-agent: *
Disallow: /thank-you/
<!-- /thank-you/ page -->
<meta name="robots" content="noindex">
Google can't visit /thank-you/ , so it never sees the noindex . If someone links to it, the
bare address can still show up in Google ("Indexed, though blocked by robots.txt").
✅
Right: allow the visit, show the sign
 # robots.txt — /thank-you/ is NOT blocked
User-agent: *
Disallow: /wp-admin/
Allow: /wp-admin/admin-ajax.php
<meta name="robots" content="noindex">
Extra: Rule 1 as a picture
The top row is the trap: blocking the visit hides the very sign that would keep the page
out.
Rule 2: The sign must be on the printed label
From Stage 3: put noindex in the raw HTML or the HTTP header. A noindex printed there
may stop Google from rendering at all, so JavaScript can never remove it. And adding it
only by JavaScript is slower and less reliable.
Rule 3: It works on the next visit, not instantly
noindex takes effect when Google next crawls the page. That can take days or weeks.
Need Tool
Remove a page permanently noindex (or a 404/410)
Hide a page urgently (e.g. wrong price, Search Console → Removals → temporary
private info) removal (hides it for about 6 months), plus
or 404 for the permanent fix
noindex
Rule 4: Don't send mixed signals
❌ ✅
Mixed signal Why it's confusing Fix
Page is , but listed in Sitemap says "please index", Sitemap lists only
noindex
the sitemap page says "don't" indexable pages
❌ ✅
Mixed signal Why it's confusing Fix
Page A's canonical points to "The main copy is one you Canonical must point to an
page B, and B is noindex shouldn't list" indexable page
Page is noindex , but many Wasted crawling Link to it less, or make it
internal links call it important indexable
Rule 5: Long-term noindex also stops the links
noindex, follow sounds like "don't list, but follow the links." But if a page stays noindex
for a long time, Google tends to stop following its links too.
⚠
So don't use a noindex page as the only route to important pages. Make sure cakes
are linked from indexable pages as well (Stage 1).

### Choosing the right tool for the job
This is the most useful table in this part. Many SEO mistakes come from using the wrong
tool.
✅ ❌
What you want Use Don't use
Keep a page out of robots.txt block
noindex
Google, but visitors can
still use it
Stop Google wasting robots.txt Disallow noindex alone (Google
visits on endless filter or still has to visit to see it)
sort URLs
Tell Google which copy is Canonical tag or 301 redirect noindex on the duplicate
the main one (loses its signals)
Page is gone forever 404 or 410 noindex on an empty
page
Page moved 301 redirect noindex on the old page
Page must be private Password / login noindex or robots.txt
(staff, partners, admin) (neither stops people
reading it)
✅ ❌
What you want Use Don't use
Keep a PDF or image out X-Robots-Tag: noindex header Meta tag (files have no
of Google <head> )
Seasonal offer that unavailable_after , then a 301 Leaving an expired offer
expires or 410 afterwards live
Hide a page urgently Search Console Removals tool + Waiting for the next crawl
/404
noindex
🍰
Bakery version:
noindex = "the shop is open, just don't put us in the guidebook"
robots.txt = "inspector, don't come into this room"
canonical = "this branch is a copy; list the main shop"
404/410 = "this shop has closed"
301 = "we've moved to a new address"
password = "staff only, locked door"

### SweetCrumb's page plan
Page Control Why
Home, categories, cake pages, (none) + max-image- Should be indexed,
blog preview:large with big photos
/cakes?sort=price Canonical to /cakes Same cakes,
different order
/cakes?page=2 Self-canonical, indexable Real list page (Stage
3 Part 3)
Endless thin result
/search?q=truffle noindex
pages
, , (and robots.txt block is Private, useless in
/cart/ /checkout/ /my- noindex
account/ OK, since there's nothing to index search
there)
/thank-you/ noindex , not blocked in robots.txt Must stay out of
Google
Page Control Why
/offers/diwali-2026 unavailable_after: 2026-11- Expires after the
30 , then 301 to /offers/ festival
/downloads/menu-2023.pdf X-Robots-Tag: noindex (or Old prices
delete it with a 410)
/staff/price-sheet Login required Truly private
staging.sweetcrumb.in Password and noindex Must never appear
in Google
⚠
Cart and checkout: robots.txt blocking is fine here because nobody links to these
pages from outside and there's nothing worth indexing. For pages that must disappear
from results (like /thank-you/ ), use noindex without the block.

### Code: how to add the controls on each platform
Plain HTML
<!-- /thank-you/index.html -->
<head>
<meta name="robots" content="noindex">
</head>
<!-- Seasonal offer -->
<head>
<meta name="robots" content="unavailable_after: 2026-11-30">
</head>
Apache (.htaccess): header for PDFs
 # Keep all PDFs out of Google
<FilesMatch "\.pdf$">
Header set X-Robots-Tag "noindex"
</FilesMatch>
Nginx: header for PDFs
location ~* \.pdf$ {
add_header X-Robots-Tag "noindex" always;
}
Node.js + Express
// Internal search results: noindex via header
app.get('/search', (req, res) => {
res.set('X-Robots-Tag', 'noindex');
res.render('search', { results: findCakes(req.query.q) });
});
// Old PDF menus
app.use('/downloads', (req, res, next) => {
if (req.path.endsWith('.pdf')) res.set('X-Robots-Tag', 'noindex');
next();
});
WordPress
Easiest: your SEO plugin (Yoast / Rank Math) → the page's Advanced tab → "Allow search
engines to show this page?" → No.
In code (from Stage 3 Part 5):
<?php
add_filter( 'wp_robots', function ( $robots ) {
if ( is_search() || is_page( 'thank-you' ) ) {
$robots['noindex'] = true;
}
$robots['max-image-preview'] = 'large'; // WordPress adds this by
default too
return $robots;
} );
⚠
The big WordPress trap: Settings → Reading → "Discourage search engines" adds
noindex to the whole site (Stage 3 Part 5).
Next.js (App Router)
Per page, with the Metadata API:
// app/thank-you/page.tsx
export const metadata = {
robots: { index: false, follow: true },
};
// app/cakes/[slug]/page.tsx — normal page with large images
export const metadata = {
robots: { index: true, follow: true, 'max-image-preview': 'large' },
};
Headers for files, in next.config.js :
module.exports = {
async headers() {
return [
{
source: '/downloads/:file*.pdf',
headers: [{ key: 'X-Robots-Tag', value: 'noindex' }],
},
];
},
};

### Link-level hints (a quick side note)
These go on individual links, not the whole page. They tell Google about the link's
relationship, not about indexing.
Attribute Meaning SweetCrumb example
rel="sponsored" Paid or advertising link Link to a partner's site in a paid promotion
rel="ugc" Link written by users Links inside customer reviews or
comments
rel="nofollow" "Don't vouch for this Any outside link you don't want to vouch
link" for
<a href="https://partner-florist.example" rel="sponsored">Add flowers from
our partner</a>
❌
Don't add nofollow to your own internal links (Stage 1). It weakens your own site's
roads.

### Common mistakes
❌ ✅
 # Mistake What happens Fix
1 Staging noindex left on Whole site disappears Release-day check
after launch (Stage 3 Part 7)
2 robots.txt block plus Google never sees the Allow crawling so the
noindex noindex ; URL can still noindex is read
appear
3 noindex pages listed in the Mixed signals Sitemap = indexable
sitemap pages only
4 Canonical pointing to a Google may ignore both Canonical → indexable
page page
noindex
5 Using noindex on Duplicate's signals are Canonical or 301
duplicates instead of a wasted
canonical
6 Using noindex or robots.txt Anyone with the link can Login / password
to hide private data read it
7 noindex added only by Seen late, or not at all Raw HTML or header
JavaScript
8 Two systems printing Strictest wins, often One owner per tag
different robots tags by accident
noindex
9 max-image-preview:none or Smaller photos in results Use large
standard by default and Discover
10 Old PDFs with wrong prices Customers see old prices
X-Robots-Tag:
left indexable noindex , or remove
(410)
11 Expecting noindex to work Panic, repeated changes Wait for recrawl; use
instantly Removals if urgent

### How to check
Check How What to look for
Meta tag View Source → Ctrl+F Only the tags you intended,
robots
once each
Header curl -sI x-robots-tag: noindex
https://sweetcrumb.in/downloads/menu-
2023.pdf
Google's URL Inspection → Indexing allowed? "Yes", or "No: 'noindex'
view detected in 'robots' meta
tag" / "…in 'X-Robots-Tag'
http header"
Site-wide Page indexing report → Excluded by 'noindex' Only pages you meant to
tag exclude
Mixed Page indexing report → Submitted URL Should be empty; sitemap
signals marked 'noindex' and tags disagree
Whole-site Screaming Frog → Directives tab Noindex, nofollow and
crawl conflicting directives
✅
The curl check, for headers you can't see in View Source:
curl -sI https://sweetcrumb.in/thank-you/ | grep -i x-robots
curl -s https://sweetcrumb.in/thank-you/ | grep -i 'name="robots"'

### Part 2 checklist
Normal pages have no noindex , and use max-image-preview:large
Thank-you, internal search, cart, checkout and account pages are noindex
Pages that must disappear from Google are not blocked in robots.txt
PDFs and other files you want out of Google use the header
X-Robots-Tag
Private content is behind a login, not just noindex
Each page has one robots instruction source (no conflicting tags or headers)
The sitemap lists only indexable pages
Canonicals never point to noindex pages
Duplicates use a canonical or 301, not noindex
Gone pages return 404/410; moved pages return 301
Seasonal pages have an end plan ( unavailable_after , then 301 or 410)
Staging is password-protected and noindex
Own internal links have no nofollow ; paid links use sponsored , user links use ugc
URL Inspection's "Indexing allowed?" matches what you intended on key pages
The "Excluded by 'noindex'" report contains only pages you chose
👉
One-line takeaway: noindex means "don't list," robots.txt means "don't visit,"
canonical means "list the main copy," and a password means "keep out." Pick the right sign
for the job, and make sure Google can actually read it.

## Part 3: Duplicates and canonicals

### The big idea: photocopies of the same menu
Imagine SweetCrumb's Chocolate Truffle menu card gets photocopied and pinned up at
six different addresses. The guidebook editor finds all six. He doesn't want six identical
listings, so he:
1. Groups the copies together (Google calls this a duplicate cluster)
2. Picks one as the master copy (the canonical)
3. Lists only the master, and credits it with everything the copies earned (links, reviews,
mentions)
Term Simple meaning Bakery version
Duplicate The same (or almost the same) Photocopies of one menu card
content at more than one address
Canonical The one address Google treats as The original menu card
the main copy
Canonical tag Your note saying which address is A stamp on each copy: "Original is
the main one at 8th Cross"
Consolidation Google adds up signals from all All compliments go to the main
copies onto the main one shop
👉
Simple line to remember: duplicates aren't a crime, but you should decide which copy
is the master, before Google guesses.

### Is duplicate content a penalty?
No, not for normal duplicates on your own site. Google simply picks one copy. The real
problems are:
Problem What happens to SweetCrumb
🎯
Wrong copy chosen Google shows /cakes/chocolate-truffle-cake?
in results instead of the
utm_source=instagram
clean address
🔀
Split signals Some sites link to , some to non- . Until
www. www
Google merges them, the strength is split
🐌
Wasted crawling Googlebot spends visits on 200 copies instead of
new cakes (Stage 2)
📉
Unclear reports Search Console numbers scatter across many
addresses
⚠
The exception: content copied from other sites on purpose, at scale, to manipulate
search. That's spam, and it's treated very differently.

### Where duplicates come from
Most duplicates aren't created on purpose. The website makes them on its own.
Same page, different address
Cause Example addresses for the same cake page
http vs https and
http://sweetcrumb.in/...
https://sweetcrumb.in/...
www vs non-www https://www.sweetcrumb.in/... and
https://sweetcrumb.in/...
Trailing slash /cakes/chocolate-truffle-cake and
/cakes/chocolate-truffle-cake/
Cause Example addresses for the same cake page
Capital letters /Cakes/Chocolate-Truffle-Cake and
/cakes/chocolate-truffle-cake
index files /cakes/ and /cakes/index.html
Tracking tags , ,
?utm_source=instagram ?fbclid=... ?
gclid=...
Sort and filter /cakes?sort=price , /cakes?
flavour=chocolate&sort=new
Session IDs ?sessionid=8f3a2c
Multiple category paths and
/birthday-cakes/chocolate-truffle-cake
/chocolate-cakes/chocolate-truffle-cake
Print versions /cakes/chocolate-truffle-cake/print
Staging copies
staging.sweetcrumb.in/cakes/...
🍰
One cake page could easily exist at 20+ addresses without anyone noticing.
Near-duplicates (very similar pages)
Example Why it's a problem
/cakes/chocolate-truffle-1kg and Only the weight differs
with identical
/cakes/chocolate-truffle-2kg
text
40 "Cake delivery in [area]" pages with only the Google sees 40 versions of one page
area name swapped
Eggless and regular versions of every cake with Twice the pages, no new information
the same description
Copies on other sites
Example What happens
Your blog post republished on a food portal Google may pick their copy as the canonical
Example What happens
Swiggy or Zomato using your exact cake Your site competes with the delivery apps
descriptions for your own words
A scraper site copying your pages Usually Google spots the original, but not
always

### How Google picks the main copy
Google looks at many signals together and picks the copy that most of them agree on.
Your canonical tag is one strong vote, not an order.
Signal Strength What it says
🔥
301 redirect Very "This address moved; use the new one"
strong
🔥
rel="canonical" tag Strong "This is the main copy"
hint
Internal links Strong Which version your own site links to
Sitemap Weaker Which version you list as important
https over http Preference Google prefers the secure version
Cleaner, shorter URL Preference /cakes/truffle beats /cakes/truffle?
ref=home
hreflang Supporting Ties language versions together
Page quality and Supporting The fuller version is more likely chosen
completeness
👉
The secret: make every signal agree. When your redirect, canonical, internal links and
sitemap all point to the same address, Google almost always follows you.
🍰
SweetCrumb story: the canonical tag says
https://sweetcrumb.in/cakes/chocolate-truffle-cake , but the menu links to
and the sitemap lists the version. Three
/Cakes/Chocolate-Truffle-Cake/ www
different votes, so Google picks one itself, and it may not be yours.

### Extra: A duplicate cluster as a picture
All five addresses show the same cake; when the four signals at the bottom agree, Google
keeps the one you chose.

### The canonical tag: format and rules
Format
<head>
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
</head>
Part Meaning
"This link is the main copy"
rel="canonical"
href="https://..." The full address of the main copy
The 8 rules
Self-referencing canonicals
Every main page should point to itself:
<!-- On https://sweetcrumb.in/cakes/chocolate-truffle-cake -->
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
Why bother? Because when someone visits , the same HTML
...?utm_source=instagram
is served, and the tag automatically tells Google "the clean address is the main one."
❌
Wrong: canonical copied from the current address
<link rel="canonical" href="<?php echo $_SERVER['REQUEST_URI']; ?>">
<!-- On ?utm_source=instagram this prints the tracking address as "main" -->
✅
Right: canonical built from the clean, known address
<link rel="canonical" href="https://sweetcrumb.in/cakes/<?php echo
$cake['slug']; ?>">
Canonical for files (PDFs)
Files have no <head> , so use an HTTP header:
Link: <https://sweetcrumb.in/menu>; rel="canonical"
🍰
Use this if menu.pdf duplicates your HTML menu page and you want the page shown,
not the PDF.

### Which tool to use for which duplicate
✅
Situation Best tool Why
http → https, www → non- 301 redirect, site-wide Visitors and Google should
www never land on the wrong
version
Trailing slash, capital letters, 301 redirect to one style Same reason
index.html
Page renamed or moved 301 redirect The old address is gone
, , Self-canonical on the clean Tracking must keep
?utm_ ?fbclid ?gclid
tracking tags page working for visitors
?sort=price , ?view=grid Canonical to the unsorted Visitors still need sorting
page
Filters creating thousands Canonical plus don't link Saves crawl budget (Stage
of URLs every combination (and 2)
robots.txt if crawl waste is
huge)
Same cake reachable One URL per cake; category Prevent the duplicate in the
through several categories pages link to it first place
1 kg / 2 kg / eggless variants One page with a selector One strong page beats
with the same text (canonical to it) three weak ones
✅
Situation Best tool Why
Print version Canonical to the normal page Same content
(or use print CSS instead)
Your blog republished Ask them to add a canonical Credit stays with you
elsewhere to your page
Staging site Password + noindex (Part 2) Must never be indexed
❌
Tools that don't fix duplicates:
Tool Why it's wrong for duplicates
noindex on the copy The copy's signals are wasted instead of passed to
the main page
robots.txt block on the copy Google can't see the canonical tag, so it can't
group them properly
Removals tool Temporary hiding only, about 6 months

### Fix 1: Choose one site-wide address style
Decide once, then 301-redirect everything else to it.
Choice SweetCrumb decision
Protocol
https
www or not Without :
www https://sweetcrumb.in
Trailing slash Without for pages: /cakes/chocolate-truffle-
(with is also fine, as long as you're
cake
consistent)
Case Lowercase only
Apache (.htaccess)
RewriteEngine On
 # 1. http or www → https://sweetcrumb.in (one hop)
RewriteCond %{HTTPS} off [OR]
RewriteCond %{HTTP_HOST} ^www\. [NC]
RewriteRule ^(.*)$ https://sweetcrumb.in/$1 [R=301,L]
 # 2. Remove trailing slash (except for real folders)
RewriteCond %{REQUEST_FILENAME} !-d
RewriteRule ^(.+)/$ /$1 [R=301,L]
 # 3. /index.html → /
RewriteRule ^(.*)index\.html$ /$1 [R=301,L]
Nginx
 # http and www → https://sweetcrumb.in
server {
listen 80;
listen 443 ssl;
server_name www.sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
server {
listen 80;
server_name sweetcrumb.in;
return 301 https://sweetcrumb.in$request_uri;
}
Node.js + Express
app.use((req, res, next) => {
const host = req.headers.host;
const isHttps = req.headers['x-forwarded-proto'] === 'https';
let path = req.path;
// lowercase + no trailing slash (except root)
let cleanPath = path.toLowerCase();
if (cleanPath.length > 1 && cleanPath.endsWith('/')) cleanPath =
cleanPath.slice(0, -1);
const query = req.url.slice(req.path.length); // keep ?utm etc.
if (!isHttps || host !== 'sweetcrumb.in' || cleanPath !== path) {
return res.redirect(301, `https://sweetcrumb.in${cleanPath}${query}`);
}
next();
});
WordPress
Settings → General: set both WordPress Address and Site Address to
https://sweetcrumb.in
WordPress then redirects www and mixed versions automatically
Settings → Permalinks: choose "Post name" for clean URLs
Your SEO plugin adds self-canonicals to every page automatically
Next.js
// next.config.js
module.exports = {
trailingSlash: false, // pick one style
async redirects() {
return [
{
source: '/:path*',
has: [{ type: 'host', value: 'www.sweetcrumb.in' }],
destination: 'https://sweetcrumb.in/:path*',
permanent: true, // 308, treated like 301
},
];
},
};
// app/layout.tsx — base for all canonicals
export const metadata = {
metadataBase: new URL('https://sweetcrumb.in'),
};
// app/cakes/[slug]/page.tsx
export async function generateMetadata({ params }) {
const { slug } = await params;
return { alternates: { canonical: `/cakes/${slug}` } }; // becomes a full
URL
}
👉
After any of these: your internal links, sitemap and canonicals must all use the chosen
style. A redirect fixes visitors; consistent links fix the signals.

### Fix 2: One URL per cake, even in many categories
❌
Wrong: the category is part of the cake's address
/birthday-cakes/chocolate-truffle-cake
/chocolate-cakes/chocolate-truffle-cake
/eggless-cakes/chocolate-truffle-cake
Three addresses, one cake.
✅
Right: one home for the cake; categories just link to it
/cakes/chocolate-truffle-cake ← the only address
/birthday-cakes/ → links to /cakes/chocolate-truffle-cake
/chocolate-cakes/ → links to /cakes/chocolate-truffle-cake
/eggless-cakes/ → links to /cakes/chocolate-truffle-cake
⚠
WooCommerce: under Settings → Permalinks → Product permalinks, avoid options that
put the category into product URLs, or make sure the SEO plugin canonicals them to one
address.

### Fix 3: Variants (weight, eggless, flavour)
Approach When to use SweetCrumb example
One page with a Variants share the same Chocolate Truffle: 0.5 kg / 1 kg /
✅
selector description 2 kg selector on one page
Separate pages, each Each variant has its own "Eggless Chocolate Truffle
self-canonical search demand and its own Cake" with its own recipe
unique content details and photos, if people
search for it specifically
❌
Separate pages Never Six near-identical pages
with copied text
✅
One page, with the selection in a parameter
<!-- On /cakes/chocolate-truffle-cake?weight=2kg -->
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">

### Fix 4: Near-duplicate area pages
❌
Wrong: 40 copies with one word changed
<h1>Cake Delivery in Rajajinagar</h1>
<p>SweetCrumb delivers fresh cakes in Rajajinagar. Order now for Rajajinagar
delivery.</p>
<h1>Cake Delivery in Yeshwanthpur</h1>
<p>SweetCrumb delivers fresh cakes in Yeshwanthpur. Order now for
Yeshwanthpur delivery.</p>
Google sees the same page 40 times, and these can look like doorway pages (pages
made only to catch searches).
✅
Right: fewer pages, each genuinely different
Option When
One "Delivery areas" page listing all areas, Most bakeries
times and charges
Separate area pages only where you have e.g. a second outlet in Rajajinagar with its
real, unique local facts own address, hours, photos and reviews

### Fix 5: Copies on other sites
✅
Situation What to do
A food portal republishes your blog Ask them to add
<link rel="canonical"
post href="https://sweetcrumb.in/blog/..."> , or
at least a clear link back to your original
Swiggy / Zomato listings Write different, shorter descriptions there; keep
the full, detailed version on your site
Supplier gives the same product text to Rewrite it in your own words, with your own
every shop details
A scraper copies your site Usually ignore it; if it outranks you, use Google's
copyright removal (DMCA) request

### Things that are NOT duplicates
Looks similar, but… Correct setup
Paginated pages ( /cakes?page=2 ) Different cakes on each page. Self-canonical
❌
each one (Stage 3 Part 3). Don't canonical
page 2 to page 1
Looks similar, but… Correct setup
Language versions (English and Different languages. Self-canonical each, plus
❌
Kannada) hreflang linking them. Don't canonical
Kannada to English
Category vs product page Different purposes. Each self-canonical
<!-- On the Kannada page -->
<link rel="canonical" href="https://sweetcrumb.in/kn/cakes/chocolate-truffle-
cake">
<link rel="alternate" hreflang="kn-IN"
href="https://sweetcrumb.in/kn/cakes/chocolate-truffle-cake">
<link rel="alternate" hreflang="en-IN"
href="https://sweetcrumb.in/cakes/chocolate-truffle-cake">
<link rel="alternate" hreflang="x-default"
href="https://sweetcrumb.in/cakes/chocolate-truffle-cake">

### Why Google ignores your canonical
Search Console calls this "Duplicate, Google chose different canonical than user." Here's
why it happens:
✅
Reason SweetCrumb example Fix
Other signals disagree Menu links to /Cakes/... , Make links, sitemap,
sitemap uses redirects and canonical all
www
match
Canonical points to a page All cake pages canonical to Canonical only between
with different content /cakes/ true copies
Canonical points to a Old canonical to Point to the final, live,
broken, redirected or /chocolate-truffle (now a indexable address
page 301)
noindex
Two canonicals on the page Theme + SEO plugin (Stage 3 One owner
Part 4)
Canonical added or changed Template says homepage, JS Server-printed canonical
by JavaScript "fixes" it
✅
Reason SweetCrumb example Fix
Canonical prefers http, or a http:// canonical on an Use the https, clean version
messy URL https site
Canonical in <body> Page builder injected it lower Must be in <head>
down
The "copy" is actually more The print version has more Make the main page the
complete detail most complete

### How to check duplicates and canonicals
Check How What to look for
Tag on one page View Source → Ctrl+F canonical One tag, full clean https
address
✅
Google's choice URL Inspection → User-declared They match
canonical vs Google-selected canonical
Site-wide Page indexing report See the table below
problems
Redirect style One 301 straight to the final
curl -sI
http://www.sweetcrumb.in/Cakes/ address
Whole site Screaming Frog → Canonicals tab Missing, multiple, non-
indexable or canonicalised
pages
Duplicate text Search a sentence in quotes: "three Other sites using your
elsewhere exact words
layers of soft chocolate sponge"
Page indexing report: duplicate-related reasons
Reason Meaning Action
✅
Alternate page with proper A copy correctly points to Usually fine (e.g.
?utm_
canonical tag the main page versions)
Duplicate without user- Google found copies, and Add self-canonicals and fix
selected canonical you didn't say which is main the source of the copies
Reason Meaning Action
Duplicate, Google chose Google disagreed with your Check the "why ignored"
different canonical than canonical table above
user
✅
Page with redirect The address redirects Fine, if the redirect is
intended
✅
The one-hop redirect test:
curl -sIL http://www.sweetcrumb.in/Cakes/Chocolate-Truffle-Cake/ | grep -iE
"^HTTP|^location"
Good result: one followed by at
301 200 https://sweetcrumb.in/cakes/chocolate-
truffle-cake .

### Common mistakes
❌ ✅
 # Mistake What happens Fix
1 No canonical tags at all Google guesses among Self-canonical on
tracking/sort copies every page
2 Every page canonicals to the All pages treated as Per-page canonical
homepage homepage copies
3 Canonical copies the current Tracking addresses called Build canonical from
URL with ?utm_ "main" the clean address
4 Page 2, 3… canonical to page Cakes on later pages lose Self-canonical
1 discovery paginated pages
5 Kannada page canonical to Kannada page dropped Self-canonical +
English hreflang
6 Canonical to a redirect, 404 Google ignores it Point to the final 200,
or noindex page indexable page
7 Internal links use a different Mixed votes Link only to canonical
version than the canonical addresses
8 Sitemap lists non-canonical Mixed votes Sitemap = canonical
addresses URLs only
❌ ✅
 # Mistake What happens Fix
9 noindex or robots.txt used Signals wasted / canonical Canonical or 301
instead of canonical unseen
10 http/https or www both live Two copies of the whole Site-wide 301
(no redirect) site
11 Category in product URL Same cake at several One URL per product
addresses
12 40 thin area pages Near-duplicates, doorway Merge, or make
risk genuinely unique
13 Two canonicals (theme + Google may ignore both One owner
plugin)

### Part 3 checklist
One site-wide style chosen (https, www or not, slash or not, lowercase), with one-hop
301s to it
Every indexable page has one self-referencing canonical with the full https address
Canonicals are in the <head> , in the raw HTML, never changed by JavaScript
Canonicals point to live (200), indexable, crawlable pages
Tracking, sort and selector parameters canonical to the clean page
Each cake has one URL, whatever category it's reached from
Variants with the same content share one page
No thin "swap-the-area-name" pages
Paginated and language versions are self-canonical (with hreflang for languages)
Internal links, sitemap, redirects and canonical all point to the same address
URL Inspection shows user-declared = Google-selected canonical on key pages
"Duplicate, Google chose different canonical than user" is empty or explained
Your own descriptions are used on your site; delivery apps get different text
Republished content carries a canonical or link back to your original
👉
One-line takeaway: Google will always pick one copy. Make your redirects, canonical
tag, internal links and sitemap all vote for the same address, and Google will pick yours.

## Part 4: Mobile-first indexing

### The big idea: the editor reads the pocket menu
SweetCrumb has two menus:
A big wall menu in the shop (the desktop version)
A small pocket menu customers carry (the mobile version)
The guidebook editor used to read the wall menu. Now he reads only the pocket menu,
because most customers search on their phones.
If the pocket menu leaves out the eggless options, the delivery areas or the reviews to
save space, the editor never learns about them, even though they're printed on the wall.
This is called mobile-first indexing: Google uses the mobile version of your page to
understand it, index it and rank it.
Before Now
Which version Google reads Desktop Mobile
Which crawler visits most Googlebot desktop Googlebot smartphone
❌
What happens to desktop-only Indexed May not be indexed
content
❌
A site that doesn't work on phones Still indexed from May not be indexed at
desktop all
👉
Simple line to remember: if it's not on the mobile page, assume Google doesn't know
about it.

### Why this matters for SkyUp clients
Many Indian business sites were built "desktop first" and then squeezed onto phones.
Designers often hide or remove things on mobile to make it look cleaner:
What gets cut on mobile What Google loses
Long descriptions The facts that fill the index card (Part 1)
Delivery areas list "cake delivery Rajajinagar" searches
What gets cut on mobile What Google loses
Reviews section Review text and star ratings
Breadcrumbs Breadcrumb links and structured data
Footer links Roads to other pages (Stage 1)
Big image galleries Image search visibility
Structured data in a desktop-only widget Rich results (stars, price)

### The 3 ways to build a mobile site
Way How it works Bakery version Google's view
✅
1. Responsive Same address, same One menu card Recommended:
✅
design HTML; CSS rearranges it that folds neatly simplest, least that can
for each screen size for your pocket go wrong
⚠
2. Dynamic Same address, but the Two different Works, but easy to
⚠
serving server sends different menu cards make them differ
HTML to phones and handed out at the
computers same counter
❌
3. Separate Different address, e.g. A second shop just Most problems;
❌
mobile site m.sweetcrumb.in for phone avoid for new sites
customers
✅
Way 1: Responsive design
Same HTML for everyone; only the layout changes.
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/css/style.css">
</head>
/* Desktop: cake photo and details side by side */
.cake { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
/* Phones: stack them, same content */
@media (max-width: 640px) {
.cake { grid-template-columns: 1fr; gap: 16px; }
}
👉
The viewport tag is essential. Without it, phones show a tiny zoomed-out desktop
page.
⚠
Way 2: Dynamic serving
The server checks the visitor's device and sends a different template. It must send this
header so Google knows the page changes by device:
Vary: User-Agent
// Express — dynamic serving (only if you must)
app.get('/cakes/:slug', async (req, res) => {
const cake = await getCake(req.params.slug);
const isMobile = /Mobile|Android|iPhone/i.test(req.get('User-Agent') ||
'');
res.set('Vary', 'User-Agent');
res.render(isMobile ? 'cake-mobile' : 'cake-desktop', { cake });
});
⚠
The risk: two templates drift apart over time. Someone adds reviews to cake-desktop
and forgets cake-mobile . Google reads the mobile one, so the reviews are lost.
❌
Way 3: Separate mobile site (m-dot)
for desktop, for phones. This needs special tags on
sweetcrumb.in m.sweetcrumb.in
both sites to connect each pair of pages:
<!-- On desktop: https://sweetcrumb.in/cakes/chocolate-truffle-cake -->
<link rel="alternate" media="only screen and (max-width: 640px)"
href="https://m.sweetcrumb.in/cakes/chocolate-truffle-cake">
<!-- On mobile: https://m.sweetcrumb.in/cakes/chocolate-truffle-cake -->
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
m-dot problem Effect
Every page needs a matching pair Missing pairs = lost pages
Two robots.txt files, two sitemaps Easy to block one by mistake
Mobile pages usually have less Google indexes the thinner version
content
Redirects by device can go wrong Phones sent to the mobile homepage instead of
the right cake
👉
SkyUp advice: if a client still has an m-dot site, plan a move to responsive. It removes a
whole category of problems.

### Content parity: what must match on mobile and desktop
Parity means "the same." This is the heart of this part.
 # Item Must SweetCrumb check
match?
✅
1 Main text (description, facts) Yes Ingredients, eggless option,
storage all on mobile
✅
2 Headings ( <h1> , <h2> ) Yes Same headings, not shortened or
removed
✅
3 <title> and meta description Yes Identical
✅
4 Robots meta ( noindex etc.) Yes No noindex on mobile only
✅
5 Canonical and hreflang Yes Same tags
✅
6 Structured data Yes Product, Bakery, Breadcrumb on
mobile too
✅
7 Images and alt text Yes Same photos, good quality, same
alt
 # Item Must SweetCrumb check
match?
✅
8 Internal links (menu, breadcrumbs, Yes All present in the mobile HTML
footer, related cakes)
✅
9 Reviews and ratings Yes Present (can be collapsed)
✅
10 Videos Yes Same videos, easy to find on the
page
❌
— Layout, spacing, font sizes Can That's the point of responsive
differ design
❌
— Large decorative banners Can Fine to simplify
differ

### Hidden vs removed: the most important difference
There are two very different ways to "save space" on mobile:
Way What happens in the code Google
✅
Folded / collapsed (accordion, Text is in the HTML, just Indexed with full value
tab, "Read more") visually closed
⚠
Hidden with CSS ( Text is in the HTML, but Usually read, but risky,
display:
none on mobile) never shown on phones and visitors can't see it at all
❌
Removed (not sent to mobile, Text is not in the mobile Not indexed
or deleted by JavaScript) HTML
❌
Wrong: removing reviews on mobile with JavaScript
// "Phones are small, skip the reviews"
if (window.innerWidth < 640) {
document.getElementById('reviews').remove();
}
Googlebot smartphone uses a phone-sized screen, so the reviews are deleted before
Google sees them.
❌
Wrong: not rendering content on mobile (React)
function CakePage({ cake }) {
const isMobile = useMediaQuery('(max-width: 640px)');
return (
<main>
<h1>{cake.name}</h1>
<p> ₹ {cake.price}</p>
❌
{!isMobile && <DeliveryAreas areas={cake.areas} />} {/* gone on
mobile */}
❌
{!isMobile && <Reviews items={cake.reviews} />} {/* gone on
mobile */}
</main>
);
}
❌
Wrong: a different, shorter server template for phones (Next.js)
import { headers } from 'next/headers';
export default async function CakePage({ params }) {
const ua = (await headers()).get('user-agent') || '';
const isMobile = /Mobile|Android|iPhone/i.test(ua);
const cake = await getCake((await params).slug);
if (isMobile) {
❌
return <MobileCakeCard name={cake.name} price={cake.price} />; //
thin page for Google
}
return <FullCakePage cake={cake} />;
}
✅
Right: same content for everyone, folded on mobile
<main>
<h1>Chocolate Truffle Cake (1 kg)</h1>
<p class="price"> ₹ 850 · Serves 8–10 · Eggless option available</p>
<p>Three layers of soft chocolate sponge with Belgian dark chocolate
ganache.</p>
<details class="fold-mobile" open>
<summary>Delivery areas and timing</summary>
<p>Same-day delivery in Malleshwaram, Rajajinagar, Sadashivanagar and
Yeshwanthpur for orders placed before 4 pm.</p>
</details>
<details class="fold-mobile">
<summary>Reviews (48)</summary>
<p>"Best truffle cake in Malleshwaram!" – Priya, 5 ★ </p>
<!-- more reviews -->
</details>
</main>
👉
Rule: on mobile, you may fold content, but never remove it.

### The WordPress page-builder trap
Page builders like Elementor, Divi and WPBakery have "Hide on mobile" switches.
Designers often build two copies of a section: one for desktop, one for mobile.
What the designer did What's in the HTML Problem
⚠
Hid a section on mobile The section is still in the Visitors on phones can't
HTML, hidden by CSS see it; risky
⚠
Built a desktop version and a Both copies in the HTML Duplicate headings and
mobile version of the same text on every page
section
❌
Hid the mobile menu's links Links may be missing from Lost roads to other
and used an icon-only menu the mobile HTML pages (Stage 1)
✅
Better: one section that adapts (responsive columns, smaller images, collapsing)
instead of two copies or hidden blocks.
👉
Quick check in Elementor: open the Navigator and look for sections with a "hidden on
mobile" or "hidden on desktop" icon. Each one is worth a second look.

### Images on mobile
❌ ✅
Wrong Why Right
Tiny, blurry photo on Lower-quality image Same quality, served at the right
phones indexed size with
srcset
Different alt text on Weaker image Same alt everywhere
mobile, or none understanding
Image URL changes every Google can't index it Stable image URLs
visit reliably
Gallery only loads after a Google doesn't swipe All gallery images in the HTML;
swipe (Stage 3) swipe only moves them
✅
Right: one image, different sizes for different screens
<img src="/images/chocolate-truffle-cake-800.jpg"
srcset="/images/chocolate-truffle-cake-400.jpg 400w,
/images/chocolate-truffle-cake-800.jpg 800w,
/images/chocolate-truffle-cake-1200.jpg 1200w"
sizes="(max-width: 640px) 100vw, 50vw"
alt="Chocolate truffle cake with dark ganache and chocolate curls on
top"
width="800" height="800">
The browser picks the right size for the screen. Google sees the same image and the
same alt on every device.

### Links and navigation on mobile
❌ ✅
Wrong Right
Mobile "hamburger" menu that loads its links Menu links in the HTML; the tap only shows
only when tapped them
Breadcrumbs removed on mobile Breadcrumbs kept (they can be small, one
line)
❌ ✅
Wrong Right
Footer links cut down to "Home" and Same important footer links on all devices
"Contact"
"Related cakes" section removed on mobile Kept, maybe as a horizontal scroll row
❌
Wrong: menu links fetched on tap
menuButton.onclick = () => {
fetch('/api/menu').then(r => r.json()).then(renderMenu); // Google never
taps
};
✅
Right: links already in the HTML, the button only opens the panel
<button aria-expanded="false" aria-controls="main-menu"> ☰ Menu</button>
<nav id="main-menu" class="menu-panel">
<a href="/cakes/">Cakes</a>
<a href="/cakes/eggless-cakes/">Eggless Cakes</a>
<a href="/cakes/birthday-cakes/">Birthday Cakes</a>
<a href="/contact/">Contact</a>
</nav>

### Other mobile issues that affect indexing
✅
Issue Effect Fix
No tag Page treated as not
viewport <meta name="viewport"
mobile-friendly content="width=device-width,
initial-scale=1">
Mobile-only noindex or Mobile pages not Same rules on both
robots.txt block (common indexed, so nothing is
on m-dot sites)
Phones redirected to the Every mobile cake URL Phones go to the same cake page
homepage becomes the homepage
Full-screen pop-up on Page-experience Small banners
phones problems (Stage 3 Part
3)
✅
Issue Effect Fix
Mobile page much slower Slower rendering and Smaller images, less JavaScript
worse experience
Server blocks or limits Pages not crawled Check firewall and bot-protection
Googlebot smartphone settings
⚠
Firewall trap: some security tools (bot protection, "block unknown crawlers") treat
Googlebot smartphone differently. If URL Inspection's live test fails while the page works
fine in your browser, check these settings.

### SweetCrumb: desktop vs mobile audit
A real comparison on the Chocolate Truffle page:
Item Desktop Mobile (before fix) Verdict Fix
✅ ✅ ✅
Title, H1, price —
✅ ❌
Description (3 1 short line Same text, "Read
paragraphs) more" fold
✅ ❌
Delivery areas Removed by Elementor Show as a collapsed
"hide on mobile" section
✅ ❌
Reviews (48) "See reviews" button Reviews in HTML,
loads them folded
✅ ❌
Product structured Inside the hidden Put JSON-LD in
data reviews widget <head> for all
✅ ⚠
Breadcrumbs Hidden Show a one-line
breadcrumb
❌
Footer links 12 links 2 links Same links, smaller
layout
❌
Cake photo 1200px, 300px blurry, no alt srcset , same alt
alt
✅
Layout 2 1 column Allowed to differ
columns
👉 ❌
Every here is content Google doesn't know about, because Google reads the
mobile column.

### How to check
Check How What to look for
Which crawler Search Console → Settings → "Indexing Googlebot
Google uses crawler" smartphone
What Google's URL Inspection → Test live URL → View tested Screenshot is a phone
phone saw page screen; HTML has all
key content
Phone view in Chrome DevTools → Ctrl+Shift+M (device All sections present
your browser toolbar) → choose a phone → reload (folded is fine)
✅,
Mobile HTML vs DevTools device mode on, then Elements → Found = missing =
❌
desktop HTML Ctrl+F a review sentence or delivery area removed on mobile
Structured data Rich Results Test (smartphone is the default) Product / Bakery
on mobile detected
Whole site Screaming Frog: crawl once as Googlebot Big drops on mobile =
Smartphone, once as Googlebot Desktop, missing content
compare word counts and links
Mobile PageSpeed Insights → Mobile tab Good scores; no "tap
experience targets" or font-size
problems
Dynamic serving if
curl -sI Vary: User-Agent
header https://sweetcrumb.in/cakes/chocolate- you serve different
HTML
truffle-cake | grep -i vary
✅
Fetch the page as a phone, from the command line:
curl -s -A "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML,
like Gecko) Chrome/120.0 Mobile Safari/537.36" \
https://sweetcrumb.in/cakes/chocolate-truffle-cake | grep -ic "rajajinagar"
Compare the count with the desktop fetch. If the mobile count is 0 and desktop is higher,
the delivery areas are missing for phones.
⚠
Note: the old Mobile-Friendly Test tool was retired (Stage 3 Part 6). Use URL
Inspection, the Rich Results Test and Lighthouse instead.

### Common mistakes
❌ ✅
 # Mistake What happens Fix
1 Shorter description on Fewer facts indexed Same text, folded
mobile
2 Sections removed with "hide Content not seen Fold instead of hide
on mobile"
3 Content deleted by JS based Google's phone Render for all, collapse with
on screen width screen deletes it too CSS/ <details>
4 Separate thin mobile Thin page indexed Responsive, one template
template
5 Desktop and mobile copies Duplicate headings One adaptive section
of the same section and text
6 Structured data only on Lost rich results Same JSON-LD everywhere
desktop
7 Low-quality or missing Weaker image srcset , same alt
images on mobile indexing
8 Mobile menu links loaded on Lost internal links Links in HTML
tap
9 m-dot site with missing pairs Pages lost Move to responsive
or a different robots.txt
10 Phones redirected to the Wrong page indexed Same URL for all devices
homepage
11 No tag Treated as not Add it
viewport
mobile-friendly
12 Security tool blocking Pages not crawled Allow verified Googlebot
Googlebot smartphone

### Part 4 checklist
Site is responsive (same URL, same HTML, CSS adapts); no m-dot site
viewport meta tag is present on every page
Mobile has the same main text, headings, title, description and robots tags as desktop
Content is folded on mobile, never removed
No JavaScript or server code drops content based on screen size or device
No page-builder sections hidden on mobile, and no duplicate desktop/mobile copies
Structured data, canonical and hreflang are the same on mobile
Images: same photos and alt text, good quality via srcset , stable URLs
Menu, breadcrumbs, footer and related-cake links are all in the mobile HTML
Phones land on the same page as desktop (no homepage redirects)
Dynamic serving (if used) sends , and both templates match
Vary: User-Agent
Search Console Settings shows Googlebot smartphone as the indexing crawler
URL Inspection's phone screenshot shows the full page
A smartphone vs desktop crawl shows no big drop in words or links
👉
One-line takeaway: Google reads the pocket menu, not the wall menu. Fold things on
mobile if you need space, but never leave anything out.

## Part 5: Why pages get left out

### The big idea: the editor's "not listed" pile
The guidebook editor doesn't list everything the inspector brings back. Some reports go
on a "not listed" pile. A few are there because the shop asked ("don't list us"), but many
are there because the editor decided:
"This display is empty."
"This is the same as a listing we already have."
"This says 'coming soon' and nothing else."
"This looks like a fake shop made just to catch customers."
"I haven't had time to visit this one yet."
👉
Simple line to remember: Parts 2 and 3 covered pages left out because you said so
(noindex, canonical). This part covers pages left out because Google decided they
weren't worth it, or hasn't got to them yet.

### The two big groups of "not indexed" reasons
Search Console's Page indexing report lists every reason. They fall into two groups:
Group A: technical reasons (mostly covered already)
Reason in Search Console Meaning Covered in
Excluded by 'noindex' tag You said "don't list" Stage 4 Part
2
Blocked by robots.txt You said "don't visit" Stage 2
Alternate page with proper canonical A copy pointing to the main page Stage 4 Part
tag 3
Duplicate without user-selected Google found copies; you didn't Stage 4 Part
canonical choose 3
Duplicate, Google chose different Google disagreed with you Stage 4 Part
canonical than user 3
Page with redirect The address moves elsewhere Stage 2
Not found (404) The page doesn't exist Stage 2
Server error (5xx) The server failed Stage 2
Blocked due to access forbidden (403) / Login or firewall Stage 2
unauthorized (401)
Soft 404 Looks empty or "not found" but This part
says 200 OK
Group B: Google's choice (this part)
Reason in Search Console Bakery version
Discovered – currently not indexed "I've heard of this shop, but haven't visited yet"
Crawled – currently not indexed "I visited, but didn't think it was worth listing (for
now)"
These two are the most confusing, so let's start there.

### "Discovered – currently not indexed"
Meaning: Google knows the address exists (from a link or sitemap) but hasn't crawled it
yet. It's still in the "visit later" queue.
🍰
The inspector wrote SweetCrumb's new Rasmalai Cake page in his diary, but there are
600 other entries from your site ahead of it, so he keeps postponing.
Common causes
Cause SweetCrumb example Links
back to
Too many low-value URLs eating 5,000 filter combinations like /cakes? Stage 2
the crawl budget
flavour=x&sort=y&page=z
Slow or struggling server Google slows down to avoid overloading Stage 2
it
Weak internal linking The new cake is linked only from page 9 Stage 1
of a listing
Very new site with little authority Google hasn't decided how much to crawl Stage 2
yet
Huge numbers of new pages at 2,000 auto-made pages launched in one Stage 2
once day
Fixes
✅
Fix How
Cut the junk URLs Canonical or robots.txt for filter/sort
combinations; don't link endless combinations
Speed up the server Caching, better hosting (Stage 2)
Link the page from strong pages Homepage "New arrivals", category page,
related cakes
Put it in the sitemap with a correct Stage 1
lastmod
✅
Fix How
Publish gradually Fewer, better pages instead of thousands at
once
👉
Key insight: "Discovered" is usually a crawling problem (Stage 2), not a content
problem. Google hasn't even read the page yet, so rewriting the content won't help.

### "Crawled – currently not indexed"
Meaning: Google visited and read the page, then decided not to list it, for now.
🍰
The inspector visited the "Eggless Cupcakes" page, found one sentence and no
cupcakes, and left it off the guidebook.
Common causes
Cause What Google saw
Thin content Very little useful text or substance
Near-duplicate Very similar to another page, but not flagged
as a duplicate
Empty after rendering JavaScript failed, so the rendered page was
nearly blank (Stage 3)
Low value compared with what's already Nothing new compared with thousands of
indexed similar pages
Page is very new Google may index it later
Site-wide quality signals A site full of weak pages gets fewer pages
indexed overall
Fixes
✅
Fix How
Check the rendered page first URL Inspection → View crawled page: is the
content really there?
✅
Fix How
Add real, specific substance Facts, photos, details, answers people want
(Part 1)
Merge weak, similar pages Three thin pages → one strong page, with
301s
Improve internal links to it Show Google it matters to your site
Remove or noindex pages that will never be Fewer weak pages lifts the whole site
useful
Then Request indexing or Validate fix Ask Google to look again
⚠
Important: "Crawled – currently not indexed" is not an error message. Pages can move
in and out of this state. Only worry about it for pages that should be indexed.

### Thin content: the most common cause
Thin content means a page with little or no unique value. It's not just about word count; a
short page that fully answers a question isn't thin.
✅
Type of thin page SweetCrumb example Fix
Empty category "Eggless Cupcakes": 0 products Hide it until products exist, or
noindex , or remove from
menus
Category with no intro, "Birthday Cakes" with only Add a short, useful intro: how
just a grid product tiles to choose, sizes, delivery
Product with a one-line "Delicious cake. Order now!" Real facts: ingredients,
description weight, serves, storage,
delivery
"Coming soon" page "Blueberry Cheesecake – coming Don't publish until it's ready,
soon" or make it useful (launch
date, pre-order details)
Tag pages , , tag archives, or
/tag/chocolate/ /tag/cake/ noindex
/tag/yummy/ with 1–2 posts stop using so many tags
each
✅
Type of thin page SweetCrumb example Fix
Image attachment /chocolate-truffle- Redirect attachment pages
pages cake/img_4471/ (WordPress) to the image or parent post
Author archives on a /author/admin/ noindex or disable
one-author blog
Copied supplier text Same text as 50 other shops Rewrite in your own words,
with your own details
Only an image, no text A banner with the offer written Write the text in HTML (Part
inside the image 1)
Before and after: a thin category page
❌
Before: thin
<h1>Birthday Cakes</h1>
<div class="grid">
<!-- 12 product tiles, no text -->
</div>
✅
After: useful
<h1>Birthday Cakes in Bengaluru</h1>
<p>Choose from 24 birthday cakes, all available eggless. Order before 4 pm
for same-day delivery across Malleshwaram, Rajajinagar and Yeshwanthpur.
Add a free name message on any cake.</p>
<h2>Which size do I need?</h2>
<ul>
<li>0.5 kg: 4–5 people</li>
<li>1 kg: 8–10 people</li>
<li>2 kg: 16–20 people</li>
</ul>
<div class="grid">
<!-- 12 product tiles, each a real <a href> link -->
</div>
<h2>Popular birthday flavours</h2>
<p>Chocolate Truffle is our best seller for children's parties; Red Velvet
and
Rasmalai are favourites for adult birthdays.
See all <a href="/cakes/eggless-cakes/">eggless cakes</a>.</p>
👉
The test: if a customer landed on this page from Google, would they be glad they
came? If not, it's thin.

### Soft 404s
A soft 404 is a page that looks like an error or an empty page but tells Google "200 OK"
(Stage 2). Google detects it from the content and drops it.
✅
What Google sees Example Fix
"Not found" text with /cakes/blueberry-cake says Return a real 404
200 OK "Sorry, not found"
Empty search results /search?q=xyz with "No noindex all search pages
results" (Part 2)
Empty category "Eggless Cupcakes: 0 products" noindex or 404 until filled
Out-of-stock page with "Out of stock." and no other Keep the full description,
nothing else content add "back soon" + similar
cakes (Stage 2)
Deleted page Old cake 301 → homepage 301 to the closest page, or
redirected to the 404/410
homepage
Page that failed to JavaScript error → blank page Fix rendering
render (Stage 3)
Code: empty categories
❌
Wrong: empty category served as a normal page
<?php if ( ! have_posts() ) : ?>
<p>No cakes found in this category.</p> <!-- 200 OK + empty = soft 404 --
>
<?php endif; ?>
✅
Right (WordPress): noindex empty categories automatically
<?php
add_filter( 'wp_robots', function ( $robots ) {
if ( ( is_product_category() || is_category() ) && ! have_posts() ) {
$robots['noindex'] = true;
}
return $robots;
} );
✅
Right (Next.js): a real 404 for an empty or unknown category
// app/cakes/category/[slug]/page.tsx
import { notFound } from 'next/navigation';
export default async function CategoryPage({ params }) {
const { slug } = await params;
const category = await getCategory(slug);
if (!category || category.cakes.length === 0) notFound(); // real 404
return <CategoryGrid category={category} />;
}

### Doorway pages
Doorway pages are pages made only to catch searches and push people somewhere else,
with no real value of their own. Google treats them as spam.
🍰
The classic SweetCrumb mistake:
/cake-delivery-malleshwaram
/cake-delivery-rajajinagar
/cake-delivery-yeshwanthpur
/cake-delivery-jayanagar ← SweetCrumb doesn't even deliver here
... 60 more
Each page: the same 3 sentences, with the area name swapped, and a button to the main
shop.
✅
Sign of a doorway page Instead
Same text with only the place name One "Delivery areas" page with a real table of
changed areas, times and charges
✅
Sign of a doorway page Instead
Pages for areas you don't serve Only areas you genuinely serve
Pages that just send people to another page Pages that answer the question themselves
Dozens of pages targeting tiny keyword One strong page that covers the topic well
variations
✅
When separate area pages are fine: when each has real, unique content, e.g. a second
outlet in Rajajinagar with its own address, hours, photos, reviews, map and phone number.

### Mass-produced pages
Pages made in bulk (by templates, scripts or AI) just to fill the site, with little value for
readers, can count as scaled content abuse under Google's spam policies.
❌ ✅
Mass-produced Fine
500 AI-written "Best cake for [occasion] in 20 well-researched pages, each genuinely
[area]" pages, all alike helpful
Auto-generated pages for every keyword in Pages planned around what customers
a tool actually ask
Recipe pages copied and lightly reworded Your own recipes, photos and tips
👉
How the content was written doesn't matter to Google; whether it helps people
does. AI-assisted content is fine when it's useful, accurate and checked. Thousands of
thin pages are not.

### Site-wide quality: why junk pages hurt good ones
Google judges how much of a site to crawl and index partly by the site's overall quality.
🍰
If 80% of SweetCrumb's pages are empty tags, attachment pages, thin area pages and
filter combinations, Google may index fewer of the good cake pages too.
Index bloat is when a site has far more indexable pages than useful ones.
SweetCrumb before cleanup Count
Real cake, category, blog and info pages 120
SweetCrumb before cleanup Count
Tag archives 340
Image attachment pages 600
Filter/sort combinations 2,000+
Thin area pages 60
Total indexable 3,100+ (only ~4% useful)
✅
Content pruning plan:
Page type Action
Tag archives
noindex
Attachment pages 301 to the image or parent page
Filter/sort combinations Canonical to the main category; robots.txt for the
worst crawl traps
Thin area pages Merge into one delivery page with 301s
Old, useless blog posts Improve, merge (301), or remove (410)
Real pages Strengthen with better content and links
👉
After pruning: ~150 indexable pages, almost all useful. Google can now spend its
attention on the pages that matter.
⚠
Prune carefully: before removing any page, check Search Console → Performance for
clicks, and check whether other sites link to it. A page with traffic or links should be
improved or 301'd, not deleted.

### Special cases
Situation What to do
New page, not indexed after a few Normal. Check it's linked and in the sitemap;
days Request indexing once; then wait
Situation What to do
Seasonal page (Diwali offers) Keep a permanent /offers/diwali/ page and
update it each year, rather than new URLs every
year
Out of stock for a while Keep the page with full content + "back soon" +
similar cakes (200 OK)
Discontinued for good 301 to the closest cake or category; 410 if nothing
is similar
Page indexed, then dropped Check: did content change? Did rendering break?
Did a noindex or canonical appear? Is it now too
similar to another page?

### The decision path for any page that isn't indexed
Work through these in order:
Step Question If yes If no
✅
1 Should this page be in Go to step 2 Fine. Make sure it's
Google? , canonicalised or
noindex
removed on purpose
2 Is it blocked, , Fix that (Parts 2–3, Go to step 3
noindex
redirected or Stage 2)
canonicalised elsewhere?
3 Does the rendered page Go to step 4 Fix rendering (Stage 3)
show the full content?
4 Is it "Discovered" (never Fix crawling: links, Go to step 5
crawled)? sitemap, junk URLs,
server speed
5 Is the content useful, Go to step 6 Improve it, or merge it
specific and unique?
6 Is it well linked from Request indexing, then Add links, then request
important pages? wait indexing
Extra: The decision path as a picture
Follow the left column down; the first arrow that turns right tells you which fix to make.

### How to check
Check How What to look for
All reasons at a Search Console → Indexing → The "Why pages aren't indexed"
glance Pages table
Only pages you At the top of the Pages report, Reasons for pages in your
care about switch "All known pages" to "All sitemap (the important ones)
submitted pages"
One reason in Click a reason → see example Patterns (all tags? all filters? all
detail URLs area pages?)
Check How What to look for
One page URL Inspection → crawled page Is there real content?
HTML and screenshot
After fixing Click Validate fix on that reason Google rechecks those URLs
over the next days/weeks
Traffic before Performance → Pages tab Clicks per page; don't delete
pruning pages that earn traffic
Thin pages site- Screaming Frog → Content tab → Lists of thin and similar pages
wide low word count; Near duplicates
👉
The most useful filter: "All submitted pages." Unknown junk URLs being excluded is
usually fine and even good. Submitted pages being excluded is the real problem.

### Common mistakes
❌ ✅
 # Mistake Fix
1 Panicking over every excluded URL Focus on submitted pages that should
be indexed
2 Rewriting content for "Discovered" That's a crawling issue: fix links, sitemap,
pages junk URLs
3 Publishing empty categories and Publish only when there's real content
"coming soon" pages
4 Dozens of area pages with swapped One real delivery page, or genuinely
names unique local pages
5 Hundreds of tag and attachment pages noindex tags, redirect attachments
left indexable
6 Mass-producing pages to "cover more Fewer, better pages
keywords"
7 Redirecting all deleted pages to the 301 to the closest page, or 404/410
homepage
8 Deleting pages that still get clicks or Improve or 301 them instead
links
❌ ✅
 # Mistake Fix
9 Requesting indexing again and again Once is enough; fix the cause instead
10 Copying supplier descriptions Your own words and details

### Part 5 checklist
I filter the Pages report by "All submitted pages" and review every reason monthly
"Discovered – currently not indexed" pages: fixed with better links, a clean sitemap,
fewer junk URLs and a faster server
"Crawled – currently not indexed" pages: rendered content checked, then improved
or merged
No empty categories, "coming soon" pages or one-line product descriptions are
indexable
Category pages have a short, useful intro, not just a grid
Tag archives are noindex ; attachment pages redirect
No soft 404s: missing pages return 404, empty search pages are
noindex
Out-of-stock pages keep full content; discontinued pages 301 to the closest match
No doorway pages: area pages exist only with real, unique local content
No mass-produced thin pages
Indexable pages are mostly useful (no index bloat)
Before pruning, I check clicks and backlinks for each page
After fixes, I use Validate fix and track the report over the next weeks
👉
One-line takeaway: Google lists pages that are worth listing. Fewer, fuller pages beat
many thin ones, and cleaning out the junk helps the good pages get noticed.

## Part 6: Coding level (indexing)

### The big idea: the label printer in the bakery
In Parts 1–5 we learned what the guidebook editor (Google) looks for. This part is about
the machine that prints the labels: your code.
🍰
A good bakery doesn't hand-write every cake label. It has one label printer that takes
the cake's details and prints the name, price, "best before" date and barcode, the same
way every time. If the printer is set up right, every label is right. If it has one bug, every
label is wrong.
Websites work the same way. One template prints the title, canonical, robots tag and
structured data for all 60 cake pages. So:
✅
Fix the template once, and every page is fixed
❌
One bug in the template, and every page breaks at once
👉
Golden rule for this part: make indexing decisions in one place, on the server, from
the same data that shows the page. Never by hand, never page by page, and never by
JavaScript afterwards.

### Which code controls which indexing decision
Remember the 4 decisions from the Stage 4 overview:
Google's question Code that answers it Covered
in
1. May I keep it? HTTP status code, , Part 2
meta robots X-Robots-
Tag
2. Which copy is the main 301 redirects, rel="canonical" , internal links, Part 3
one? sitemap
3. Is it worth keeping? Main content, empty-page handling, soft-404 Part 5
prevention
4. What is it about? Title, H1, headings, alt text, structured data, Part 1
lang

### Universal code (works on any platform)
A1. The indexing-ready page <head>
This is the "label" every indexable page should carry.
❌
Wrong: a typical broken template
<html>
<head>
<title>SweetCrumb</title> <!-- same
on every page -->
<meta name="keywords" content="cake, cakes, best cake"> <!--
ignored by Google -->
<meta name="robots" content="index, follow">
<meta name="robots" content="noindex"> <!-- left
over from staging -->
<link rel="canonical" href="https://sweetcrumb.in/"> <!--
homepage on every page -->
</head>
✅
Right: every line printed from the cake's own data
<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Part 1: what is it about? -->
<title>Chocolate Truffle Cake 1 kg – ₹ 850 | SweetCrumb Bakery,
Malleshwaram</title>
<meta name="description" content="Rich Belgian chocolate truffle cake, 1 kg
for ₹ 850. Eggless option and same-day delivery across Malleshwaram,
Bengaluru.">
<!-- Part 2: may I keep it? (default index, large images allowed) -->
<meta name="robots" content="max-image-preview:large">
<!-- Part 3: which copy is the main one? -->
<link rel="canonical" href="https://sweetcrumb.in/cakes/chocolate-truffle-
cake">
<!-- Social preview (Stage 3 Part 4) -->
<meta property="og:title" content="Chocolate Truffle Cake 1 kg – ₹850">
<meta property="og:image" content="https://sweetcrumb.in/images/chocolate-
truffle-cake-og.jpg">
</head>
Line Rule
lang Matches the page language
Unique, built from the cake name, size and price
<title>
description Unique, one line
robots Exactly one source, decided by your rules
Exactly one, full https address, built from the clean
canonical
URL
A2. Status codes: the server's first word
Indexing decisions start before any HTML: with the status code (Stage 2).
Situation Status Effect on indexing
Live cake page 200 Can be indexed
Cake renamed or moved Old address dropped, signals passed
301
to the new one
Cake never existed / typo Dropped
404
address
Cake removed for good, 410 Dropped, slightly faster
nothing similar
Out of stock, coming back 200 with full Stays indexed (Part 5)
content
✅
Right: Node.js + Express
app.get('/cakes/:slug', async (req, res) => {
const slug = req.params.slug.toLowerCase();
const cake = await db.getCake(slug);
if (!cake) {
const newSlug = await db.getRedirect(slug); // renamed cakes
if (newSlug) return res.redirect(301, `/cakes/${newSlug}`);
if (await db.wasRemoved(slug)) { // discontinued,
nothing similar
return res.status(410).render('gone');
}
return res.status(404).render('404'); // real 404, not a
soft 404
}
res.render('cake', {
cake,
canonical: canonicalFor(req.originalUrl), // A3
robots: robotsFor(cake), // A4
});
});
❌
Wrong: "not found" with a 200
if (!cake) return res.render('cake', { message: 'Cake not found' }); //
soft 404
❌
Also wrong: every missing page to the homepage
if (!cake) return res.redirect(301, '/'); // Google treats these as soft
404s
A3. One canonical builder for the whole site
Build the canonical from a clean address, never by copying the current one (Part 3).
❌
Wrong
const canonical = 'https://sweetcrumb.in' + req.originalUrl;
// On ?utm_source=instagram&sort=price, this calls the tracking copy "main"
✅
Right: keep only the parameters that change the content
// lib/canonical.js
const KEEP_PARAMS = ['page']; // only parameters that show DIFFERENT
content
function canonicalFor(path) {
const url = new URL(path, 'https://sweetcrumb.in');
url.protocol = 'https:';
url.host = 'sweetcrumb.in'; // no www
url.pathname = url.pathname.toLowerCase().replace(/\/+$/, '') || '/';
url.hash = '';
for (const key of [...url.searchParams.keys()]) {
if (!KEEP_PARAMS.includes(key)) url.searchParams.delete(key); // utm,
fbclid, sort, weight…
}
if (url.searchParams.get('page') === '1') url.searchParams.delete('page');
return url.toString();
}
module.exports = { canonicalFor };
Visited address canonicalFor() returns
/Cakes/Chocolate-Truffle-Cake/? https://sweetcrumb.in/cakes/chocolate-
utm_source=instagram truffle-cake
/cakes?sort=price&page=2 https://sweetcrumb.in/cakes?page=2
/cakes?page=1 https://sweetcrumb.in/cakes
👉
Why an allowlist ( KEEP_PARAMS ) and not a blocklist? New tracking tags appear all the
time ( fbclid , gclid , srsltid …). A blocklist always misses the next one. An allowlist
keeps only what you know matters.
A4. Indexing rules in one place
Instead of deciding noindex page by page, write one function that decides for every
page type. It's the same idea as keeping business rules in one file in an Apps Script
project.
✅
Right
// lib/robots.js
const LARGE = 'max-image-preview:large';
function robotsFor(page) {
// Private or useless in search (Part 2)
if (['cart', 'checkout', 'account', 'thank-you',
'search'].includes(page.type)) {
return 'noindex';
}
// Thin pages (Part 5): empty categories, products without a real
description
if (page.type === 'category' && page.productCount === 0) return 'noindex';
if (page.type === 'product' && !page.description) return 'noindex';
// Tag archives (Part 5)
if (page.type === 'tag') return 'noindex';
return LARGE; // normal page: indexable, big images allowed
}
module.exports = { robotsFor };
<!-- template: printed once, from the function -->
<meta name="robots" content="<%= robots %>">
⚠
Your rules, your thresholds. "No description = noindex" is a sensible starting rule for
SweetCrumb. Don't use word counts as a quality test. A short page that fully answers a
question is fine.
A5. The XML sitemap: only pages you want indexed
The sitemap is your list of recommended pages (Stage 1). It must agree with everything
else.
❌
Wrong
<url>
<loc>http://www.sweetcrumb.in/Cakes/Chocolate-Truffle-Cake/?ref=home</loc>
<!-- not canonical -->
<lastmod>2026-11-24</lastmod> <!-- today's date on every URL, every
day -->
<changefreq>daily</changefreq> <!-- ignored by Google -->
<priority>1.0</priority> <!-- ignored by Google -->
</url>
<url>
<loc>https://sweetcrumb.in/thank-you</loc> <!-- noindex page in the
sitemap -->
</url>
✅
Right
<url>
<loc>https://sweetcrumb.in/cakes/chocolate-truffle-cake</loc>
<lastmod>2026-11-02T10:15:00+05:30</lastmod> <!-- when the content really
changed -->
</url>
Sitemap rule Why
Only canonical addresses Matches the canonical tag (Part 3)
Only indexable pages (no noindex ) Avoids "Submitted URL marked 'noindex'"
Only 200 pages (no redirects, no 404s) Clean signals
= real content change date Google uses it only if it's consistently accurate
lastmod
Skip changefreq and priority Google ignores them
✅
Right: Express sitemap built from the same rules
app.get('/sitemap.xml', async (req, res) => {
const pages = await db.getPublishedPages(); // cakes, categories, blog,
info pages
const urls = pages
.filter(p => robotsFor(p) !== 'noindex') // same rule as the robots
tag
.map(p => `
<url>
<loc>${canonicalFor(p.path)}</loc>
<lastmod>${p.updatedAt.toISOString()}</lastmod>
</url>`).join('');
res.type('application/xml').send(
`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls}
</urlset>`);
});
👉
The key point: the sitemap uses robotsFor() and canonicalFor() , the same
functions as the page. The page and the sitemap cannot disagree.
A6. Structured data: one connected graph
Instead of several separate JSON-LD blocks, link them with @id so Google sees one
bakery, one product and one breadcrumb trail.
✅
Right
<script type="application/ld+json">
{
"@context": "https://schema.org",
"@graph": [
{
"@type": "Bakery",
"@id": "https://sweetcrumb.in/#bakery",
"name": "SweetCrumb Bakery",
"url": "https://sweetcrumb.in/",
"address": {
"@type": "PostalAddress",
"streetAddress": "8th Cross, Malleshwaram",
"addressLocality": "Bengaluru",
"postalCode": "560003",
"addressCountry": "IN"
}
},
{
"@type": "Product",
"@id": "https://sweetcrumb.in/cakes/chocolate-truffle-cake#product",
"name": "Chocolate Truffle Cake – 1 kg",
"image": "https://sweetcrumb.in/images/chocolate-truffle-cake-1kg.jpg",
"description": "Three layers of chocolate sponge with Belgian dark
chocolate ganache.",
"brand": { "@id": "https://sweetcrumb.in/#bakery" },
"offers": {
"@type": "Offer",
"url": "https://sweetcrumb.in/cakes/chocolate-truffle-cake",
"price": "850",
"priceCurrency": "INR",
"availability": "https://schema.org/InStock",
"seller": { "@id": "https://sweetcrumb.in/#bakery" }
}
},
{
"@type": "BreadcrumbList",
"itemListElement": [
{ "@type": "ListItem", "position": 1, "name": "Home", "item":
"https://sweetcrumb.in/" },
{ "@type": "ListItem", "position": 2, "name": "Cakes", "item":
"https://sweetcrumb.in/cakes" },
{ "@type": "ListItem", "position": 3, "name": "Chocolate Truffle
Cake" }
]
}
]
}
</script>
Rule Why
Built from the same data as the visible Price on the page = price in the data (Stage 3
page Part 4)
One @graph with @id links No duplicate "bakeries" or "products"
In the raw HTML, on mobile and desktop Part 4
Last breadcrumb item has no It's the current page
item
A7. A 30-line indexing self-check script
This fetches the raw HTML (the printed label, no JavaScript) and flags the most common
indexing problems. It's a good seed for the SkyUp SEO Auditor.
✅
check-index.mjs (needs Node.js 18 or newer)
// Usage: node check-index.mjs https://sweetcrumb.in/cakes/chocolate-truffle-
cake
const url = process.argv[2];
const res = await fetch(url, { redirect: 'manual' });
const html = res.status === 200 ? await res.text() : '';
const all = (re) => [...html.matchAll(re)].map(m => m[1].trim());
const r = {
status: res.status,
redirectTo: res.headers.get('location'),
xRobotsTag: res.headers.get('x-robots-tag'),
titles: all(/<title[^>]*>([^<]*)<\/title>/gi),
canonicals: all(/<link[^>]*rel=["']canonical["'][^>]*href=["']([^"']+)/gi),
robotsMeta: all(/<meta[^>]*name=["'](?:robots|googlebot)["'][^>]*content=
["']([^"']+)/gi),
h1Count: (html.match(/<h1[\s>]/gi) || []).length,
jsonLdBlocks: (html.match(/application\/ld\+json/gi) || []).length,
hasViewport: /name=["']viewport["']/i.test(html),
};
const warn = [];
if (r.status !== 200) warn.push(`Status ${r.status}${r.redirectTo ? ' → ' +
r.redirectTo : ''}`);
if (r.titles.length !== 1) warn.push(`${r.titles.length} <title> tags (want
1)`);
if (r.canonicals.length !== 1) warn.push(`${r.canonicals.length} canonicals
(want 1)`);
if (r.canonicals[0] && r.canonicals[0] !== url) warn.push(`Canonical points
elsewhere: ${r.canonicals[0]}`);
if (/noindex/i.test([r.xRobotsTag, ...r.robotsMeta].join(' ')))
warn.push('noindex found');
if (r.h1Count !== 1) warn.push(`${r.h1Count} <h1> tags`);
if (!r.hasViewport) warn.push('No viewport tag');
console.log(JSON.stringify(r, null, 2));
'⚠ warn.join('\n⚠ '✅
console.log(warn.length ? ' + ') : No indexing
problems found in raw HTML');
⚠
Limits: this uses simple patterns, so a canonical written with before won't
href rel
be caught. For the real auditor tool, use a proper HTML parser (for example cheerio ).
"Canonical points elsewhere" is normal on pages that are meant to be copies.

### WordPress fixes
WordPress already prints most tags on the server. The work is settings, one SEO plugin,
and removing the junk pages WordPress creates on its own.
B1. The 6 settings to check first
 # Where Set to Why
1 Settings → Reading → ☐ Unticked Ticked = whole site
Search engine visibility noindex
 # Where Set to Why
2 Settings → General → https://sweetcrumb.in (both One site-wide
WordPress Address / Site the same) address (Part 3)
Address
3 Settings → Permalinks "Post name" Clean, readable
URLs
4 SEO plugin → Tag archives Thin pages (Part 5)
noindex
5 SEO plugin → Media / Redirect to the file or parent Removes
attachment URLs post hundreds of thin
pages
6 SEO plugin → Author Disabled or noindex Duplicate of the
archives (one-author site) blog list
👉
One SEO plugin only (Yoast or Rank Math), never both. Two plugins means two titles,
two canonicals and two sitemaps (Stage 3 Part 4).
B2. Robots rules in code (one place)
✅
functions.php or a small custom plugin
<?php
add_filter( 'wp_robots', function ( $robots ) {
// Private or useless in search
if ( is_search() || is_page( array( 'thank-you', 'order-received' ) ) ) {
$robots['noindex'] = true;
}
// Thin archives
if ( is_tag() || is_author() || is_date() ) {
$robots['noindex'] = true;
}
// Empty categories (WooCommerce and blog)
$is_category = is_category() || ( function_exists( 'is_product_category'
) && is_product_category() );
if ( $is_category && ! have_posts() ) {
$robots['noindex'] = true;
}
$robots['max-image-preview'] = 'large';
return $robots;
} );
⚠
If you use Yoast or Rank Math, they control the robots tag. Use their settings first. If
you need code, use their filters so there's still only one source:
<?php
// Yoast
add_filter( 'wpseo_robots', function ( $robots ) {
return is_tag() ? 'noindex, follow' : $robots;
} );
// Rank Math (receives an array)
add_filter( 'rank_math/frontend/robots', function ( $robots ) {
if ( is_tag() ) { $robots['index'] = 'noindex'; }
return $robots;
} );
B3. Canonical: let the plugin do it, fix only edge cases
The SEO plugin already prints a self-canonical on every page. Only override it for a real
reason:
<?php
// Yoast: product variant pages (?weight=2kg) point to the main product
add_filter( 'wpseo_canonical', function ( $canonical ) {
if ( is_singular( 'product' ) && isset( $_GET['weight'] ) ) {
return get_permalink(); // clean product URL, no parameters
}
return $canonical;
} );
❌
Never hard-code <link rel="canonical"> in header.php while a plugin is active.
B4. Attachment pages
Since WordPress 6.4, new sites have attachment pages switched off. Older sites (most
SkyUp clients) often still have them, one thin page per uploaded image.
✅
Use the SEO plugin setting first. If you need code:
<?php
add_action( 'template_redirect', function () {
if ( is_attachment() ) {
$parent = wp_get_post_parent_id( get_the_ID() );
$target = $parent ? get_permalink( $parent ) : wp_get_attachment_url(
get_the_ID() );
wp_safe_redirect( $target, 301 );
exit;
}
} );
B5. One sitemap only
Situation What to do
Yoast or Rank Math active Use its sitemap ( /sitemap_index.xml ); it
switches off the WordPress core one and leaves
out noindex pages automatically
No SEO plugin WordPress core sitemap at /wp-sitemap.xml ;
remove the users list (below)
Two sitemaps submitted in Search Remove the old one
Console
<?php
// Core sitemap only: remove the author/user list
add_filter( 'wp_sitemaps_add_provider', function ( $provider, $name ) {
return ( 'users' === $name ) ? false : $provider;
}, 10, 2 );
B6. WooCommerce specifics
❌ ✅
Issue Wrong Right
Out-of-stock cakes Deleted, or emptied to "Out of Keep the full page at 200;
stock." WooCommerce → Settings →
Products → Inventory → "Hide out
of stock items from the catalog"
only removes them from lists, the
page stays
❌ ✅
Issue Wrong Right
Discontinued cake Moved to Trash (404 with lost 301 to the closest cake or
links) category (Redirection plugin or
the SEO plugin's redirect
manager)
Sort/filter URLs Indexable ?orderby=price Plugin canonical to the clean
copies category (default in Yoast/Rank
Math)
Product schema WooCommerce + plugin + One source (Stage 3 Part 4)
theme all print it
Category in Settings → Permalinks → Product
/birthday-cakes/chocolate-
product URL truffle-cake base without category (Part 3)

### React fixes (plain client-side React)
A plain React app has built-in limits for indexing, because everything happens in the
browser after the page loads.
Indexing need Possible in plain CSR React?
⚠
Unique titles and descriptions Only after JavaScript runs
❌
Canonical in the raw HTML No (only added later)
❌
Real 404 / 410 status codes No (the host returns 200 for every path)
❌
301 redirects Not from React; only from the host or server
❌
X-Robots-Tag headers Not from React; only from the host
❌
Structured data in raw HTML No
✅
A sitemap Yes, generated at build time
👉
Honest advice: for public pages that must be indexed, the real fix is pre-rendering or
moving to Next.js (Stage 3 Part 5). The patches below reduce damage; they don't remove
the limits.
C1. Per-page tags (React 19)
React 19 lets components render <title> and <meta> directly; React moves them into
the <head> .
function CakePage({ cake }) {
const url = `https://sweetcrumb.in/cakes/${cake.slug}`;
return (
<main>
<title>{`${cake.name} 1 kg – ₹ ${cake.price} | SweetCrumb Bakery`}
</title>
<meta name="description" content={cake.summary} />
<link rel="canonical" href={url} />
<h1>{cake.name} (1 kg)</h1>
<p> ₹ {cake.price}</p>
</main>
);
}
⚠
In a plain CSR app, these are still stickers added after JavaScript runs (Stage 3 Part 4).
On older React versions, react-helmet-async does the same job.
C2. Not-found and empty pages
The host sends 200 for every path, so the app must at least say :
noindex
function NotFound() {
return (
<main>
<title>Page not found | SweetCrumb</title>
<meta name="robots" content="noindex" />
<h1>Sorry, we couldn't find that cake</h1>
<a href="/cakes">See all cakes</a>
</main>
);
}
function CakeRoute({ slug }) {
const { cake, status } = useCake(slug);
if (status === 'loading') return <p>Loading…</p>;
if (status === 'error' || !cake) return <NotFound />; // unknown or
deleted cake
return <CakePage cake={cake} />;
}
C3. Sitemap at build time
✅
scripts/build-sitemap.mjs (runs before deploy, reads the same data the app uses)
import { writeFileSync } from 'node:fs';
import cakes from '../src/data/cakes.json' with { type: 'json' };
const urls = cakes
.filter(c => c.published && c.description) // indexable only
.map(c => ` <url><loc>https://sweetcrumb.in/cakes/${c.slug}</loc>
<lastmod>${c.updatedAt}</lastmod></url>`)
.join('\n');
writeFileSync('public/sitemap.xml',
`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls}
</urlset>`);
// package.json
"scripts": {
"build": "node scripts/build-sitemap.mjs && vite build"
}
C4. Redirects and headers: done at the host
React can't send status codes, so set them in the hosting configuration. For example, on
Netlify:
 # public/_redirects
http://www.sweetcrumb.in/* https://sweetcrumb.in/:splat 301!
/chocolate-truffle /cakes/chocolate-truffle-cake 301
 # public/_headers
/downloads/*.pdf
X-Robots-Tag: noindex
👉
Every host has its own format (Vercel uses vercel.json , Apache uses .htaccess ).
The rule is the same: status codes and headers live on the server, not in React.

### Next.js fixes (App Router)
Next.js can handle every indexing decision on the server. Here's the full set, building on
the Stage 3 Part 5 cake template.
D1. Site-wide defaults
✅
app/layout.tsx
import type { Metadata } from 'next';
export const metadata: Metadata = {
metadataBase: new URL('https://sweetcrumb.in'), // relative
canonicals become full URLs
title: { default: 'SweetCrumb Bakery', template: '%s | SweetCrumb Bakery'
},
robots: process.env.VERCEL_ENV === 'production'
? { index: true, follow: true, 'max-image-preview': 'large' }
: { index: false, follow: false }, // previews and
staging stay out
};
export default function RootLayout({ children }: { children: React.ReactNode
}) {
return (
<html lang="en-IN">
<body>{children}</body>
</html>
);
}
D2. Cake pages: 404, 301 and metadata from one data source
✅
app/cakes/[slug]/page.tsx
import type { Metadata } from 'next';
import { notFound, permanentRedirect } from 'next/navigation';
import { getCake, getRedirect, getAllCakeSlugs } from '@/lib/cakes';
export const revalidate = 3600;
export const dynamicParams = true; // allow cakes added after the build
export async function generateStaticParams() {
return (await getAllCakeSlugs()).map((slug) => ({ slug }));
}
async function loadCake(slug: string) {
const cake = await getCake(slug);
if (cake) return cake;
const newSlug = await getRedirect(slug);
if (newSlug) permanentRedirect(`/cakes/${newSlug}`); // 308, treated like
301
notFound(); // real 404
}
export async function generateMetadata(
{ params }: { params: Promise<{ slug: string }> }
): Promise<Metadata> {
const cake = await loadCake((await params).slug);
return {
title: `${cake.name} 1 kg – ₹ ${cake.price}`,
description: cake.summary,
alternates: { canonical: `/cakes/${cake.slug}` },
robots: cake.description ? undefined : { index: false }, // thin →
noindex
};
}
export default async function CakePage(
{ params }: { params: Promise<{ slug: string }> }
) {
const cake = await loadCake((await params).slug);
const jsonLd = buildCakeGraph(cake); // the @graph from A6, same data
return (
<main>
<script
type="application/ld+json"
dangerouslySetInnerHTML={{ __html:
JSON.stringify(jsonLd).replace(/</g, '\\u003c') }}
/>
<h1>{cake.name} (1 kg)</h1>
<p>₹{cake.price}</p>
{/* full content, as in Stage 3 Part 5 */}
</main>
);
}
Line Indexing job
Renamed cakes pass their signals on (Part 3)
permanentRedirect()
Line Indexing job
notFound() Real 404, no soft 404s (Part 5)
Self-canonical, made absolute by
alternates.canonical metadataBase
(Part 3)
when Thin pages stay out (Part 5)
robots: { index: false }
thin
.replace(/</g, '\\u003c') Stops text inside the data from breaking the
<script> tag
D3. Pages that must stay out
✅
app/search/page.tsx
export const metadata = {
robots: { index: false, follow: true },
};
✅
app/thank-you/page.tsx
export const metadata = {
robots: { index: false, follow: false },
};
D4. Sitemap from the same rules
✅
app/sitemap.ts
import type { MetadataRoute } from 'next';
import { getPublishedCakes, getCategories } from '@/lib/cakes';
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
const cakes = (await getPublishedCakes()).filter((c) => c.description);
// indexable only
const categories = (await getCategories()).filter((c) => c.cakeCount > 0);
// no empty ones
return [
{ url: 'https://sweetcrumb.in/' },
...categories.map((c) => ({
url: `https://sweetcrumb.in/cakes/category/${c.slug}`,
lastModified: c.updatedAt,
})),
...cakes.map((c) => ({
url: `https://sweetcrumb.in/cakes/${c.slug}`,
lastModified: c.updatedAt,
})),
];
}
👉
For very large catalogues (tens of thousands of URLs), Next.js can split the sitemap
with generateSitemaps . SweetCrumb doesn't need it.
D5. Headers for files
✅
next.config.js
module.exports = {
async headers() {
return [
{
source: '/downloads/:file*.pdf',
headers: [{ key: 'X-Robots-Tag', value: 'noindex' }],
},
];
},
};

### What to recommend to SkyUp clients
Client's platform Biggest indexing risk First fix
WordPress (blog / Tag, attachment and author SEO plugin settings:
noindex
service site) pages bloating the index tags, redirect attachments
WooCommerce Empty categories, deleted Robots rules (B2), redirects for
products, sort/filter copies removed products, plugin
canonicals
Plain React Soft 404s, no raw-HTML Short term: C1–C4. Long term:
canonical, no status codes pre-render or Next.js
Next.js pages, missing D1–D4
'use client'
notFound() , preview URLs
indexed
Custom Node/PHP Hand-built tags drift apart One canonicalFor() , one
over time , used by pages
robotsFor()
and sitemap

### Summary: the whole part in one table
Decision Code that gets it right Shared rule
May I keep it? Status codes on the server; one Same function for the page and
robotsFor() the sitemap
Which copy is One with an Same function for the page,
canonicalFor()
main? allowlist; 301s on the server sitemap and links
Is it worth Thin-page rules; real 404s; no empty Decided from the data, not by
keeping? categories hand
What is it Title, H1 and JSON-LD printed from One template for every page of
about? the same data a type

### Part 6 checklist
Any platform
One template per page type prints title, description, robots and canonical from the
page's own data
Missing pages return 404/410, renamed pages 301, and no "not found" page returns
200
Canonicals come from one function that keeps only content-changing parameters
noindex decisions come from one rules function, not page by page
The sitemap uses the same canonical and robots rules, has real lastmod dates, and
no priority / changefreq
Structured data is one @graph , built from the same data as the visible page
The self-check script (or the auditor tool) runs on key pages after every release
WordPress
"Discourage search engines" unticked; both site addresses on https:// without
www
Exactly one SEO plugin
Tag, author and date archives noindex ; attachment pages redirect
Empty categories noindex ; one sitemap only
Removed products redirect; out-of-stock products keep their full pages
React (CSR)
Per-page title, description and canonical set in components
Not-found and missing-data screens add noindex
Sitemap generated at build time from indexable pages only
Redirects and file headers configured at the host
A plan exists to pre-render or move public pages to Next.js
Next.js
metadataBase and production-only indexing set in the root layout
and used in data loading
notFound() permanentRedirect()
generateMetadata sets canonical and thin-page noindex
Search and thank-you pages have robots: { index: false }
sitemap.ts filters out thin and empty pages
File headers set in next.config.js
👉
One-line takeaway: build one label printer, not 60 hand-written labels. When the page,
the sitemap and the status code all come from the same rules and the same data, Google
gets one clear answer every time.

## Part 7: Testing tools (indexing)

### The big idea: checking the guidebook itself
In Stage 3 Part 6, the tools answered "what did Google see?" In Stage 4, the question is
different:
👉
"Did Google keep it, which copy did it keep, and why did it leave the others out?"
🍰
It's the difference between asking the inspector "Did you photograph my cake?" and
opening the published guidebook to check if SweetCrumb is listed, under the right name,
on the right page.
Question Bakery version Best tool
Is this page in Google? Is my Chocolate Truffle URL Inspection
listed?
Which pages are in, and why are Which of my 60 cakes made Page indexing report
the others out? the guidebook?
Is my recommended list being Did the editor read my menu Sitemaps report
used? list?
Did Google understand the Is it listed under "Chocolate Performance report
page? cakes" or "Misc"?
How do I hide something Pull a wrong listing off the Removals tool
urgently? shelf today
Which pages across the whole Audit every label before Screaming Frog / self-
site are indexable? printing check script

### URL Inspection: one page in detail
You met this tool in Stage 3 for rendering. For indexing, read the top half of the report.
How: Search Console → paste the full URL in the top search bar → Enter.
The headline result
Message Meaning Next step
✅
URL is on Google Indexed and can appear in Check the canonical (below)
search
⚠
URL is on Google, but Indexed, but e.g. structured Open the Enhancements
has issues data has errors section
❌
URL is not on Google Not indexed Read the reason under "Page
indexing"
❓
URL is unknown to Never discovered Stage 1: links and sitemap
Google
The indexing fields, one by one
Field What it tells you SweetCrumb: good value
Discovery → Which sitemap
https://sweetcrumb.in/sitemap.xml
Sitemaps listed it
Discovery → A page that links to /cakes
Referring page it
Last crawl When Google last Recent (days, not months)
visited
Crawled as Which crawler Googlebot smartphone (Part 4)
Crawl allowed? robots.txt check Yes
Page fetch Did the visit work? Successful
Indexing noindex check Yes
allowed? (meta and header)
User-declared Your canonical tag
https://sweetcrumb.in/cakes/chocolate-
canonical truffle-cake
Google-selected Google's choice The same as yours (Part 3)
canonical
👉
The three fields that explain most problems: "Indexing allowed?", "User-declared
canonical" and "Google-selected canonical."
Pattern you see Diagnosis
Indexing allowed: No: 'noindex' detected A noindex you may not know about (Part 2).
Check the meta tag and the
X-Robots-Tag
header
Google-selected canonical is a different Google thinks this page is a copy (Part 3)
URL
✅
Google-selected canonical says "Inspected Google agrees this page is the main copy
URL"
Last crawl is months old A crawling problem (Stage 2), not an indexing
one
Indexed version vs live test
View Use it for
Default (indexed version) What Google has stored: "Why is the wrong title
showing?"
Test live URL What Google would see now: "Did my fix work?"
⚠
A common confusion: the live test can say "URL is available to Google" while the main
report says "URL is not on Google." That's normal. The live test only checks whether the
page can be indexed; it doesn't index it.
Request indexing
After a fix, click Request indexing.
✅ ❌
Do Don't
Use it for a few important new or fixed Use it for all 60 cakes (use the sitemap)
pages
Use it once per page Click it again and again (it doesn't speed
anything up)
✅ ❌
Do Don't
Fix the cause first Request indexing on a thin page and hope
There's a daily limit per property, so save it for pages that matter.

### The Page indexing report: the whole site
Where: Search Console → Indexing → Pages
The top chart
Line Meaning
Indexed (green) Pages Google has kept
Not indexed (grey) Pages Google knows about but left out
👉
What a healthy chart looks like for SweetCrumb: indexed pages roughly match the
number of real pages you have (~150 after cleanup). A sudden drop in indexed pages, or a
sudden jump in not-indexed pages, deserves a look the same day.
The most important filter
At the top-left of the report, a dropdown switches between:
Filter Shows When to use
All known pages Every URL Google has ever Big-picture view
(default) found
✅
All submitted pages Only URLs in your sitemaps Your main view: pages you
want indexed
Unsubmitted pages URLs Google found that aren't Find junk URLs and missing
only in your sitemap sitemap entries
A specific sitemap Only that sitemap's URLs Check one section, e.g.
/sitemap-cakes.xml
🍰
SweetCrumb example:
Filter Indexed Not What it tells you
indexed
All known pages 148 2,910 Looks scary…
✅
All submitted pages 146 4 Only 4 wanted pages are out
Unsubmitted pages 2 2,906 The junk (filters, tags, attachments) is
only staying out. Good
Reading the "Why pages aren't indexed" table
Each row shows a reason, a source and a count:
Column Meaning
Reason Why the pages are out (Parts 2–5)
Source Website = something you can fix. Google systems
= Google's own decision (e.g. "Crawled – currently
not indexed")
Validation Status of your last "Validate fix"
Pages How many URLs
Sorting reasons into "fine" and "fix"
Reason Usually Check
✅
Alternate page with proper Fine That the canonicals are
canonical tag intended
✅
Page with redirect Fine That redirects go to the right
pages
✅
Excluded by 'noindex' tag Fine if chosen No important page is in this list
✅
Not found (404) Fine if the pages No live page or important old
are really gone URL is here
✅
Blocked by robots.txt Fine if intended Only junk URLs
Reason Usually Check
❌
Duplicate without user- Fix Add self-canonicals (Part 3)
selected canonical
❌
Duplicate, Google chose Fix Make the signals agree (Part 3)
different canonical than user
❌
Soft 404 Fix Real 404 or real content (Part
5)
❌
Server error (5xx) Fix Server stability (Stage 2)
⚠
Crawled – currently not indexed Fix if submitted Improve or merge (Part 5)
⚠
Discovered – currently not Fix if submitted Links, sitemap, crawl waste
indexed (Part 5)
❌
Indexed, though blocked by Fix Unblock, then noindex (Part
robots.txt 2)
❌
Submitted URL marked Fix Remove from the sitemap, or
'noindex' remove the
noindex
👉
Rule of thumb: any reason under "All submitted pages" needs a decision. Most
reasons under "Unsubmitted pages only" are Google correctly ignoring junk.
Drilling into one reason
1. Click the reason (e.g. Soft 404)
2. Look at the example URLs (up to 1,000 are listed)
3. Look for a pattern: all empty categories? all /search? ? all old cake URLs?
4. Click one URL → Inspect URL to confirm on a single page
5. Fix the pattern in the template or rules (Part 6), not page by page
6. Come back and click Validate fix
Validate fix
After fixing, click Validate fix on that reason. Google rechecks the listed URLs over the
next days or weeks.
Status Meaning
Started Google is rechecking
Looking good So far, the URLs checked are fixed
Passed All checked URLs are fixed
Failed Some URLs still have the problem; click to see
which
⚠
Search Console data is a few days behind. A fix made today won't show in the chart
today. Don't change things again before Google has had a chance to see the first fix.

### The Sitemaps report
Where: Search Console → Indexing → Sitemaps
Submitting
Enter sitemap.xml (or sitemap_index.xml for WordPress SEO plugins) → Submit.
👉
You only need to submit once. Google rechecks it on its own. Also keep the Sitemap:
line in robots.txt (Stage 1).
Reading the status
✅
Status Meaning Fix
Success Read without problems Check discovered count (below)
Has errors Some entries are broken Click to see which lines
Couldn't fetch Google couldn't Open the sitemap URL yourself; check
download it robots.txt, firewall, status code
Sitemap is You submitted a normal Submit the XML file
HTML page
The two numbers that matter
Number Where Good sign
Discovered Sitemaps report Matches the number of real pages
pages you listed
Indexed Click the sitemap → See page Close to "Discovered pages"
indexing
🍰
SweetCrumb: sitemap lists 146 URLs → 146 discovered → 142 indexed. Those 4 missing
pages are the ones to inspect.
Split sitemaps for clearer reports
With a sitemap index file, each section gets its own row in the report, so problems are
easier to spot:
<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>https://sweetcrumb.in/sitemap-cakes.xml</loc></sitemap>
<sitemap><loc>https://sweetcrumb.in/sitemap-categories.xml</loc></sitemap>
<sitemap><loc>https://sweetcrumb.in/sitemap-blog.xml</loc></sitemap>
</sitemapindex>
Sitemap Listed Indexed Reading
✅
Cakes 60 59
⚠
Categories 12 8 4 categories out: probably thin intros (Part 5)
✅
Blog 74 75
👉
Without splitting, "142 of 146" hides which section has the problem.

### The Performance report: proof of understanding
Being indexed is the ticket in. The Performance report shows whether Google filed the
page under the right topics (Part 1).
Where: Search Console → Performance → Search results
Step How
1 Click + Add filter → Page → paste the cake URL
2 Open the Queries tab
3 Read which searches the page appeared for
What you see Meaning
✅
"chocolate truffle cake", "eggless truffle Google understood the page well
cake bengaluru", "1 kg chocolate cake price"
⚠
Only "sweetcrumb" Indexed, but the index card is nearly
empty (Part 1)
❓
0 impressions after several weeks Indexed but not shown: check it's really
indexed, then content and competition
(Stage 5)
👉
Another quick test: the Pages tab lists every page that earned impressions. An
important page missing from that list is either not indexed or not understood.

### The Removals tool: emergencies only
Where: Search Console → Indexing → Removals
Use it when Example
Something must disappear from results Old menu PDF with wrong prices, a staging
today page, private info published by mistake
What it does What it doesn't do
❌
Hides the URL from Google results for It doesn't remove the page from the index
about 6 months permanently
❌
Works quickly (usually within a day) It doesn't fix the cause
✅
The correct two-step:
1. Removals → New request → hide the URL now
2. The permanent fix: noindex , a 404/410, or a login, before the 6 months run out
⚠
Never use Removals to fix duplicates or canonicals. Hiding a copy can hide the wrong
version.

### Whole-site indexability: Screaming Frog
Search Console shows what Google did. A crawler shows what your site tells Google, on
every page, before Google decides.
Setup (adds to the Stage 3 setup):
User-agent: Googlebot (Smartphone)
Connect the Search Console API (Configuration → API Access) to pull indexing data
next to each URL
Where to look:
Tab / filter Finds
Internal → Indexability column "Indexable" or "Non-Indexable" plus the
reason, for every URL
Directives → Noindex Every noindex page; check none are
important
Canonicals → Canonicalised / Missing / Part 3 problems
Multiple / Non-Indexable Canonical
Response Codes → 3xx, 4xx Redirects and broken pages linked from
your own site
Sitemaps → Non-indexable URLs in sitemap Mixed signals (Part 2)
Sitemaps → Orphan URLs Pages in the sitemap with no internal links
(Stage 1)
Content → Low content pages / Near Thin and similar pages (Part 5)
duplicates
Page Titles / H1 → Duplicate / Missing Part 1 problems
👉
The most useful report: Sitemaps → Non-indexable URLs in sitemap. It should be
empty. Anything there is a page you're asking Google to index while telling it not to.

### The self-check script and the URL Inspection API
The check-index.mjs script from Part 6 checks the raw HTML of any page in seconds.
For checking many URLs against Google's real index, there's the URL Inspection API.
Tool Checks Good for
check-index.mjs Status, robots, canonical, title, Before and after a release; any
(Part 6) H1 in your HTML site
URL Inspection Google's actual indexing status, Checking a list of key URLs
API canonical choice and last crawl automatically, e.g. in the SkyUp
SEO Auditor
The API returns the same information as the URL Inspection tool, for properties you own
in Search Console. It has a daily quota per property (around 2,000 checks a day), so use it
for your important URLs, not every filter combination.
⚠
Not the same thing: Google's Indexing API. Google allows that API only for job
postings and live-stream event pages. Using it to push normal pages (cakes, blog posts)
breaks its rules and doesn't help. For normal pages: sitemap + internal links + occasional
Request indexing.

### Quick checks without Search Console
For client sites you don't have access to yet:
Check How Reliability
⚠
Is the page indexed? Search Hint only; a
missing result isn't
site:sweetcrumb.in/cakes/chocolate-
truffle-cake proof
⚠
Roughly how many Search Very rough
site:sweetcrumb.in
pages are indexed? estimate
⚠
Is a sentence Search the sentence in quotes Hint only
indexed?
⚠
Are copies indexed? site:sweetcrumb.in inurl:utm_ or Shows if junk
URLs got in
inurl:sort=
Check How Reliability
✅
What does the page check-index.mjs , View Source, curl -sI Reliable for your
tell Google? side of the story
✅
Second opinion from Bing Webmaster Tools (free; can import Useful cross-
another search from Search Console) check
engine
👉
Sales tip for SkyUp: before a pitch, site:prospect.in inurl:tag or
often shows hundreds of junk pages indexed.
site:prospect.in inurl:attachment
That's a visible, easy-to-explain problem (Part 5).

### Which tool for which symptom
Symptom First tool Then
"My new cake isn't on URL Inspection Unknown → Stage 1.
Google" Discovered → Part 5. Crawled
not indexed → improve
content
"Google shows the URL Inspection → canonicals Make signals agree (Part 3)
wrong URL"
"Indexed pages dropped Page indexing report → Check for a new noindex ,
suddenly" compare reasons by date robots block or canonical
change after a release
"Lots of pages Pages report → All submitted Fix only reasons affecting
excluded" pages submitted pages
"Sitemap says Couldn't Open the sitemap URL; curl - Fix status code, robots.txt or
fetch" firewall
sI
"Old PDF with wrong Removals tool Then X-Robots-Tag:
prices is showing" or 410
noindex
"Page is indexed but Performance → filter by page → Part 1 content; Stage 5 ranking
gets no traffic" Queries
✅/⚠/❌
"Is this client's site searches + Turn findings into a
site: check-
healthy?" (no access) index.mjs + Screaming Frog table

### The 15-minute indexing audit (for a SkyUp client)
Step Minutes Do this Note down
1 2 Pages report → All submitted pages Indexed vs not indexed count; top
3 reasons
2 2 Pages report → Unsubmitted pages Any junk that is indexed?
only
3 2 Sitemaps report Status; discovered vs indexed per
sitemap
4 3 URL Inspection on home, top Indexed? Canonicals match? Last
category, top product crawl recent?
5 2 check-index.mjs on the same 3 One title, one canonical, no stray
pages noindex
6 2 Performance → filter top product → Does Google understand the
Queries topic?
7 2 searches for , Junk in the index?
site: tag
attachment , utm_ , ?s=
👉
Turn the notes into the "Indexing Health" section of the SkyUp audit, next to the
"Technical Rendering Check" from Stage 3.

### Summary: the whole part in one table
Question Best tool
Is this page indexed, and which copy did URL Inspection
Google choose?
Which wanted pages are out, and why? Page indexing report → All submitted pages
Is junk getting into the index? Pages report → Unsubmitted pages only;
site: searches
Is my sitemap being read and used? Sitemaps report → See page indexing
Did Google understand the topic? Performance report → Queries for that page
Did my fix work across many pages? Validate fix
Question Best tool
Must something disappear today? Removals tool, then a permanent fix
Does my site send consistent signals? Screaming Frog indexability +
check-
index.mjs

### Part 7 checklist
I read URL Inspection's Indexing allowed? and both canonicals on key pages
I use Test live URL to confirm fixes, and Request indexing only for a few important
pages
I review the Pages report with All submitted pages first
I check Unsubmitted pages only for indexed junk
I fix reasons by pattern (template/rules), not page by page
I use Validate fix after each fix and wait for the result before changing more
My sitemap shows Success, and discovered ≈ indexed for each section
Large sites use a sitemap index split by section
I use the Performance report to confirm Google understands key pages
I use Removals only for emergencies, always with a permanent fix
Screaming Frog's Non-indexable URLs in sitemap list is empty
I run check-index.mjs on key pages after every release
I never use the Indexing API for normal pages
I treat site: results as hints, not proof
👉
One-line takeaway: URL Inspection answers "is this page in?", the Pages report
answers "which pages are out and why?", and the Performance report answers "did
Google understand them?" Start every review with All submitted pages: that's where the
problems that matter live.

## Part 8: Extras (glossary, common mistakes, monthly routine)

### The big idea: the guidebook editor's notebook
Every good editor keeps a notebook: the words the team must use the same way, the
listing mistakes that embarrassed the guidebook before, and a routine for checking that
every shop is still listed correctly. This part is that notebook for indexing.

### A. Glossary
Grouped so related words sit together.
Core indexing words
Term Simple meaning Bakery analogy
Index Google's catalogue of the pages it The published guidebook
has chosen to keep
Indexing Google deciding whether to keep The editor deciding whether a shop
a page, and filing it goes in, and under what
Indexed The page is stored and can Your shop is in the guidebook
appear in search
Inverted index A list of words and things, each The index at the back of a
pointing to the pages about them cookbook
Entity A real "thing" Google Knowing "SweetCrumb" is a bakery
understands: a business, place, and "Malleshwaram" is a
product or person neighbourhood
Main content The part of the page unique to it The description card next to the
cake
Boilerplate Header, menu, footer and sidebar The shop's signboard and opening-
repeated on every page hours card
Mobile-first Google uses the mobile version of The editor reads the pocket menu,
indexing the page not the wall menu
Content parity Mobile and desktop say the same Pocket menu and wall menu list the
thing same cakes
Index bloat Far more indexable pages than A guidebook padded with empty
useful ones shop listings
Control words (Part 2)
Term Simple meaning Bakery analogy
Meta robots A tag in the page's <head> A label printed on the cake box
giving indexing instructions
Term Simple meaning Bakery analogy
X-Robots-Tag The same instructions, sent in A note on the delivery slip, for
the HTTP header things with no box
noindex "Don't list this page" "Not for display"
nofollow "Don't use the links on this "Don't follow the arrows on this
page" card"
nosnippet / max- Control the text shown under "Don't quote our menu" / "Quote
snippet your result only 100 letters"
max-image- Allow big image previews "Show our cake photo large"
preview:large
unavailable_after Drop the page after a date "List us only until 30 November"
data-nosnippet Keep one part of the page out Covering one line of the menu
of the snippet with your thumb
Removals tool Hides a URL from results for Pulling a wrong listing off the
about 6 months shelf today
rel="sponsored" / Marks paid links / user-written "Paid advertisement" /
"ugc" links "Customer's note" stickers
Duplicate words (Part 3)
Term Simple meaning Bakery analogy
Duplicate Same content at more than one Photocopies of one menu card
address
Near-duplicate Very similar pages with tiny Menu cards that differ only in
differences the area name
Duplicate cluster Google's group of copies of the A folder of photocopies
same page
Canonical The one address Google treats as The original menu card
the main copy
Self-referencing A page's canonical points to itself The original stamped "I am the
canonical original"
Term Simple meaning Bakery analogy
User-declared The canonical you chose Your stamp
canonical
Google-selected The canonical Google chose The editor's decision
canonical
Consolidation Google adds up signals from all All compliments go to the
copies onto the main one main shop
Parameter The ?something= part of a URL A sticky note on the address
Faceted navigation Filters and sorting that create A menu you can sort a
many URL combinations thousand ways
"Left out" words (Part 5)
Term Simple meaning Bakery analogy
Thin content A page with little or no unique An empty display case with a
value price tag
Soft 404 Looks empty or "not found" A box labelled "Chocolate
but says 200 OK Truffle" with nothing inside
Doorway page A page made only to catch A fake shopfront that only
searches and push people points to the real shop
elsewhere
Scaled content abuse Mass-produced pages with Printing 500 near-identical
little value, made to fill the site flyers to cover the city
Discovered – currently Google knows the URL but "Heard of you, haven't visited
not indexed hasn't crawled it yet"
Crawled – currently Google visited but chose not "Visited, not worth listing yet"
not indexed to list it, for now
Content pruning Improving, merging or Clearing stale cakes from the
removing weak pages display
Tool words (Parts 6–7)
Term Simple meaning
URL Inspection Search Console's report on one URL: indexed or
not, and why
Page indexing report Search Console's list of indexed and not-indexed
pages, with reasons
All submitted pages The Pages report filter showing only URLs in your
sitemaps
Validate fix Asks Google to recheck pages after you fix a
reason
Sitemap index A file that lists several sitemaps, one per section
lastmod The date a page's content really changed, in the
sitemap
URL Inspection API Checks many URLs' Google index status
automatically
Indexing API Google's push API, allowed only for job postings
and live-stream events
@graph / @id A way to link several structured-data items into
one connected description

### B. The 25 most common indexing mistakes
Grouped by how much damage they do.
🔴
Critical: can remove pages or the whole site from Google
❌ ✅
 # Mistake Fix Spot it with
1 noindex left on the live site Remove it; release- View Source; Pages →
after launch (staging, day checklist Excluded by 'noindex'
WordPress "Discourage" box)
2 Stray from a second One owner for the ; tag
noindex check-index.mjs
plugin, theme or GTM robots tag count
❌ ✅
 # Mistake Fix Spot it with
3 X-Robots-Tag: noindex Remove from the curl -sI ; URL Inspection
header nobody knew about server or CDN config
4 Every page canonicals to the Per-page self- URL Inspection canonicals
homepage canonical
5 http/https or www/non-www Site-wide one-hop 301 curl -sIL
both live with no redirect
6 Content removed on mobile Fold, don't remove Phone view; smartphone
vs desktop crawl
7 Using robots.txt to "remove" Allow crawling, add Pages → Indexed, though
pages noindex blocked by robots.txt
🟠
Serious: wanted pages left out, or the wrong copy chosen
❌ ✅
 # Mistake Fix Spot it with
8 Canonical copies the Canonical from an allowlist View Source on a
current URL with or (Part 6) tracking URL
?utm_
?sort=
9 Internal links, sitemap and Make every signal agree Google chose different
canonical point to different canonical than user
versions
10 Same cake at several One URL per product Screaming Frog near
category-based URLs duplicates
11 Paginated or language Self-canonical (+ hreflang) View Source
pages canonical to page 1 /
English
12 Soft 404s: "not found" or Real 404/410; noindex Pages → Soft 404
empty pages returning 200 empty pages
13 Deleted pages all 301'd to 301 to the closest page, or Pages → Soft 404
the homepage 404/410
14 Thin product pages with Real facts and details Pages → Crawled –
one-line descriptions currently not indexed
❌ ✅
 # Mistake Fix Spot it with
15 Swap-the-area-name One real delivery page, or site: + Screaming
delivery pages genuinely unique local Frog near duplicates
pages
16 Thousands of filter/sort Canonical, fewer links, Pages → Discovered –
URLs eating crawl budget robots.txt for crawl traps currently not indexed
🟡
Moderate: weaker understanding, wasted effort, messy reports
❌ ✅
 # Mistake Fix Spot it with
17 Same or vague title on Unique titles from the Screaming Frog
every page page data duplicate titles
18 Important text only inside Write it in HTML Try to select the text
images or PDFs
19 "Click here" link text Descriptive link text Read your links aloud
20 Tag, author, date and noindex or redirect site: + inurl:tag /
attachment pages
attachment
indexable
21 pages listed in the Sitemap = indexable, Pages → Submitted URL
noindex
sitemap canonical, 200 pages only marked 'noindex'
22 Fake lastmod (today's date Real content-change Look at the sitemap
on everything) dates
23 Structured data price Build both from the same Rich Results Test
differs from the page data
24 Requesting indexing again Fix the cause; request —
and again once
25 Panicking over "All known Start with All submitted Pages report filter
pages" exclusions pages
👉
Pattern behind all 25: Google got mixed or missing signals about whether to keep a
page, which copy to keep, or what it's about. Clear, consistent signals from one set of
rules fix nearly all of them.

### C. The indexing-health routine
The guidebook editor checks the listings regularly. Do the same for each SkyUp client site.
This builds on the Stage 3 rendering routine; run them together.
🔁
Weekly (5 minutes per site)
Check Tool Looking for
Indexed vs not-indexed Pages report → All submitted Sudden drop in indexed pages
chart pages
New messages Search Console inbox / email New indexing issues
One new or updated URL Inspection "URL is on Google," canonicals
page match
📅
Monthly (20–30 minutes per site)
 # Task Tool Pass condition
1 Review every reason Pages report Each reason explained or
under All submitted being fixed
pages
2 Check for junk getting in Pages report → No tag, filter, search or
Unsubmitted pages only attachment URLs
(Indexed tab) indexed
3 Sitemap health Sitemaps report → See Success; discovered ≈
page indexing indexed in each section
4 Canonical agreement on 3 URL Inspection User-declared = Google-
key pages selected
5 Raw HTML labels on 3 key check-index.mjs One title, one canonical,
pages no stray
noindex
6 Understanding check Performance → top pages Pages appear for the
→ Queries expected topics
7 Thin and duplicate pages Screaming Frog → Low No new thin or swapped-
content, Near duplicates name pages
 # Task Tool Pass condition
8 Mixed signals Screaming Frog → Non- Empty
indexable URLs in sitemap
9 Follow up open validations Pages report → Validation Passed, or failures
column investigated
🔍
Quarterly (1–2 hours per site)
Task Tool
Full content-pruning review: improve, Performance (clicks) + Screaming Frog +
merge, noindex or remove weak pages backlink check
Mobile vs desktop parity crawl Screaming Frog, smartphone vs desktop
Review all URL parameters in use, and the Screaming Frog +
canonicalFor()
canonical allowlist
Check structured data across page types Rich Results Test + Enhancements reports
✅/⚠/❌
Update the client's Indexing Your report template
Health scorecard
🚀
After every release, redesign, migration or plugin change
Most indexing disasters happen on one day, not slowly.
✅
Release-day check Why
No in raw HTML or headers on live pages Staging leftovers
noindex
Canonicals point to the live domain and clean URLs Copied config, new templates
One title, one canonical, one robots tag per page New plugins or components
Old URLs 301 to the right new URLs (test a sample) Redesigns change URLs
Missing URLs return 404, not 200 or the homepage New routing setup
Mobile still shows the full content New theme or layout
Sitemap lists only new, canonical, indexable URLs Old sitemap left behind
✅
Release-day check Why
Resubmit the sitemap Faster rediscovery
URL Inspection on 3 key pages, then Request Google's real view
indexing
Watch the Pages report daily for 2 weeks Catch drops early
👉
SkyUp process tip: combine this table with the Stage 3 release-day table into one
launch sign-off sheet. One person ticks it, one person checks it, before the site goes live.

### D. Stage 4 on one page
Part Core lesson One-line rule
Overview Indexing is Google deciding Crawled ≠ indexed; indexing is
whether to keep a page the entry ticket
1. How Google reads Google fills an index card from Make every part say the same
a page title, H1, content, images, links clear thing
and data
2. Indexing controls noindex , X-Robots-Tag, snippet Right sign for the job, and
controls Google must be able to read it
3. Duplicates and Google groups copies and keeps Make every signal vote for the
canonicals one same address
4. Mobile-first Google reads the mobile version Fold on mobile; never leave
indexing anything out
5. Why pages get Thin, soft 404, doorway, not yet Fewer, fuller pages beat many
left out crawled thin ones
6. Coding level Templates and shared rules One label printer, not hand-
written labels
7. Testing tools URL Inspection, Pages report, Start with All submitted pages
Sitemaps, Performance
8. Extras Glossary, mistakes, routine Check monthly, and always on
release day
How Stages 1–4 connect
Stage Question If it fails
1. Discovery Does Google know the page "URL is unknown to Google"
exists?
2. Crawling Can Google fetch it? "Discovered – currently not indexed",
5xx, blocked
3. Rendering Can Google build it? Empty rendered page → soft 404 or thin
4. Indexing Will Google keep it, and which Excluded, duplicate, or wrong canonical
copy?
5. Ranking Where does it appear for each Indexed, but no impressions or clicks
(next) search?

### Part 8 checklist (Stage 4 completion)
I can explain every glossary term in one sentence with an analogy
I can name the 7 critical indexing mistakes and how to spot each in under a minute
I can sort a client's problems into critical, serious and moderate to prioritise fixes
I have a weekly 5-minute check set up for each client site
I have a monthly 9-step routine and a quarterly pruning review planned
The release-day indexing checks are part of SkyUp's launch sign-off
I can trace any "not indexed" page back to the stage where it failed (1–4)
✅ ⚠ ❌
I can run the 15-minute indexing audit (Part 7) and turn it into a / / scorecard
👉
One-line takeaway for all of Stage 4: Google keeps pages that are allowed, unique,
useful and clear. Send one consistent signal for each page, keep the junk out, and the
guidebook lists you correctly.
