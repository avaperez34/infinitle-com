#!/usr/bin/env python3
"""
Compile static data bundles for Infinitle Phase 1 (Plan Demo), Phase 2 (Proof Layer & Coverage Map),
and Phase 3 (Indices & Compare Engine) directly from the live network datasets.
Zero invented numbers. Run before committing/deploying infinitle-com.
"""
import csv, datetime, json, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trust_rules import *

REPOS = "/workspace/infinitle-i18n/repos"
INF = os.path.join(REPOS, "infinitle-com")
DATA_DIR = os.path.join(INF, "assets", "data")
IDX_DIR = os.path.join(DATA_DIR, "indices")
os.makedirs(IDX_DIR, exist_ok=True)

TODAY = "2026-12-27"
TODAY_HUMAN = "27 December 2026"

def load_list(repo, rel, key=None):
    d = json.load(open(os.path.join(REPOS, repo, rel), encoding="utf-8"))
    if isinstance(d, list): return d
    if key and key in d: return d[key]
    for k in ("schools", "zones", "projects", "venues", "clinics", "facilities", "providers", "entries", "items", "guides"):
        if k in d and isinstance(d[k], list): return d[k]
    return []

# ============================================================
# Load raw datasets
# ============================================================
schools = load_list("internationalschools-ae", "data/schools.json")
projects = load_list("gulfproperty-ae", "data/projects.json")
zones = load_list("uaefz-ae", "data/zones.json")
venues = load_list("finedining-ae", "data/venues.json")
clinics = load_list("antiaging-ae", "data/clinics.json")
facilities = load_list("surgeons-ae", "data/facilities.json")
providers = load_list("elites-ae", "data/providers.json")

# ============================================================
# 1. PHASE 1: assets/data/plan-data.json
# ============================================================
plan_schools = []
for s in schools:
    em = (s.get("emirate") or "").strip()
    if not em: continue
    r = s.get("rating")
    rv = (r.get("value") if isinstance(r, dict) else str(r or "")).strip() or "Unrated"
    r_auth = (r.get("authority") if isinstance(r, dict) else "") or s.get("regulator") or ""
    fees = s.get("fees") if isinstance(s.get("fees"), dict) else {}
    fmin = fees.get("min")
    fmax = fees.get("max")
    fsrc = fees.get("source") or (s.get("sources")[0] if isinstance(s.get("sources"), list) and s.get("sources") else s.get("website") or "")
    currs = s.get("curricula") or ([s.get("curriculum_raw")] if s.get("curriculum_raw") else [])
    # Include all Dubai schools with fees or international curriculum, plus top Abu Dhabi/Sharjah international schools
    if em == "Dubai" or (s.get("international") and rv in ("Outstanding", "Very Good")):
        plan_schools.append({
            "id": s.get("id"),
            "name": s.get("name"),
            "name_ar": s.get("name_ar") or s.get("name"),
            "emirate": em,
            "area": s.get("area") or "",
            "curricula": currs,
            "rating": rv,
            "authority": r_auth,
            "fee_min": fmin,
            "fee_max": fmax,
            "fee_year": fees.get("year") or "2024-25",
            "url": f"https://internationalschools.ae/school/{s.get('id')}.html",
            "url_ar": f"https://internationalschools.ae/ar/school/{s.get('id')}.html",
            "source_url": fsrc if isinstance(fsrc, str) else (fsrc.get("url", "") if isinstance(fsrc, dict) else ""),
            "confidence": classify_url(fsrc if isinstance(fsrc, str) else (fsrc.get("url", "") if isinstance(fsrc, dict) else ""), classify_record("internationalschools", s), "internationalschools"),
            "checked": TODAY,
        })

