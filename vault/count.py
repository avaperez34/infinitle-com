#!/usr/bin/env python3
"""Count Infinitle Data Vault receipts from Muse and Grok (stdlib only)."""
import argparse, collections, datetime, json, os, re
from pathlib import Path
from zoneinfo import ZoneInfo

THRESHOLDS = [
    {"level": "Demo", "receipts": 26, "layers": 1},
    {"level": "Pilot", "receipts": 1000, "layers": 7, "sectors": 3},
    {"level": "Sellable v1", "receipts": 10000, "layers": 30, "countries": 12},
    {"level": "Moat", "receipts": 100000, "layers": 90},
    {"level": "Category king", "receipts": 1000000, "layers": 365},
]
TRUSTED = {"official", "entity", "entity-confirmed"}

def today():
    return datetime.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()

def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)

def write_json(path, obj):
    write_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")

def canonical(r):
    return json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

def collector(r):
    method = str(r.get("method", ""))
    if "collect_specialists" in method:
        return "grok"
    if "collect.py" in method:
        return "muse"
    # Muse's initial Day-1 receipts were entered by its governance check.
    if "muse" in method.lower():
        return "muse"
    return "other"

def ledger_files(directory):
    directory = Path(directory)
    if not directory.exists():
        return []
    return sorted(p for p in directory.glob("*.json") if re.fullmatch(r"(bulk-)?\d{4}-\d{2}-\d{2}(-\d+)?\.json", p.name))

def pct(n, d):
    return round(100.0 * n / d, 2) if d else 0.0

def is_fresh(r, as_of):
    try:
        checked = datetime.date.fromisoformat(str(r.get("checked_at", ""))[:10])
    except ValueError:
        return False
    age = (datetime.date.fromisoformat(as_of) - checked).days
    return 0 <= age <= 7

def metrics(records, as_of):
    n = len(records)
    c = collections.Counter(collector(r) for r in records)
    official = sum(r.get("source_tier") == "official" for r in records)
    entity = sum(r.get("source_tier") in ("entity", "entity-confirmed") for r in records)
    trusted = official + entity
    fresh = sum(is_fresh(r, as_of) for r in records)
    both = sum(r.get("source_tier") in TRUSTED and is_fresh(r, as_of) for r in records)
    specialists = {f"INF-{i:02d}": 0 for i in range(19)}
    for r in records:
        a = r.get("agent", "unknown")
        specialists[a] = specialists.get(a, 0) + 1
    return {
        "muse": c["muse"],
        "grok": c["grok"],
        "other": c["other"],
        "combined": n,
        "official_source_pct": pct(trusted, n),
        "official_only_pct": pct(official, n),
        "entity_confirmed_pct": pct(entity, n),
        "checked_within_7_days_pct": pct(fresh, n),
        "official_or_entity_and_fresh_pct": pct(both, n),
        "records_per_specialist": specialists,
    }

def coverage(records):
    # Use the latest observation of each metric for current coverage.
    latest = {}
    for r in records:
        latest[(r.get("agent"), r.get("entity_id"), r.get("field"))] = r
    sectors = collections.defaultdict(list)
    for r in latest.values():
        sectors[r.get("sector", "unknown")].append(r)
    countries = sorted({r.get("country") for r in latest.values()
                        if isinstance(r.get("country"), str) and re.fullmatch(r"[A-Z]{2}", r.get("country"))})
    return sectors, countries

def meets(t, total, layers, sectors, countries, quality):
    if total < t["receipts"] or layers < t["layers"]:
        return False
    if "sectors" in t and sectors < t["sectors"]:
        return False
    if "countries" in t and countries < t["countries"]:
        return False
    if t["level"] in ("Sellable v1", "Moat", "Category king") and not quality:
        return False
    return True

def merge_corrections(*lists):
    out, seen = [], set()
    for items in lists:
        for item in items or []:
            k = canonical(item)
            if k not in seen:
                seen.add(k)
                out.append(item)
    return out

