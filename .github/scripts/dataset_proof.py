"""Build-time provenance for Infinitle datasets, in all five languages."""
import datetime
import html
import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_GUESS = HERE.parent.parent

def _rules(root):
    for p in (Path(root) / ".github/scripts/trust_rules.py", Path(root) / "tools/trust_rules.py"):
        if p.exists():
            spec = importlib.util.spec_from_file_location("inf_proof_trust_rules", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise SystemExit("BUILD CHECK FAILED: missing trust rules for dataset proof")

NETWORK = (
    "infinitle.com", "dubaiite.com", "elites.ae", "internationalschools.ae", "gulfproperty.ae",
    "finedining.ae", "uaefz.ae", "antiaging.ae", "surgeons.ae", "oldmoney.ae", "dubaimesh.com",
    "dubaiboutiques.com", "dubaiguidelines.com", "robos.ae", "embodied.ae", "synth.ae", "ai1.ae",
    "arabcamelracing.com", "middleeastagent.com",
)

L = {
 "en": {
  "checked":"Last checked","asof":"Data as of","confidence":"Confidence","High":"High","Medium":"Medium","Low":"Low",
  "share":"{p}% official or primary sources",
 "share_full":"Every record links its source; official sources where available",
  "recorded":"The date is the earliest recorded source check; confidence reflects the share of official or primary sources (high ≥80%, medium ≥50%).",
  "git":"No source-check date is recorded, so the date is the last saved change to this data; confidence reflects the share of official or primary sources (high ≥80%, medium ≥50%).",
  "internal":"The date is the recorded measurement of the network; confidence reflects the share of entries with a recorded status.",
  "mixed":"Dates come from recorded source checks or, where none exist, saved data changes; confidence reflects the share of official or primary sources (high ≥80%, medium ≥50%).",
  "policy":"Editorial policy"},
 "ar": {
  "checked":"آخر تحقق","asof":"البيانات بتاريخ","confidence":"مستوى الثقة","High":"مرتفع","Medium":"متوسط","Low":"منخفض",
  "share":"{p}% من المصادر رسمية أو أولية",
 "share_full":"كل سجل مرتبط بمصدره؛ ومصادر رسمية حيثما توفرت",
  "recorded":"التاريخ هو أقدم تحقق مسجّل من المصادر؛ وتعكس الثقة نسبة المصادر الرسمية أو الأولية (مرتفعة ≥80%، متوسطة ≥50%).",
  "git":"لا يوجد تاريخ مسجّل للتحقق من المصادر، لذا التاريخ هو آخر تعديل محفوظ لهذه البيانات؛ وتعكس الثقة نسبة المصادر الرسمية أو الأولية (مرتفعة ≥80%، متوسطة ≥50%).",
  "internal":"التاريخ هو تاريخ القياس المسجّل للشبكة؛ وتعكس الثقة نسبة الإدخالات التي لها حالة مسجّلة.",
  "mixed":"التواريخ مأخوذة من عمليات التحقق المسجّلة من المصادر أو، عند عدم وجودها، من التعديلات المحفوظة على البيانات؛ وتعكس الثقة نسبة المصادر الرسمية أو الأولية (مرتفعة ≥80%، متوسطة ≥50%).",
  "policy":"السياسة التحريرية"},
 "fr": {
  "checked":"Dernière vérification","asof":"Données au","confidence":"Confiance","High":"Élevée","Medium":"Moyenne","Low":"Faible",
  "share":"{p} % de sources officielles ou primaires",
 "share_full":"chaque fiche renvoie à sa source ; sources officielles lorsque disponibles",
  "recorded":"La date est celle de la plus ancienne vérification enregistrée des sources ; la confiance reflète la part de sources officielles ou primaires (élevée ≥80 %, moyenne ≥50 %).",
  "git":"Aucune date de vérification des sources n’est enregistrée : la date correspond à la dernière modification enregistrée de ces données ; la confiance reflète la part de sources officielles ou primaires (élevée ≥80 %, moyenne ≥50 %).",
  "internal":"La date est celle de la mesure enregistrée du réseau ; la confiance reflète la part des entrées ayant un statut enregistré.",
  "mixed":"Les dates proviennent des vérifications enregistrées des sources ou, à défaut, des modifications enregistrées des données ; la confiance reflète la part de sources officielles ou primaires (élevée ≥80 %, moyenne ≥50 %).",
  "policy":"Politique éditoriale"},
 "tr": {
  "checked":"Son kontrol","asof":"Veri tarihi","confidence":"Güven düzeyi","High":"Yüksek","Medium":"Orta","Low":"Düşük",
  "share":"kaynakların %{p} kadarı resmî veya birincil",
 "share_full":"her kayıt kaynağına bağlanır; mümkün olduğunda resmî kaynaklar",
  "recorded":"Tarih, kayıtlı en eski kaynak kontrolüdür; güven düzeyi resmî veya birincil kaynakların oranını yansıtır (yüksek ≥%80, orta ≥%50).",
  "git":"Kayıtlı bir kaynak kontrol tarihi yok; bu nedenle tarih, bu verilerin kaydedilen son değişikliğidir. Güven düzeyi resmî veya birincil kaynakların oranını yansıtır (yüksek ≥%80, orta ≥%50).",
  "internal":"Tarih, ağın kayıtlı ölçüm tarihidir; güven düzeyi, durumu kaydedilmiş girdilerin oranını yansıtır.",
  "mixed":"Tarihler kayıtlı kaynak kontrollerinden veya bunlar yoksa verilerin kaydedilen değişikliklerinden alınır; güven düzeyi resmî veya birincil kaynakların oranını yansıtır (yüksek ≥%80, orta ≥%50).",
  "policy":"Editoryal politika"},
 "ckb": {
  "checked":"دوایین پشکنین","asof":"زانیارییەکان بەرواری","confidence":"ئاستی متمانە","High":"بەرز","Medium":"مامناوەند","Low":"نزم",
  "share":"{p}% لە سەرچاوەکان فەرمی یان سەرەتایین",
 "share_full":"هەر تۆمارێک بە سەرچاوەکەیەوە بەستراوە؛ سەرچاوەی فەرمی لە کاتی بەردەستبووندا",
  "recorded":"بەروارەکە کۆنترین پشکنینی تۆمارکراوی سەرچاوەکانە؛ متمانە ڕێژەی سەرچاوە فەرمی یان سەرەتاییەکان پیشان دەدات (بەرز ≥80%، مامناوەند ≥50%).",
  "git":"هیچ بەروارێکی پشکنینی سەرچاوە تۆمار نەکراوە، بۆیە بەروارەکە دوایین گۆڕانکاریی پاشەکەوتکراوی ئەم زانیارییانەیە؛ متمانە ڕێژەی سەرچاوە فەرمی یان سەرەتاییەکان پیشان دەدات (بەرز ≥80%، مامناوەند ≥50%).",
  "internal":"بەروارەکە بەرواری تۆمارکراوی پێوانەی تۆڕەکەیە؛ متمانە ڕێژەی ئەو تۆمارانە پیشان دەدات کە دۆخیان تۆمار کراوە.",
  "mixed":"بەروارەکان لە پشکنینی تۆمارکراوی سەرچاوەکان یان، ئەگەر نەبێت، لە گۆڕانکارییە پاشەکەوتکراوەکانی زانیاری وەرگیراون؛ متمانە ڕێژەی سەرچاوە فەرمی یان سەرەتاییەکان پیشان دەدات (بەرز ≥80%، مامناوەند ≥50%).",
  "policy":"سیاسەتی دەستکاریکردن"},
}

SCRIPT = re.compile(r'(<script\b[^>]*\bld\+json[^>]*>)(.*?)(</script\s*>)', re.I | re.S)
TABLE = re.compile(r'<table\b.*?</table>', re.S | re.I)
NOTICE = re.compile(r'<div class="inf-data-proof"[^>]*>.*?</div>\n?', re.S)

def git(root, *args):
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)
        return p.stdout if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""

