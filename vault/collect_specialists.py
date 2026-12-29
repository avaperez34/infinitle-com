#!/usr/bin/env python3
"""Infinitle Data Vault per-specialist collector (stdlib only).
Checks registered external sources first, then the Infinitle network sites.
Appends records to vault/ledger/<date>.json; never replaces existing receipts.
External sources are limited to robots.txt and one public-page metadata request."""
import argparse, csv, datetime, hashlib, io, json, os, re, sys, threading, time
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

UA = "InfinitleVaultCollector/1.0 (+https://infinitle.com/agents.html#vault)"
BOT = "infinitlevaultcollector"
METHOD = "vault/collect_specialists.py live fetch"
EXCLUDED = ("gaminghub.ae", "polybeing.com")
SITES = {
    "INF-00": "infinitle.com", "INF-01": "dubaiite.com", "INF-02": "internationalschools.ae",
    "INF-03": "gulfproperty.ae", "INF-04": "finedining.ae", "INF-05": "uaefz.ae",
    "INF-06": "antiaging.ae", "INF-07": "surgeons.ae", "INF-08": "elites.ae",
    "INF-09": "oldmoney.ae", "INF-10": "dubaimesh.com", "INF-11": "dubaiboutiques.com",
    "INF-12": "dubaiguidelines.com", "INF-13": "robos.ae", "INF-14": "embodied.ae",
    "INF-15": "synth.ae", "INF-16": "ai1.ae", "INF-17": "arabcamelracing.com",
    "INF-18": "middleeastagent.com",
}
# Sites that publish /dataset.csv (HTTP 200 on 2026-12-29). Other network sites return 404.
DATASET_CSV_SITES = {"internationalschools.ae", "uaefz.ae", "middleeastagent.com"}
# Known public JSON endpoints; additional ones are discovered from each data page.
KNOWN_JSON = {
    "antiaging.ae": [("data/clinics.json", "clinics")],
    "elites.ae": [("data/providers.json", "providers")],
    "finedining.ae": [("data/venues.json", "venues")],
    "gulfproperty.ae": [("data/projects.json", "projects")],
    "internationalschools.ae": [("data/schools.json", "schools")],
    "oldmoney.ae": [("data/guides.json", "places")],
    "surgeons.ae": [("data/facilities.json", "facilities")],
    "uaefz.ae": [("data/zones.json", "zones")],
    "infinitle.com": [("network.json", None), ("assets/network-stats.json", None)],
}
FIELDS = ["entity_id", "agent", "country", "sector", "field", "value", "unit",
          "source_url", "source_tier", "checked_at", "method", "confidence",
          "previous_value", "change_type"]
MAX_BYTES = 20 * 1024 * 1024

def today_paris():
    return datetime.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()

def excluded(url):
    h = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
    return any(h == d or h.endswith("." + d) for d in EXCLUDED)