def build(ledger_dir, as_of=None, corrections=None):
    files = ledger_files(ledger_dir)
    as_of = as_of or (read_json(files[-1]).get("date") if files else today())
    days = {}
    cumulative = []
    duplicates = 0
    for p in files:
        d = read_json(p)
        date = d.get("date")
        if not isinstance(date, str) or not isinstance(d.get("records"), list):
            raise ValueError(f"Invalid ledger: {p}")
        if date > as_of:
            continue
        seen = set()
        records = []
        for r in d["records"]:
            k = canonical(r)
            if k in seen:
                duplicates += 1
                continue
            seen.add(k)
            records.append(r)
        cumulative.extend(records)
        if date in days:  # bulk shard of same layer: recompute day from all its records
            records = [r for r in cumulative if r in records] or records
            day_records = days[date].pop("_records") + records
        else:
            day_records = records
        day = metrics(day_records, date)
        day["_records"] = day_records
        day["added_today"] = {k: day[k] for k in ("muse", "grok", "other", "combined")}
        cum = collections.Counter(collector(r) for r in cumulative)
        day["cumulative"] = {
            "muse": cum["muse"], "grok": cum["grok"], "other": cum["other"],
            "combined": len(cumulative),
        }
        day["layers"] = len(days) + 1
        days[date] = day

    for _d in days.values(): _d.pop("_records", None)
    layers = len(days)
    totals = metrics(cumulative, as_of)
    sectors, countries = coverage(cumulative)
    core = {s: rs for s, rs in sectors.items() if s != "network"}
    core_quality = {}
    for s, rs in sorted(core.items()):
        good = sum(r.get("source_tier") in TRUSTED and is_fresh(r, as_of) for r in rs)
        core_quality[s] = {"records": len(rs), "official_or_entity_and_fresh_pct": pct(good, len(rs))}
    quality = bool(core_quality) and all(v["official_or_entity_and_fresh_pct"] >= 70 for v in core_quality.values())

    current = None
    next_level = THRESHOLDS[0]
    for i, t in enumerate(THRESHOLDS):
        if meets(t, len(cumulative), layers, len(core), len(countries), quality):
            current = t
            next_level = THRESHOLDS[i + 1] if i + 1 < len(THRESHOLDS) else None
        else:
            next_level = t
            break

    today_day = days.get(as_of)
    added = today_day["added_today"] if today_day else {"muse": 0, "grok": 0, "other": 0, "combined": 0}
    score = (len(cumulative) * layers *
             (sum(r.get("source_tier") in TRUSTED for r in cumulative) / len(cumulative) if cumulative else 0) *
             (sum(is_fresh(r, as_of) for r in cumulative) / len(cumulative) if cumulative else 0))
    return {
        "name": "Infinitle Data Vault combined daily count",
        "date": as_of,
        "timezone": "Europe/Paris",
        "today_additions": added,
        "totals": totals,
        "combined_total": len(cumulative),
        "layers": layers,
        "countries": countries,
        "core_sectors": core_quality,
        "core_sector_quality_target_pct": 70,
        "core_sector_quality_met": quality,
        "sellable_score": round(score, 2),
        "current_threshold": current,
        "next_threshold": next_level,
        "days": days,
        "duplicate_records_excluded": duplicates,
        "definitions": {
            "muse": "Method contains collect.py (excluding collect_specialists), or is a manual Muse governance receipt.",
            "grok": "Method contains collect_specialists.",
            "combined": "All receipts across daily layers. Exact duplicate records within the same day are counted once; the same metric on different days is a separate dated receipt.",
            "added_today": "Receipts recorded in that day's ledger.",
            "official_source_pct": "Share of records with source_tier official, entity or entity-confirmed. official_only_pct shows official alone.",
            "freshness": "checked_at is between 0 and 7 days before the reference date. Daily rows use their own date; totals use the report date.",
            "sellable_score": "receipts × layers × official/entity fraction × freshness fraction.",
            "thresholds": "Sectors exclude the generic network sector. Countries count only explicit two-letter country codes; AE/region is not counted as a specific country. Sellable v1 and above also require at least 70% official or entity records checked within 7 days in every core sector.",
        },
        "corrections": merge_corrections(corrections or []),
    }

def generate(vault_dir, as_of=None, output=None, extra_corrections=None):
    vault_dir = Path(vault_dir)
    output = Path(output) if output else vault_dir / "daily-count.json"
    existing = []
    for p in {vault_dir / "daily-count.json", output}:
        if p.exists():
            existing.append(read_json(p).get("corrections", []))
    # Deterministic order: vault file first, then output.
    ordered = []
    for p in (vault_dir / "daily-count.json", output):
        if p.exists():
            ordered.append(read_json(p).get("corrections", []))
    corrections = merge_corrections(*ordered, extra_corrections or [])
    result = build(vault_dir / "ledger", as_of=as_of, corrections=corrections)
    write_json(output, result)
    return result

def missing_records(remote_records, local_records):
    """Return local receipts absent from remote, preserving the original local receipts."""
    present = {canonical(r) for r in remote_records}
    missing = []
    for r in local_records:
        k = canonical(r)
        if k not in present:
            present.add(k)
            missing.append(r)
    return missing