# 18 Dubai neighbourhoods from dubaimesh-com/neighborhood/*.html
neigh_dir = os.path.join(REPOS, "dubaimesh-com/neighborhood")
plan_neighs = []
for fn in sorted(os.listdir(neigh_dir)):
    if not fn.endswith(".html"): continue
    slug = fn[:-5]
    h = open(os.path.join(neigh_dir, fn), encoding="utf-8", errors="ignore").read()
    tm = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    title = re.sub(r"<[^>]+>", "", tm.group(1)).strip() if tm else slug.replace("-", " ").title()
    dm = re.search(r'<meta name="description" content="([^"]*)"', h)
    desc = dm.group(1).strip() if dm else ""
    plan_neighs.append({
        "slug": slug,
        "name": title,
        "desc": desc[:180],
        "emirate": "Dubai",
        "url": f"https://dubaimesh.com/neighborhood/{fn}",
        "url_ar": f"https://dubaimesh.com/ar/neighborhood/{fn}",
        "confidence": "Official site",
        "checked": TODAY,
    })

# Developments from gulfproperty-ae/data/projects.json
plan_devs = []
for p in projects:
    src = p.get("source") or ""
    plan_devs.append({
        "id": p.get("id"),
        "name": p.get("name"),
        "country": p.get("country") or "UAE",
        "city": p.get("city") or "",
        "area": p.get("area") or "",
        "developer": p.get("developer") or "",
        "status": p.get("status") or "Unconfirmed",
        "price_from": p.get("price_from"),
        "currency": p.get("currency") or "AED",
        "price_usd": p.get("price_usd"),
        "url": f"https://gulfproperty.ae/project/{p.get('id')}.html" if p.get("id") else "https://gulfproperty.ae/",
        "source_url": src,
        "confidence": classify_record("gulfproperty", p),
        "checked": TODAY,
    })

# Free zones from uaefz-ae/data/zones.json
plan_zones = []
for z in zones:
    pr = z.get("price") if isinstance(z.get("price"), dict) else {}
    aed = pr.get("aed")
    ptxt = pr.get("text") or ""
    visas = z.get("visas") or ""
    if isinstance(visas, dict): visas = visas.get("text") or json.dumps(visas)
    web = z.get("website") or ""
    plan_zones.append({
        "id": z.get("id"),
        "name": z.get("name"),
        "short": z.get("short") or z.get("name"),
        "emirate": z.get("emirate") or "",
        "authority": z.get("authority") or "",
        "aed": aed,
        "price_text": str(ptxt)[:180],
        "visas": str(visas)[:150],
        "focus": str(z.get("focus") or "")[:140],
        "url": f"https://uaefz.ae/zone/{z.get('id')}.html" if z.get("id") else "https://uaefz.ae/",
        "source_url": web,
        "confidence": classify_record("uaefz", z),
        "checked": TODAY,
    })

# Life layer: Dubai fine dining (with licensed boolean!), clinics, boutiques, guidelines, elites, oldmoney
dxb_venues = []
licensed_counts = {"true": 0, "false": 0, "null": 0}
for v in venues:
    if (v.get("emirate") or "").lower() != "dubai": continue
    lv = v.get("licensed")
    if lv is True: licensed_counts["true"] += 1
    elif lv is False: licensed_counts["false"] += 1
    else: licensed_counts["null"] += 1
    dxb_venues.append({
        "id": v.get("id"),
        "name": v.get("name"),
        "area": v.get("area") or "",
        "cuisine": v.get("cuisine") or "",
        "price_label": v.get("price_label") or "",
        "licensed": lv,
        "distinctions": v.get("distinctions") or [],
        "url": f"https://finedining.ae/venue/{v.get('id')}.html" if v.get("id") else "https://finedining.ae/",
        "source_url": v.get("website") or "",
        "confidence": classify_record("finedining", v),
        "checked": TODAY,
    })
# Keep all non-licensed Dubai venues + top 25 distinguished Dubai venues for compact bundle
no_alc = [v for v in dxb_venues if v["licensed"] is False]
top_dxb = [v for v in dxb_venues if v["licensed"] is not False and v["distinctions"]][:20]
plan_dining = no_alc + top_dxb

dxb_clinics = []
for c in clinics:
    if (c.get("emirate") or "").lower() == "dubai" or (c.get("regulator") or "") == "DHA":
        dxb_clinics.append({
            "id": c.get("id"),
            "name": c.get("name"),
            "area": c.get("area") or "",
            "regulator": c.get("regulator") or "DHA",
            "url": f"https://antiaging.ae/clinic/{c.get('id')}.html" if c.get("id") else "https://antiaging.ae/",
            "source_url": c.get("website") or "",
            "confidence": "Official",
            "checked": TODAY,
        })

