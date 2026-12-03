"""JSON-LD structured data validation against Schema.org-style property rules.

Rules follow Schema.org definitions and Google's documented required/recommended properties for
rich results. This is a compatible checker, not Google's Rich Results Test.
"""
import json
import re
from urllib.parse import urlparse

ARTICLE = {"required": ["headline"], "recommended": ["author", "datePublished", "dateModified", "image", "publisher"]}
LOCAL = {"required": ["name", "address"],
         "recommended": ["telephone", "openingHoursSpecification", "geo", "url", "image", "priceRange"]}

RULES = {
    "Organization": {"required": ["name"], "recommended": ["url", "logo", "sameAs", "contactPoint"]},
    "LocalBusiness": LOCAL,
    "Article": ARTICLE, "BlogPosting": ARTICLE, "NewsArticle": ARTICLE, "TechArticle": ARTICLE,
    "BreadcrumbList": {"required": ["itemListElement"], "recommended": []},
    "ListItem": {"required": ["position"], "recommended": ["name", "item"]},
    "Product": {"required": ["name"], "recommended": ["image", "description", "offers", "brand", "sku",
                                                      "aggregateRating", "review"]},
    "Offer": {"required": ["price", "priceCurrency"], "recommended": ["availability", "url", "priceValidUntil"]},
    "AggregateRating": {"required": ["ratingValue"], "recommended": ["reviewCount", "ratingCount", "bestRating"]},
    "Event": {"required": ["name", "startDate", "location"],
              "recommended": ["endDate", "eventStatus", "image", "offers", "organizer", "description"]},
    "JobPosting": {"required": ["title", "description", "datePosted", "hiringOrganization", "jobLocation"],
                   "recommended": ["validThrough", "employmentType", "baseSalary", "identifier"]},
    "VideoObject": {"required": ["name", "thumbnailUrl", "uploadDate"],
                    "recommended": ["description", "contentUrl", "embedUrl", "duration"]},
    "FAQPage": {"required": ["mainEntity"], "recommended": []},
    "Service": {"required": ["name"], "recommended": ["serviceType", "provider", "areaServed", "description", "offers"]},
    "Question": {"required": ["name", "acceptedAnswer"], "recommended": []},
    "WebSite": {"required": ["name", "url"], "recommended": ["potentialAction"]},
    "WebPage": {"required": ["name"], "recommended": ["description", "url"]},
    "Person": {"required": ["name"], "recommended": ["url", "sameAs"]},
    "Recipe": {"required": ["name", "image"], "recommended": ["recipeIngredient", "recipeInstructions", "author",
                                                              "totalTime", "nutrition"]},
    "Review": {"required": ["author", "reviewRating"], "recommended": ["itemReviewed", "datePublished"]},
    "HowTo": {"required": ["name", "step"], "recommended": ["image", "totalTime"]},
    "Course": {"required": ["name", "description"], "recommended": ["provider"]},
    "SoftwareApplication": {"required": ["name"], "recommended": ["offers", "aggregateRating",
                                                                  "operatingSystem", "applicationCategory"]},
}
LOCAL_SUBTYPES = {"Restaurant", "Dentist", "Store", "AutoRepair", "Bakery", "BarOrPub", "CafeOrCoffeeShop",
                  "HealthAndBeautyBusiness", "HomeAndConstructionBusiness", "LegalService", "MedicalBusiness",
                  "ProfessionalService", "RealEstateAgent", "FinancialService", "LodgingBusiness", "Hotel",
                  "FoodEstablishment", "SportsActivityLocation", "EntertainmentBusiness", "Physician",
                  "Attorney", "Plumber", "Electrician", "HVACBusiness", "GeneralContractor", "BeautySalon",
                  "HairSalon", "DaySpa", "ExerciseGym", "TravelAgency", "AutoDealer", "ChildCare", "School"}
SINGLETON_TYPES = {"Organization", "WebSite", "BreadcrumbList", "Article", "BlogPosting", "NewsArticle", "Product",
                   "FAQPage", "LocalBusiness"}
DATE_FIELDS = {"datePublished", "dateModified", "startDate", "endDate", "uploadDate", "datePosted", "validThrough",
               "priceValidUntil"}
URL_FIELDS = {"url", "logo", "thumbnailUrl", "contentUrl", "embedUrl", "item"}
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")


def _types(obj):
    t = obj.get("@type")
    if isinstance(t, list):
        return [str(x) for x in t]
    return [str(t)] if t else []


def _rule_for(t):
    if t in RULES:
        return t, RULES[t]
    if t in LOCAL_SUBTYPES:
        return "LocalBusiness", LOCAL
    return None, None


def _walk(node, out, depth=0):
    """Collect every typed object (top-level and nested) with its path."""
    if depth > 8:
        return
    if isinstance(node, list):
        for n in node:
            _walk(n, out, depth + 1)
    elif isinstance(node, dict):
        if "@graph" in node:
            _walk(node["@graph"], out, depth + 1)
        if node.get("@type"):
            out.append((node, depth))
        for k, v in node.items():
            if k != "@graph" and isinstance(v, (dict, list)):
                _walk(v, out, depth + 1)


