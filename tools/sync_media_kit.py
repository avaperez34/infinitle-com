#!/usr/bin/env python3
"""Render media kit figures from the canonical network statistics."""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def values(stats):
    c = stats["counts"]
    return {
        "network_sites": f'{c["network_sites"]:,}',
        "specialist_guides": f'{c["specialist_guides"]:,}',
        "total_domains": f'{c["total_domains"]:,}',
        "countries": f'{c["middleeast_countries"]:,}',
        "topics": f'{c["middleeast_topics_per_country"]:,}',
        "languages": f'{c["languages"]:,}',
        "sitemap_pages": f'{stats["sitemap_pages"]["network_19"]["total"]:,}',
        "indexed_pages": f'{stats["search_index"]["total_pages_all_languages"]:,}',
        "measured_date": stats["measured_date"],
    }

def sync_media_kit():
    with open(os.path.join(ROOT, "assets", "data", "network-stats.json"), encoding="utf-8") as f:
        stats = json.load(f)
    vals = values(stats)
    for lang in ("en", "ar"):
        prefix = "" if lang == "en" else "ar/"
        p = os.path.join(ROOT, prefix + "advertise.html")
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            h = f.read()

        def repl(m):
            key = m.group(3)
            if key not in vals:
                raise SystemExit(f"Unknown media kit statistic: {key}")
            return m.group(1) + html.escape(vals[key]) + m.group(5)

        h = re.sub(r'(<(b|span|time) data-mk-stat="([^"]+)"[^>]*>)(.*?)(</(?:b|span|time)>)', repl, h, flags=re.S)
        rows = []
        for s in stats["sites"]:
            domain = html.escape(s["domain"])
            by_lang = s.get("sitemap_pages") if isinstance(s.get("sitemap_pages"), dict) else {}
            has_ar = "ar" not in by_lang or bool(by_lang.get("ar"))
            href = f"https://{domain}/" + ("ar/" if lang == "ar" and has_ar else "")
            rows.append(f'<tr><td><a href="{href}" dir="ltr">{domain}</a></td><td data-mk-stat="site_{html.escape(s["id"])}" dir="ltr">{s["sitemap_pages"]["total"]:,}</td></tr>')
        h = re.sub(r'(<tbody id="mk-sites">).*?(</tbody>)', lambda m: m.group(1) + "".join(rows) + m.group(2), h, flags=re.S)
        with open(p, "w", encoding="utf-8") as f:
            f.write(h)

if __name__ == "__main__":
    sync_media_kit()