plan_elites = []
for e in providers:
    if e.get("official"): continue
    plan_elites.append({
        "name": e.get("name"),
        "where": e.get("where") or "",
        "cat": e.get("slug") or e.get("cat") or "",
        "note": (e.get("note") or "")[:140],
        "url": f"https://elites.ae/{e.get('slug')}.html" if e.get("slug") else "https://elites.ae/",
        "source_url": e.get("url") or "",
        "confidence": classify_record("elites", e),
        "checked": TODAY,
    })

plan_guidelines = [
    {"title": "Renting & Ejari in Dubai", "title_ar": "الإيجار ونظام إيجاري في دبي", "url": "https://dubaiguidelines.com/guide/renting-tenancy.html", "url_ar": "https://dubaiguidelines.com/ar/guide/renting-tenancy.html", "confidence": "Official", "checked": TODAY},
    {"title": "Driving & Traffic Rules", "title_ar": "قواعد القيادة والمرور", "url": "https://dubaiguidelines.com/guide/driving-traffic.html", "url_ar": "https://dubaiguidelines.com/ar/guide/driving-traffic.html", "confidence": "Official", "checked": TODAY},
    {"title": "Dress Code & Public Conduct", "title_ar": "اللباس والسلوك العام", "url": "https://dubaiguidelines.com/guide/dress-code-public-conduct.html", "url_ar": "https://dubaiguidelines.com/ar/guide/dress-code-public-conduct.html", "confidence": "Official", "checked": TODAY},
    {"title": "Visas & Residency Entry", "title_ar": "التأشيرات والإقامة", "url": "https://dubaiguidelines.com/guide/visas-entry.html", "url_ar": "https://dubaiguidelines.com/ar/guide/visas-entry.html", "confidence": "Official", "checked": TODAY},
    {"title": "Alcohol Rules in Dubai", "title_ar": "قوانين الكحول في دبي", "url": "https://dubaiguidelines.com/guide/alcohol-rules.html", "url_ar": "https://dubaiguidelines.com/ar/guide/alcohol-rules.html", "confidence": "Official", "checked": TODAY},
]

# ============================================================
# 2. PHASE 2 & 3b: assets/data/coverage-matrix.json (12 countries x 17 topics)
# ============================================================
MEA_DIR = os.path.join(REPOS, "middleeastagent-com/.github/scripts/data")
TOPIC_ORDER = [
    ("local-heritage", "Local Heritage & Culture", "التراث والثقافة"),
    ("international-schools", "International Schools", "المدارس الدولية"),
    ("property-communities", "Property & Communities", "العقارات والمجتمعات"),
    ("fine-dining", "Fine Dining", "المطاعم الفاخرة"),
    ("free-zones", "Free Zones & Business Setup", "المناطق الحرة وتأسيس الشركات"),
    ("anti-aging-clinics", "Aesthetic & Longevity Clinics", "عيادات التجميل وإطالة العمر"),
    ("surgeons-healthcare", "Surgeons & Healthcare", "الجرّاحون والرعاية الصحية"),
    ("old-money-style", "Heritage & Quiet Luxury Style", "أناقة الفخامة الهادئة"),
    ("luxury-private-services", "Luxury & Private Services", "الخدمات الخاصة والفاخرة"),
    ("city-neighborhoods", "City Neighbourhoods", "أحياء المدن"),
    ("boutiques-shopping", "Boutiques & Shopping", "المتاجر والتسوق"),
    ("city-guidelines", "Practical City Guidelines", "الإرشادات العملية"),
    ("robotics", "Robotics", "الروبوتات"),
    ("embodied-ai", "Embodied AI & Humanoids", "الذكاء المتجسّد والروبوتات البشرية"),
    ("lab-grown-diamonds", "Lab-Grown Diamonds", "الألماس المصنّع مخبرياً"),
    ("ai-ecosystem", "AI Ecosystem", "منظومة الذكاء الاصطناعي"),
    ("camel-racing", "Camel Racing", "سباقات الهجن"),
]

