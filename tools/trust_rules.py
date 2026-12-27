"""Shared source-classification and trust-score rules for the Infinitle network.
Canonical copy: infinitle-com/tools/trust_rules.py. Specialist sites carry an identical
copy at .github/scripts/trust_rules.py so their CI trust bars use the same rules.
"""
import datetime, glob, json, os, re, statistics
from urllib.parse import urlparse

GOV_DOMAINS = (
    ".gov.ae", ".gov.sa", ".gov.qa", ".gov.bh", ".gov.kw", ".gov.om", ".gov.eg", ".gov.jo", ".gov.tr",
    "khda.gov.ae", "adek.gov.ae", "spea.shj.ae", "dha.gov.ae", "doh.gov.ae", "mohap.gov.ae",
    "dubaistatistics.com", "dsc.gov.ae", "dmcc.ae", "difc.ae", "adgm.com", "jafza.ae", "dafz.ae",
    "ifza.com", "shams.ae", "rakez.com", "saif-zone.com", "hamriyahfreezone.ae", "dso.ae", "dwtc.com",
    "kizad.ae", "kezadgroup.com", "masdarcity.ae", "twofour54.com", "hfza.ae", "fujairahfreezone.com",
    "uaqftz.com", "afz.ae", "ajmanmedia.ae", "spcfreezone.com", "srtip.ae", "dubaicommercity.ae",
    "meydanfz.ae", "d3.ae", "dubaidesigndistrict.com", "dic.ae", "dmc.ae", "dkp.ae", "diac.ae",
    "dubaisciencepark.ae", "dubaistudiocity.ae", "dubaiproductioncity.ae", "dubaicomp.ae", "dubaigolfcity.ae",
    "dubaisouth.ae", "expo2020dubai.com", "expocitydubai.com", "dhcr.gov.ae", "dhcc.ae", "gcaa.gov.ae",
    "sca.gov.ae", "centralbank.ae", "misa.gov.sa", "qfc.qa", "qfz.gov.qa", "invest.qa"
)

SECONDARY_DOMAINS = (
    "wikipedia.org", "reuters.com", "bloomberg.com", "gulfnews.com", "khaleejtimes.com",
    "thenationalnews.com", "relocate2uae.com", "gulfconstructiononline.com", "markaz.com",
    "guide.michelin.com", "gaultmillauae.com", "factmagazines.com", "cntravellerme.com",
    "cntraveler.com", "the50.com", "timeoutdubai.com", "timeoutrasalkhaimah.com",
    "timeoutsharjah.com", "timeoutabudhabi.com", "timeout.com", "tripadvisor.com",
    "zomato.com", "bayut.com", "propertyfinder.ae", "whichschooladvisor.com", "edsarabia.com",
    "visit-ajman.ae", "aesinternational.com",
)
# Third-party commercial operators, malls and property developers. These are not the
# authority for a free zone, and a mall directory is not the restaurant's own website.
COMMERCIAL_OPERATOR_DOMAINS = (
    "emaarmalls.ae", "emaar.com", "emaarproperties.com", "thedubaimall.com",
    "thegalleria.ae", "mafmalls.com", "majidalfuttaim.com", "mallofemirates.com",
    "nakheel.com", "aldar.com", "damacproperties.com", "sobharealty.com",
    "binghatti.com", "arada.com", "modon.com", "malls.ae",
)
SOCIAL_DOMAINS = ("instagram.com", "facebook.com", "tiktok.com", "x.com", "twitter.com", "linkedin.com", "youtube.com")

DATASETS = {
    "internationalschools": ("internationalschools-ae", "data/schools.json", "schools"),
    "gulfproperty": ("gulfproperty-ae", "data/projects.json", "projects"),
    "uaefz": ("uaefz-ae", "data/zones.json", "zones"),
    "finedining": ("finedining-ae", "data/venues.json", "venues"),
    "antiaging": ("antiaging-ae", "data/clinics.json", "clinics"),
    "surgeons": ("surgeons-ae", "data/facilities.json", "facilities"),
    "elites": ("elites-ae", "data/providers.json", "providers"),
}

CONFIDENCE_RULE = (
    "Official = government/regulator domain (.gov.ae, khda.gov.ae, dha.gov.ae, dmcc.ae, etc.); "
    "Official site = primary entity/developer/brand website; "
    "Secondary = press, independent guides, Wikipedia, or a third-party commercial operator, mall or developer site that is not the entity or authority itself; "
    "Indicative = self-reported, social media only, or unconfirmed."
)

