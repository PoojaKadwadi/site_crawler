"""AI search (GEO) and local SEO signals, built from the connected seo-geo and seo-local skills.

GEO: Google says optimising for AI search "is still SEO". The page metrics below (question headings, lists/tables, short
paragraphs, an early direct answer, publish/update dates) are a readability heuristic for quotable passages, not a model of
citation rates, and are reported as such. Many AI crawlers do not run JavaScript, so content that needs JS is a real risk.

Local: business type (storefront / service-area / hybrid), LocalBusiness schema completeness, click-to-call, phone
consistency, the service city in the homepage title, and the "swap test" for doorway-style location pages (pages that
read the same once the place name is swapped)."""
import json
import re
from urllib.parse import urlparse

LOCAL_TYPES = {
    "LocalBusiness", "AutomotiveBusiness", "AutoRental", "AutoRepair", "TravelAgency", "TaxiService", "Store", "ProfessionalService",
    "HomeAndConstructionBusiness", "MedicalBusiness", "MedicalClinic", "Dentist", "LegalService", "FinancialService", "FoodEstablishment",
    "Restaurant", "Bakery", "CafeOrCoffeeShop", "LodgingBusiness", "Hotel", "HealthAndBeautyBusiness", "EntertainmentBusiness",
    "EmergencyService", "RealEstateAgent", "SportsActivityLocation", "ChildCare", "DryCleaningOrLaundry", "EmploymentAgency",
    "GovernmentOffice", "InternetCafe", "Library", "RecyclingCenter", "SelfStorage", "ShoppingCenter", "TouristInformationCenter",
    "MovingCompany", "Plumber", "Electrician", "HVACBusiness", "Locksmith", "RoofingContractor", "GeneralContractor", "HousePainter",
}
ORG_TYPES = {"Organization", "Corporation", "OnlineBusiness", "NGO"} | LOCAL_TYPES
WORD = re.compile(r"[a-z0-9\u0900-\u0dff]+")


def _types(obj):
    t = obj.get("@type")
    return set(t if isinstance(t, list) else [t]) if t else set()


def schema_objects(page):
    """Top-level structured data objects from JSON-LD, Microdata and RDFa (with @graph flattened)."""
    d = page.get("data") or page
    out = []
    for raw in (d.get("jsonld_raw") or []) + (d.get("microdata_json") or []) + (d.get("rdfa_json") or []):
        try:
            obj = json.loads(raw)
        except (TypeError, ValueError):
            continue
        stack = obj if isinstance(obj, list) else [obj]
        for o in stack:
            if isinstance(o, dict):
                if isinstance(o.get("@graph"), list):
                    out += [g for g in o["@graph"] if isinstance(g, dict)]
                else:
                    out.append(o)
    return out


def _decimals(v):
    s = str(v or "")
    return len(s.split(".")[1]) if "." in s else 0


def _phone_digits(v):
    d = re.sub(r"\D", "", str(v or ""))
    return d[-10:] if len(d) >= 10 else None


def _names(v):
    vals = v if isinstance(v, list) else [v]
    out = []
    for x in vals:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict) and x.get("name"):
            out.append(x["name"])
    return [n.strip() for n in out if n and n.strip()]


def local_profile(pages, start_url):
    """Is this a local business, what kind, and what its structured data says."""
    html = [p for p in pages if p.get("kind", "page") == "page" and p.get("status") and 200 <= p["status"] < 300]
    home = next((p for p in html if p["url"].rstrip("/") == start_url.rstrip("/")), html[0] if html else None)
    lb, orgs = [], []
    for p in html:
        for o in schema_objects(p):
            t = _types(o)
            if t & LOCAL_TYPES:
                lb.append((p["url"], o))
            if t & ORG_TYPES:
                orgs.append((p["url"], o))
    sig = [((p.get("data") or p).get("local_signals") or {}) for p in html]
    pages_with_phone = sum(1 for s in sig if s.get("phones"))
    visible_phones = sorted({ph for s in sig for ph in s.get("phones", [])})
    maps = any(s.get("maps_link") for s in sig)
    home_sig = ((home.get("data") or home).get("local_signals") or {}) if home else {}
    street = any(isinstance(o.get("address"), dict) and o["address"].get("streetAddress") for _, o in lb)
    area = any(o.get("areaServed") for _, o in lb) or home_sig.get("service_area_text")
    is_local = bool(lb) or maps or (html and pages_with_phone / len(html) >= 0.3 and (home_sig.get("service_area_text") or home_sig.get("hours_text")))
    btype = None
    if is_local:
        btype = "hybrid" if (street or maps) and area else "storefront" if (street or maps) else "service-area" if area else "unclear"
    cities = []
    for _, o in lb:
        if isinstance(o.get("address"), dict) and o["address"].get("addressLocality"):
            cities.append(o["address"]["addressLocality"])
        cities += _names(o.get("areaServed"))
    schema_phones = sorted({d for _, o in orgs for d in [_phone_digits(o.get("telephone"))] if d})
    return {"is_local": bool(is_local), "business_type": btype, "local_schema": [{"url": u, "types": sorted(_types(o))} for u, o in lb][:10],
            "best_local_schema": (lb[0][1] if lb else None), "cities": list(dict.fromkeys(c for c in cities if c))[:10],
            "visible_phones": visible_phones[:10], "schema_phones": schema_phones, "pages_with_phone": pages_with_phone, "html_pages": len(html),
            "tel_links": sum(s.get("tel_links", 0) for s in sig), "maps_link": maps, "hours_text": any(s.get("hours_text") for s in sig),
            "same_as": sorted({x for _, o in orgs for x in (o.get("sameAs") if isinstance(o.get("sameAs"), list) else [o.get("sameAs")]) if x})[:15],
            "home": home["url"] if home else None, "home_title": (home.get("title") if home else "") or ""}