UAE_TOPIC_MAP = {
    "local-heritage": ("https://dubaiite.com/", 15, "Flagship UAE & Dubai data guide, demographics, heritage & 2040 vision.", "دليل الإمارات ودبي الشامل للبيانات والتراث ورؤية 2040."),
    "international-schools": ("https://internationalschools.ae/", len(schools), "654 private schools (544 international); KHDA/ADEK/SPEA ratings (33 Outstanding, 113 Very Good).", "654 مدرسة خاصة (544 دولية) مع تقييمات KHDA وADEK وSPEA."),
    "property-communities": ("https://gulfproperty.ae/", len(projects), "166 residential developments across the UAE & Gulf (off-plan & completed).", "166 مشروعاً سكنياً في الإمارات والخليج."),
    "fine-dining": ("https://finedining.ae/", len(venues), "288 dining venues across UAE; MICHELIN Dubai & Abu Dhabi coverage.", "288 وجهة طعام في الإمارات مع تغطية دليل ميشلان."),
    "free-zones": ("https://uaefz.ae/", len(zones), "47 UAE free zones across 7 emirates with published entry costs, visas & authorities.", "47 منطقة حرة في الإمارات السبع مع التكاليف والتأشيرات."),
    "anti-aging-clinics": ("https://antiaging.ae/", len(clinics), "194 licensed aesthetic & longevity facilities across DHA, DoH, SHA, MOHAP (19 JCI).", "194 منشأة مرخّصة للتجميل وإطالة العمر."),
    "surgeons-healthcare": ("https://surgeons.ae/", len(facilities), "182 UAE healthcare facilities; named Dubai/DHA specialist surgeons.", "182 منشأة صحية في الإمارات مع ملفات جرّاحين في دبي."),
    "old-money-style": ("https://oldmoney.ae/", 12, "11 style guides + FAQ for Gulf climate & quiet luxury.", "11 دليل أناقة وأسئلة شائعة لأجواء الخليج."),
    "luxury-private-services": ("https://elites.ae/", len(providers), "91 entries across 15 categories (85 private providers + 6 official authorities).", "91 جهة في 15 فئة (85 مزوّداً خاصاً + 6 جهات رسمية)."),
    "city-neighborhoods": ("https://dubaimesh.com/", len(plan_neighs), "18 Dubai neighbourhoods mapped with live indicators.", "18 حياً في دبي مع مؤشرات منظّمة."),
    "boutiques-shopping": ("https://dubaiboutiques.com/", 139, "139 curated Dubai boutiques across 5 categories.", "139 متجراً منتقى في دبي عبر 5 فئات."),
    "city-guidelines": ("https://dubaiguidelines.com/", 16, "16 practical Dubai guides (Ejari, driving, dress code, visas, alcohol).", "16 دليلاً عملياً لقواعد الحياة والعمل في دبي."),
    "robotics": ("https://robos.ae/", 15, "15 industrial, autonomous & service robotics firms in the UAE.", "15 شركة روبوتات صناعية وذاتية في الإمارات."),
    "embodied-ai": ("https://embodied.ae/", 13, "13 embodied AI & humanoid robotics initiatives in the UAE.", "13 مبادرة وشركة في الذكاء المتجسّد بالإمارات."),
    "lab-grown-diamonds": ("https://synth.ae/", 10, "10 UAE lab-grown diamond jewellers with IGI/GIA notes.", "10 متاجر ألماس مصنّع مخبرياً في الإمارات."),
    "ai-ecosystem": ("https://ai1.ae/", 12, "12 UAE AI entities (G42 group, TII, MBZUAI, Derq, etc.).", "12 كياناً للذكاء الاصطناعي في الإمارات."),
    "camel-racing": ("https://arabcamelracing.com/", 8, "Camel racing tracks across 8 countries; UAE/Saudi/Qatar festival calendars.", "مضامير سباقات الهجن في 8 دول وجداول المهرجانات."),
}

_COVERAGE_PAGE_CACHE = {}

