#!/usr/bin/env python3
"""Build-time 5-language generator (EN/AR/FR/TR/CKB) for infinitle.com.
Runs during GitHub Actions Pages deploy:
1. Generates /fr/, /tr/, /ckb/ mirrors of EN pages from committed .github/scripts/i18n/{lang}.json.
2. Upgrades .lang-switch to all 5 languages (EN | عربي | FR | TR | کوردی) on all EN/AR/FR/TR/CKB pages.
3. Injects hreflang alternates (en, ar, fr, tr, ckb, x-default), canonical/og:url, and Noto Sans Arabic on ar/ckb.
4. Rewrites network & Middle East map links in /fr/, /tr/, /ckb/ to point to /{lang}/.
5. Updates sitemap.xml with all 5 languages.
"""
import hashlib, html, json, os, re
from html.parser import HTMLParser

ROOT = os.getcwd()
DOMAIN = "infinitle.com"
LANGS = [
    ("en", "EN", "English"),
    ("ar", "عربي", "العربية"),
    ("fr", "FR", "Français"),
    ("tr", "TR", "Türkçe"),
    ("ckb", "کوردی", "کوردی (سۆرانی)"),
]
NETWORK_DOMAINS = (
    "dubaiite.com", "elites.ae", "internationalschools.ae", "gulfproperty.ae",
    "finedining.ae", "uaefz.ae", "antiaging.ae", "surgeons.ae", "oldmoney.ae",
    "dubaimesh.com", "dubaiboutiques.com", "dubaiguidelines.com", "robos.ae",
    "embodied.ae", "synth.ae", "ai1.ae", "arabcamelracing.com", "middleeastagent.com",
)
SKIP_TAGS = {"script", "style", "svg", "noscript", "code", "pre"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
TRANS_ATTRS = {"title", "alt", "placeholder", "aria-label"}
ASSET_PREFIXES = ("assets/", "favicon", "network.json")

FOUNDER_COPY = {
    "fr": {
        "eyebrow": "Fondateur et équipe",
        "role": "PDG et Fondateur · Infinitle",
        "bio": "Entrepreneur en série · Parcours en philosophie et finance · 48 ans.",
        "team": "Équipe : à annoncer après la levée de fonds pré-amorçage (pre-seed).",
    },
    "tr": {
        "eyebrow": "Kurucu ve Ekip",
        "role": "CEO ve Kurucu · Infinitle",
        "bio": "Seri girişimci · Felsefe ve finans geçmişi · 48 yaşında.",
        "team": "Ekip: pre-seed yatırım turunun ardından açıklanacaktır.",
    },
    "ckb": {
        "eyebrow": "دامەزرێنەر و تیم",
        "role": "بەڕێوەبەری جێبەجێکار و دامەزرێنەر · Infinitle",
        "bio": "کارسازێکی بەردەوام · پاشخانی فەلسەفە و دارایی · ٤٨ ساڵ.",
        "team": "تیم: دوای قۆناغی وەبەرهێنانی پێش-سەرەتایی (Pre-seed) ڕادەگەیەنرێت.",
    },
}

def _key(s):
    return hashlib.md5(re.sub(r"\s+", " ", s).strip().encode("utf-8")).hexdigest()[:12]

def _tr(s, tr_map):
    if not s or not s.strip():
        return s
    m = re.match(r"^(\s*)(.*?)(\s*)$", s, re.S)
    lead, core, trail = m.group(1), m.group(2), m.group(3)
    k = _key(core)
    return (lead + tr_map[k] + trail) if k in tr_map else s

def _rewrite_url(val, lang):
    if not val:
        return val
    v = val.strip()
    if v.startswith(("mailto:", "tel:", "javascript:", "data:", "#")):
        return val
    if v.startswith(("http://", "https://")):
        for d in NETWORK_DOMAINS:
            pref = f"https://{d}/"
            if v == pref:
                return f"https://{d}/{lang}/"
            if d == "middleeastagent.com" and v.startswith(pref) and not any(v.startswith(pref + lp + "/") for lp in ("ar", "fr", "tr", "ckb", "assets")):
                return pref + lang + "/" + v[len(pref):]
        return val
    if v.startswith(ASSET_PREFIXES):
        return "../" + v
    if v.startswith("/") and not v.startswith(("//", "/assets/", "/ar/", "/fr/", "/tr/", "/ckb/", "/favicon", "/notrack/", "/network.json")):
        return f"/{lang}" + v
    return val

class _InfTranslator(HTMLParser):
    def __init__(self, tr_map, lang):
        super().__init__(convert_charrefs=True)
        self.tr_map = tr_map
        self.lang = lang
        self.skip_depth = 0
        self.out = []

    def _fmt_attrs(self, tag, attrs):
        t = tag.lower()
        d = {k.lower(): (v if v is not None else "") for k, v in attrs}
        is_meta = t == "meta" and (
            d.get("name", "").lower() in ("description", "keywords")
            or d.get("property", "").lower() in ("og:title", "og:description", "twitter:title", "twitter:description")
        )
        parts = []
        for k, v in attrs:
            kl = k.lower()
            if v is None:
                parts.append(k)
                continue
            val = html.unescape(v)
            if t == "html" and kl == "lang":
                val = self.lang
            elif t == "html" and kl == "dir":
                val = "rtl" if self.lang in ("ar", "ckb") else "ltr"
            elif is_meta and kl == "content":
                val = _tr(val, self.tr_map)
            elif kl in TRANS_ATTRS:
                val = _tr(val, self.tr_map)
            elif kl in ("href", "src", "srcset", "poster"):
                if kl == "srcset":
                    val = ", ".join((("../" + p.strip()) if p.strip().startswith("assets/") else p.strip()) for p in val.split(","))
                else:
                    val = _rewrite_url(val, self.lang)
            parts.append(f'{k}="{html.escape(val, quote=True)}"')
        return (" " + " ".join(parts)) if parts else ""

    def handle_starttag(self, tag, attrs):
        if tag.lower() in SKIP_TAGS:
            self.skip_depth += 1
        self.out.append(f"<{tag}{self._fmt_attrs(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.out.append(f"<{tag}{self._fmt_attrs(tag, attrs)}/>")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        if t not in VOID_TAGS:
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.skip_depth > 0:
            self.out.append(data)
        else:
            self.out.append(html.escape(_tr(data, self.tr_map), quote=False))

    def handle_comment(self, data):
        self.out.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.out.append(f"<!{decl}>")

def build_lang_switch(page, cur_lang):
    sub_url = "" if page == "index.html" else page
    parts = []
    for lc, label, title in LANGS:
        if lc == cur_lang:
            parts.append(f'<span lang="{lc}" aria-current="true">{label}</span>')
        else:
            href = ("/" + sub_url) if lc == "en" else (f"/{lc}/" + sub_url)
            if lc != "en" and not os.path.exists(os.path.join(ROOT, lc, page)):
                href = f"/{lc}/"
            parts.append(f'<a href="{href}" hreflang="{lc}" lang="{lc}" title="{title}">{label}</a>')
    return '<div class="lang-switch" translate="no">' + '<span class="sep">|</span>'.join(parts) + '</div>'

def build_hreflangs(page):
    sub_url = "" if page == "index.html" else page
    tags = []
    for lc, _, _ in LANGS:
        if lc == "en" or os.path.exists(os.path.join(ROOT, lc, page)):
            href = f"https://{DOMAIN}/" + ("" if lc == "en" else f"{lc}/") + sub_url
            tags.append(f'<link rel="alternate" hreflang="{lc}" href="{href}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="https://{DOMAIN}/{sub_url}">')
    return "".join(tags)

def patch_page(path, page, lang):
    h = open(path, encoding="utf-8", errors="replace").read()
    sub_url = "" if page == "index.html" else page
    canon = f"https://{DOMAIN}/" + ("" if lang == "en" else f"{lang}/") + sub_url
    h = re.sub(r'<link[^>]+rel=["\']alternate["\'][^>]+hreflang=[^>]*>', "", h, flags=re.I)
    h = re.sub(r'<link[^>]+rel=["\']canonical["\'][^>]*>', f'<link rel="canonical" href="{canon}">' + build_hreflangs(page), h, count=1, flags=re.I)
    h = re.sub(r'<meta[^>]+property=["\']og:url["\'][^>]*>', f'<meta property="og:url" content="{canon}">', h, flags=re.I)
    h = re.sub(r'<div class="lang-switch"[^>]*>.*?</div>', build_lang_switch(page, lang), h, flags=re.S | re.I)
    if lang in ("ar", "ckb") and "Noto+Sans+Arabic" not in h:
        font = '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet"><style>body{font-family:"Noto Sans Arabic",Sora,system-ui,sans-serif}</style>'
        h = h.replace("</head>", font + "\n</head>", 1)
    if lang in ("fr", "tr", "ckb"):
        h = h.replace('id="agent-app"', f'id="agent-app" data-lang="{lang}" data-search-base="../assets/search"', 1)
        h = re.sub(r'(<input[^>]+name="language"[^>]+value=")[^"]*(")', rf'\g<1>{lang}\g<2>', h)
    open(path, "w", encoding="utf-8").write(h)

def main():
    i18n_dir = os.path.join(ROOT, ".github", "scripts", "i18n")
    en_pages = sorted(f for f in os.listdir(ROOT) if f.endswith(".html") and f != "404.html" and not f.startswith("google"))
    gen_langs = []
    for lang in ("fr", "tr", "ckb"):
        jp = os.path.join(i18n_dir, f"{lang}.json")
        if not os.path.exists(jp):
            continue
        tr_map = json.load(open(jp, encoding="utf-8"))
        os.makedirs(os.path.join(ROOT, lang), exist_ok=True)
        for page in en_pages:
            raw = open(os.path.join(ROOT, page), encoding="utf-8", errors="replace").read()
            tr = _InfTranslator(tr_map, lang)
            tr.feed(raw)
            tr.close()
            out_p = os.path.join(ROOT, lang, page)
            open(out_p, "w", encoding="utf-8").write("".join(tr.out))
        gen_langs.append(lang)

    # Patch all 5 languages (lang-switch, hreflang, canonical, fonts)
    total = 0
    for page in en_pages:
        patch_page(os.path.join(ROOT, page), page, "en")
        total += 1
        for lc in ("ar", "fr", "tr", "ckb"):
            p = os.path.join(ROOT, lc, page)
            if os.path.exists(p):
                patch_page(p, page, lc)
                total += 1

    # Update sitemap.xml (preserve measured_date lastmod from assets/data/network-stats.json)
    sm_p = os.path.join(ROOT, "sitemap.xml")
    _lm = "2026-12-27"
    _sp = os.path.join(ROOT, "assets", "data", "network-stats.json")
    if os.path.exists(_sp):
        try:
            _lm = json.load(open(_sp, encoding="utf-8")).get("measured_date", _lm)
        except Exception:
            pass
    if os.path.exists(sm_p):
        sm = open(sm_p, encoding="utf-8", errors="replace").read()
        existing = set(re.findall(r"<loc>(.*?)</loc>", sm))
        extra = []
        for lc in gen_langs:
            for page in en_pages:
                if os.path.exists(os.path.join(ROOT, lc, page)):
                    u = f"https://{DOMAIN}/{lc}/" + ("" if page == "index.html" else page)
                    if u not in existing:
                        existing.add(u)
                        extra.append(f"  <url><loc>{u}</loc></url>")
        if extra and "</urlset>" in sm:
            sm = sm.replace("</urlset>", "\n".join(extra) + "\n</urlset>", 1)
            open(sm_p, "w", encoding="utf-8").write(sm)
    print(f"infinitle.com: processed {total} pages across 5 languages.")

if __name__ == "__main__":
    main()
