#!/usr/bin/env python3
"""Render coverage and index source figures from the canonical generated data."""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sync_trust_pages():
    trust = json.load(open(os.path.join(ROOT, "assets", "data", "trust-scores.json"), encoding="utf-8"))
    indices = json.load(open(os.path.join(ROOT, "assets", "data", "indices", "indices.json"), encoding="utf-8"))
    for lang in ("en", "ar"):
        prefix = "" if lang == "en" else "ar/"
        unknown = "غير مسجّل" if lang == "ar" else "Not recorded"
        p = os.path.join(ROOT, prefix + "coverage.html")
        h = open(p, encoding="utf-8").read()
        rows = []
        for site, v in trust["sites"].items():
            checked = unknown if v.get("pct_checked_90d") is None else f'{v["pct_checked_90d"]:.1f}%'
            age = "—" if v.get("median_age_days") is None else f'{v["median_age_days"]} d'
            date = v.get("checked_date") or unknown
            primary = v["official_gov"] + v["official_site"]
            rows.append(
                f'<tr><td><strong>{html.escape(site)}</strong></td><td>{v["records"]}</td>'
                f'<td>{v["pct_official_or_primary"]:.1f}% ({primary} / {v["records"]})</td>'
                f'<td>{v["pct_official_gov"]:.1f}%</td><td>{checked}</td><td>{age}</td><td>{date}</td></tr>'
            )
        tables = list(re.finditer(r'<table class="p-tbl">.*?</table>', h, re.S))
        matches = [m for m in tables if "<strong>uaefz</strong>" in m.group(0)]
        if len(matches) != 1:
            raise SystemExit(f"Trust table not found uniquely in {prefix}coverage.html")
        m = matches[0]
        table = re.sub(r"<tbody>.*?</tbody>", lambda _: "<tbody>" + "".join(rows) + "</tbody>", m.group(0), flags=re.S)
        h = h[:m.start()] + table + h[m.end():]
        rule = RULES[lang]
        h, n = re.subn(r'<p class="p-note">Official = .*?</p>', lambda _: f'<p class="p-note">{html.escape(rule, quote=False)}</p>', h, count=1, flags=re.S)
        if not n:
            # Arabic description is already translated on subsequent builds.
            h, n = re.subn(r'<p class="p-note" data-trust-rule>.*?</p>', lambda _: f'<p class="p-note" data-trust-rule>{html.escape(rule, quote=False)}</p>', h, count=1, flags=re.S)
        else:
            h = h.replace(f'<p class="p-note">{html.escape(rule, quote=False)}</p>', f'<p class="p-note" data-trust-rule>{html.escape(rule, quote=False)}</p>', 1)
        if not n:
            raise SystemExit(f"Trust description not found in {prefix}coverage.html")
        open(p, "w", encoding="utf-8").write(h)

        p = os.path.join(ROOT, prefix + "indices.html")
        h = open(p, encoding="utf-8").read()
        for anchor, key in (("school-fees", "school_fees"), ("property-entry", "property_entry"), ("free-zones", "free_zone_setup")):
            m = re.search(r'<section\b[^>]*id="' + anchor + r'".*?</section>', h, re.S)
            if not m:
                raise SystemExit(f"Index section {anchor} not found in {prefix}indices.html")
            sec = m.group(0)
            info = indices[key]
            text = info["source"]
            if lang == "ar":
                text = arabic_index_source(key, info)
            sec, n = re.subn(r'<p class="p-note">.*?</p>', lambda _: f'<p class="p-note">{html.escape(text, quote=False)}</p>', sec, count=1, flags=re.S)
            if not n:
                raise SystemExit(f"Index source not found in {prefix}indices.html: {anchor}")
            h = h[:m.start()] + sec + h[m.end():]
        open(p, "w", encoding="utf-8").write(h)

RULES = {
    "en": "Official = government/regulator domain (.gov.ae, khda.gov.ae, dha.gov.ae, dmcc.ae, etc.); Official site = primary entity/developer/brand website; Secondary = press, independent guides, Wikipedia, or a third-party commercial operator, mall or developer site that is not the entity or authority itself; Indicative = self-reported, social media only, or unconfirmed. Checked figures use only recorded check dates.",
    "ar": "رسمي = موقع حكومي أو جهة تنظيمية؛ الموقع الرسمي = الموقع الأساسي للجهة أو المطوّر أو العلامة التجارية؛ ثانوي = الصحافة أو الأدلة المستقلة أو ويكيبيديا أو موقع مشغّل تجاري أو مركز تجاري أو مطوّر ليس هو الجهة أو السلطة نفسها؛ استرشادي = بيانات ذاتية أو حسابات تواصل اجتماعي فقط أو غير مؤكدة. تعتمد أرقام الفحص على تواريخ الفحص المسجّلة فقط.",
}

def arabic_index_source(key, info):
    b = info["source_breakdown"]
    if key == "school_fees":
        base = "internationalschools.ae (بيانات الرسوم المفتوحة لدى الجهات التنظيمية وأدلة مستقلة؛ نطاقات رسوم ADEK في أبوظبي غير منشورة في الدليل المفتوح)"
    elif key == "property_entry":
        base = info["source"].split(". Sources:")[0]
    else:
        base = info["source"].split(". Sources:")[0]
    text = f'{base}. المصادر: {b["official_or_primary"]} / {b["n"]} رسمية أو أولية'
    if b["secondary"]:
        text += f'؛ {b["secondary"]} ثانوية'
    if b["indicative"]:
        text += f'؛ {b["indicative"]} استرشادية'
    return text

if __name__ == "__main__":
    sync_trust_pages()