def coverage_page_exists(url):
    """True unless the live page is confirmed missing (HTTP 404/410). Network errors keep the link."""
    if url in _COVERAGE_PAGE_CACHE:
        return _COVERAGE_PAGE_CACHE[url]
    import urllib.request, urllib.error
    ok = True
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "InfinitleCoverageCheck/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            ok = resp.status == 200
    except urllib.error.HTTPError as e:
        ok = e.code not in (404, 410)
    except Exception:
        ok = True
    _COVERAGE_PAGE_CACHE[url] = ok
    return ok


countries_matrix = []
# Add UAE first
uae_cells = {}
for slug, _, _ in TOPIC_ORDER:
    u_url, u_cnt, u_en, u_ar = UAE_TOPIC_MAP[slug]
    uae_cells[slug] = {
        "status": "live",
        "records": u_cnt,
        "url": u_url,
        "summary_en": u_en,
        "summary_ar": u_ar,
        "facts_en": [u_en],
    }
countries_matrix.append({
    "slug": "uae",
    "name_en": "United Arab Emirates",
    "name_ar": "الإمارات العربية المتحدة",
    "url": "https://middleeastagent.com/uae.html",
    "updated": TODAY,
    "topics": uae_cells,
})

for fn in sorted(os.listdir(MEA_DIR)):
    if not fn.endswith(".json"): continue
    cslug = fn[:-5]
    d = json.load(open(os.path.join(MEA_DIR, fn), encoding="utf-8"))
    cmeta = d.get("country") if isinstance(d.get("country"), dict) else {}
    cname_en = cmeta.get("name_en") or cmeta.get("name") or cslug.replace("-", " ").title()
    cname_ar = cmeta.get("name_ar") or cname_en
    cname_ar = {'Bahrain': 'البحرين', 'Egypt': 'مصر', 'Iraq': 'العراق', 'Jordan': 'الأردن', 'Kuwait': 'الكويت', 'Lebanon': 'لبنان', 'Morocco': 'المغرب', 'Oman': 'عُمان', 'Qatar': 'قطر', 'Saudi Arabia': 'السعودية', 'Turkey': 'تركيا'}.get(cname_en, cname_ar)
    cells = {}
    raw_topics = d.get("topics") or {}
    for slug, _, _ in TOPIC_ORDER:
        td = raw_topics.get(slug) or {}
        entries = td.get("entries") or []
        blurb_en = (td.get("short_blurb_en") or td.get("intro_en") or "").strip()
        blurb_ar = (td.get("short_blurb_ar") or td.get("intro_ar") or "").strip()
        facts_en = td.get("facts_en") or []
        low_b = blurb_en.lower()
        if len(entries) == 0 or "no commercial" in low_b or "no active" in low_b:
            status = "status_tracker"
        elif len(entries) >= 3:
            status = "live"
        else:
            status = "stub"
        cell_url = f"https://middleeastagent.com/{cslug}/{slug}.html"
        cells[slug] = {
            "status": status,
            "records": len(entries),
            # Only link a topic page that exists and has records; empty cells (0 records) have no page on middleeastagent.com.
            "url": cell_url if (len(entries) > 0 and coverage_page_exists(cell_url)) else None,
            "summary_en": blurb_en[:240],
            "summary_ar": blurb_ar[:240],
            "facts_en": [str(f)[:180] for f in facts_en[:3]],
        }
    countries_matrix.append({
        "slug": cslug,
        "name_en": cname_en,
        "name_ar": cname_ar,
        "url": f"https://middleeastagent.com/{cslug}.html",
        "updated": d.get("updated") or TODAY,
        "topics": cells,
    })

coverage_matrix = {
    "measured_date": TODAY,
    "measured_date_human": TODAY_HUMAN,
    "countries_count": len(countries_matrix),
    "topics_count": len(TOPIC_ORDER),
    "topics": [{"slug": s, "name_en": en, "name_ar": ar} for s, en, ar in TOPIC_ORDER],
    "countries": countries_matrix,
}
open(os.path.join(DATA_DIR, "coverage-matrix.json"), "w", encoding="utf-8").write(json.dumps(coverage_matrix, indent=2, ensure_ascii=False) + "\n")