def paris_date(value):
    from zoneinfo import ZoneInfo
    return datetime.datetime.fromisoformat(value.strip()).astimezone(ZoneInfo("Europe/Paris")).date().isoformat()

def git_date(root, rel, table_only=False):
    if not table_only:
        out = git(root, "log", "-1", "--format=%cI", "--", rel).strip()
        return paris_date(out) if out else None
    # Ignore unrelated changes to the same page, such as footer updates.
    log = git(root, "log", "--format=%H %cI", "--", rel).splitlines()
    versions = []
    for line in log:
        sha, date = line.split(" ", 1)
        content = git(root, "show", sha + ":" + rel)
        tables = TABLE.findall(content)
        versions.append((date, re.sub(r"\s+", " ", "".join(tables)).strip()))
    for i, (date, tables) in enumerate(versions):
        if not tables:
            continue
        if i + 1 == len(versions) or versions[i + 1][1] != tables:
            return paris_date(date)
    return paris_date(versions[0][0]) if versions else None

def level(pct):
    return "High" if pct >= 80 else "Medium" if pct >= 50 else "Low"

def make(t, date, basis, primary, total):
    if not date:
        raise SystemExit("BUILD CHECK FAILED: no recorded or git date for dataset")
    pct = t.percentage(primary, total)
    return {"date": date, "basis": basis, "pct": pct, "level": level(pct) if total else "Low"}

