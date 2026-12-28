#!/usr/bin/env python3
"""
Measure canonical Infinitle network statistics from live sitemaps and the
committed Infinitle Agent search index (assets/search/meta.json), writing
assets/data/network-stats.json.

Usage:
  python3 tools/measure_network_stats.py
"""
import datetime
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "assets", "data", "network-stats.json")
META_PATH = os.path.join(ROOT, "assets", "search", "meta.json")

# 17 specialist guides + middleeastagent.com + westasia.ai = 19 network publications (+ infinitle.com hub = 20 domains)
NETWORK_SITES = [
    {"id": "dubaiite", "domain": "dubaiite.com", "kind": "specialist_guide", "topic": "Flagship UAE & Gulf guide"},
    {"id": "internationalschools", "domain": "internationalschools.ae", "kind": "specialist_guide", "topic": "International schools"},
    {"id": "finedining", "domain": "finedining.ae", "kind": "specialist_guide", "topic": "Fine dining"},
    {"id": "antiaging", "domain": "antiaging.ae", "kind": "specialist_guide", "topic": "Longevity & clinics"},
    {"id": "surgeons", "domain": "surgeons.ae", "kind": "specialist_guide", "topic": "Specialist surgeons"},
    {"id": "gulfproperty", "domain": "gulfproperty.ae", "kind": "specialist_guide", "topic": "Gulf property"},
    {"id": "uaefz", "domain": "uaefz.ae", "kind": "specialist_guide", "topic": "UAE free zones"},
    {"id": "elites", "domain": "elites.ae", "kind": "specialist_guide", "topic": "Luxury & superyachts"},
    {"id": "oldmoney", "domain": "oldmoney.ae", "kind": "specialist_guide", "topic": "Heritage & style"},
    {"id": "dubaimesh", "domain": "dubaimesh.com", "kind": "specialist_guide", "topic": "Dubai neighbourhoods"},
    {"id": "dubaiboutiques", "domain": "dubaiboutiques.com", "kind": "specialist_guide", "topic": "Dubai boutiques"},
    {"id": "dubaiguidelines", "domain": "dubaiguidelines.com", "kind": "specialist_guide", "topic": "Dubai practical guides"},
    {"id": "robos", "domain": "robos.ae", "kind": "specialist_guide", "topic": "Robotics"},
    {"id": "embodied", "domain": "embodied.ae", "kind": "specialist_guide", "topic": "Embodied intelligence"},
    {"id": "synth", "domain": "synth.ae", "kind": "specialist_guide", "topic": "Lab-grown diamonds"},
    {"id": "ai1", "domain": "ai1.ae", "kind": "specialist_guide", "topic": "UAE AI index"},
    {"id": "arabcamelracing", "domain": "arabcamelracing.com", "kind": "specialist_guide", "topic": "Camel racing"},
    {"id": "middleeastagent", "domain": "middleeastagent.com", "kind": "regional_guide", "topic": "12 Middle East country guides"},
    {"id": "westasia", "domain": "westasia.ai", "kind": "regional_guide", "topic": "21 West Asia and network country guides"},
]
HUB_SITE = {"id": "infinitle", "domain": "infinitle.com", "kind": "hub", "topic": "Network hub"}