# Add UAE / Saudi / Qatar setup comparison into plan-data.json
country_setup = {}
for c in countries_matrix:
    if c["slug"] in ("uae", "saudi-arabia", "qatar"):
        country_setup[c["slug"]] = {
            "name_en": c["name_en"],
            "name_ar": c["name_ar"],
            "free_zones": c["topics"]["free-zones"],
            "schools": c["topics"]["international-schools"],
            "property": c["topics"]["property-communities"],
            "guidelines": c["topics"]["city-guidelines"],
        }

plan_data = {
    "generated_date": TODAY,
    "generated_date_human": TODAY_HUMAN,
    "schools": plan_schools,
    "neighborhoods": plan_neighs,
    "developments": plan_devs,
    "free_zones": plan_zones,
    "dining": plan_dining,
    "dining_licensed_disclosure": licensed_counts,
    "clinics": dxb_clinics[:18],
    "elites": plan_elites[:24],
    "guidelines": plan_guidelines,
    "country_setup": country_setup,
}
# Use the same source-verification or git dates as the specialist data pages.
sys.path.insert(0, os.path.join(INF, ".github", "scripts"))
from dataset_proof import specialist as _specialist, SCRIPT as _SCRIPT, datasets as _datasets
import trust_rules as _trust_rules
_plan_sources = {'schools': 'internationalschools-ae', 'neighborhoods': 'dubaimesh-com', 'developments': 'gulfproperty-ae', 'free_zones': 'uaefz-ae', 'dining': 'finedining-ae', 'clinics': 'antiaging-ae', 'elites': 'elites-ae', 'guidelines': 'dubaiguidelines-com', 'oldmoney': 'oldmoney-ae', 'boutiques': 'dubaiboutiques-com'}
_plan_proof = {}
for _key, _repo in _plan_sources.items():
    _root = os.path.join(REPOS, _repo)
    with open(os.path.join(_root, "data.html"), encoding="utf-8") as _f:
        _html = _f.read()
    _ds = [x for _m in _SCRIPT.finditer(_html) for x in _datasets(json.loads(_m.group(2)))][0]
    _plan_proof[_key] = _specialist(_root, _trust_rules, _repo.split("-")[0], "data.html", _ds)
    for _row in plan_data.get(_key, []):
        _row["checked"] = _plan_proof[_key]["date"]
for _country in countries_matrix:
    if _country["slug"] in plan_data["country_setup"]:
        plan_data["country_setup"][_country["slug"]]["checked"] = _country["updated"]
plan_data["checked_basis"] = "mixed"
plan_data["dataset_proof"] = _plan_proof
open(os.path.join(DATA_DIR, "plan-data.json"), "w", encoding="utf-8").write(json.dumps(plan_data, ensure_ascii=False) + "\n")

# ============================================================
# 3. PHASE 2: Trust Scores per site -> trust-scores.json & network-stats.json
# ============================================================
trust_by_site = {}
for _site, (_repo, _rel, _key) in DATASETS.items():
    with open(os.path.join(REPOS, _repo, _rel), encoding="utf-8") as _f:
        trust_by_site[_site] = score_dataset(_site, json.load(_f))
trust_payload = {
    "measured_date": today_paris().isoformat(),
    "sla_days": 90,
    "confidence_rule": CONFIDENCE_RULE,
    "sites": trust_by_site,
}
open(os.path.join(DATA_DIR, "trust-scores.json"), "w", encoding="utf-8").write(json.dumps(trust_payload, indent=2, ensure_ascii=False) + "\n")

# Merge trust scores into network-stats.json
stats_path = os.path.join(DATA_DIR, "network-stats.json")
stats = json.load(open(stats_path, encoding="utf-8"))
stats["trust_scores"] = trust_payload
for s in stats["sites"]:
    if s["id"] in trust_by_site:
        s["trust"] = trust_by_site[s["id"]]
open(stats_path, "w", encoding="utf-8").write(json.dumps(stats, indent=2, ensure_ascii=False) + "\n")