def origin(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme + "://" + p.netloc

def same_site(a, b):
    def norm(u):
        h = (urllib.parse.urlsplit(u).hostname or "").lower()
        return h[4:] if h.startswith("www.") else h
    return norm(a) == norm(b)

def login_url(url):
    p = urllib.parse.urlsplit(url)
    return bool(re.search(r"(^|/)(login|log-in|signin|sign-in|sign_in|auth|oauth|sso)(/|$|\.)", p.path, re.I))

def safe_redirect(current, target):
    p = urllib.parse.urlsplit(target)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        return False
    # Never downgrade HTTPS; destination robots.txt is checked before fetching a page.
    return not (urllib.parse.urlsplit(current).scheme == "https" and p.scheme != "https")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Page(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.links, self.title_parts, self.in_title = [], [], False
        self.meta = []
        try:
            self.feed(body.decode("utf-8", "replace"))
        except Exception:
            pass
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title" and not self.title_parts:
            self.in_title = True
        if tag in ("a", "link") and a.get("href"):
            self.links.append((a["href"], ""))
        if tag == "meta" and (a.get("name") or "").lower() in ("robots", BOT):
            self.meta.append((a.get("content") or "").lower())
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
    @property
    def title(self):
        return re.sub(r"\s+", " ", "".join(self.title_parts)).strip() or None

def parse_robots(text):
    groups, sitemaps = [], []
    cur = None
    in_rules = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "sitemap":
            sitemaps.append(v)
        elif k == "user-agent":
            if cur is None or in_rules:
                cur = {"agents": [], "rules": [], "delay": 0.0}
                groups.append(cur)
                in_rules = False
            cur["agents"].append(v.lower().split("/")[0].strip())
        elif k in ("allow", "disallow", "crawl-delay") and cur is not None:
            in_rules = True
            if k == "crawl-delay":
                try:
                    cur["delay"] = max(cur["delay"], float(v))
                except ValueError:
                    pass
            elif v:
                cur["rules"].append((k, v))
    specific = [g for g in groups if any(a != "*" and a and a in BOT for a in g["agents"])]
    chosen = specific or [g for g in groups if "*" in g["agents"]]
    return {
        "rules": [r for g in chosen for r in g["rules"]],
        "delay": max([g["delay"] for g in chosen] or [0.0]),
        "sitemaps": sitemaps,
    }

def robots_match(rules, url):
    p = urllib.parse.urlsplit(url)
    path = (p.path or "/") + (("?" + p.query) if p.query else "")
    best = (-1, True)
    for kind, pattern in rules:
        end = pattern.endswith("$")
        pat = pattern[:-1] if end else pattern
        rx = "^" + ".*".join(re.escape(x) for x in pat.split("*")) + ("$" if end else "")
        if re.search(rx, path):
            score = len(pattern.replace("*", "").rstrip("$"))
            allow = kind == "allow"
            if score > best[0] or (score == best[0] and allow):
                best = (score, allow)
    return best[1]

class Fetcher:
    def __init__(self, delay=1.0):
        self.delay = delay
        self.robots = {}
        self.locks = {}
        self.last = {}
        self.stopped = set()
        self.cache = {}
        self.guard = threading.RLock()
        self.requests = []

    def lock(self, url):
        h = (urllib.parse.urlsplit(url).hostname or "").lower()
        with self.guard:
            return self.locks.setdefault(h, threading.RLock())

    def raw(self, url):
        if excluded(url):
            return {"status": None, "error": "excluded domain", "url": url, "headers": {}, "body": b""}
        p = urllib.parse.urlsplit(url)
        if p.scheme not in ("http", "https") or p.username or p.password:
            return {"status": None, "error": "unsupported URL", "url": url, "headers": {}, "body": b""}
        o = origin(url)
        h = (p.hostname or "").lower()
        with self.lock(url):
            if h in self.stopped:
                return {"status": None, "error": "host stopped after access refusal or rate limit", "url": url, "headers": {}, "body": b""}
            delay = max(self.delay, self.robots.get(o, {}).get("delay", 0.0))
            if delay > 30:
                return {"status": None, "error": "crawl-delay exceeds collector limit", "url": url, "headers": {}, "body": b""}
            wait = self.last.get(h, 0) + delay - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "identity"})
            opener = urllib.request.build_opener(NoRedirect())
            try:
                try:
                    r = opener.open(req, timeout=20)
                except urllib.error.HTTPError as e:
                    r = e
                with r:
                    status = r.code
                    headers = {k.lower(): v for k, v in r.headers.items()}
                    body = r.read(MAX_BYTES + 1)
                res = {"status": status, "url": url, "headers": headers, "body": body}
                if len(body) > MAX_BYTES:
                    res.update(error="response too large", body=b"")
                if status in (429, 403, 401):
                    self.stopped.add(h)
            except Exception as e:
                res = {"status": None, "url": url, "headers": {}, "body": b"", "error": type(e).__name__ + ": " + str(e)[:200]}
            self.last[h] = time.monotonic()
            with self.guard:
                self.requests.append({"url": url, "status": res["status"]})
            return res

    def get_robots(self, url):
        o = origin(url)
        with self.lock(url):
            if o in self.robots:
                return self.robots[o]
            target = o + "/robots.txt"
            res = None
            for _ in range(5):
                res = self.raw(target)
                if res["status"] in (301, 302, 303, 307, 308) and res["headers"].get("location"):
                    nxt = urllib.parse.urljoin(target, res["headers"]["location"])
                    if excluded(nxt) or login_url(nxt) or not safe_redirect(target, nxt):
                        break
                    target = nxt
                    continue
                break
            info = {"status": res["status"], "rules": [], "delay": 0.0, "sitemaps": [], "mode": "deny"}
            if res["status"] == 200 and not res.get("error"):
                info.update(parse_robots(res["body"].decode("utf-8-sig", "replace")))
                info["mode"] = "parsed"
            elif res["status"] in (404, 410):
                info["mode"] = "absent"
            if res.get("error"):
                info["error"] = res["error"]
            self.robots[o] = info
            return info

    def allowed(self, url):
        if excluded(url):
            return False, "excluded"
        info = self.get_robots(url)
        if info["mode"] == "absent":
            return True, "allowed (robots.txt absent: HTTP %s)" % info["status"]
        if info["mode"] == "parsed":
            ok = robots_match(info["rules"], url)
            return ok, "allowed" if ok else "disallowed"
        return False, "unknown; skipped (robots.txt HTTP %s%s)" % (
            info["status"], ", " + info["error"] if info.get("error") else "")

    def get(self, url):
        with self.guard:
            cached = self.cache.get(url)
        if cached is not None:
            return cached
        target = url
        initial_robots = None
        res = None
        for _ in range(6):
            if excluded(target) or login_url(target):
                res = {"status": None, "url": target, "headers": {}, "body": b"", "error": "excluded or login URL; skipped"}
                break
            ok, why = self.allowed(target)
            if initial_robots is None:
                initial_robots = why
            if not ok:
                res = {"status": None, "url": target, "headers": {}, "body": b"", "error": "robots: " + why, "robots": why}
                break
            res = self.raw(target)
            if res["status"] in (301, 302, 303, 307, 308) and res["headers"].get("location"):
                nxt = urllib.parse.urljoin(target, res["headers"]["location"])
                if not safe_redirect(target, nxt):
                    res = dict(res, error="unsafe redirect not followed: " + origin(nxt))
                    break
                target = nxt
                continue
            break
        else:
            res = dict(res, error="too many redirects")
        res = dict(res)
        res.setdefault("robots", initial_robots)
        res["robots_status"] = self.robots.get(origin(url), {}).get("status")
        with self.guard:
            self.cache[url] = res
        return res