def source_host(url):
    if not isinstance(url, str) or not url.strip():
        return ""
    try:
        h = (urlparse(url.strip()).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h

def host_in(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)

def classify_url(url, fallback="Indicative", site=None):
    if not url or not isinstance(url, str):
        return fallback
    u = url.strip().lower()
    h = source_host(u)
    if not u.startswith(("http://", "https://")) or not h:
        return fallback
    if host_in(h, SECONDARY_DOMAINS):
        return "Secondary"
    if site in ("uaefz", "dubaiguidelines"):
        if host_in(h, COMMERCIAL_OPERATOR_DOMAINS) or "malls." in h or h.endswith("malls"):
            return "Secondary"
    if site == "finedining" and host_in(h, COMMERCIAL_OPERATOR_DOMAINS):
        return "Secondary"
    if host_in(h, SOCIAL_DOMAINS):
        return "Indicative"
    if site == "dubaiguidelines" and host_in(h, ("u.ae", "rta.ae", "visitdubai.com")):
        return "Official"
    if host_in(h, ("u.ae", "rak.ae", "dok.rak.ae", "arcgis.sdi.abudhabi.ae", "adafz.ae")):
        return "Official"
    for g in GOV_DOMAINS:
        if g.startswith("."):
            if h.endswith(g):
                return "Official"
        elif host_in(h, (g,)):
            return "Official"
    if re.search(r"(^|\.)gov\.[a-z]{2}$", h):
        return "Official"
    return "Official site"

def recorded_sources(r):
    out = []
    for s in r.get("sources") or []:
        if isinstance(s, str):
            out.append((s, ""))
        elif isinstance(s, dict):
            u = s.get("u") or s.get("url") or ""
            if u:
                out.append((u, s.get("l") or s.get("label") or ""))
    return out

def record_source(site, r):
    if site == "internationalschools":
        fees = r.get("fees") if isinstance(r.get("fees"), dict) else {}
        return fees.get("source") or r.get("website") or ""
    if site == "gulfproperty":
        return r.get("source") or ""
    if site == "elites":
        return r.get("url") or ""
    return r.get("website") or ""

def classify_record(site, r):
    url = record_source(site, r)
    if url:
        tier = classify_url(url, "Indicative", site)
        if r.get("secondary_source") and tier in ("Official", "Official site"):
            # The dataset itself marks this record as coming from an independent source.
            return "Secondary"
        return tier
    # No main link: use the record's first cited source, never an assumed official tier.
    sources = recorded_sources(r)
    if not sources:
        return "Indicative"
    if r.get("secondary_source"):
        return "Secondary"
    first = classify_url(sources[0][0], "Indicative", site)
    # A later citation can still be primary when it is a regulator or the entity's own publication.
    if first not in ("Official", "Official site"):
        for u, label in sources[1:]:
            t = classify_url(u, "Indicative", site)
            if site == "surgeons" and t == "Official":
                return t
            if site == "finedining" and t == "Official site":
                return t
    return first

def parse_date(value):
    if not isinstance(value, str) or not value.strip():
        return None
    v = value.strip()
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y"):
        try:
            return datetime.datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    return None

def percentage(part, total):
    if not total:
        return 0
    if part == total:
        return 100.0
    p = round(part * 100 / total, 1)
    # Never round an incomplete share up to a full 100%.
    return min(p, 99.9)

def today_paris():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Paris")).date()
    except Exception:
        return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date()

def summarize(tiers, dates, today=None):
    today = today or today_paris()
    n = len(tiers)
    gov = tiers.count("Official")
    prim = tiers.count("Official site")
    sec = tiers.count("Secondary")
    ind = n - gov - prim - sec
    known = [d for d in dates if d is not None]
    ages = [(today - d).days for d in known]
    recent = sum(1 for a in ages if 0 <= a <= 90)
    median = statistics.median(ages) if ages else None
    if isinstance(median, float) and median.is_integer():
        median = int(median)
    return {
        "records": n,
        "official_gov": gov,
        "official_site": prim,
        "secondary": sec,
        "indicative": ind,
        "pct_official_gov": percentage(gov, n),
        "pct_official_or_primary": percentage(gov + prim, n),
        "pct_checked_90d": percentage(recent, n) if known else None,
        "checked_records": len(known),
        "median_age_days": median,
        # Oldest recorded check: do not imply that every record was checked on the latest date.
        "checked_date": min(known).isoformat() if known else None,
    }

def dataset_rows(data, key):
    if isinstance(data, list):
        return data
    return data.get(key, [])

def score_dataset(site, data, today=None):
    key = DATASETS[site][2]
    rows = dataset_rows(data, key)
    meta = data.get("meta", {}) if isinstance(data, dict) else {}
    meta = meta if isinstance(meta, dict) else {}
    default = parse_date(meta.get("checked")) or (parse_date(data.get("checked")) if isinstance(data, dict) else None)
    tiers = [classify_record(site, r) for r in rows]
    dates = []
    for r in rows:
        if r.get("checked"):
            dates.append(parse_date(r.get("checked")))
        else:
            dates.append(default)
    return summarize(tiers, dates, today)

def score_guidelines(root, today=None):
    network = (
        "infinitle.com", "dubaiite.com", "elites.ae", "internationalschools.ae", "gulfproperty.ae",
        "finedining.ae", "uaefz.ae", "antiaging.ae", "surgeons.ae", "oldmoney.ae", "dubaimesh.com",
        "dubaiboutiques.com", "dubaiguidelines.com", "robos.ae", "embodied.ae", "synth.ae", "ai1.ae",
        "arabcamelracing.com", "middleeastagent.com",
    )
    tiers, dates = [], []
    for p in sorted(glob.glob(os.path.join(root, "guide", "*.html"))):
        s = open(p, encoding="utf-8").read()
        m = re.search(r"<main\b.*?</main>", s, re.S | re.I)
        body = m.group(0) if m else s
        links = re.findall(r'href=["\'](https?://[^"\']+)["\']', body, re.I)
        ts = [classify_url(u, "Indicative", "dubaiguidelines") for u in links if not host_in(source_host(u), network)]
        if not ts:
            tiers.append("Indicative")
        elif all(t == "Official" for t in ts):
            tiers.append("Official")
        elif all(t in ("Official", "Official site") for t in ts):
            tiers.append("Official site")
        elif "Secondary" in ts:
            tiers.append("Secondary")
        else:
            tiers.append("Indicative")
        dm = re.search(r"Last checked:\s*(\d{4}-\d{2}-\d{2})", body)
        dates.append(parse_date(dm.group(1)) if dm else None)
    return summarize(tiers, dates, today)