def _empty(v):
    return v is None or v == "" or v == [] or v == {}


def validate_jsonld(raw_blocks, page_title="", page_h1=""):
    """Returns {items:[...], problems:[{code, severity, type, message, property}]}."""
    items, problems, type_counts = [], [], {}
    for i, raw in enumerate(raw_blocks):
        raw_s = (raw or "").strip()
        if not raw_s:
            continue
        try:
            data = json.loads(raw_s)
        except json.JSONDecodeError as e:
            problems.append({"code": "schema_invalid_json", "severity": "warning", "type": "",
                             "property": "", "message": f"JSON-LD block {i + 1} is not valid JSON: {e.msg} "
                                                        f"(line {e.lineno}, column {e.colno})"})
            continue
        top = data if isinstance(data, list) else [data]
        for t in top:
            if isinstance(t, dict) and "@context" not in t and "@graph" not in t:
                problems.append({"code": "schema_invalid_value", "severity": "notice", "type": ", ".join(_types(t)),
                                 "property": "@context", "message": "Top-level object has no @context "
                                                                    "(expected \"https://schema.org\")"})
        found = []
        _walk(data, found)
        for obj, depth in found:
            for t in _types(obj):
                rule_name, rule = _rule_for(t)
                item = {"type": t, "block": i + 1, "nested": depth > 1, "properties": sorted(k for k in obj if not k.startswith("@"))}
                items.append(item)
                if depth <= 1:
                    type_counts[t] = type_counts.get(t, 0) + 1
                if not rule:
                    continue
                missing_req = [p for p in rule["required"] if _empty(obj.get(p))]
                missing_rec = [p for p in rule["recommended"] if _empty(obj.get(p))]
                item["missing_required"], item["missing_recommended"] = missing_req, missing_rec
                for p in missing_req:
                    problems.append({"code": "schema_missing_required", "severity": "warning", "type": t,
                                     "property": p, "message": f"{t} is missing required property \"{p}\""})
                if missing_rec and depth <= 1:
                    problems.append({"code": "schema_missing_recommended", "severity": "notice", "type": t,
                                     "property": ", ".join(missing_rec),
                                     "message": f"{t} is missing recommended properties: {', '.join(missing_rec)}"})
                for k, v in obj.items():
                    msg = _check_value(k, v)
                    if msg:
                        problems.append({"code": "schema_invalid_value", "severity": "warning", "type": t,
                                         "property": k, "message": f"{t}.{k}: {msg}"})
                if rule_name in ("Article",) or t in ("BlogPosting", "NewsArticle", "Article"):
                    hl = str(obj.get("headline") or "").strip().lower()
                    visible = f"{page_title} {page_h1}".lower()
                    if hl and visible.strip() and not _overlaps(hl, visible):
                        problems.append({"code": "schema_mismatch", "severity": "notice", "type": t,
                                         "property": "headline",
                                         "message": f"headline \"{obj.get('headline')}\" does not match the visible "
                                                    f"title or H1"})
    for t, n in type_counts.items():
        if n > 1 and t in SINGLETON_TYPES:
            problems.append({"code": "schema_duplicate", "severity": "notice", "type": t, "property": "",
                             "message": f"{n} separate top-level {t} objects on one page"})
    return {"items": items, "problems": problems}


def _overlaps(a, b):
    wa = set(re.findall(r"\w+", a))
    wb = set(re.findall(r"\w+", b))
    return bool(wa) and len(wa & wb) / len(wa) >= 0.5


def _check_value(key, v):
    if key in DATE_FIELDS and isinstance(v, str) and v and not ISO_DATE.match(v.strip()):
        return f"\"{v}\" is not an ISO 8601 date"
    if key in URL_FIELDS and isinstance(v, str) and v:
        p = urlparse(v)
        if p.scheme not in ("http", "https") or not p.netloc:
            return f"\"{v}\" is not an absolute URL"
    if key == "price" and isinstance(v, str) and v and not re.match(r"^\d+(\.\d+)?$", v.strip()):
        return f"\"{v}\" should be a plain number without currency symbols"
    if key == "priceCurrency" and isinstance(v, str) and v and not re.match(r"^[A-Z]{3}$", v):
        return f"\"{v}\" should be a 3-letter ISO 4217 code like USD or INR"
    if key == "ratingValue" and isinstance(v, str):
        try:
            float(v)
        except ValueError:
            return f"\"{v}\" is not numeric"
    return None


def suggested_jsonld(item_type, existing=None):
    """A template the user can copy: existing values kept, missing required properties shown as placeholders.
    Placeholders are clearly marked and must be replaced with real values."""
    rule_name, rule = _rule_for(item_type)
    out = {"@context": "https://schema.org", "@type": item_type}
    existing = existing or {}
    for k, v in existing.items():
        if not k.startswith("@"):
            out[k] = v
    if rule:
        for p in rule["required"] + rule["recommended"]:
            if _empty(out.get(p)):
                out[p] = f"<REPLACE: {p}>"
    return json.dumps(out, indent=2, ensure_ascii=False)