def is_html(res):
    ct = res["headers"].get("content-type", "").lower()
    start = res["body"][:500].lstrip().lower()
    return "html" in ct or start.startswith(b"<!doctype html") or start.startswith(b"<html")

def clean_text(s):
    if not s:
        return s
    # Public ledger must not expose email addresses.
    return re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email removed]", s)

def challenge(res, title):
    t = (title or "").lower()
    return any(x in t for x in ("just a moment", "access denied", "attention required", "captcha", "request rejected", "403 forbidden", "verify you are human")) or res["headers"].get("cf-mitigated") == "challenge"

def local(tag):
    return tag.rsplit("}", 1)[-1]

def parse_sitemap(body):
    if body[:2] == b"\x1f\x8b":
        import gzip
        body = gzip.GzipFile(fileobj=io.BytesIO(body)).read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("sitemap too large")
    root = ET.fromstring(body)
    kind = local(root.tag)
    if kind not in ("urlset", "sitemapindex"):
        raise ValueError("not a sitemap")
    child = "url" if kind == "urlset" else "sitemap"
    locs, mods = [], []
    for el in root:
        if local(el.tag) != child:
            continue
        for c in el:
            if local(c.tag) == "loc" and c.text:
                locs.append(c.text.strip())
            elif local(c.tag) == "lastmod" and c.text:
                mods.append(c.text.strip())
    return kind, locs, mods