def datasets(obj):
    if isinstance(obj, dict):
        kind = obj.get("@type")
        if kind == "Dataset" or (isinstance(kind, list) and "Dataset" in kind):
            yield obj
        for v in list(obj.values()):
            yield from datasets(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from datasets(v)

def reject(v):
    raise ValueError("nonstandard JSON constant " + v)

def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"), parse_constant=reject)

DATE = r"(\d{4}-\d{2}-\d{2}|\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) 20\d{2})"

def text_dates(t, s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"\s+", " ", s)
    found = re.findall(r"(?i)(?:last checked|last verified|verified on|retrieved on|checked)\s*:?\s*" + DATE, s)
    return [d.isoformat() for d in (t.parse_date(x) for x in found) if d]

def main_content(s):
    m = re.search(r"<main\b.*?</main>", s, re.S | re.I)
    return NOTICE.sub("", m.group(0) if m else s)

def specialist(root, t, site, rel, dataset):
    root = Path(root)
    source = root / rel
    s = source.read_text(encoding="utf-8") if source.exists() else ""
    date = None
    score = None
    if site in t.DATASETS:
        _, f, _ = t.DATASETS[site]
        score = t.score_dataset(site, load(root / f))
        date = score["checked_date"]
        if not date:
            dates = [git_date(root, f), git_date(root, rel, table_only=True)]
            return make(t, max((x for x in dates if x), default=None), "git", score["official_gov"] + score["official_site"], score["records"])
    elif site == "dubaiguidelines":
        score = t.score_guidelines(str(root))
        date = score["checked_date"]
    if not date:
        ds = text_dates(t, main_content(s))
        if not ds and (root / "index.html").exists():
            ds = text_dates(t, main_content((root / "index.html").read_text(encoding="utf-8")))
        if ds:
            date = min(ds)
    basis = "recorded" if date else "git"
    if not date:
        date = git_date(root, rel, table_only=bool(TABLE.search(s)))
    if score and score["records"]:
        return make(t, date, basis, score["official_gov"] + score["official_site"], score["records"])

    def external(urls):
        out = []
        for u in urls:
            if isinstance(u, dict):
                u = u.get("url") or ""
            if not isinstance(u, str):
                continue
            u = html.unescape(u)
            h = t.source_host(u)
            if u.startswith(("http://", "https://")) and h and not t.host_in(h, NETWORK):
                out.append(u)
        return out

    tiers = []
    for table in TABLE.findall(s):
        rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S | re.I)
        body = [r for r in rows if re.search(r"<td\b", r, re.I)]
        linked = [external(re.findall(r'href=["\'](https?://[^"\']+)', r, re.I)) for r in body]
        if any(linked):
            for links in linked:
                tiers.append(t.classify_url(links[0], "Indicative", site) if links else "Indicative")
    if not tiers:
        citations = dataset.get("citation") or []
        if not isinstance(citations, list):
            citations = [citations]
        tiers = [t.classify_url(u, "Indicative", site) for u in external(citations)]
    return make(t, date, basis, sum(x in ("Official", "Official site") for x in tiers), len(tiers))

