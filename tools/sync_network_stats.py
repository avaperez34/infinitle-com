#!/usr/bin/env python3
"""
Sync canonical network statistics from assets/data/network-stats.json across
all infinitle.com HTML pages, network.json, and sitemap.xml.

Run after tools/measure_network_stats.py (and automatically during GitHub Pages deploy):
  python3 tools/measure_network_stats.py
  python3 tools/sync_network_stats.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS_PATH = os.path.join(ROOT, "assets", "data", "network-stats.json")

def fmt(n: int) -> str:
    return f"{n:,}"


def refresh_index_stats(stats):
    """Derive all indexed-page statistics from the generated search index."""
    meta_path = os.path.join(ROOT, "assets", "search", "meta.json")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    languages = ("en", "ar", "fr", "tr", "ckb")
    by_id = {s["id"]: s for s in meta["sites"]}
    counts = {}
    per_site = {}
    for lang in languages:
        total = 0
        for site in meta["sites"]:
            shard = os.path.join(ROOT, "assets", "search", lang, "sites", site["id"] + ".json")
            with open(shard, "r", encoding="utf-8") as f:
                n = len(json.load(f))
            per_site[(site["id"], lang)] = n
            total += n
        counts[lang] = total

    si = dict(stats.get("search_index") or {})
    si.update({
        "built_at_utc": meta.get("built_at"),
        "sites_indexed": len(meta["sites"]),
        "total_pages_all_languages": sum(counts.values()),
        **counts,
    })
    stats["search_index"] = si
    for entry in [stats["hub"]] + stats["sites"]:
        if entry["id"] in by_id:
            entry["indexed_pages"] = {lang: per_site[(entry["id"], lang)] for lang in ("en", "ar")}

    sm = stats["sitemap_pages"]
    difference = si["total_pages_all_languages"] - sm["all_20_domains"]["total"]
    by_lang = {lang: counts[lang] - sm["all_20_domains"].get(lang, 0) for lang in languages}
    stats["index_vs_sitemap"] = {
        "indexed_pages": si["total_pages_all_languages"],
        "sitemap_pages_19": sm["network_19"]["total"],
        "sitemap_pages_20": sm["all_20_domains"]["total"],
        "difference_20": difference,
        "difference_19": si["total_pages_all_languages"] - sm["network_19"]["total"],
        "by_language": by_lang,
    }
    detail = ", ".join(f"{lang.upper()} {by_lang[lang]:+,}" for lang in languages)
    stats.setdefault("notes", {})["index_vs_sitemap_gap"] = (
        f'{si["total_pages_all_languages"]:,} indexed pages vs {sm["all_20_domains"]["total"]:,} '
        f'sitemap pages across all 20 domains ({difference:+,}); by language: {detail}. '
        f'Compared with {sm["network_19"]["total"]:,} sitemap pages across the 19 network sites: '
        f'{si["total_pages_all_languages"] - sm["network_19"]["total"]:+,}.'
    )
    return stats


def refresh_live_sitemaps(stats):
    """Refresh sitemap counts during deployment; retain stored counts if any fetch fails."""
    import concurrent.futures
    import datetime
    from zoneinfo import ZoneInfo
    from measure_network_stats import fetch_sitemap_counts

    entries = [stats["hub"]] + stats["sites"]
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=19) as ex:
            results = list(ex.map(lambda e: fetch_sitemap_counts(e["domain"]), entries))
        if any(not c.get("total") for c in results):
            raise ValueError("empty sitemap")
    except Exception as exc:
        print(f"Warning: could not refresh live sitemaps; using stored counts: {exc}")
        return stats

    for entry, counts in zip(entries, results):
        entry["sitemap_pages"] = counts
    keys = ("total", "en", "ar", "fr", "tr", "ckb")

    def total(items):
        return {k: sum(e["sitemap_pages"][k] for e in items) for k in keys}

    stats["sitemap_pages"] = {
        "network_19": total(stats["sites"]),
        "specialist_17": total([s for s in stats["sites"] if s.get("kind") == "specialist_guide"]),
        "all_20_domains": total(entries),
        "hub_infinitle": dict(stats["hub"]["sitemap_pages"]),
    }
    now = datetime.datetime.now(datetime.timezone.utc)
    paris = now.astimezone(ZoneInfo("Europe/Paris"))
    stats["measured_date"] = paris.strftime("%Y-%m-%d")
    stats["measured_date_human"] = paris.strftime("%-d %B %Y")
    stats["measured_at_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return stats


def reconciliation_text(stats, lang):
    d = stats["index_vs_sitemap"]["difference_20"]
    n = stats["counts"]["total_domains"]
    signed = f"{d:+,}" if d else "0"
    templates = {
        "en": "({d} vs sitemaps across {n} domains)",
        "ar": "({d} مقارنة بخرائط المواقع عبر {n} نطاقاً)",
        "fr": "({d} par rapport aux sitemaps des {n} domaines)",
        "tr": "({n} alan adının site haritalarına göre {d})",
        "ckb": "({d} بەراورد بە نەخشەی سایتەکانی {n} دۆمەین)",
    }
    return templates.get(lang, templates["en"]).format(d=signed, n=n)


def render_index_figures(h, stats, lang):
    """Render canonical figures into marked elements and search status lines."""
    import html
    si = stats["search_index"]
    sm = stats["sitemap_pages"]
    values = {
        "sitemap_pages_19": sm["network_19"]["total"],
        "sitemap_pages_20": sm["all_20_domains"]["total"],
        "indexed_pages_total": si["total_pages_all_languages"],
        "indexed_pages_en": si["en"],
        "indexed_pages_ar": si["ar"],
        "indexed_sites": si["sites_indexed"],
    }
    status = {
        "en": "Indexed: {total} pages across {sites} indexed domains of 20 total ( 5 languages; {n} in English) · Live search, not AI",
        "ar": "مفهرس: {total} صفحة عبر {sites} نطاقاً مفهرساً من أصل 20 ( 5 لغات؛ {n} بالعربية) · بحث مباشر بدون ذكاء اصطناعي",
        "fr": "Indexé : {total} pages sur {sites} domaines indexés sur 20 au total ( 5 langues ; {n} en français) · Recherche en direct, pas IA",
        "tr": "Dizine eklendi: toplam 20 alan adından {sites} dizine eklenmiş alanda {total} sayfa ( 5 dil; Türkçe {n}) · Canlı arama, yapay zekâ değil",
        "ckb": "پێڕستکراو: {total} پەڕە لە {sites} دۆمەینی پێڕستکراو لە کۆی 20 ( 5 زمان؛ {n} بە کوردی) · گەڕانی ڕاستەوخۆ، نەک ژیریی دەستکرد",
    }
    h = re.sub(
        r'(<span\b[^>]*\bdata-stat="index_reconciliation"[^>]*>).*?(</span>)',
        lambda m: m.group(1) + html.escape(reconciliation_text(stats, lang), quote=False) + m.group(2),
        h, flags=re.S)
    h = re.sub(
        r'(<(span|b)\b[^>]*\bdata-stat="([^"]+)"[^>]*>)([^<]*)(</\2>)',
        lambda m: m.group(1) + (fmt(values[m.group(3)]) if m.group(3) in values else m.group(4)) + m.group(5), h)
    h = re.sub(
        r'(<b\b[^>]*\bdata-mk-stat="indexed_pages"[^>]*>)[^<]*(</b>)',
        lambda m: m.group(1) + fmt(si["total_pages_all_languages"]) + m.group(2), h)
    paragraphs = {
        "en": "Figures measured from each site’s live sitemap and the Infinitle Agent index on {date}: {s18} sitemap pages across {n18} network sites in 5 languages ({s19} including infinitle.com). Infinitle Agent indexes {total} pages across {sites} indexed domains of {n19} total {rec}.",
        "ar": "الأرقام مقاسة من خريطة الموقع الحيّة لكل موقع وفهرس وكيل إنفينيتل بتاريخ {date}: {s18} صفحة عبر {n18} موقعاً بخمس لغات ({s19} شاملة infinitle.com). ويفهرس وكيل إنفينيتل {total} صفحة عبر {sites} نطاقاً مفهرساً من أصل {n19} (فهرسة westasia.ai قيد الانتظار) {rec}.",
        "fr": "Chiffres mesurés à partir du sitemap en ligne de chaque site et de l’index d’Infinitle Agent le {date} : {s18} pages dans les sitemaps de {n18} sites du réseau en 5 langues ({s19} en incluant infinitle.com). Infinitle Agent indexe {total} pages sur {sites} domaines indexés sur {n19} au total (indexation de westasia.ai en attente) {rec}.",
        "tr": "Rakamlar {date} tarihinde her sitenin canlı site haritasından ve Infinitle Agent dizininden ölçülmüştür: {n18} ağ sitesinde 5 dilde {s18} site haritası sayfası (infinitle.com dahil {s19}). Infinitle Agent, toplam {n19} alan adından {sites} dizine eklenmiş alanda {total} sayfayı dizine eklemiştir (westasia.ai dizine eklenmesi bekleniyor) {rec}.",
        "ckb": "ژمارەکان لە {date} لە نەخشەی ڕاستەوخۆی هەر سایتێک و پێڕستی Infinitle Agent وەرگیراون: {s18} پەڕە لە نەخشەی {n18} سایتی تۆڕەکە بە 5 زمان ({s19} لەگەڵ infinitle.com). Infinitle Agent {total} پەڕەی لە {sites} دۆمەینی پێڕستکراو لە کۆی {n19} پێڕست کردووە (پێڕستکردنی westasia.ai چاوەڕوانە) {rec}.",
    }
    def span(key, value):
        return '<span data-stat="' + key + '">' + html.escape(str(value), quote=False) + '</span>'
    def paragraph(m):
        if 'data-stat="index_reconciliation"' not in m.group(0):
            return m.group(0)
        date = (span("measured_date_human", stats["measured_date_human"]) if lang == "en"
                else '<span dir="ltr" data-stat="measured_date">' + stats["measured_date"] + '</span>')
        body = paragraphs[lang].format(
            date=date,
            s18=span("sitemap_pages_19", fmt(values["sitemap_pages_19"])),
            s19=span("sitemap_pages_20", fmt(values["sitemap_pages_20"])),
            total=span("indexed_pages_total", fmt(values["indexed_pages_total"])),
            n18=stats["counts"]["network_sites"],
            n19=stats["counts"]["total_domains"],
            sites=si["sites_indexed"],
            rec='<span data-stat="index_reconciliation" translate="no">' + html.escape(reconciliation_text(stats, lang), quote=False) + '</span>',
        )
        return m.group(1) + body + '</p>'
    h = re.sub(r'(<p(?:\s[^>]*)?>).*?</p>', paragraph, h, flags=re.S)
    text = status[lang].format(total=fmt(si["total_pages_all_languages"]), sites=si["sites_indexed"], n=fmt(si[lang]))
    h = re.sub(r'(<div\b[^>]*\bclass="ag-status"[^>]*>).*?(</div>)',
               lambda m: m.group(1) + html.escape(text, quote=False) + m.group(2), h, flags=re.S)
    return h


def render_all_index_figures(root, stats=None):
    from pathlib import Path
    stats = stats or load_stats()
    for lang in ("en", "ar", "fr", "tr", "ckb"):
        base = Path(root) if lang == "en" else Path(root) / lang
        for path in base.glob("*.html"):
            h = path.read_text(encoding="utf-8")
            out = render_index_figures(h, stats, lang)
            if out != h:
                path.write_text(out, encoding="utf-8")


def load_stats() -> dict:
    with open(STATS_PATH, "r", encoding="utf-8") as f:
        return refresh_index_stats(json.load(f))


def domain_has_lang(site: dict, lang: str) -> bool:
    """A domain has a language version only if its sitemap lists pages in that language (westasia.ai is English-only)."""
    if lang == "en":
        return True
    by_lang = site.get("sitemap_pages") if isinstance(site.get("sitemap_pages"), dict) else {}
    if not isinstance(by_lang, dict) or lang not in by_lang:
        return True
    return bool(by_lang.get(lang))


def sync_footer_network_list(html: str, stats: dict, ar: bool) -> str:
    items = ['<li><span class="inf-net-current" aria-current="page">infinitle.com</span></li>']
    for s in stats["sites"]:
        href = f"https://{s['domain']}/ar/" if ar and domain_has_lang(s, "ar") else f"https://{s['domain']}/"
        items.append(f'<li><a href="{href}" dir="ltr">{s["domain"]}</a></li>')
    items.append('<li><a href="https://ghost.infinitle.com/preview.html" dir="ltr">\U0001f47b ghost.infinitle.com</a></li>')
    ul = '<ul class="inf-net-list">' + "".join(items) + '</ul>'
    return re.sub(r'<ul class="inf-net-list">.*?</ul>', ul, html, flags=re.S)

def ensure_sync_script_tag(html: str, is_sub: bool) -> str:
    src = "../assets/js/network-stats-sync.js" if is_sub else "assets/js/network-stats-sync.js"
    tag = f'<script src="{src}" defer></script>'
    if "network-stats-sync.js" in html:
        return html
    return html.replace("</body>", f"{tag}\n</body>", 1)


def sync_entity_counts(html: str, stats: dict, ar: bool) -> str:
    ents = stats.get("entities") or {}
    # 1. Sync net-data tooltips
    def repl_nd(m):
        obj = json.loads(m.group(1))
        for node in obj.get("nodes", []):
            e = ents.get(node.get("id"))
            if e:
                k = "tooltip_ar" if ar else "tooltip_en"
                if k in e:
                    node["countLabel"] = e[k]
        return '<script type="application/json" id="net-data">' + json.dumps(obj, ensure_ascii=False) + '</script>'
    html = re.sub(r'<script type="application/json" id="net-data">(.*?)</script>', repl_nd, html, count=1, flags=re.S)
    # 2. Sync site cards (<div class="nums"><div><b>N</b>label</div>...) for elites & gulfproperty
    el = ents.get("elites")
    if el:
        lbl = el["card_label_ar"] if ar else el["card_label_en"]
        html = re.sub(
            r'(<span class="site-dom"[^>]*>elites\.ae</span>.*?<div class="nums"><div><b>)\d+(</b>)[^<]*(</div>)',
            lambda m: f'{m.group(1)}{el["count"]}{m.group(2)}{lbl}{m.group(3)}',
            html, count=1, flags=re.S
        )
    gp = ents.get("gulfproperty")
    if gp:
        lbl = gp["card_label_ar"] if ar else gp["card_label_en"]
        html = re.sub(
            r'(<span class="site-dom"[^>]*>gulfproperty\.ae</span>.*?<div class="nums"><div><b>)\d+(</b>)[^<]*(</div>)',
            lambda m: f'{m.group(1)}{gp["count"]}{m.group(2)}{lbl}{m.group(3)}',
            html, count=1, flags=re.S
        )
    return html

FOOTER_COVERAGE_TEMPLATES = {
    "en": "Published sitemap pages: {hub} \u00b7 Network: {network} sitemap pages \u00b7 {indexed} pages in agent search \u00b7 Measured {date}",
    "ar": "\u0635\u0641\u062d\u0627\u062a \u062e\u0631\u064a\u0637\u0629 \u0627\u0644\u0645\u0648\u0642\u0639 \u0627\u0644\u0645\u0646\u0634\u0648\u0631\u0629: {hub} \u00b7 \u0627\u0644\u0634\u0628\u0643\u0629: {network} \u0635\u0641\u062d\u0629 \u0641\u064a \u062e\u0631\u0627\u0626\u0637 \u0627\u0644\u0645\u0648\u0627\u0642\u0639 \u00b7 {indexed} \u0635\u0641\u062d\u0629 \u0641\u064a \u0628\u062d\u062b \u0627\u0644\u0648\u0643\u064a\u0644 \u00b7 \u0642\u064a\u0627\u0633 {date}",
    "fr": "Pages de sitemap publi\u00e9es : {hub} \u00b7 R\u00e9seau : {network} pages de sitemap \u00b7 {indexed} pages dans la recherche agent \u00b7 Mesur\u00e9 le {date}",
    "tr": "Yay\u0131nlanan site haritas\u0131 sayfalar\u0131: {hub} \u00b7 A\u011f: {network} site haritas\u0131 sayfas\u0131 \u00b7 arac\u0131 aramas\u0131nda {indexed} sayfa \u00b7 \u00d6l\u00e7\u00fcm {date}",
    "ckb": "\u067e\u06d5\u0695\u06d5 \u0628\u06b5\u0627\u0648\u06a9\u0631\u0627\u0648\u06d5\u06a9\u0627\u0646\u06cc \u0646\u06d5\u062e\u0634\u06d5\u06cc \u0633\u0627\u06cc\u062a: {hub} \u00b7 \u062a\u06c6\u0695: {network} \u067e\u06d5\u0695\u06d5\u06cc \u0646\u06d5\u062e\u0634\u06d5\u06cc \u0633\u0627\u06cc\u062a \u00b7 {indexed} \u067e\u06d5\u0695\u06d5 \u0644\u06d5 \u06af\u06d5\u0695\u0627\u0646\u06cc \u0628\u0631\u06cc\u06a9\u0627\u0631\u062f\u0627 \u00b7 \u067e\u06ce\u0648\u0627\u0646\u06d5 {date}",
}

def footer_coverage_html(stats, lang):
    text = FOOTER_COVERAGE_TEMPLATES.get(lang, FOOTER_COVERAGE_TEMPLATES["en"]).format(
        hub=fmt(stats["sitemap_pages"]["hub_infinitle"]["total"]),
        network=fmt(stats["sitemap_pages"]["all_20_domains"]["total"]),
        indexed=fmt(stats["search_index"]["total_pages_all_languages"]),
        date=stats["measured_date"],
    )
    return ('<div class="f-coverage" style="font-size:12px;color:var(--muted,#64748b);margin-top:8px">'
            + text + '</div>')

def apply_footer_coverage(root, stats):
    """Insert/refresh the published-pages footer line on every hub page."""
    for lang in ("en", "ar", "fr", "tr", "ckb"):
        base = root if lang == "en" else os.path.join(root, lang)
        if not os.path.isdir(base):
            continue
        cov = footer_coverage_html(stats, lang)
        for name in sorted(os.listdir(base)):
            if not name.endswith(".html") or name.startswith("google"):
                continue
            fp = os.path.join(base, name)
            h = open(fp, encoding="utf-8", errors="replace").read()
            if "f-coverage" in h:
                nh = re.sub(r'<div class="f-coverage"[^>]*>.*?</div>', cov, h, count=1, flags=re.S)
            elif "</footer>" in h:
                nh = h.replace("</footer>", cov + "</footer>", 1)
            else:
                continue
            if nh != h:
                open(fp, "w", encoding="utf-8").write(nh)


def update_index_en(stats: dict):
    path = os.path.join(ROOT, "index.html")
    with open(path, "r", encoding="utf-8") as f:
        h = f.read()

    c = stats["counts"]
    sm18 = stats["sitemap_pages"]["network_19"]
    sm19 = stats["sitemap_pages"]["all_20_domains"]
    si = stats["search_index"]
    date_h = stats["measured_date_human"]
    sites_by_domain = {s["domain"].lower(): s for s in stats["sites"]}

    # P2.12: Meta/OG/Twitter free of fast-changing counts
    desc = "Infinitle is an independent information and data network covering the UAE, the Gulf, and the wider Middle East across specialist guides and five languages. Live cross-network search today; AI agent in development."
    h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', h, count=1)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{desc}">', h, count=1)
    h = re.sub(r'<meta name="twitter:description" content="[^"]*">', f'<meta name="twitter:description" content="{desc}">', h, count=1)

    # P1.8: Clarify geographic scope in hero lead
    h = re.sub(
        r'<p class="lead">.*?</p>',
        '<p class="lead">Infinitle is a central data and knowledge network: 17 UAE and Gulf specialist guides, expanded across 12 Middle East countries via middleeastagent.com, building toward a global intelligence platform. We work with UAE and international companies.</p>',
        h, count=1, flags=re.S
    )

    # P0.1, P0.2, P0.3, P1.9: Hero 4-stat bar (all canonical from assets/data/network-stats.json, replacing "16+")
    hero_stats = (
        '<div class="stats">'
        f'<div><b class="ltr" data-stat="network_sites">{c["network_sites"]}</b><span>live network sites (17 specialist guides + middleeastagent.com + westasia.ai)</span></div>'
        f'<div><b class="ltr" data-stat="sitemap_pages_19">{fmt(sm18["total"])}</b><span>sitemap pages across 19 network sites</span></div>'
        f'<div><b class="ltr" data-stat="languages">{c["languages"]}</b><span>languages (EN · عربي · FR · TR · کوردی)</span></div>'
        f'<div><b class="ltr" data-stat="middleeast_countries">{c["middleeast_countries"]}</b><span>Middle East countries (17 topics each)</span></div>'
        '</div>'
    )
    h = re.sub(r'<div class="stats">.*?</div></div>', hero_stats + '</div>', h, count=1, flags=re.S)

    # Update net-data JSON pagesLabel for all 18 sites
    def repl_net_data(m):
        obj = json.loads(m.group(1))
        for node in obj.get("nodes", []):
            dom = re.sub(r"^https?://|/.*$", "", node.get("url", "")).lower()
            s = sites_by_domain.get(dom)
            if s:
                node["pagesLabel"] = f"{fmt(s['sitemap_pages']['total'])} pages (5 langs)"
        return '<script type="application/json" id="net-data">' + json.dumps(obj, ensure_ascii=False) + '</script>'
    h = re.sub(r'<script type="application/json" id="net-data">(.*?)</script>', repl_net_data, h, count=1, flags=re.S)

    # P0.4 & P1.6: #agent section (honest non-AI statement + canonical index numbers)
    agent_p = (
        f'<p>Live network search today; AI agent in development. Searches <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> indexed pages across <span data-stat="indexed_sites">{si["sites_indexed"]}</span> indexed domains of 20 total in <span data-stat="languages">{c["languages"]}</span> languages (<span data-stat="indexed_pages_en">{fmt(si["en"])}</span> English) — schools, property, fine dining, free zones, clinics, luxury services, robotics and 21 West Asia country guides.</p>'
    )
    h = re.sub(
        r'(<section id="agent"[\s\S]*?<h2>Ask Infinitle Agent</h2>\s*)<p>[\s\S]*?</p>',
        r'\1' + agent_p,
        h, count=1
    )
    h = h.replace(
        'aria-label="Search across all 18 Infinitle sites"',
        'aria-label="Search across 19 indexed Infinitle domains of 20 total"'
    )
    h = re.sub(
        r'<div class="ag-status" role="status" aria-live="polite">.*?</div>',
        f'<div class="ag-status" role="status" aria-live="polite">Indexed: {fmt(si["total_pages_all_languages"])} pages across {si["sites_indexed"]} indexed domains of 20 total ( 5 languages; {fmt(si["en"])} in English) · Live search, not AI</div>',
        h, count=1
    )

    # P0.4, P1.6, P1.7: Business model (3 pillars clearly separated from unifying Agent search layer)
    model_agent_html = (
        '<div class="model-divider">Unifying search layer</div>'
        '<div class="model-agent"><div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M5.6 18.4l2.8-2.8M15.6 8.4l2.8-2.8"/><circle cx="12" cy="12" r="2.5"/></svg></div>'
        f'<div><h3>Infinitle Agent</h3><p>Live cross-network search across <span data-stat="indexed_sites">{si["sites_indexed"]}</span> indexed domains of 20 total (19 network sites + infinitle.com) and <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> indexed pages in 5 languages (<span data-stat="indexed_pages_en">{fmt(si["en"])}</span> English). <strong>Live network search today; AI agent in development.</strong></p><a class="ag-inline" href="#agent">Open Infinitle Agent ↑</a></div></div>'
    )
    h = re.sub(
        r'(?:<div class="model-divider">.*?</div>\s*)?<div class="model-agent">[\s\S]*?</a></div></div>',
        model_agent_html,
        h, count=1
    )

    # P0.2, P0.3, P0.5: #network heading + date + arithmetic + all 18 cards updated
    h = re.sub(
        r'(<section id="network"[^>]*><div class="container">\s*<div class="sec-head rv"><span class="kicker">The live network</span>)<h2>.*?</h2><p>.*?</p>(</div>)',
        rf'\1<h2><span data-stat="network_sites">{c["network_sites"]}</span> live network sites (<span data-stat="specialist_guides">{c["specialist_guides"]}</span> specialist guides + middleeastagent.com + westasia.ai).</h2><p>Figures measured from each site’s live sitemap and the Infinitle Agent index on <span data-stat="measured_date_human">{date_h}</span>: <span data-stat="sitemap_pages_19">{fmt(sm18["total"])}</span> sitemap pages across 19 network sites in 5 languages (<span data-stat="sitemap_pages_20">{fmt(sm19["total"])}</span> including infinitle.com). Infinitle Agent indexes <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> pages across 20 indexed domains <span data-stat="index_reconciliation" translate="no">{reconciliation_text(stats, "en")}</span>.</p>\2',
        h, count=1, flags=re.S
    )

    # Update each of the 17 specialist site cards' page count to exact 5-language sitemap count
    for s in stats["sites"]:
        if s["id"] == "middleeastagent":
            continue
        dom = s["domain"]
        pgs = fmt(s["sitemap_pages"]["total"])
        sid = s["id"]
        # Format A: .nums card
        pat_nums = rf'(<a class="site rv" href="https://{re.escape(dom)}/"[\s\S]*?<div class="nums"><div>[\s\S]*?</div><div>)(?:<b[^>]*>[^<]*</b>[^<]*)(</div></div></a>)'
        h, n1 = re.subn(pat_nums, rf'\1<b data-stat="site_pages_{sid}">{pgs}</b>pages · 5 languages\2', h, count=1)
        if n1 == 0:
            # Format B: .site-meta card
            pat_meta = rf'(<a class="site rv" href="https://{re.escape(dom)}/"[\s\S]*?<div class="site-meta"><span class="ltr">[^<]*</span>)<span class="ltr">[^<]*</span>(</div></a>)'
            h = re.sub(pat_meta, rf'\1<span class="ltr"><b data-stat="site_pages_{sid}">{pgs}</b> pages · 5 langs</span>\2', h, count=1)

    # Update stale "bilingual" descriptions on cards to "5-language"
    h = h.replace("An independent bilingual UAE", "An independent 5-language UAE")
    h = h.replace("Independent bilingual Middle East", "Independent 5-language Middle East")

    # Add .site-meta block to the 18th card (middleeastagent.com) so all 18 cards sum to 10,364
    mea_s = sites_by_domain["middleeastagent.com"]
    mea_pgs = fmt(mea_s["sitemap_pages"]["total"])
    if 'data-stat="site_pages_middleeastagent"' not in h:
        h = re.sub(
            r'(<div class="site rv site-mea"[\s\S]*?</ul>)(\s*<div class="mena-map-wrap">)',
            rf'\1<div class="site-meta"><span class="ltr">12 countries · 17 topics</span><span class="ltr"><b data-stat="site_pages_middleeastagent">{mea_pgs}</b> pages · 5 langs</span></div>\2',
            h, count=1
        )
    else:
        h = re.sub(
            r'<b data-stat="site_pages_middleeastagent">[^<]*</b>',
            f'<b data-stat="site_pages_middleeastagent">{mea_pgs}</b>',
            h, count=1
        )

    # P1.10: Request a briefing links -> briefing.html (with contextual ?purpose=)
    h = h.replace('<a href="contact.html">Request a briefing</a>', '<a href="briefing.html">Request a briefing</a>')
    h = h.replace('<a class="hdr-cta" href="contact.html">Request a briefing</a>', '<a class="hdr-cta" href="briefing.html">Request a briefing</a>')
    h = h.replace('<a class="btn btn-p" href="contact.html">Request a briefing</a>', '<a class="btn btn-p" href="briefing.html?purpose=data">Request a briefing</a>')

    # P1.11: Unified newsletter promise
    h = re.sub(
        r'(<section class="inf-nl-sec" id="newsletter">[\s\S]*?<h2>Infinitle Network Newsletter</h2>\s*)<p>[\s\S]*?</p>',
        r'\1<p>One shared briefing across all 19 Infinitle network publications (17 specialist guides + middleeastagent.com + westasia.ai): new datasets, updated guides, and key shifts — zero spam.</p>',
        h, count=1
    )

    # P2.12: Update JSON-LD ItemList to include all 18 sites with 5 languages and no stale counts
    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Infinitle network publications",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "item": {
                    "@type": "WebSite",
                    "name": s["domain"],
                    "url": s["url"],
                    "description": s["topic"],
                    "inLanguage": ["en", "ar", "fr", "tr", "ckb"],
                },
            }
            for idx, s in enumerate(stats["sites"])
        ],
    }
    h = re.sub(
        r'<script type="application/ld+json">{"@context":"https://schema.org","@type":"ItemList"[\s\S]*?</script>',
        '<script type="application/ld+json">' + json.dumps(item_list, ensure_ascii=False) + '</script>',
        h, count=1
    )

    # Remove stale leftover "476 pages" block after mena-map-wrap
    h = re.sub(r'<div class="site-meta"><span class="ltr">12 countries · 17 topics · 476 pages</span></div>', '', h)
    # Sync canonical footer list (includes dubaiite.com through middleeastagent.com)
    h = sync_footer_network_list(h, stats, ar=False)
    h = ensure_sync_script_tag(h, False)
    h = sync_entity_counts(h, stats, ar=False)
    with open(path, "w", encoding="utf-8") as f:
        f.write(h)
    print("Updated index.html")


def update_index_ar(stats: dict):
    path = os.path.join(ROOT, "ar", "index.html")
    with open(path, "r", encoding="utf-8") as f:
        h = f.read()

    c = stats["counts"]
    sm18 = stats["sitemap_pages"]["network_19"]
    sm19 = stats["sitemap_pages"]["all_20_domains"]
    si = stats["search_index"]
    sites_by_domain = {s["domain"].lower(): s for s in stats["sites"]}

    desc = "إنفينيتل شبكة معلومات وبيانات مستقلة تغطي الإمارات والخليج والشرق الأوسط عبر أدلة متخصصة بخمس لغات. بحث مباشر عبر الشبكة اليوم؛ ووكيل ذكاء اصطناعي قيد التطوير."
    h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', h, count=1)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{desc}">', h, count=1)

    h = re.sub(
        r'<p class="lead">.*?</p>',
        '<p class="lead">إنفينيتل شبكة مركزية للبيانات والمعرفة: 17 دليلاً متخصصاً في الإمارات والخليج، ممتدة إلى 12 دولة في الشرق الأوسط عبر middleeastagent.com، نحو منصة معرفة عالمية. نعمل مع الشركات الإماراتية والدولية.</p>',
        h, count=1, flags=re.S
    )

    hero_stats = (
        '<div class="stats">'
        f'<div><b class="ltr" data-stat="network_sites">{c["network_sites"]}</b><span>موقعاً حيّاً في الشبكة (17 دليلاً + middleeastagent.com + westasia.ai)</span></div>'
        f'<div><b class="ltr" data-stat="sitemap_pages_19">{fmt(sm18["total"])}</b><span>صفحة في خرائط 19 موقعاً (5 لغات)</span></div>'
        f'<div><b class="ltr" data-stat="languages">{c["languages"]}</b><span>لغات (EN · عربي · FR · TR · کوردی)</span></div>'
        f'<div><b class="ltr" data-stat="middleeast_countries">{c["middleeast_countries"]}</b><span>دولة في الشرق الأوسط (17 موضوعاً لكل دولة)</span></div>'
        '</div>'
    )
    h = re.sub(r'<div class="stats">.*?</div></div>', hero_stats + '</div>', h, count=1, flags=re.S)

    def repl_net_data(m):
        obj = json.loads(m.group(1))
        for node in obj.get("nodes", []):
            dom = re.sub(r"^https?://|/.*$", "", node.get("url", "")).lower()
            s = sites_by_domain.get(dom)
            if s:
                node["pagesLabel"] = f"{fmt(s['sitemap_pages']['total'])} صفحة (5 لغات)"
        return '<script type="application/json" id="net-data">' + json.dumps(obj, ensure_ascii=False) + '</script>'
    h = re.sub(r'<script type="application/json" id="net-data">(.*?)</script>', repl_net_data, h, count=1, flags=re.S)

    agent_p = (
        f'<p>بحث مباشر عبر الشبكة اليوم؛ ووكيل ذكاء اصطناعي قيد التطوير. يبحث في <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> صفحة مفهرسة عبر <span data-stat="indexed_sites">{si["sites_indexed"]}</span> نطاقاً مفهرساً من أصل 20 (فهرسة westasia.ai قيد الانتظار) بخمس لغات (<span data-stat="indexed_pages_en">{fmt(si["en"])}</span> بالإنجليزية و<span data-stat="indexed_pages_ar">{fmt(si["ar"])}</span> بالعربية) — المدارس والعقارات والمطاعم والمناطق الحرة والعيادات والروبوتات و12 دولة في الشرق الأوسط.</p>'
    )
    h = re.sub(
        r'(<section id="agent"[\s\S]*?<h2>اسأل وكيل إنفينيتل</h2>\s*)<p>[\s\S]*?</p>',
        r'\1' + agent_p,
        h, count=1
    )
    h = re.sub(
        r'<div class="ag-status" role="status" aria-live="polite">.*?</div>',
        f'<div class="ag-status" role="status" aria-live="polite">مفهرس: {fmt(si["total_pages_all_languages"])} صفحة عبر {si["sites_indexed"]} نطاقاً مفهرساً من أصل 20 ( 5 لغات؛ {fmt(si["ar"])} بالعربية) · بحث مباشر بدون ذكاء اصطناعي</div>',
        h, count=1
    )

    model_agent_html = (
        '<div class="model-divider">طبقة البحث الموحّدة</div>'
        '<div class="model-agent"><div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M5.6 18.4l2.8-2.8M15.6 8.4l2.8-2.8"/><circle cx="12" cy="12" r="2.5"/></svg></div>'
        f'<div><h3>وكيل إنفينيتل</h3><p>بحث مباشر عبر <span data-stat="indexed_sites">{si["sites_indexed"]}</span> نطاقاً مفهرساً من أصل 20 (19 موقعاً في الشبكة + infinitle.com) وفي <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> صفحة مفهرسة بخمس لغات. <strong>بحث مباشر عبر الشبكة اليوم؛ ووكيل ذكاء اصطناعي قيد التطوير.</strong></p><a class="ag-inline" href="#agent">افتح وكيل إنفينيتل ↑</a></div></div>'
    )
    h = re.sub(
        r'(?:<div class="model-divider">.*?</div>\s*)?<div class="model-agent">[\s\S]*?</a></div></div>',
        model_agent_html,
        h, count=1
    )

    h = re.sub(
        r'(<section id="network"[^>]*><div class="container">\s*<div class="sec-head rv"><span class="kicker">الشبكة الحيّة</span>)<h2>.*?</h2><p>.*?</p>(</div>)',
        rf'\1<h2><span data-stat="network_sites">{c["network_sites"]}</span> موقعاً حيّاً في الشبكة (17 دليلاً متخصصاً + middleeastagent.com + westasia.ai).</h2><p>الأرقام مقاسة من خريطة الموقع الحيّة لكل موقع وفهرس وكيل إنفينيتل بتاريخ 27 ديسمبر 2026: <span data-stat="sitemap_pages_19">{fmt(sm18["total"])}</span> صفحة عبر 19 موقعاً بخمس لغات (<span data-stat="sitemap_pages_20">{fmt(sm19["total"])}</span> شاملة infinitle.com). ويفهرس وكيل إنفينيتل <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> صفحة عبر 19 نطاقاً مفهرساً من أصل 20 (فهرسة westasia.ai قيد الانتظار) <span data-stat="index_reconciliation" translate="no">{reconciliation_text(stats, "ar")}</span>.</p>\2',
        h, count=1, flags=re.S
    )

    for s in stats["sites"]:
        if s["id"] == "middleeastagent":
            continue
        dom = s["domain"]
        pgs = fmt(s["sitemap_pages"]["total"])
        sid = s["id"]
        pat_nums = rf'(<a class="site rv" href="https://{re.escape(dom)}/ar/"[\s\S]*?<div class="nums"><div>[\s\S]*?</div><div>)(?:<b[^>]*>[^<]*</b>[^<]*)(</div></div></a>)'
        h, n1 = re.subn(pat_nums, rf'\1<b data-stat="site_pages_{sid}">{pgs}</b>صفحة · 5 لغات\2', h, count=1)
        if n1 == 0:
            pat_meta = rf'(<a class="site rv" href="https://{re.escape(dom)}/ar/"[\s\S]*?<div class="site-meta"><span[^>]*>[^<]*</span>)<span[^>]*>[^<]*</span>(</div></a>)'
            h = re.sub(pat_meta, rf'\1<span class="ltr"><b data-stat="site_pages_{sid}">{pgs}</b> صفحة · 5 لغات</span>\2', h, count=1)

    mea_pgs = fmt(sites_by_domain["middleeastagent.com"]["sitemap_pages"]["total"])
    if 'data-stat="site_pages_middleeastagent"' not in h:
        h = re.sub(
            r'(<div class="site rv site-mea"[\s\S]*?</ul>)(\s*<div class="mena-map-wrap">)',
            rf'\1<div class="site-meta"><span>12 دولة · 17 موضوعاً</span><span class="ltr"><b data-stat="site_pages_middleeastagent">{mea_pgs}</b> صفحة · 5 لغات</span></div>\2',
            h, count=1
        )

    h = h.replace('<a href="contact.html">اطلب إحاطة</a>', '<a href="briefing.html">اطلب إحاطة</a>')
    h = h.replace('<a class="hdr-cta" href="contact.html">اطلب إحاطة</a>', '<a class="hdr-cta" href="briefing.html">اطلب إحاطة</a>')
    h = h.replace('<a class="btn btn-p" href="contact.html">اطلب إحاطة</a>', '<a class="btn btn-p" href="briefing.html?purpose=data">اطلب إحاطة</a>')

    # Remove stale leftover "476 صفحة" block after mena-map-wrap
    h = re.sub(r'<div class="site-meta"><span>12 دولة · 17 موضوعاً · 476 صفحة</span></div>', '', h)
    # Sync canonical footer list (includes dubaiite.com through middleeastagent.com)
    h = sync_footer_network_list(h, stats, ar=True)
    h = ensure_sync_script_tag(h, True)
    h = sync_entity_counts(h, stats, ar=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(h)
    print("Updated ar/index.html")


def update_roadmap(stats: dict, ar: bool):
    path = os.path.join(ROOT, "ar", "roadmap.html") if ar else os.path.join(ROOT, "roadmap.html")
    with open(path, "r", encoding="utf-8") as f:
        h = f.read()

    c = stats["counts"]
    si = stats["search_index"]

    if not ar:
        desc = "The Infinitle roadmap: from a Middle East network of specialist guides to a global intelligence platform. Live cross-network search today; AI agent in development."
        h = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', h, count=1)
        h = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{desc}">', h, count=1)
        agent_p = (
            f'<p>Live network search today; AI agent in development. Searches <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> indexed pages across <span data-stat="indexed_sites">{si["sites_indexed"]}</span> indexed domains of 20 total in <span data-stat="languages">{c["languages"]}</span> languages (<span data-stat="indexed_pages_en">{fmt(si["en"])}</span> English) — directly from the network index.</p>'
        )
        h = re.sub(r'(<section id="agent"[\s\S]*?<h2>Ask Infinitle Agent</h2>\s*)<p>[\s\S]*?</p>', r'\1' + agent_p, h, count=1)
        h = h.replace('aria-label="Search across all 18 Infinitle sites"', 'aria-label="Search across 19 indexed Infinitle domains of 20 total"')
        h = re.sub(
            r'<div class="ag-status" role="status" aria-live="polite">.*?</div>',
            f'<div class="ag-status" role="status" aria-live="polite">Indexed: {fmt(si["total_pages_all_languages"])} pages across {si["sites_indexed"]} indexed domains of 20 total ( 5 languages; {fmt(si["en"])} in English) · Live search, not AI</div>',
            h, count=1
        )
        h = h.replace('<a href="contact.html">Request a briefing</a>', '<a href="briefing.html?purpose=investor">Request a briefing</a>')
        h = h.replace('<a class="hdr-cta" href="contact.html">Request a briefing</a>', '<a class="hdr-cta" href="briefing.html?purpose=investor">Request a briefing</a>')
        h = h.replace('<a class="btn btn-g" href="contact.html">Request a briefing</a>', '<a class="btn btn-g" href="briefing.html?purpose=investor">Request a briefing</a>')
        h = h.replace('<a class="btn btn-p" href="contact.html">Request a briefing</a>', '<a class="btn btn-p" href="briefing.html?purpose=investor">Request a briefing</a>')
    else:
        agent_p = (
            f'<p>بحث مباشر عبر الشبكة اليوم؛ ووكيل ذكاء اصطناعي قيد التطوير. يبحث في <span data-stat="indexed_pages_total">{fmt(si["total_pages_all_languages"])}</span> صفحة مفهرسة عبر <span data-stat="indexed_sites">{si["sites_indexed"]}</span> نطاقاً مفهرساً من أصل 20 (فهرسة westasia.ai قيد الانتظار) بخمس لغات (<span data-stat="indexed_pages_ar">{fmt(si["ar"])}</span> بالعربية).</p>'
        )
        h = re.sub(r'(<section id="agent"[\s\S]*?<h2>اسأل وكيل إنفينيتل</h2>\s*)<p>[\s\S]*?</p>', r'\1' + agent_p, h, count=1)
        h = re.sub(
            r'<div class="ag-status" role="status" aria-live="polite">.*?</div>',
            f'<div class="ag-status" role="status" aria-live="polite">مفهرس: {fmt(si["total_pages_all_languages"])} صفحة عبر {si["sites_indexed"]} نطاقاً مفهرساً من أصل 20 ( 5 لغات؛ {fmt(si["ar"])} بالعربية) · بحث مباشر بدون ذكاء اصطناعي</div>',
            h, count=1
        )
        h = h.replace('<a href="contact.html">اطلب إحاطة</a>', '<a href="briefing.html?purpose=investor">اطلب إحاطة</a>')
        h = h.replace('<a class="hdr-cta" href="contact.html">اطلب إحاطة</a>', '<a class="hdr-cta" href="briefing.html?purpose=investor">اطلب إحاطة</a>')
        h = h.replace('<a class="btn btn-g" href="contact.html">اطلب إحاطة</a>', '<a class="btn btn-g" href="briefing.html?purpose=investor">اطلب إحاطة</a>')
        h = h.replace('<a class="btn btn-p" href="contact.html">اطلب إحاطة</a>', '<a class="btn btn-p" href="briefing.html?purpose=investor">اطلب إحاطة</a>')

    h = sync_footer_network_list(h, stats, ar=ar)
    h = ensure_sync_script_tag(h, ar)
    with open(path, "w", encoding="utf-8") as f:
        f.write(h)
    print(f"Updated {'ar/' if ar else ''}roadmap.html")


def update_contact_and_other_pages(stats: dict):
    # EN contact.html
    c_path = os.path.join(ROOT, "contact.html")
    with open(c_path, "r", encoding="utf-8") as f:
        h = f.read()
    h = h.replace("Contact Infinitle, the publisher of Infinitle, using the contact form.", "Contact the Infinitle editorial and operations team for general enquiries or listing corrections.")
    h = h.replace("Contact Infinitle, the publisher of Infinitle. Use the form below and we will reply to the email address you enter.", "Contact the Infinitle editorial and operations team for general enquiries or listing corrections. For data, partnerships, placements, or investor enquiries, use our dedicated briefing request page.")
    h = h.replace('"name":"Sitemap"', '"name":"Contact"')
    h = h.replace('<a href="contact.html">Request a briefing</a>', '<a href="briefing.html">Request a briefing</a>')
    h = h.replace('<a class="hdr-cta" href="contact.html">Request a briefing</a>', '<a class="hdr-cta" href="briefing.html">Request a briefing</a>')
    if "form-privacy" not in h:
        h = h.replace(
            '<button class="inf-contact-btn" type="submit">Send message</button>',
            '<button class="inf-contact-btn" type="submit">Send message</button>\n  <p class="form-privacy">Privacy: Your email address is used solely to reply to your message and is never sold or added to a mailing list. We reply within 2 business days.</p>'
        )
    if "form-alt-route" not in h:
        h = h.replace(
            '<div class="inf-contact-error" hidden role="alert"></div>',
            '<div class="inf-contact-error" hidden role="alert"></div>\n<p class="form-alt-route">Looking for a structured briefing on data, partnerships, placements, or investment? <a href="briefing.html">Request a briefing</a>.</p>'
        )
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(h)

    # AR contact.html
    ac_path = os.path.join(ROOT, "ar", "contact.html")
    with open(ac_path, "r", encoding="utf-8") as f:
        ah = f.read()
    ah = ah.replace('<a href="contact.html">اطلب إحاطة</a>', '<a href="briefing.html">اطلب إحاطة</a>')
    ah = ah.replace('<a class="hdr-cta" href="contact.html">اطلب إحاطة</a>', '<a class="hdr-cta" href="briefing.html">اطلب إحاطة</a>')
    if "form-privacy" not in ah:
        ah = re.sub(
            r'(<button class="inf-contact-btn" type="submit">[^<]*</button>)',
            r'\1\n  <p class="form-privacy">الخصوصية: يُستخدم بريدك الإلكتروني للرد على رسالتك فقط، ولا يُباع أو يُضاف إلى أي قائمة بريدية. نردّ خلال يومَي عمل.</p>',
            ah, count=1
        )
    if "form-alt-route" not in ah:
        ah = ah.replace(
            '<div class="inf-contact-error" hidden role="alert"></div>',
            '<div class="inf-contact-error" hidden role="alert"></div>\n<p class="form-alt-route">هل ترغب في إحاطة حول البيانات أو الشراكات أو المساحات الإعلانية أو الاستثمار؟ <a href="briefing.html">اطلب إحاطة</a>.</p>'
        )
    with open(ac_path, "w", encoding="utf-8") as f:
        f.write(ah)

    # advertise.html, privacy.html, sitemap.html (EN & AR): update briefing links + fix tautology in privacy.html + unify newsletter
    for rel in ["partners.html", "ar/partners.html", "editorial-policy.html", "ar/editorial-policy.html", "briefing.html", "ar/briefing.html", "contact.html", "ar/contact.html", "advertise.html", "ar/advertise.html", "privacy.html", "ar/privacy.html", "sitemap.html", "ar/sitemap.html"]:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8") as f:
            txt = f.read()
        purpose = "?purpose=placements" if "advertise.html" in rel else ""
        txt = txt.replace('<a href="contact.html">Request a briefing</a>', f'<a href="briefing.html{purpose}">Request a briefing</a>')
        txt = txt.replace('<a class="hdr-cta" href="contact.html">Request a briefing</a>', f'<a class="hdr-cta" href="briefing.html{purpose}">Request a briefing</a>')
        txt = txt.replace('<a href="contact.html">اطلب إحاطة</a>', f'<a href="briefing.html{purpose}">اطلب إحاطة</a>')
        txt = txt.replace('<a class="hdr-cta" href="contact.html">اطلب إحاطة</a>', f'<a class="hdr-cta" href="briefing.html{purpose}">اطلب إحاطة</a>')
        txt = txt.replace("Infinitle, the publisher of Infinitle", "Infinitle")
        if rel == "advertise.html":
            txt = re.sub(
                r'(<section class="inf-nl-sec" id="newsletter">[\s\S]*?<h2>Infinitle Network Newsletter</h2>\s*)<p>[\s\S]*?</p>',
                r'\1<p>One shared briefing across all 19 Infinitle network publications (17 specialist guides + middleeastagent.com + westasia.ai): new datasets, updated guides, and key shifts — zero spam.</p>',
                txt, count=1
            )
        if rel == "privacy.html":
            txt = re.sub(r'Last updated: [^<]+</p>', f'Last updated: {stats["measured_date_human"]}.</p>', txt)
        txt = sync_footer_network_list(txt, stats, ar=rel.startswith("ar/"))
        with open(p, "w", encoding="utf-8") as f:
            f.write(txt)
    print("Updated contact.html, ar/contact.html, advertise.html, privacy.html, sitemap.html")


def update_network_json(stats: dict):
    out = {
        "network": "Infinitle",
        "hub": "https://infinitle.com/",
        "measured_date": stats["measured_date"],
        "measured_at_utc": stats["measured_at_utc"],
        "counts": stats["counts"],
        "sitemap_pages_total_18_sites": stats["sitemap_pages"]["network_19"]["total"],
        "sitemap_pages_total_19_domains": stats["sitemap_pages"]["all_20_domains"]["total"],
        "search_index": stats["search_index"],
        "sites": [
            {
                "id": s["id"],
                "name": s["domain"],
                "url": s["url"],
                "arabic_url": s["url"] + "ar/" if domain_has_lang(s, "ar") else s["url"],
                "languages": [lc for lc in ("en", "ar", "fr", "tr", "ckb") if domain_has_lang(s, lc)],
                "topic": s["topic"],
                "sitemap_pages": s["sitemap_pages"]["total"],
                "sitemap_pages_by_lang": s["sitemap_pages"],
                "sitemap": s["sitemap"],
            }
            for s in stats["sites"]
        ],
    }
    with open(os.path.join(ROOT, "network.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Updated network.json")


def hub_sitemap_pages():
    """All indexable hub pages, preserving the original page order."""
    preferred = ["", "briefing.html", "roadmap.html", "advertise.html", "partners.html",
                 "editorial-policy.html", "contact.html", "privacy.html", "sitemap.html"]
    pages = list(preferred)
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".html") and name not in ("index.html", "404.html") and not name.startswith("google") and name not in pages:
            with open(os.path.join(ROOT, name), encoding="utf-8", errors="replace") as f:
                content = f.read()
            if re.search(r'<meta\b[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', content, re.I):
                continue
            pages.append(name)
    return pages

# EN-only pages: no machine-faked translations, so no FR/TR/CKB sitemap
# entries or hreflang alternates until real translations exist.
EN_ONLY_PAGES = {"agents.html"}

def sitemap_languages(pg):
    name = pg or "index.html"
    if name in EN_ONLY_PAGES:
        return ["en"]
    return [lg for lg in ("en", "ar", "fr", "tr", "ckb")
            if lg == "en" or lg in ("fr", "tr", "ckb") or os.path.exists(os.path.join(ROOT, lg, name))]

def refresh_hub_sitemap_stats(stats):
    """Count the hub sitemap that this build publishes, rather than the previous deployment."""
    counts = {"total": 0, "en": 0, "ar": 0, "fr": 0, "tr": 0, "ckb": 0}
    for pg in hub_sitemap_pages():
        for lg in sitemap_languages(pg):
            counts[lg] += 1
            counts["total"] += 1
    stats["hub"]["sitemap_pages"] = dict(counts)
    stats["sitemap_pages"]["hub_infinitle"] = dict(counts)
    stats["sitemap_pages"]["all_20_domains"] = {
        k: stats["sitemap_pages"]["network_19"][k] + counts[k] for k in counts
    }

def update_sitemap_xml(stats: dict):
    lastmod = stats["measured_date"]
    pages = hub_sitemap_pages()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    count = 0
    for pg in pages:
        langs = sitemap_languages(pg)
        for lg in langs:
            loc = f"https://infinitle.com/{pg}" if lg == "en" else f"https://infinitle.com/{lg}/{pg}"
            alts = "".join(
                f'<xhtml:link rel="alternate" hreflang="{al}" href="https://infinitle.com/{"" if al=="en" else al+"/"}{pg}"/>'
                for al in langs
            ) + f'<xhtml:link rel="alternate" hreflang="x-default" href="https://infinitle.com/{pg}"/>'
            lines.append(f'<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod>{alts}</url>')
            count += 1
    lines.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Updated sitemap.xml ({count} URLs, lastmod={lastmod})")

def main():
    with open(STATS_PATH, "r", encoding="utf-8") as f:
        stats = json.load(f)
    if os.environ.get("GITHUB_ACTIONS") == "true" or "--refresh-sitemaps" in __import__("sys").argv:
        refresh_live_sitemaps(stats)
    refresh_hub_sitemap_stats(stats)
    refresh_index_stats(stats)
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
        f.write("\n")
    from sync_trust_pages import sync_trust_pages
    sync_trust_pages()
    update_index_en(stats)
    update_index_ar(stats)
    update_roadmap(stats, ar=False)
    update_roadmap(stats, ar=True)
    update_contact_and_other_pages(stats)
    from sync_media_kit import sync_media_kit
    sync_media_kit()
    render_all_index_figures(ROOT, stats)
    apply_footer_coverage(ROOT, stats)
    update_network_json(stats)
    update_sitemap_xml(stats)
    # Design A (Country Atlas) homepages survive a stats sync too.
    _atlas_dir = os.path.join(ROOT, ".github", "scripts")
    if os.path.exists(os.path.join(_atlas_dir, "atlas_home.py")):
        import sys as _atlas_sys
        if _atlas_dir not in _atlas_sys.path:
            _atlas_sys.path.insert(0, _atlas_dir)
        from atlas_home import apply_atlas_home
        apply_atlas_home(ROOT)
    print("Done syncing canonical stats across infinitle.com.")

if __name__ == "__main__":
    main()