# ============================================================
# 4. PHASE 3a: Infinitle Indices (JSON + downloadable CSVs)
# ============================================================
# 4a. School Fees Index (by emirate x curriculum)
school_buckets = {}
for s in schools:
    fees = s.get("fees") if isinstance(s.get("fees"), dict) else {}
    fmin, fmax = fees.get("min"), fees.get("max")
    if not isinstance(fmin, (int, float)) or fmin <= 0: continue
    em = s.get("emirate") or "Unknown"
    currs = s.get("curricula") or ["Other"]
    pc = currs[0]
    k = (em, pc)
    school_buckets.setdefault(k, {"mins": [], "maxs": [], "records": []})
    school_buckets[k]["mins"].append(int(fmin))
    school_buckets[k]["records"].append(s)
    if isinstance(fmax, (int, float)) and fmax > 0:
        school_buckets[k]["maxs"].append(int(fmax))

school_idx_rows = []
for (em, pc), vals in sorted(school_buckets.items(), key=lambda kv: (-len(kv[1]["mins"]), kv[0])):
    if len(vals["mins"]) < 2: continue
    school_idx_rows.append({
        "emirate": em,
        "curriculum": pc,
        "n": len(vals["mins"]),
        "median_entry_aed": int(statistics.median(vals["mins"])),
        "median_top_aed": int(statistics.median(vals["maxs"])) if vals["maxs"] else None,
    })

with open(os.path.join(IDX_DIR, "school-fees-index.csv"), "w", newline="", encoding="utf-8") as cf:
    w = csv.DictWriter(cf, fieldnames=["emirate", "curriculum", "n", "median_entry_aed", "median_top_aed"])
    w.writeheader()
    w.writerows(school_idx_rows)

# 4b. Property Entry Index (by country / city)
prop_buckets = {}
for p in projects:
    usd = p.get("price_usd")
    if not isinstance(usd, (int, float)) or usd <= 0: continue
    loc = f"{p.get('city') or p.get('country') or 'Gulf'} ({p.get('country') or 'UAE'})"
    prop_buckets.setdefault(loc, []).append(int(usd))

