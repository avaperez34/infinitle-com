#!/usr/bin/env python3
"""
Build the static, sharded multilingual search index for Infinitle Agent.

Usage:
  # Rebuild from live sitemaps & data JSONs (default):
  python3 tools/build_search_index.py

  # Rebuild from local clones of avaperez34/<repo>:
  python3 tools/build_search_index.py --source repos --repos-dir /path/to/sites

  # Live with local repo fallback (useful if a new site's HTTPS cert is still pending):
  python3 tools/build_search_index.py --source live --fallback-repos-dir /path/to/sites

  # Rebuild only additional languages (FR, TR, CKB and any other <html lang> found),
  # preserving the existing EN and AR indexes:
  python3 tools/build_search_index.py --additional-only --workers 24

Requires only Python 3 standard library.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

FORBIDDEN_EMAILS = (
    "magmasearch@gmail.com",
    "contact@domainelysee.com",
    "contact@infinitle.com",
)

SITES = [
    {
        "id": "internationalschools",
        "name": "InternationalSchools.ae",
        "short": "Schools",
        "short_ar": "المدارس",
        "domain": "internationalschools.ae",
        "repo": "internationalschools-ae",
        "color": "#38E1FF",
        "data_json": "data/schools.json",
    },
    {
        "id": "gulfproperty",
        "name": "GulfProperty.ae",
        "short": "Property",
        "short_ar": "العقارات",
        "domain": "gulfproperty.ae",
        "repo": "gulfproperty-ae",
        "color": "#6E8BFF",
        "data_json": "data/projects.json",
    },
    {
        "id": "finedining",
        "name": "FineDining.ae",
        "short": "Dining",
        "short_ar": "المطاعم",
        "domain": "finedining.ae",
        "repo": "finedining-ae",
        "color": "#E8C26A",
        "data_json": "data/venues.json",
    },
    {
        "id": "uaefz",
        "name": "UAEFZ.ae",
        "short": "Free Zones",
        "short_ar": "المناطق الحرة",
        "domain": "uaefz.ae",
        "repo": "uaefz-ae",
        "color": "#3DDC97",
        "data_json": "data/zones.json",
    },
    {
        "id": "antiaging",
        "name": "AntiAging.ae",
        "short": "Clinics",
        "short_ar": "العيادات",
        "domain": "antiaging.ae",
        "repo": "antiaging-ae",
        "color": "#C9A2FF",
        "data_json": "data/clinics.json",
    },
    {
        "id": "surgeons",
        "name": "Surgeons.ae",
        "short": "Surgeons",
        "short_ar": "الجراحون",
        "domain": "surgeons.ae",
        "repo": "surgeons-ae",
        "color": "#FF8A7A",
        "data_json": "data/facilities.json",
    },
    {
        "id": "oldmoney",
        "name": "OldMoney.ae",
        "short": "Style",
        "short_ar": "الأناقة",
        "domain": "oldmoney.ae",
        "repo": "oldmoney-ae",
        "color": "#D9B98C",
        "data_json": "data/guides.json",
    },
    {
        "id": "elites",
        "name": "Elites.ae",
        "short": "Luxury",
        "short_ar": "الرفاهية",
        "domain": "elites.ae",
        "repo": "elites-ae",
        "color": "#EADBB8",
        "data_json": "data/providers.json",
    },
    {
        "id": "dubaimesh",
        "name": "DubaiMesh.com",
        "short": "Neighborhoods",
        "short_ar": "الأحياء",
        "domain": "dubaimesh.com",
        "repo": "dubaimesh-com",
        "color": "#C8A465",
    },
    {
        "id": "dubaiboutiques",
        "name": "DubaiBoutiques.com",
        "short": "Boutiques",
        "short_ar": "البوتيكات",
        "domain": "dubaiboutiques.com",
        "repo": "dubaiboutiques-com",
        "color": "#D8A89A",
    },
    {
        "id": "dubaiguidelines",
        "name": "DubaiGuidelines.com",
        "short": "Guidelines",
        "short_ar": "الأدلة",
        "domain": "dubaiguidelines.com",
        "repo": "dubaiguidelines-com",
        "color": "#2EC4B6",
    },
    {
        "id": "robos",
        "name": "Robos.ae",
        "short": "Robotics",
        "short_ar": "الروبوتات",
        "domain": "robos.ae",
        "repo": "robos-ae",
        "color": "#FF9F1C",
    },
    {
        "id": "embodied",
        "name": "Embodied.ae",
        "short": "Embodied AI",
        "short_ar": "الذكاء المجسّد",
        "domain": "embodied.ae",
        "repo": "embodied-ae",
        "color": "#EC4899",
    },
    {
        "id": "synth",
        "name": "Synth.ae",
        "short": "Lab Diamonds",
        "short_ar": "الألماس المخبري",
        "domain": "synth.ae",
        "repo": "synth-ae",
        "color": "#06B6D4",
    },
    {
        "id": "ai1",
        "name": "AI1.ae",
        "short": "UAE AI Index",
        "short_ar": "مؤشر الذكاء الاصطناعي",
        "domain": "ai1.ae",
        "repo": "ai1-ae",
        "color": "#818CF8",
    },
    {
        "id": "arabcamelracing",
        "name": "ArabCamelRacing.com",
        "short": "Camel Racing",
        "short_ar": "سباقات الهجن",
        "domain": "arabcamelracing.com",
        "repo": "arabcamelracing-com",
        "color": "#E5B95C",
    },
    {
        "id": "middleeastagent",
        "name": "middleeastagent.com",
        "short": "Middle East country guides",
        "short_ar": "أدلة دول الشرق الأوسط",
        "domain": "middleeastagent.com",
        "repo": "middleeastagent-com",
        "color": "#5B8DEF",
    },
    {
        "id": "dubaiite",
        "name": "dubaiite.com",
        "short": "Dubaiite",
        "short_ar": "دبيّت",
        "domain": "dubaiite.com",
        "repo": "dubaiite-com",
        "color": "#38E1FF",
    },
    {
        "id": "infinitle",
        "name": "Infinitle.com",
        "short": "Infinitle",
        "short_ar": "إنفينيتل",
        "domain": "infinitle.com",
        "repo": "infinitle-com",
        "color": "#38E1FF",
    },
]

EMIRATE_AR = {
    "dubai": "دبي",
    "abu dhabi": "أبوظبي",
    "sharjah": "الشارقة",
    "ajman": "عجمان",
    "ras al khaimah": "رأس الخيمة",
    "fujairah": "الفجيرة",
    "umm al quwain": "أم القيوين",
    "uae": "الإمارات",
}

WS_RE = re.compile(r"\s+")
BOILERPLATE_H_RE = re.compile(r"^(reserved for one partner|مخصص لشريك واحد|\d+\s+listings?)$", re.I)


def clean_text(text: str, max_len: int = 0) -> str:
    if not text:
        return ""
    t = html.unescape(str(text))
    for email in FORBIDDEN_EMAILS:
        t = re.sub(re.escape(email), "", t, flags=re.IGNORECASE)
    t = WS_RE.sub(" ", t).strip()
    if max_len and len(t) > max_len:
        cut = t[:max_len].rsplit(" ", 1)[0]
        t = (cut if len(cut) > max_len * 0.6 else t[:max_len]).rstrip(" ,;:-·|") + "…"
    return t


def item_str(x) -> str:
    if not x:
        return ""
    if isinstance(x, dict):
        for k in ("label", "value", "name", "title"):
            if x.get(k):
                return str(x[k])
        return ""
    return str(x)


def list_str(val) -> str:
    if not val:
        return ""
    if isinstance(val, list):
        parts = [item_str(x) for x in val]
        return ", ".join(p for p in parts if p)
    return item_str(val)


def emirate_ar(em: str) -> str:
    return EMIRATE_AR.get((em or "").strip().lower(), em or "")


class PageExtractor(HTMLParser):
    SKIP_TAGS = {"script", "style", "noscript", "svg", "template", "iframe"}
    CHROME_TAGS = {"nav", "header", "footer"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.title_parts: list[str] = []
        self.description = ""
        self.headings: list[str] = []
        self.body_parts: list[str] = []
        self._in_title = False
        self._heading_buf: list[str] | None = None
        self._skip_depth = 0
        self._chrome_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and attr_map.get("lang"):
            self.lang = attr_map["lang"].lower()
        if tag == "meta":
            name = attr_map.get("name", "").lower()
            prop = attr_map.get("property", "").lower()
            content = attr_map.get("content", "")
            if name == "description" and content and not self.description:
                self.description = content
            elif prop == "og:description" and content and not self.description:
                self.description = content
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag in self.CHROME_TAGS:
            self._chrome_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag == "title":
            self._in_title = True
        elif tag in ("h1", "h2", "h3") and self._chrome_depth == 0:
            self._heading_buf = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if tag in self.CHROME_TAGS and self._chrome_depth > 0:
            self._chrome_depth -= 1
            return
        if tag == "title":
            self._in_title = False
        elif tag in ("h1", "h2", "h3") and self._heading_buf is not None:
            h = clean_text(" ".join(self._heading_buf), 120)
            if h and not BOILERPLATE_H_RE.match(h) and not h.lower().startswith("reserved for one partner") and h not in self.headings:
                self.headings.append(h)
            self._heading_buf = None

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self.title_parts.append(data)
            return
        if self._chrome_depth > 0:
            return
        if self._heading_buf is not None:
            self._heading_buf.append(data)
        if len(self.body_parts) < 160:
            txt = data.strip()
            if txt:
                self.body_parts.append(txt)


def parse_sitemap_locs(xml_text: str) -> list[str]:
    locs: list[str] = []
    try:
        root = ET.fromstring(xml_text)
        for el in root.iter():
            if el.tag.endswith("loc") and el.text:
                locs.append(el.text.strip())
    except ET.ParseError:
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml_text)
    seen: set[str] = set()
    out: list[str] = []
    for u in locs:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


_FETCH_CACHE: dict[str, str | None] | None = None


def fetch_url(url: str, timeout: int = 12) -> str | None:
    if _FETCH_CACHE is not None and url in _FETCH_CACHE:
        return _FETCH_CACHE[url]
    result = _fetch_url(url, timeout)
    if _FETCH_CACHE is not None:
        _FETCH_CACHE[url] = result
    return result


def _fetch_url(url: str, timeout: int = 12) -> str | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "InfinitleSearchIndexer/1.0 (+https://infinitle.com/)",
            "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status >= 400:
                return None
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def url_to_rel_path(url: str) -> tuple[str, str, dict[str, str]]:
    parsed = urllib.parse.urlparse(url)
    path = parsed.path or "/"
    if not path.startswith("/"):
        path = "/" + path
    qs = urllib.parse.parse_qs(parsed.query)
    qmap = {k: v[0] for k, v in qs.items() if v}
    full_rel = f"{path}?{parsed.query}" if parsed.query else path
    return full_rel, path, qmap


def rel_path_to_local_file(repo_dir: Path, path_only: str) -> Path | None:
    clean = path_only.lstrip("/")
    candidates: list[Path] = []
    if not clean or clean.endswith("/"):
        candidates.append(repo_dir / clean / "index.html")
    else:
        candidates.append(repo_dir / clean)
        if not clean.endswith(".html"):
            candidates.append(repo_dir / f"{clean}.html")
            candidates.append(repo_dir / clean / "index.html")
    for c in candidates:
        if c.is_file():
            return c
    return None


def detect_lang(path_only: str, html_lang: str = "") -> str:
    if path_only == "/ar" or path_only.startswith("/ar/"):
        return "ar"
    if html_lang.startswith("ar"):
        return "ar"
    return "en"


KNOWN_EXTRA_LANGS = ("fr", "tr", "ckb")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def page_language(path_only: str, html_lang: str = "") -> str:
    code = (html_lang or "").strip().lower().replace("_", "-").split("-")[0]
    if re.fullmatch(r"[a-z]{2,3}", code or ""):
        return code
    first = path_only.strip("/").split("/")[0].lower()
    if first in KNOWN_EXTRA_LANGS or first == "ar":
        return first
    return "en"


def html_language(raw: str) -> str:
    m = re.search(r"<html\b[^>]*>", raw, flags=re.I)
    if not m:
        return ""
    l = re.search(r"\blang\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", m.group(0), flags=re.I)
    if not l:
        return ""
    return next((g for g in l.groups() if g is not None), "").lower()


def load_site_json(site: dict, use_repo: Path | None) -> dict | None:
    rel = site.get("data_json")
    if not rel:
        return None
    raw: str | None = None
    if use_repo is not None:
        p = use_repo / rel
        if p.is_file():
            raw = p.read_text(encoding="utf-8", errors="replace")
    else:
        raw = fetch_url(f"https://{site['domain']}/{rel}", timeout=15)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def build_entity_lookup(site_id: str, data: dict | None) -> tuple[dict[str, dict], dict[str, list[str]]]:
    """
    Return (entities_by_id, extra_page_keywords_by_path).
    """
    entities: dict[str, dict] = {}
    extra_kw: dict[str, list[str]] = {}
    if not data:
        return entities, extra_kw

    def add_kw(path: str, text: str) -> None:
        if not path or not text:
            return
        if not path.startswith("/"):
            path = "/" + path
        extra_kw.setdefault(path, []).append(text)

    if site_id == "internationalschools":
        for s in data.get("schools", []):
            if s.get("id"):
                entities[s["id"]] = s
    elif site_id == "gulfproperty":
        for p in data.get("projects", []):
            if p.get("id"):
                entities[p["id"]] = p
    elif site_id == "finedining":
        for v in data.get("venues", []):
            if v.get("id"):
                entities[v["id"]] = v
    elif site_id == "uaefz":
        for z in data.get("zones", []):
            if z.get("id"):
                entities[z["id"]] = z
    elif site_id == "antiaging":
        svc_map = {x[0]: x[1] for x in data.get("services", []) if isinstance(x, list) and len(x) >= 2}
        for c in data.get("clinics", []):
            if c.get("id"):
                c = dict(c)
                c["_svc_names"] = [svc_map.get(s, str(s)) for s in (c.get("services") or [])]
                entities[c["id"]] = c
    elif site_id == "surgeons":
        spec_map = {x[0]: x[1] for x in data.get("spec", []) if isinstance(x, list) and len(x) >= 2}
        for f in data.get("facilities", []):
            if f.get("id"):
                f = dict(f)
                f["_spec_names"] = [spec_map.get(s, str(s)) for s in (f.get("spec") or [])]
                entities[f["id"]] = f
    elif site_id == "elites":
        for p in data.get("providers", []):
            name = p.get("name", "")
            where = p.get("where", "")
            cat = p.get("cat", "")
            url = p.get("url", "")
            tag = f"{name} ({where})" if where else name
            if url and not url.startswith("http"):
                add_kw(url.split("#")[0], tag)
            if cat:
                add_kw(f"/{cat}.html", tag)
                add_kw(f"/ar/{cat}.html", tag)
            add_kw("/directory.html", name)
            add_kw("/ar/directory.html", name)
    elif site_id == "oldmoney":
        for pl in data.get("places", []):
            name = pl.get("name", "")
            city = pl.get("city", "")
            kind = pl.get("kind", "")
            if name:
                add_kw("/directory.html", f"{name} {city} {kind}".strip())
                add_kw("/ar/directory.html", f"{name} {city} {kind}".strip())

    return entities, extra_kw


def entity_to_record(site_id: str, item: dict, rel_url: str, lang: str) -> dict | None:
    if site_id == "internationalschools":
        name_en = item.get("name", "")
        name_ar = item.get("name_ar") or ""
        em = item.get("emirate", "")
        area = item.get("area", "")
        curr = item.get("curriculum_raw") or list_str(item.get("curricula"))
        rating = item_str(item.get("rating"))
        fees = item_str(item.get("fees"))
        grades = item.get("grades", "")
        if lang == "ar":
            title = f"{name_ar or name_en} — مدرسة دولية في {emirate_ar(em)}"
            desc = f"مدرسة دولية في {area or emirate_ar(em)}، {emirate_ar(em)}. المنهج: {curr}. التقييم: {rating}."
            kw = f"{name_en} {curr} {area} {emirate_ar(em)} مدارس دولية"
            body = f"{name_ar} {name_en}. {area}, {em}. Curriculum: {curr}. Grades: {grades}. Rating: {rating}. Fees: {fees}."
        else:
            title = f"{name_en} — International School in {em}"
            parts = [p for p in [area, em] if p]
            loc = ", ".join(parts)
            desc = f"{curr} school in {loc}." + (f" Rating: {rating}." if rating else "") + (f" Grades: {grades}." if grades else "")
            kw = f"{curr} {area} {em} {rating} international school"
            body = f"{name_en} in {loc}. Curriculum: {curr}. Grades: {grades}. Rating: {rating}. Fees: {fees}."
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 180), "h": clean_text(title, 120), "b": clean_text(body, 320)}

    if site_id == "finedining":
        name = item.get("name", "")
        em = item.get("emirate", "")
        area = item.get("area", "")
        hotel = item.get("hotel", "")
        cuisine = list_str(item.get("cuisine"))
        cats = list_str(item.get("categories"))
        dist = list_str(item.get("distinctions"))
        note = item.get("note", "")
        if lang == "ar":
            title = f"{name} — مطعم فاخر في {emirate_ar(em)}"
            desc = f"{cuisine or cats} في {area or hotel or emirate_ar(em)}، {emirate_ar(em)}." + (f" {dist}." if dist else "")
            kw = f"{name} {cuisine} {area} {hotel} {cats} {emirate_ar(em)} مطاعم فاخرة"
            body = f"{name} · {cuisine} · {area} {hotel} {em}. {dist}. {note}"
        else:
            title = f"{name} — Fine Dining in {area or em}"
            loc = ", ".join(p for p in [hotel, area, em] if p)
            desc = f"{cuisine or cats} in {loc}." + (f" {dist}." if dist else "")
            kw = f"{cuisine} {cats} {area} {hotel} {em} {dist} fine dining"
            body = f"{name} ({loc}). Cuisine: {cuisine}. Categories: {cats}. Distinctions: {dist}. {note}"
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 180), "h": clean_text(title, 120), "b": clean_text(body, 320)}

    if site_id == "gulfproperty":
        name = item.get("name", "")
        city = item.get("city", "")
        country = item.get("country", "")
        area = item.get("area", "")
        dev = item.get("developer", "")
        types = list_str(item.get("types"))
        status = item.get("status", "")
        handover = item.get("handover", "")
        note = item.get("note", "")
        if lang == "ar":
            title = f"{name} — مشروع عقاري في {emirate_ar(city) or city}"
            desc = f"تطوير {dev} في {area or city}. {types}. الحالة: {status}."
            kw = f"{name} {dev} {area} {city} {emirate_ar(city)} {types} عقارات الخليج"
            body = f"{name} by {dev} in {area}, {city}, {country}. {types}. Status: {status}. Handover: {handover}. {note}"
        else:
            title = f"{name} by {dev} — {area or city} Property"
            desc = f"{types} in {area}, {city} ({country}). Status: {status}." + (f" Handover: {handover}." if handover else "")
            kw = f"{dev} {area} {city} {country} {types} {status} property real estate"
            body = f"{name} by {dev} in {area}, {city}, {country}. Types: {types}. Status: {status}. Handover: {handover}. {note}"
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 180), "h": clean_text(title, 120), "b": clean_text(body, 320)}

    if site_id == "uaefz":
        name = item.get("name", "")
        short = item.get("short", "")
        em = item.get("emirate", "")
        focus = item.get("focus", "")
        sectors = list_str(item.get("sectors"))
        lic = list_str(item.get("licences"))
        alias = list_str(item.get("alias"))
        note = item.get("note", "")
        if lang == "ar":
            title = f"{short or name} ({name}) — منطقة حرة في {emirate_ar(em)}"
            desc = f"تأسيس شركة في {short or name}، {emirate_ar(em)}. {focus or sectors}."
            kw = f"{short} {name} {alias} {em} {emirate_ar(em)} منطقة حرة تأسيس شركات {sectors}"
            body = f"{name} ({short}), {em}. Focus: {focus}. Sectors: {sectors}. Licences: {lic}. {note}"
        else:
            title = f"{name} ({short}) — UAE Free Zone in {em}" if short and short not in name else f"{name} — UAE Free Zone in {em}"
            desc = f"{focus}. Sectors: {sectors}." if focus else f"Free zone in {em}. Sectors: {sectors}."
            kw = f"{short} {alias} {em} free zone company setup licence {sectors} {lic}"
            body = f"{name} ({short}) in {em}. Focus: {focus}. Sectors: {sectors}. Licences: {lic}. {note}"
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 200), "h": clean_text(title, 120), "b": clean_text(body, 340)}

    if site_id == "antiaging":
        name = item.get("name", "")
        em = item.get("emirate", "")
        area = item.get("area") or item.get("city") or ""
        svcs = ", ".join(item.get("_svc_names") or [])
        reg = item.get("regulator_name") or item.get("regulator") or ""
        if lang == "ar":
            title = f"{name} — عيادة تجميل في {emirate_ar(em)}"
            desc = f"عيادة مرخصة ({reg}) في {area}، {emirate_ar(em)}. الخدمات: {svcs}."
            kw = f"{name} {area} {emirate_ar(em)} {svcs} عيادة تجميل جلدية"
            body = f"{name} in {area}, {em}. Regulator: {reg}. Services: {svcs}."
        else:
            title = f"{name} — Aesthetic Clinic in {area or em}"
            desc = f"Licensed aesthetic clinic ({reg}) in {area}, {em}. Services: {svcs}."
            kw = f"{area} {em} {reg} {svcs} aesthetic anti-aging dermatology clinic"
            body = f"{name} in {area}, {em}. Regulator: {reg}. Services: {svcs}."
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 180), "h": clean_text(title, 120), "b": clean_text(body, 320)}

    if site_id == "surgeons":
        name = item.get("name", "")
        em = item.get("emirate", "")
        area = item.get("area") or item.get("city") or ""
        specs = ", ".join(item.get("_spec_names") or [])
        group = item.get("group", "")
        reg = item.get("regulator_name") or item.get("regulator") or ""
        if lang == "ar":
            title = f"{name} — مستشفى ومركز جراحة في {emirate_ar(em)}"
            desc = f"منشأة طبية مرخصة في {area}، {emirate_ar(em)}. التخصصات: {specs}."
            kw = f"{name} {group} {area} {emirate_ar(em)} {specs} جراحة مستشفى"
            body = f"{name} ({group}) in {area}, {em}. Regulator: {reg}. Specialties: {specs}."
        else:
            title = f"{name} — Surgery & Hospital in {area or em}"
            desc = f"Licensed surgical facility ({reg}) in {area}, {em}. Specialties: {specs}."
            kw = f"{group} {area} {em} {reg} {specs} surgery hospital surgeon"
            body = f"{name} ({group}) in {area}, {em}. Regulator: {reg}. Specialties: {specs}."
        return {"lang": lang, "u": rel_url, "t": clean_text(title, 120), "d": clean_text(desc, 145), "k": clean_text(kw, 180), "h": clean_text(title, 120), "b": clean_text(body, 320)}

    return None


def index_site(
    site: dict,
    source: str,
    repos_dir: Path | None,
    fallback_repos_dir: Path | None,
    root_dir: Path,
    workers: int,
) -> tuple[list[dict], list[dict], str]:
    site_id = site["id"]
    domain = site["domain"]
    repo_name = site["repo"]

    def get_repo_path(base: Path | None) -> Path | None:
        if site_id == "infinitle":
            return root_dir
        if base and (base / repo_name).is_dir():
            return base / repo_name
        return None

    use_repo: Path | None = None
    sitemap_xml: str | None = None
    method = "live"

    if source == "repos":
        use_repo = get_repo_path(repos_dir)
        if use_repo and (use_repo / "sitemap.xml").is_file():
            sitemap_xml = (use_repo / "sitemap.xml").read_text(encoding="utf-8", errors="replace")
            method = "repo"
    else:
        sitemap_xml = fetch_url(f"https://{domain}/sitemap.xml", timeout=10)
        if not sitemap_xml and fallback_repos_dir:
            use_repo = get_repo_path(fallback_repos_dir)
            if use_repo and (use_repo / "sitemap.xml").is_file():
                sitemap_xml = (use_repo / "sitemap.xml").read_text(encoding="utf-8", errors="replace")
                method = "repo-fallback"

    if not sitemap_xml:
        return [], [], "failed"

    locs = parse_sitemap_locs(sitemap_xml)
    site_json = load_site_json(site, use_repo)
    entities, extra_kw = build_entity_lookup(site_id, site_json)

    def process_loc(loc: str) -> dict | None:
        rel_url, path_only, qmap = url_to_rel_path(loc)
        if path_only.endswith("404.html"):
            return None

        lang = detect_lang(path_only)
        # If this is a data-driven detail page (?id=... or /<subdir>/<id>.html), build directly from structured data!
        item_id = qmap.get("id")
        if not item_id and entities:
            m_static = re.match(r"^(?:/ar)?/(?:school|venue|clinic|facility|zone|project)/([^/]+)\.html$", path_only)
            if m_static:
                item_id = m_static.group(1)
        if item_id and item_id in entities:
            return entity_to_record(site_id, entities[item_id], rel_url, lang)

        raw_html: str | None = None
        if use_repo is not None:
            f = rel_path_to_local_file(use_repo, path_only)
            if f:
                raw_html = f.read_text(encoding="utf-8", errors="replace")
        else:
            raw_html = fetch_url(loc, timeout=12)

        if not raw_html:
            return None

        parser = PageExtractor()
        try:
            parser.feed(raw_html)
        except Exception:
            pass

        actual_lang = page_language(path_only, parser.lang)
        if actual_lang not in ("en", "ar"):
            return None
        lang = detect_lang(path_only, parser.lang)
        title = clean_text(" ".join(parser.title_parts), 120)
        if not title and parser.headings:
            title = parser.headings[0]
        if not title:
            return None

        desc = clean_text(parser.description, 180)
        headings = parser.headings[:10]
        body_snippet = clean_text(" ".join(parser.body_parts), 360)
        if not desc:
            desc = clean_text(body_snippet, 160)

        kw_parts: list[str] = []
        title_l = title.lower()
        for h in headings[:8]:
            if h.lower() not in title_l:
                kw_parts.append(h)
        for ex in extra_kw.get(path_only, [])[:60]:
            if ex not in kw_parts:
                kw_parts.append(ex)
        kw = clean_text(" · ".join(kw_parts), 360)

        return {
            "lang": lang,
            "u": rel_url,
            "t": title,
            "d": clean_text(desc, 145),
            "k": kw,
            "h": clean_text(" · ".join(headings), 280),
            "b": body_snippet,
        }

    en_docs: list[dict] = []
    ar_docs: list[dict] = []

    if use_repo is not None:
        for loc in locs:
            rec = process_loc(loc)
            if rec:
                (ar_docs if rec["lang"] == "ar" else en_docs).append(rec)
    else:
        # In live mode, split entity URLs (instant in-memory) vs static HTML URLs (concurrent HTTP)
        static_locs = []
        for loc in locs:
            _, _, qmap = url_to_rel_path(loc)
            if qmap.get("id") and qmap["id"] in entities:
                rec = process_loc(loc)
                if rec:
                    (ar_docs if rec["lang"] == "ar" else en_docs).append(rec)
            else:
                static_locs.append(loc)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for rec in ex.map(process_loc, static_locs):
                if rec:
                    (ar_docs if rec["lang"] == "ar" else en_docs).append(rec)

    return en_docs, ar_docs, method


def build_additional_indexes(
    args: argparse.Namespace,
    site_meta_list: list[dict] | None = None,
) -> dict[str, int]:
    """Index every live page whose <html lang> is neither English nor Arabic."""
    out_root = args.root / "assets" / "search"
    if site_meta_list is None:
        base_path = out_root / "en" / "index.json"
        if not base_path.is_file():
            raise SystemExit("--additional-only requires an existing assets/search/en/index.json")
        site_meta_list = json.loads(base_path.read_text(encoding="utf-8"))["sites"]

    # Preserve the site numbering of the existing EN/AR indexes.
    by_id = {site["id"]: site for site in SITES}
    sites_meta = [dict(sm) for sm in site_meta_list]
    scan_sites: list[tuple[int, dict]] = []
    for sm in sites_meta:
        if sm["id"] in by_id:
            scan_sites.append((sm["i"], by_id[sm["id"]]))

    # dubaiite.com is part of the network; include it in language discovery.
    if not any(site["id"] == "dubaiite" for _, site in scan_sites):
        dubaiite = {
            "id": "dubaiite", "name": "dubaiite.com", "short": "dubaiite.com",
            "short_ar": "dubaiite.com", "domain": "dubaiite.com",
            "repo": "dubaiite-com", "color": "#38E1FF",
        }
        next_i = max([sm["i"] for sm in sites_meta], default=-1) + 1
        scan_sites.append((next_i, dubaiite))
        by_id["dubaiite"] = dubaiite

    failures: list[str] = []

    def scan(entry: tuple[int, dict]) -> tuple[int, dict, dict[str, list[dict]]]:
        idx, site = entry
        domain = site["domain"]
        base = f"https://{domain}"

        def repo_path(base_dir: Path | None) -> Path | None:
            if site["id"] == "infinitle":
                return args.root
            if base_dir and (base_dir / site["repo"]).is_dir():
                return base_dir / site["repo"]
            return None

        use_repo = None
        if args.source == "repos":
            use_repo = repo_path(args.repos_dir)

        def read_local_or_live(url: str) -> str | None:
            parsed = urllib.parse.urlparse(url)
            if use_repo is not None:
                f = rel_path_to_local_file(use_repo, parsed.path or "/")
                return f.read_text(encoding="utf-8", errors="replace") if f else None
            raw = fetch_url(url, timeout=20)
            if raw is None:
                raw = _fetch_url(url, timeout=20)
            return raw

        sitemap = read_local_or_live(base + "/sitemap.xml")
        if not sitemap and args.source == "live" and args.fallback_repos_dir:
            use_repo = repo_path(args.fallback_repos_dir)
            if use_repo is not None:
                sitemap = read_local_or_live(base + "/sitemap.xml")
        if not sitemap:
            failures.append(base + "/sitemap.xml")
            return idx, site, {}

        def same_site(url: str) -> str | None:
            u = urllib.parse.urljoin(base + "/", html.unescape(url))
            parsed = urllib.parse.urlparse(u)
            if parsed.netloc.lower().removeprefix("www.") != domain:
                return None
            return base + (parsed.path or "/") + (("?" + parsed.query) if parsed.query else "")

        urls: list[str] = []
        seen_maps: set[str] = set()

        def collect(xml_text: str) -> None:
            if "<sitemapindex" in xml_text:
                for child in parse_sitemap_locs(xml_text):
                    c = same_site(child)
                    if c and c not in seen_maps:
                        seen_maps.add(c)
                        body = read_local_or_live(c)
                        if body:
                            collect(body)
                        else:
                            failures.append(c)
                return
            for loc in parse_sitemap_locs(xml_text):
                u = same_site(loc)
                if u:
                    urls.append(u)
            for tag in re.findall(r"<xhtml:link\b[^>]*>", xml_text, flags=re.I):
                h = re.search(r'\bhref=["\']([^"\']+)', tag, flags=re.I)
                if h:
                    u = same_site(h.group(1))
                    if u:
                        urls.append(u)

        collect(sitemap)

        def process(url: str) -> tuple[dict | None, list[str]]:
            rel_url, path_only, _ = url_to_rel_path(url)
            if path_only.endswith("/404.html"):
                return None, []
            raw = read_local_or_live(url)
            if raw is None:
                failures.append(url)
                return None, []
            alternates = []
            for tag in re.findall(r"<link\b[^>]*>", raw, flags=re.I):
                if re.search(r'\bhreflang\s*=', tag, flags=re.I) and re.search(r'\brel=["\']alternate', tag, flags=re.I):
                    h = re.search(r'\bhref=["\']([^"\']+)', tag, flags=re.I)
                    hl = re.search(r'\bhreflang=["\']([^"\']+)', tag, flags=re.I)
                    if h and hl and page_language("/", hl.group(1)) not in ("en", "ar") and hl.group(1).lower() != "x-default":
                        u = same_site(urllib.parse.urljoin(url, h.group(1)))
                        if u:
                            alternates.append(u)
            lang = page_language(path_only, html_language(raw))
            if lang in ("en", "ar"):
                return None, alternates

            def scrub(text: str, limit: int = 0) -> str:
                return clean_text(EMAIL_RE.sub("", html.unescape(text or "")), limit)

            parser = PageExtractor()
            main_m = re.search(r"<main\b[^>]*>([\s\S]*?)</main>", raw, flags=re.I)
            try:
                parser.feed(raw)
            except Exception:
                pass
            body_parser = parser
            if main_m:
                body_parser = PageExtractor()
                try:
                    body_parser.feed(main_m.group(1))
                except Exception:
                    pass
            title = scrub(" ".join(parser.title_parts), 120)
            title = re.sub(r"\s*[|]\s*" + re.escape(domain) + r"\s*$", "", title, flags=re.I).strip()
            headings = [scrub(h) for h in (body_parser.headings or parser.headings)]
            headings = [h for h in headings if h]
            if not title and headings:
                title = headings[0]
            if not title:
                return None, alternates
            body = scrub(" ".join(body_parser.body_parts), 2200)
            desc = scrub(parser.description, 145) or scrub(body, 145)
            # The shared widget searches the master index, so include main-page
            # content (listing names etc.) in the keywords of translated pages.
            kw = scrub(" · ".join(headings[:10] + [body]), 2600)
            return {
                "lang": lang, "u": rel_url, "t": title, "d": desc, "k": kw,
                "h": scrub(" · ".join(headings[:10]), 280), "b": body,
            }, alternates

        found: dict[str, list[dict]] = {}
        seen: set[str] = set()
        todo = list(dict.fromkeys(urls))
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            while todo:
                seen.update(todo)
                following: list[str] = []
                for rec, alts in ex.map(process, todo):
                    if rec:
                        found.setdefault(rec["lang"], []).append(rec)
                    for a in alts:
                        if a not in seen and a not in following:
                            following.append(a)
                todo = following
        return idx, site, found

    # Scan sites concurrently, with each site using its own bounded pool.
    collected: dict[str, dict[int, list[dict]]] = {lang: {} for lang in KNOWN_EXTRA_LANGS}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as outer:
        for idx, site, found in outer.map(scan, scan_sites):
            print(f"[languages] {site['domain']:28s} -> " + (", ".join(f"{k.upper()}={len(v)}" for k, v in sorted(found.items())) or "EN/AR only"))
            for lang, docs in found.items():
                collected.setdefault(lang, {})[idx] = sorted(docs, key=lambda d: d["u"])
                if not any(sm["i"] == idx for sm in sites_meta):
                    sites_meta.append({
                        "i": idx, "id": site["id"], "name": site["name"],
                        "short": site["short"], "short_ar": site["short_ar"],
                        "base": f"https://{site['domain']}", "color": site["color"],
                        "en": 0, "ar": 0,
                    })

    if failures:
        for f in failures[:20]:
            print(f"ERROR: could not read {f}", file=sys.stderr)
        raise SystemExit(f"{len(failures)} pages could not be read; additional-language indexes were not written.")

    built_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    counts: dict[str, int] = {}

    def write(path: Path, payload) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    for lang in sorted(collected):
        docs = []
        lang_sites = [dict(sm) for sm in sites_meta]
        for sm in lang_sites:
            sm[lang] = len(collected[lang].get(sm["i"], []))
        for idx, site in scan_sites:
            site_docs = collected[lang].get(idx, [])
            if not site_docs:
                continue
            docs.extend([[idx, d["u"], d["t"], d["d"], d["k"]] for d in site_docs])
            write(out_root / lang / "sites" / f"{site['id']}.json",
                  [[d["u"], d["h"], d["b"]] for d in site_docs])
        write(out_root / lang / "index.json", {
            "v": 1, "lang": lang, "built": built_at, "sites": lang_sites, "docs": docs,
        })
        counts[lang] = len(docs)
        print(f"Built {lang}: {len(docs)} pages")
    return counts


def update_meta_languages(out_root: Path, counts: dict[str, int]) -> None:
    meta_path = out_root / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    languages = {"en": meta.get("total_en", 0), "ar": meta.get("total_ar", 0)}
    languages.update(counts)
    meta["languages"] = languages
    for lang, count in counts.items():
        meta["total_" + lang] = count
    meta["total"] = sum(languages.values())
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build sharded search index for Infinitle Agent")
    ap.add_argument("--source", choices=("live", "repos"), default="live")
    ap.add_argument("--repos-dir", type=Path, default=None, help="Directory containing avaperez34/<repo> clones")
    ap.add_argument("--fallback-repos-dir", type=Path, default=None, help="Fallback local repos directory when --source live")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="infinitle-com repo root")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--additional-only", action="store_true", help="Build only languages other than EN and AR, preserving existing EN/AR indexes")
    args = ap.parse_args()

    out_root = args.root / "assets" / "search"
    if args.additional_only:
        counts = build_additional_indexes(args)
        if (out_root / "meta.json").is_file():
            update_meta_languages(out_root, counts)
        return 0

    global _FETCH_CACHE
    _FETCH_CACHE = {}
    for lang in ("en", "ar"):
        (out_root / lang / "sites").mkdir(parents=True, exist_ok=True)

    site_meta_list: list[dict] = []
    master_docs: dict[str, list[list]] = {"en": [], "ar": []}

    for idx, site in enumerate(SITES):
        en_docs, ar_docs, method = index_site(
            site=site,
            source=args.source,
            repos_dir=args.repos_dir,
            fallback_repos_dir=args.fallback_repos_dir,
            root_dir=args.root,
            workers=args.workers,
        )
        site_id = site["id"]
        print(f"[{method:13s}] {site['name']:24s} -> EN={len(en_docs):4d}, AR={len(ar_docs):4d}, Total={len(en_docs)+len(ar_docs):4d}")

        site_meta_list.append({
            "i": idx,
            "id": site_id,
            "name": site["name"],
            "short": site["short"],
            "short_ar": site["short_ar"],
            "base": f"https://{site['domain']}",
            "color": site["color"],
            "en": len(en_docs),
            "ar": len(ar_docs),
        })

        for lang, docs in (("en", en_docs), ("ar", ar_docs)):
            shard = []
            for d in docs:
                master_docs[lang].append([idx, d["u"], d["t"], d["d"], d["k"]])
                shard.append([d["u"], d["h"], d["b"]])
            shard_path = out_root / lang / "sites" / f"{site_id}.json"
            shard_path.write_text(
                json.dumps(shard, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )

    built_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = {
        "version": 1,
        "built_at": built_at,
        "total_en": len(master_docs["en"]),
        "total_ar": len(master_docs["ar"]),
        "total": len(master_docs["en"]) + len(master_docs["ar"]),
        "sites": site_meta_list,
    }
    (out_root / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    for lang in ("en", "ar"):
        payload = {
            "v": 1,
            "built": built_at,
            "sites": site_meta_list,
            "docs": master_docs[lang],
        }
        p = out_root / lang / "index.json"
        p.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    additional_counts = build_additional_indexes(args, site_meta_list)
    update_meta_languages(out_root, additional_counts)
    _FETCH_CACHE = None

    en_sz = (out_root / "en" / "index.json").stat().st_size
    ar_sz = (out_root / "ar" / "index.json").stat().st_size
    total_sz = sum(f.stat().st_size for f in out_root.rglob("*.json"))
    print(f"\nBuilt {meta['total']} pages (EN={meta['total_en']}, AR={meta['total_ar']}) at {built_at}")
    print(f"Master EN index: {en_sz/1024:.1f} KB | Master AR index: {ar_sz/1024:.1f} KB | All shards+indexes: {total_sz/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