def render(proof, lang):
    tr = L[lang]
    e = lambda x: html.escape(str(x), quote=False)
    p = proof["pct"]
    p = int(p) if float(p).is_integer() else p
    policy = "https://infinitle.com/" + ("" if lang == "en" else lang + "/") + "editorial-policy.html"
    if proof["basis"] != "internal" and float(proof["pct"]) >= 100:
        # Avoid the blanket "100% official or primary sources" claim; state what the records do.
        share = " (" + e(tr["share_full"]) + ")"
    else:
        share = "" if proof["basis"] == "internal" else " (" + e(tr["share"].format(p=p)) + ")"
    return (
        '<div class="inf-data-proof" translate="no" data-checked="' + proof["date"] + '" data-confidence="' + proof["level"] +
        '" style="margin:16px 0;padding:12px 14px;border:1px solid rgba(127,127,127,.35);border-radius:8px;font-size:14px;line-height:1.6">'
        '<strong>' + e(tr["checked"] if proof["basis"] == "recorded" else tr["asof"]) + ':</strong> <time datetime="' + proof["date"] + '" dir="ltr">' + proof["date"] + '</time>'
        ' · <strong>' + e(tr["confidence"]) + ':</strong> ' + e(tr[proof["level"]]) + share +
        '<br><span>' + e(tr["git" if proof["basis"] == "git" else proof["basis"]]) + ' </span>'
        '<a href="' + policy + '">' + e(tr["policy"]) + '</a></div>\n'
    )

def insert_before_table(h, index, notice):
    tables = list(TABLE.finditer(h))
    if index < len(tables):
        pos = tables[index].start()
        before = h[:pos]
        m = re.search(r'<div\b[^>]*class="[^"]*(?:table|scroll|overflow)[^"]*"[^>]*>\s*$', before, re.I)
        if m:
            pos = m.start()
        return h[:pos] + notice + h[pos:]
    if "</main>" in h:
        return h.replace("</main>", notice + "</main>", 1)
    if "</body>" in h:
        return h.replace("</body>", notice + "</body>", 1)
    raise SystemExit("BUILD CHECK FAILED: no place for dataset proof")

def hub_proofs(root, t, sub):
    root = Path(root)
    data = root / "assets/data"
    trust = load(data / "trust-scores.json")["sites"]

    def from_trust(site, breakdown=None):
        sc = trust[site]
        if breakdown:
            primary, total = breakdown["official_or_primary"], breakdown["n"]
        else:
            primary, total = sc["official_gov"] + sc["official_site"], sc["records"]
        if sc.get("checked_date"):
            return make(t, sc["checked_date"], "recorded", primary, total)
        return make(t, git_date(root, "assets/data/trust-scores.json"), "git", primary, total)

    if sub == "indices.html":
        idx = load(data / "indices/indices.json")
        out = []
        plan_proof = load(data / "plan-data.json").get("dataset_proof", {})
        for key, site, pk in (("school_fees","internationalschools","schools"),("property_entry","gulfproperty","developments"),("free_zone_setup","uaefz","free_zones")):
            p = from_trust(site, idx[key]["source_breakdown"])
            if pk in plan_proof:
                p["date"] = plan_proof[pk]["date"]
                p["basis"] = plan_proof[pk]["basis"]
            elif p["basis"] == "git":
                p["date"] = git_date(root, "assets/data/indices/indices.json")
            out.append(p)
        return out
    if sub == "coverage.html":
        cov = load(data / "coverage-matrix.json")
        cells = [v for c in cov["countries"] for v in c["topics"].values()]
        known = sum(bool(v.get("status")) for v in cells)
        coverage = make(t, cov["measured_date"], "internal", known, len(cells))
        total = sum(v["records"] for v in trust.values())
        primary = sum(v["official_gov"] + v["official_site"] for v in trust.values())
        dates = [v["checked_date"] for v in trust.values() if v.get("checked_date")]
        aggregate = make(t, min(dates) if dates else git_date(root, "assets/data/trust-scores.json"),
                         ("recorded" if len(dates) == len(trust) else "mixed") if dates else "git", primary, total)
        return [coverage, aggregate]
    if sub in ("compare.html", "plan.html"):
        plan = load(data / "plan-data.json")
        rows = [r for k, v in plan.items() if isinstance(v, list) for r in v if isinstance(r, dict)]
        primary = sum(r.get("confidence") in ("Official", "Official site") for r in rows)
        dates = [r.get("checked") for r in rows if r.get("checked")]
        # The deployment normalizes planner dates to the underlying datasets before rendering.
        basis = plan.get("checked_basis", "git")
        date = min(dates) if dates else git_date(root, "assets/data/plan-data.json")
        return [make(t, date, basis, primary, len(rows))]
    return []