def append_restored(remote_text, restored, date, local_text=None):
    """Append lost receipts exactly, preserving every record currently on remote."""
    if remote_text is None:
        if local_text is None:
            raise ValueError("No local ledger available to restore " + date)
        return local_text
    if not restored:
        return remote_text
    old = json.loads(remote_text)
    dec = json.JSONDecoder()
    i = remote_text.index("{") + 1
    end = None
    while i < len(remote_text):
        while remote_text[i] in " \t\r\n,":
            i += 1
        if remote_text[i] == "}":
            break
        name, i = dec.raw_decode(remote_text, i)
        while remote_text[i] in " \t\r\n":
            i += 1
        if remote_text[i] != ":":
            raise ValueError("Invalid ledger JSON")
        i += 1
        while remote_text[i] in " \t\r\n":
            i += 1
        _, i = dec.raw_decode(remote_text, i)
        if name == "records":
            end = i - 1
            break
    if end is None or remote_text[end] != "]":
        raise ValueError("Records array not found")
    rendered = ",\n".join("\n".join("    " + line for line in json.dumps(r, indent=2).splitlines()) for r in restored)
    result = remote_text[:end].rstrip() + (",\n" if old["records"] else "\n") + rendered + "\n  " + remote_text[end:]
    check = json.loads(result)
    expected = dict(old)
    expected["records"] = old["records"] + restored
    if check != expected or check.get("date") != date:
        raise ValueError("Restoration verification failed for " + date)
    return result

def local_copies(root):
    """Find durable backups and earlier run outputs on the box."""
    root = Path(root)
    copies = collections.defaultdict(list)
    for p in ledger_files(root / "vault" / "ledger"):
        copies[p.stem].append(p)
    for folder in ("output", "archive"):
        base = root / folder
        if base.exists():
            for p in sorted(base.glob("*/*.json")):
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", p.name):
                    copies[p.stem].append(p)
            for p in sorted(base.glob("*/restored/*.json")):
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", p.name):
                    copies[p.stem].append(p)
    base = root / "baseline"
    if base.exists():
        for p in sorted(base.glob("vault__ledger__*.json")):
            date = p.name[len("vault__ledger__"):-len(".json")]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                copies[date].append(p)
    return copies

def restore_integrity(root, vault_dir):
    """Restore into the working vault any receipts missing from the remote snapshot."""
    vault_dir = Path(vault_dir)
    restored_days = {}
    for date, paths in sorted(local_copies(root).items()):
        target = vault_dir / "ledger" / (date + ".json")
        remote_text = target.read_text(encoding="utf-8") if target.exists() else None
        text = remote_text
        lost = []
        for p in paths:
            local_text = p.read_text(encoding="utf-8")
            local = json.loads(local_text)
            if local.get("date") != date or not isinstance(local.get("records"), list):
                raise ValueError(f"Invalid local ledger backup: {p}")
            if text is None:
                text = local_text
                lost.extend(local["records"])
                continue
            missing = missing_records(json.loads(text)["records"], local["records"])
            if missing:
                text = append_restored(text, missing, date, local_text)
                lost.extend(missing)
        if remote_text is None or lost:
            write_text(target, text)
            restored_days[date] = {
                "remote_file_missing": remote_text is None,
                "restored_records": len(lost),
                "muse": sum(collector(r) == "muse" for r in lost),
                "grok": sum(collector(r) == "grok" for r in lost),
                "records": [{"entity_id": r.get("entity_id"), "field": r.get("field"), "agent": r.get("agent")} for r in lost],
            }
    return restored_days

def save_backups(root, vault_dir):
    """Keep a cumulative box copy; never replace it with a smaller history."""
    backup = Path(root) / "vault" / "ledger"
    backup.mkdir(parents=True, exist_ok=True)
    for p in ledger_files(Path(vault_dir) / "ledger"):
        dest = backup / p.name
        text = p.read_text(encoding="utf-8")
        if dest.exists():
            old = dest.read_text(encoding="utf-8")
            # Preserve backup records even if the incoming snapshot lacks them.
            lost = missing_records(json.loads(text)["records"], json.loads(old)["records"])
            if lost:
                text = append_restored(text, lost, p.stem, old)
        write_text(dest, text)

def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vault-dir", default=str(here))
    ap.add_argument("--date", help="report date (default: latest ledger date)")
    ap.add_argument("--output", help="output path (default: <vault-dir>/daily-count.json)")
    args = ap.parse_args()
    result = generate(args.vault_dir, as_of=args.date, output=args.output)
    t = result["totals"]
    print(f"Vault count {result['date']}: Muse {t['muse']} + Grok {t['grok']} + other {t['other']} = {t['combined']}; layers {result['layers']}")

if __name__ == "__main__":
    main()