def fetch_sitemap_counts(domain: str) -> dict:
    url = f"https://{domain}/sitemap.xml"
    req = urllib.request.Request(url, headers={"User-Agent": "InfinitleStatsBot/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", raw)
    counts = {"total": len(locs), "en": 0, "ar": 0, "fr": 0, "tr": 0, "ckb": 0}
    for u in locs:
        p = re.sub(r"^https?://[^/]+", "", u)
        if p.startswith("/ar/") or p == "/ar":
            counts["ar"] += 1
        elif p.startswith("/fr/") or p == "/fr":
            counts["fr"] += 1
        elif p.startswith("/tr/") or p == "/tr":
            counts["tr"] += 1
        elif p.startswith("/ckb/") or p == "/ckb":
            counts["ckb"] += 1
        else:
            counts["en"] += 1
    return counts

def main():
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    # Europe/Paris date (UTC+1 in winter)
    paris_now = now_utc + datetime.timedelta(hours=1)
    measured_date = paris_now.strftime("%Y-%m-%d")
    measured_date_human = paris_now.strftime("%-d %B %Y")

    with open(META_PATH, "r", encoding="utf-8") as f:
        search_meta = json.load(f)
    meta_by_id = {s["id"]: s for s in search_meta.get("sites", [])}

    sites_out = []
    totals_18 = {"total": 0, "en": 0, "ar": 0, "fr": 0, "tr": 0, "ckb": 0}
    totals_17 = {"total": 0, "en": 0, "ar": 0, "fr": 0, "tr": 0, "ckb": 0}

    for s in NETWORK_SITES:
        c = fetch_sitemap_counts(s["domain"])
        m = meta_by_id.get(s["id"], {})
        entry = {
            **s,
            "url": f"https://{s['domain']}/",
            "sitemap": f"https://{s['domain']}/sitemap.xml",
            "sitemap_pages": c,
            "indexed_pages": {
                "en": m.get("en", 0),
                "ar": m.get("ar", 0),
            },
        }
        sites_out.append(entry)
        for k in totals_18:
            totals_18[k] += c[k]
            if s["kind"] == "specialist_guide":
                totals_17[k] += c[k]

    hub_c = fetch_sitemap_counts(HUB_SITE["domain"])
    hub_m = meta_by_id.get(HUB_SITE["id"], {})
    totals_19 = {k: totals_18[k] + hub_c[k] for k in totals_18}

    data = {
        "schema_version": 1,
        "measured_date": measured_date,
        "measured_date_human": measured_date_human,
        "measured_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": {
            "specialist_guides": 17,
            "regional_guides": 1,
            "network_sites": 18,
            "hub_sites": 1,
            "total_domains": 19,
            "languages": 5,
            "language_codes": ["en", "ar", "fr", "tr", "ckb"],
            "language_labels": ["EN", "AR", "FR", "TR", "CKB"],
            "middleeast_countries": 12,
            "middleeast_topics_per_country": 17,
        },
        "sitemap_pages": {
            "network_18": totals_18,
            "specialist_17": totals_17,
            "all_19_domains": totals_19,
            "hub_infinitle": hub_c,
        },
        "search_index": {
            "built_at_utc": search_meta.get("built_at"),
            "sites_indexed": len(search_meta.get("sites", [])),
            "total_pages_all_languages": search_meta.get("total", 0),
            "en": search_meta.get("total_en", 0),
            "ar": search_meta.get("total_ar", 0),
            "fr": search_meta.get("total_fr", 0),
            "tr": search_meta.get("total_tr", 0),
            "ckb": search_meta.get("total_ckb", 0),
        },
        "hub": {
            **HUB_SITE,
            "url": "https://infinitle.com/",
            "sitemap": "https://infinitle.com/sitemap.xml",
            "sitemap_pages": hub_c,
            "indexed_pages": {"en": hub_m.get("en", 0), "ar": hub_m.get("ar", 0)},
        },
        "sites": sites_out,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Wrote {OUT_PATH}")
    print(json.dumps({
        "measured_date": data["measured_date_human"],
        "counts": data["counts"],
        "sitemap_pages": data["sitemap_pages"],
        "search_index": data["search_index"],
    }, indent=2))
    print("\nPer-site sitemap totals (5 languages):")
    for s in sites_out:
        p = s["sitemap_pages"]
        print(f"  {s['domain']:25s} total={p['total']:5d} (en={p['en']}, ar={p['ar']}, fr={p['fr']}, tr={p['tr']}, ckb={p['ckb']})")
    print(f"  {HUB_SITE['domain']:25s} total={hub_c['total']:5d} (en={hub_c['en']}, ar={hub_c['ar']}, fr={hub_c['fr']}, tr={hub_c['tr']}, ckb={hub_c['ckb']})")

if __name__ == "__main__":
    main()