def apply_dataset_proof(root):
    root = Path(root)
    domain = (root / "CNAME").read_text(encoding="utf-8").strip() if (root / "CNAME").exists() else ""
    t = _rules(root)
    site = next((k for k, v in t.DATASETS.items() if v[0] == domain.replace(".", "-")), domain.split(".")[0])
    cache = {}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", ".github", "node_modules", "notrack")]
        for name in files:
            if not name.endswith(".html"):
                continue
            path = Path(base) / name
            rel = path.relative_to(root).as_posix()
            sub = rel
            for lc in ("ar", "fr", "tr", "ckb"):
                if rel.startswith(lc + "/"):
                    sub = rel[len(lc) + 1:]
                    break
            original = path.read_text(encoding="utf-8")
            is_hub = domain == "infinitle.com" and sub in ("indices.html", "coverage.html", "compare.html", "plan.html")
            if not is_hub and '"Dataset"' not in original:
                continue
            lm = re.search(r'<html\b[^>]*\blang=["\']([^"\']+)', original, re.I)
            lang = lm.group(1).lower().split("-")[0] if lm else "en"
            if lang not in L:
                raise SystemExit("BUILD CHECK FAILED: unsupported language in " + rel)
            h = NOTICE.sub("", original)
            proofs = []
            if is_hub:
                if sub not in cache:
                    cache[sub] = hub_proofs(root, t, sub)
                proofs = cache[sub]
            else:
                def replace(m):
                    obj = json.loads(m.group(2), parse_constant=reject)
                    changed = False
                    for ds in datasets(obj):
                        key = (sub, ds.get("name", ""))
                        if key not in cache:
                            cache[key] = specialist(root, t, site, sub, ds)
                        proof = cache[key]
                        proofs.append(proof)
                        if not ds.get("dateModified"):
                            ds["dateModified"] = proof["date"]
                            changed = True
                        props = ds.get("additionalProperty") or []
                        if isinstance(props, dict):
                            props = [props]
                        props = [p for p in props if not (isinstance(p, dict) and p.get("propertyID") in ("inf-last-checked", "inf-data-as-of", "inf-confidence"))]
                        props += [
                            {"@type":"PropertyValue","propertyID":"inf-last-checked" if proof["basis"] == "recorded" else "inf-data-as-of","name":"Last checked" if proof["basis"] == "recorded" else "Data as of","value":proof["date"]},
                            {"@type":"PropertyValue","propertyID":"inf-confidence","name":"Confidence","value":proof["level"]},
                        ]
                        if ds.get("additionalProperty") != props:
                            ds["additionalProperty"] = props
                            changed = True
                    if not changed:
                        return m.group(0)
                    encoded = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
                    json.loads(encoded, parse_constant=reject)
                    return m.group(1) + encoded + m.group(3)
                h = SCRIPT.sub(replace, h)
            if not proofs:
                continue
            if is_hub and sub == "plan.html":
                notice = render(proofs[0], lang)
                marker = '<div id="plan-output">'
                if marker in h:
                    h = h.replace(marker, notice + marker, 1)
                else:
                    h = insert_before_table(h, 0, notice)
            elif is_hub and sub in ("indices.html", "coverage.html"):
                for i, proof in enumerate(proofs):
                    h = insert_before_table(h, i, render(proof, lang))
            else:
                h = insert_before_table(h, 0, "".join(render(p, lang) for p in proofs))
            if h != original:
                path.write_text(h, encoding="utf-8")