def local_schema_gaps(o):
    """Missing recommended LocalBusiness properties (seo-local skill)."""
    if not o:
        return []
    miss = []
    if not o.get("name"):
        miss.append("name")
    if not o.get("telephone"):
        miss.append("telephone")
    if not (isinstance(o.get("address"), dict) and (o["address"].get("addressLocality") or o["address"].get("streetAddress"))) and not o.get("areaServed"):
        miss.append("address or areaServed")
    if not (o.get("openingHours") or o.get("openingHoursSpecification")):
        miss.append("openingHours")
    if not o.get("url"):
        miss.append("url")
    if not o.get("image"):
        miss.append("image")
    geo = o.get("geo") if isinstance(o.get("geo"), dict) else None
    if geo and (_decimals(geo.get("latitude")) < 5 or _decimals(geo.get("longitude")) < 5):
        miss.append("geo with 5+ decimal places")
    if isinstance(o.get("priceRange"), str) and len(o["priceRange"]) > 100:
        miss.append("priceRange under 100 characters")
    return miss


def page_geo(page):
    """Heuristic signals for quotable passages (not a citation prediction)."""
    d = page.get("data") or page
    st = d.get("structure") or {}
    heads = d.get("headings") or []
    paras = st.get("paragraph_words") or []
    q = sum(1 for h in heads if h["level"] in (2, 3) and h["text"].strip().endswith("?"))
    meta = d.get("meta") or {}
    objs = schema_objects(page)
    dated = bool(meta.get("article:published_time") or meta.get("article:modified_time") or st.get("time_values")
                 or any(o.get("datePublished") or o.get("dateModified") for o in objs))
    first = paras[0] if paras else None
    long_paras = sum(1 for w in paras if w > 120)
    checks = {
        "question_headings": q > 0,
        "lists_or_tables": (st.get("lists", 0) + st.get("tables", 0)) > 0,
        "early_direct_answer": first is not None and 15 <= first <= 80,
        "short_paragraphs": bool(paras) and long_paras <= len(paras) // 5,  # up to 20% long paragraphs; a single wall of text fails
        "dated": dated,
    }
    return {"question_headings": q, "lists": st.get("lists", 0), "tables": st.get("tables", 0), "paragraphs": len(paras),
            "first_paragraph_words": first, "long_paragraphs": long_paras, "dated": dated, "checks": checks,
            "readiness": round(100 * sum(checks.values()) / len(checks))}


def _template_key(title, other):
    a, b = WORD.findall((title or "").lower()), set(WORD.findall((other or "").lower()))
    return [w for w in a if w in b]


def swappable_groups(pages, threshold=0.8):
    """Pages whose titles follow one template and whose text is near-identical once the differing (place) words are removed."""
    cand = [p for p in pages if p.get("title") and (p.get("text") or "") and len((p.get("text") or "").split()) >= 80][:400]
    toks = {p["url"]: WORD.findall((p.get("text") or "").lower())[:2500] for p in cand}
    groups, seen = [], set()
    for i, a in enumerate(cand):
        for b in cand[i + 1:]:
            ta, tb = WORD.findall(a["title"].lower()), WORD.findall(b["title"].lower())
            shared = _template_key(a["title"], b["title"])
            diff_a, diff_b = [w for w in ta if w not in shared], [w for w in tb if w not in shared]
            if len(shared) < 2 or not diff_a or not diff_b or len(diff_a) > 3 or len(diff_b) > 3:
                continue
            drop = set(diff_a) | set(diff_b)
            wa = [w for w in toks[a["url"]] if w not in drop]
            wb = [w for w in toks[b["url"]] if w not in drop]
            sa = {" ".join(wa[k:k + 3]) for k in range(len(wa) - 2)}
            sb = {" ".join(wb[k:k + 3]) for k in range(len(wb) - 2)}
            if not sa or not sb:
                continue
            sim = len(sa & sb) / len(sa | sb)
            if sim >= threshold:
                key = tuple(sorted((a["url"], b["url"])))
                if key not in seen:
                    seen.add(key)
                    groups.append({"pages": list(key), "similarity": round(sim, 2), "swapped_words": sorted(drop)[:6]})
    return groups