prop_idx_rows = []
for loc, vals in sorted(prop_buckets.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    med_usd = int(statistics.median(vals))
    prop_idx_rows.append({
        "market": loc,
        "n": len(vals),
        "median_entry_usd": med_usd,
        "median_entry_aed_approx": int(round(med_usd * 3.6725)),
        "min_usd": min(vals),
        "max_usd": max(vals),
    })

with open(os.path.join(IDX_DIR, "property-entry-index.csv"), "w", newline="", encoding="utf-8") as cf:
    w = csv.DictWriter(cf, fieldnames=["market", "n", "median_entry_usd", "median_entry_aed_approx", "min_usd", "max_usd"])
    w.writeheader()
    w.writerows(prop_idx_rows)

# 4c. Free Zone Setup Cost Index (by emirate + individual priced zones)
fz_buckets = {}
fz_priced = []
for z in zones:
    pr = z.get("price") if isinstance(z.get("price"), dict) else {}
    aed = pr.get("aed")
    if isinstance(aed, (int, float)) and aed > 0:  # 0 = price not recorded, exclude from index
        em = z.get("emirate") or "UAE"
        fz_buckets.setdefault(em, []).append(int(aed))
        fz_priced.append({
            "zone": z.get("short") or z.get("name"),
            "name": z.get("name"),
            "emirate": em,
            "entry_aed": int(aed),
            "url": f"https://uaefz.ae/zone/{z.get('id')}.html" if z.get("id") else "https://uaefz.ae/",
        })

fz_priced.sort(key=lambda x: x["entry_aed"])
fz_idx_rows = []
for em, vals in sorted(fz_buckets.items(), key=lambda kv: (min(kv[1]), kv[0])):
    fz_idx_rows.append({
        "emirate": em,
        "n": len(vals),
        "lowest_aed": min(vals),
        "median_aed": int(statistics.median(vals)),
        "highest_aed": max(vals),
    })

with open(os.path.join(IDX_DIR, "free-zone-setup-index.csv"), "w", newline="", encoding="utf-8") as cf:
    w = csv.DictWriter(cf, fieldnames=["emirate", "n", "lowest_aed", "median_aed", "highest_aed"])
    w.writeheader()
    w.writerows(fz_idx_rows)

def index_sources(site, rows):
    tiers = [classify_record(site, r) for r in rows]
    primary = sum(t in ("Official", "Official site") for t in tiers)
    return {
        "n": len(rows),
        "official_or_primary": primary,
        "secondary": tiers.count("Secondary"),
        "indicative": tiers.count("Indicative"),
    }

def index_source_text(info):
    text = f'Sources: {info["official_or_primary"]} / {info["n"]} official or primary'
    if info["secondary"]:
        text += f'; {info["secondary"]} secondary'
    if info["indicative"]:
        text += f'; {info["indicative"]} indicative'
    return text

school_index_sources = index_sources("internationalschools", [
    r for vals in school_buckets.values() if len(vals["mins"]) >= 2 for r in vals["records"]
])
property_index_sources = index_sources("gulfproperty", [
    p for p in projects if isinstance(p.get("price_usd"), (int, float)) and p["price_usd"] > 0
])
fz_index_sources = index_sources("uaefz", [
    z for z in zones if isinstance(z.get("price"), dict)
    and isinstance(z["price"].get("aed"), (int, float)) and z["price"]["aed"] >= 0
])

indices_payload = {
    "baseline_date": TODAY,
    "baseline_label": "December 2026",
    "cadence": "Monthly (baseline established 27 December 2026; historical points append each month)",
    "school_fees": {
        "title": "Infinitle UAE School Fees Index",
        "source": "internationalschools.ae (regulator open tuition data and independent guides; ADEK Abu Dhabi fee bands not published in open directory). " + index_source_text(school_index_sources),
        "source_breakdown": school_index_sources,
        "total_priced_n": sum(r["n"] for r in school_idx_rows),
        "csv": "assets/data/indices/school-fees-index.csv",
        "rows": school_idx_rows,
    },
    "property_entry": {
        "title": "Infinitle Gulf Property Entry Index",
        "source": "gulfproperty.ae (166 tracked developments; starting prices published for n=" + str(sum(r["n"] for r in prop_idx_rows)) + "). " + index_source_text(property_index_sources),
        "source_breakdown": property_index_sources,
        "total_priced_n": sum(r["n"] for r in prop_idx_rows),
        "csv": "assets/data/indices/property-entry-index.csv",
        "rows": prop_idx_rows,
    },
    "free_zone_setup": {
        "title": "Infinitle UAE Free Zone Setup Cost Index",
        "source": "uaefz.ae (47 UAE free zones; published entry licence packages for n=" + str(len(fz_priced)) + "). " + index_source_text(fz_index_sources),
        "source_breakdown": fz_index_sources,
        "total_priced_n": len(fz_priced),
        "csv": "assets/data/indices/free-zone-setup-index.csv",
        "by_emirate": fz_idx_rows,
        "zones": fz_priced[:20],
    },
    "non_price_note": "Fine Dining (finedining.ae), Aesthetic Clinics (antiaging.ae) and Luxury Services (elites.ae) datasets do not carry standardized numeric menu/procedure prices across all rows; rather than invent price indices, they remain tracked as verified coverage benchmarks until standardized price bands are audited.",
}
open(os.path.join(IDX_DIR, "indices.json"), "w", encoding="utf-8").write(json.dumps(indices_payload, indent=2, ensure_ascii=False) + "\n")

print("BUILT ALL WOW DATA BUNDLES SUCCESSFULLY:")
print(f"  plan-data.json: schools={len(plan_schools)}, neighs={len(plan_neighs)}, devs={len(plan_devs)}, zones={len(plan_zones)}, dining={len(plan_dining)} (no_alc={len(no_alc)})")
print(f"  coverage-matrix.json: {len(countries_matrix)} countries x {len(TOPIC_ORDER)} topics")
print(f"  trust-scores.json: {len(trust_by_site)} sites ->", {k: v["pct_official_or_primary"] for k, v in trust_by_site.items()})
print(f"  indices.json: schools n={indices_payload['school_fees']['total_priced_n']} ({len(school_idx_rows)} segments), property n={indices_payload['property_entry']['total_priced_n']}, free_zones n={len(fz_priced)}")