def collect(sources, schema, date, workers=6, delay=1.0):
    f = Fetcher(delay=delay)
    report = {"date": date, "sources": [], "network": [], "problems": []}

    def maker(entity, agent, country, sector):
        out = []
        def add(field, value, unit, url, tier="entity", conf=0.95):
            out.append({"entity_id": entity, "agent": agent, "country": country, "sector": sector,
                        "field": field, "value": value, "unit": unit, "source_url": url,
                        "source_tier": tier, "checked_at": date, "method": METHOD,
                        "confidence": conf, "previous_value": None, "change_type": "baseline"})
        return out, add

    external = [s for s in sources["sources"] if not s["id"].startswith("net-") and s["id"] != "hub" and not excluded(s["url"])]

    def check_external(s):
        url = s["url"]
        res = f.get(url)
        page = Page(res["body"]) if res["status"] == 200 and res["body"] else None
        title = clean_text(page.title) if page else None
        blocked = bool(page and challenge(res, title))
        robots_ok = bool(res.get("robots") and res["robots"].startswith("allowed"))
        verified = res["status"] == 200 and robots_ok and not res.get("error") and not blocked
        verification = {
            "status": "verified" if verified else "failed",
            "http_status": res["status"],
            "robots": res.get("robots"),
            "robots_http_status": res.get("robots_status"),
        }
        if res.get("error"):
            verification["error"] = res["error"]
        if blocked:
            verification["error"] = "access challenge or denial page"
        metadata = None
        if verified:
            metadata = {
                "title": title,
                "final_url": res["url"],
                "last_modified": res["headers"].get("last-modified"),
                "etag": res["headers"].get("etag"),
                "sha256": hashlib.sha256(res["body"]).hexdigest(),
            }
        terms = []
        if page:
            for href, _ in page.links:
                if re.search(r"terms|conditions|disclaimer|copyright|legal", href, re.I):
                    full = urllib.parse.urljoin(res["url"], href)
                    if full.startswith(("http://", "https://")) and full not in terms:
                        terms.append(full)
        summary = {"id": s["id"], "url": url, "registry_status": s.get("status"), "agents": s["agents"],
                   **verification, "metadata": metadata, "terms_links": terms[:5]}
        recs = []
        for agent in s["agents"]:
            if agent not in SITES:
                continue
            out, add = maker("source-%s-%s" % (s["id"], agent), agent, s["country"], s["sector"])
            tier = s["tier"] if verified else "indicative"
            add("source_verification", verification, "check", url, tier, 0.95 if verified else 0.5)
            if metadata is not None:
                add("source_page_metadata", metadata, "metadata", url, tier, 0.95)
            recs.extend(out)
        return recs, summary

    records = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for recs, summary in pool.map(check_external, external):
            records.extend(recs)
            report["sources"].append(summary)
            print("source %s: %s HTTP %s robots=%s" % (summary["id"], summary["status"], summary["http_status"], summary["robots"]), flush=True)

    registry = {s["id"]: s for s in sources["sources"]}

    def check_site(item):
        agent, domain = item
        base = "https://" + domain + "/"
        src = registry.get("hub" if agent == "INF-00" else "net-" + domain, {})
        out, add = maker("network-site-" + domain, agent, src.get("country", "AE/region"), src.get("sector", "network"))
        info = {"agent": agent, "domain": domain, "endpoints": {}, "problems": []}

        def get(url):
            r = f.get(url)
            info["endpoints"][url] = r["status"] if not r.get("error") else {"http_status": r["status"], "error": r["error"]}
            if r.get("error") or r["status"] not in (200, 404, 410):
                info["problems"].append("%s: HTTP %s %s" % (url, r["status"], r.get("error") or ""))
            return r

        def ok(r):
            return r["status"] == 200 and not r.get("error")

        def status(field, r, url):
            # A skipped request has no measured HTTP status; keep it in the run report only.
            if r["status"] is not None:
                add(field, r["status"], "http_status", url)

        robots_url = base + "robots.txt"
        rb = f.get_robots(base)
        allowed, why = f.allowed(base)
        add("site_robots", {"http_status": rb["status"], "result": why}, "check", robots_url,
            "entity" if rb["status"] is not None else "indicative", 0.95 if rb["status"] is not None else 0.5)

        sm_url = base + "sitemap.xml"
        declared = [u for u in rb["sitemaps"] if same_site(u, base) and not excluded(u)]
        if declared:
            sm_url = declared[0]
        sm = get(sm_url)
        status("site_sitemap_http_status", sm, sm_url)
        if ok(sm):
            try:
                kind, locs, mods = parse_sitemap(sm["body"])
                if kind == "sitemapindex":
                    add("site_sitemap_index_entries", len(locs), "sitemaps", sm_url)
                    all_locs, complete = [], True
                    if len(locs) > 10:
                        complete = False
                        info["problems"].append("sitemap index has more than 10 children; total not collected")
                    else:
                        for child in locs:
                            if not same_site(child, base) or excluded(child):
                                complete = False
                                continue
                            cr = get(child)
                            if not ok(cr):
                                complete = False
                                continue
                            ck, cl, cm = parse_sitemap(cr["body"])
                            if ck != "urlset":
                                complete = False
                                continue
                            all_locs.extend(cl)
                            mods.extend(cm)
                    locs = all_locs if complete else None
                if locs is not None:
                    add("site_sitemap_urls", len(locs), "urls", sm_url)
                    if mods:
                        add("site_sitemap_latest_lastmod", max(mods), "date", sm_url)
                if sm["headers"].get("last-modified"):
                    add("site_sitemap_last_modified", sm["headers"]["last-modified"], "http_date", sm_url)
            except Exception as e:
                info["problems"].append("%s: invalid sitemap: %s" % (sm_url, e))

        data_url = base + "data.html"
        # infinitle.com has no /data.html (HTTP 404); do not probe it there.
        data = get(data_url) if domain != "infinitle.com" else {"status": None, "error": "skipped: no data page on infinitle.com"}
        data_page = None
        if data["status"] is not None:
            reachable = ok(data) and is_html(data)
            if ok(data) and not reachable:
                info["problems"].append(data_url + ": HTTP 200 but response is not HTML")
            add("site_data_page_reachable", reachable, "boolean", data_url)
            status("site_data_page_http_status", data, data_url)
            if reachable:
                data_page = Page(data["body"])
                if data["headers"].get("last-modified"):
                    add("site_data_page_last_modified", data["headers"]["last-modified"], "http_date", data_url)

        csv_url = base + "dataset.csv"
        # /dataset.csv exists only on these sites (checked 2026-12-29); elsewhere it returns HTTP 404.
        if domain in DATASET_CSV_SITES:
            cr = get(csv_url)
            status("site_dataset_csv_http_status", cr, csv_url)
        else:
            cr = {"status": None, "error": "skipped: site has no dataset.csv"}
        if ok(cr):
            try:
                if is_html(cr):
                    raise ValueError("HTTP 200 returned HTML, not CSV")
                text = cr["body"].decode("utf-8-sig")
                rows = [r for r in csv.reader(io.StringIO(text, newline="")) if r and any(c.strip() for c in r)]
                if not rows:
                    raise ValueError("empty CSV")
                add("site_dataset_csv_rows", len(rows) - 1, "rows", csv_url)
                add("site_dataset_csv_columns", len(rows[0]), "columns", csv_url)
            except Exception as e:
                info["problems"].append("%s: invalid CSV: %s" % (csv_url, e))

        endpoints = [(urllib.parse.urljoin(base, p), key) for p, key in KNOWN_JSON.get(domain, [])]
        if data_page:
            text = data["body"].decode("utf-8", "replace")
            discovered = re.findall(r"""["']((?:https?://[^"'\s<>]+|/|\.{1,2}/)?[A-Za-z0-9_./-]+\.(?:json|geojson))(?:\?[^"'\s<>]*)?["']""", text)
            for ref in discovered:
                full = urllib.parse.urljoin(data["url"], ref)
                p = urllib.parse.urlsplit(full)
                if p.scheme == "https" and same_site(full, base) and not excluded(full):
                    if full not in [e[0] for e in endpoints] and len(endpoints) < 4:
                        endpoints.append((full, None))

        for url, key in endpoints:
            r = get(url)
            path = urllib.parse.urlsplit(url).path.strip("/")
            slug = re.sub(r"[^a-zA-Z0-9]+", "_", path).strip("_")
            status("site_json_%s_http_status" % slug, r, url)
            if ok(r):
                try:
                    obj = json.loads(r["body"].decode("utf-8-sig"))
                    if key and isinstance(obj, dict) and isinstance(obj.get(key), list):
                        add("site_json_%s_%s" % (slug, key), len(obj[key]), "items", url)
                    elif isinstance(obj, list):
                        add("site_json_%s_items" % slug, len(obj), "items", url)
                    elif isinstance(obj, dict):
                        counts = {k: len(v) for k, v in obj.items() if isinstance(v, list)}
                        add("site_json_%s_structure" % slug, {"top_level_keys": len(obj), "list_lengths": counts}, "counts", url)
                    else:
                        raise ValueError("unexpected JSON structure")
                except Exception as e:
                    info["problems"].append("%s: invalid JSON: %s" % (url, e))
        return out, info

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for recs, info in pool.map(check_site, list(SITES.items())):
            records.extend(recs)
            report["network"].append(info)
            report["problems"].extend(info["problems"])
            print("site %s %s: %d records" % (info["agent"], info["domain"], len(recs)), flush=True)

    for r in records:
        validate(r, schema)
    report["request_count"] = len(f.requests)
    return records, report

def validate(r, schema):
    if set(r) != set(FIELDS):
        raise ValueError("record fields do not match: %s" % sorted(r))
    for k in schema.get("required", []):
        if k not in r:
            raise ValueError("missing " + k)
    types = {"string": str, "number": (int, float), "boolean": bool, "integer": int, "object": dict, "array": list}
    for k, v in r.items():
        if k not in schema["properties"]:
            raise ValueError("unknown schema field " + k)
        spec = schema["properties"][k]
        t = spec.get("type")
        if t in types:
            if not isinstance(v, types[t]) or (t in ("number", "integer") and isinstance(v, bool)):
                raise ValueError("invalid type for " + k)
        if "pattern" in spec and not re.search(spec["pattern"], v):
            raise ValueError("invalid pattern for " + k)
        if "enum" in spec and v not in spec["enum"]:
            raise ValueError("invalid enum for " + k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if "minimum" in spec and v < spec["minimum"] or "maximum" in spec and v > spec["maximum"]:
                raise ValueError("out of range: " + k)

def key(r):
    return (r["entity_id"], r["field"])

def apply_diff(records, previous_ledgers):
    """Compare with the most recent earlier observation of the same entity and field."""
    prev = {}
    for ledger in sorted(previous_ledgers, key=lambda x: x["date"]):
        for r in ledger["records"]:
            prev[key(r)] = r
    for r in records:
        p = prev.get(key(r))
        if p is not None:
            r["previous_value"] = p["value"]
            r["change_type"] = "unchanged" if p["value"] == r["value"] else "changed"
        else:
            r["previous_value"] = None
            r["change_type"] = "new" if previous_ledgers else "baseline"
    return records

def merge_text(original, additions, date):
    """Insert additions without rewriting any existing receipt bytes."""
    if original is None:
        return json.dumps({"name": "Infinitle Data Vault daily ledger", "date": date, "records": additions}, indent=2), list(additions)
    old = json.loads(original)
    if old.get("date") != date:
        raise ValueError("ledger date mismatch")
    seen = {key(r) for r in old["records"]}
    fresh = []
    for r in additions:
        if key(r) not in seen:
            fresh.append(r)
            seen.add(key(r))
    if not fresh:
        return original, []
    # Locate the top-level records array.
    dec = json.JSONDecoder()
    i = original.index("{") + 1
    end = None
    while i < len(original):
        while i < len(original) and original[i] in " \t\r\n,":
            i += 1
        if original[i] == "}":
            break
        name, i = dec.raw_decode(original, i)
        while original[i] in " \t\r\n":
            i += 1
        if original[i] != ":":
            raise ValueError("invalid ledger JSON")
        i += 1
        while original[i] in " \t\r\n":
            i += 1
        start = i
        _, i = dec.raw_decode(original, i)
        if name == "records":
            end = i - 1
            break
    if end is None or original[end] != "]":
        raise ValueError("records array not found")
    rendered = ",\n".join("\n".join("    " + line for line in json.dumps(r, indent=2).splitlines()) for r in fresh)
    before = original[:end].rstrip()
    merged = before + (",\n" if old["records"] else "\n") + rendered + "\n  " + original[end:]
    check = json.loads(merged)
    if check["records"][:len(old["records"])] != old["records"] or check["records"][len(old["records"]):] != fresh:
        raise ValueError("merge verification failed")
    if {k: v for k, v in check.items() if k != "records"} != {k: v for k, v in old.items() if k != "records"}:
        raise ValueError("ledger metadata changed")
    return merged, fresh

def read_text(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()

def write_atomic(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    os.replace(tmp, path)

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vault-dir", default=here, help="directory containing schema.json, sources.json and ledger/")
    ap.add_argument("--report", help="write collection details to this JSON file")
    ap.add_argument("--date", default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()
    date = args.date or today_paris()
    v = os.path.abspath(args.vault_dir)
    sources = json.loads(read_text(os.path.join(v, "sources.json")))
    schema = json.loads(read_text(os.path.join(v, "schema.json")))
    outdir = os.path.join(v, "ledger")
    os.makedirs(outdir, exist_ok=True)
    previous = []
    for name in sorted(os.listdir(outdir)):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", name) and name[:10] < date:
            previous.append(json.loads(read_text(os.path.join(outdir, name))))
    records, report = collect(sources, schema, date)
    apply_diff(records, previous)
    path = os.path.join(outdir, date + ".json")
    original = read_text(path) if os.path.exists(path) else None
    merged, fresh = merge_text(original, records, date)
    write_atomic(path, merged)
    if args.report:
        write_atomic(args.report, json.dumps(report, indent=2, ensure_ascii=False))
    print("Specialist collect %s: fetched %d, appended %d, total %d -> %s" % (
        date, len(records), len(fresh), len(json.loads(merged)["records"]), path))

if __name__ == "__main__":
    main()
