#!/usr/bin/env python3
"""Count Infinitle Data Vault receipts (stdlib only).

Public output carries combined totals only. The per-collector split is kept
only in a private box-only file and is never published."""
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
DAILY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")
ANY_LEDGER_RE = re.compile(r"^(?:bulk-)?(\d{4}-\d{2}-\d{2})(?:-\d+)?\.json$")
URL_RE = re.compile(r"^https?://[^\s]+$")
# Source domains verified on 2026-12-29 as parked (for-sale redirect) or hijacked (casino/slot spam).
# Receipts citing them stay in the ledger but are excluded from the honest count.
SPAM_OR_PARKED_DOMAINS = {
    "astoriabaku.com": "parked: HTTP 302 to hugedomains.com domain_profile (domain for sale)",
    "gdolphin.com": "parked: HTTP 302 to hugedomains.com domain_profile (domain for sale)",
    "cairokitchen.com": "parked: HTTP 302 to hugedomains.com domain_profile (domain for sale)",
    "astghikmc.am": "hijacked: serves a Vavada casino mirror page",
    "theemptyquarter.com": "hijacked: redirects to a slot-gambling spam site (Maxwin77)",
    "crownhotelbaku.com": "hijacked: HTTP redirect to kastexpo.org, a Mostbet casino/betting site",
}

def source_domain(r):
    url = r.get("source_url")
    if not isinstance(url, str):
        return ""
    m = re.match(r"^https?://([^/?#]+)", url.strip(), re.I)
    host = m.group(1).lower() if m else ""
    host = host.split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host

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

# Internal collector split. Used only for the private box attribution file.
BASE_COLLECTOR = "base_collector"
SPECIALIST_COLLECTOR = "specialist_collector"

def collector(r):
    method = str(r.get("method", ""))
    low = method.lower()
    if "collect_specialists" in method:
        return SPECIALIST_COLLECTOR
    if ("collect.py" in method or "infinitle governance check" in low
            or "infinitle verification check" in low or method.startswith("Daily script ")):
        return BASE_COLLECTOR
    return "other"

def public_metrics(m):
    """Drop the internal collector split from a metrics block."""
    return {k: v for k, v in m.items() if k not in (BASE_COLLECTOR, SPECIALIST_COLLECTOR, "other")}

def ledger_sort_key(path):
    m = ANY_LEDGER_RE.match(path.name)
    date_part = m.group(1) if m else ""
    is_bulk = 1 if path.name.startswith("bulk-") else 0
    return (date_part, is_bulk, path.name)

def daily_ledger_files(directory):
    directory = Path(directory)
    if not directory.exists():
        return []
    return sorted(p for p in directory.glob("*.json") if DAILY_RE.match(p.name))

def ledger_files(directory):
    directory = Path(directory)
    if not directory.exists():
        return []
    files = [p for p in directory.glob("*.json") if ANY_LEDGER_RE.match(p.name)]
    return sorted(files, key=ledger_sort_key)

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
    # Roster is INF-00..INF-18 only; legacy regional site-check receipts
    # fold into INF-18 (regional / West Asia).
    specialists = {f"INF-{i:02d}": 0 for i in range(19)}
    for r in records:
        a = r.get("agent", "unknown")
        if a not in specialists:
            a = "INF-18"
        specialists[a] = specialists.get(a, 0) + 1
    return {
        BASE_COLLECTOR: c[BASE_COLLECTOR],
        SPECIALIST_COLLECTOR: c[SPECIALIST_COLLECTOR],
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

def compute_moat_audit(cumulative, bulk_records, daily_records, today_count, layers, as_of, official_pct, fresh_pct):
    exact_seen = set()
    exact_dups = 0
    for r in cumulative:
        ek = (
            r.get("entity_id"),
            r.get("field"),
            json.dumps(r.get("value"), sort_keys=True, ensure_ascii=False),
            r.get("source_url"),
            str(r.get("checked_at", ""))[:10],
        )
        if ek in exact_seen:
            exact_dups += 1
        else:
            exact_seen.add(ek)

    # Repeated entity listings stored under different category entity_ids on the same date.
    repeated_seen = set()
    repeated_idx = set()
    for idx, r in enumerate(cumulative):
        method = str(r.get("method", ""))
        if r.get("field") in ("entity_listing", "listed_entity", "name") or "named entity with official website" in method:
            rk = (
                r.get("field"),
                json.dumps(r.get("value"), sort_keys=True, ensure_ascii=False),
                r.get("source_url"),
                str(r.get("checked_at", ""))[:10],
            )
            if rk in repeated_seen:
                repeated_idx.add(idx)
            else:
                repeated_seen.add(rk)

    malformed_idx = {
        idx for idx, r in enumerate(cumulative)
        if not isinstance(r.get("source_url"), str) or not URL_RE.match(r["source_url"])
    }
    malformed_non_repeated = malformed_idx - repeated_idx

    spam_idx = {idx for idx, r in enumerate(cumulative) if source_domain(r) in SPAM_OR_PARKED_DOMAINS}
    # Only receipts not already excluded as repeated listings reduce the honest count further.
    spam_not_repeated = spam_idx - repeated_idx
    spam_by_domain = collections.Counter(source_domain(cumulative[idx]) for idx in spam_idx)

    total_stored = len(cumulative)
    honest_excl_rep = total_stored - exact_dups - len(repeated_idx) - len(spam_not_repeated)
    honest_excl_all = honest_excl_rep - len(malformed_non_repeated)

    target_date = datetime.date(2027, 3, 28)
    try:
        ref_date = datetime.date.fromisoformat(as_of)
    except ValueError:
        ref_date = datetime.date.today()
    days_remaining = max(1, (target_date - ref_date).days)
    per_day_needed = round(max(0, 100000 - honest_excl_rep) / days_remaining, 1)

    bulk_convert = sum("bulk-convert" in str(r.get("method", "")) for r in bulk_records)
    westasia_shards = len(bulk_records) - bulk_convert

    backfill = {
        "bulk_shard_receipts": len(bulk_records),
        "bulk_convert_receipts": bulk_convert,
        "westasia_shard_receipts": westasia_shards,
        "live_daily_ledger_receipts": len(daily_records),
        "note": "Bulk shards are dated 2026-12-28 and count as receipts in that one layer. They do not add layers. Only dated daily ledger days add layers.",
    }
    moat_audit = {
        "as_of": as_of,
        "target_date": target_date.isoformat(),
        "target_receipts": 100000,
        "target_layers": 90,
        "ledger_receipts": total_stored,
        "exact_duplicates": exact_dups,
        "near_padding_repeated_entity_listings": len(repeated_idx),
        "malformed_source_url": len(malformed_idx),
        "malformed_source_url_not_already_in_repeated_listings": len(malformed_non_repeated),
        "spam_or_parked_source": len(spam_idx),
        "spam_or_parked_source_not_already_in_repeated_listings": len(spam_not_repeated),
        "spam_or_parked_source_by_domain": {d: {"receipts": spam_by_domain.get(d, 0), "evidence": SPAM_OR_PARKED_DOMAINS[d]} for d in sorted(SPAM_OR_PARKED_DOMAINS)},
        "spam_or_parked_source_exclusion": "spam_or_parked_source: receipts whose source_url domain is parked or hijacked (listed by domain) are excluded from honest_receipts_excluding_duplicates_and_repeated_listings unless already excluded as repeated listings.",
        "honest_receipts_excluding_duplicates_and_repeated_listings": honest_excl_rep,
        "honest_receipts_also_excluding_remaining_malformed_sources": honest_excl_all,
        "layers": layers,
        "official_or_entity_pct": official_pct,
        "official_target_pct": 70,
        "checked_within_7_days_pct": fresh_pct,
        "receipts_per_day_needed_after_today": per_day_needed,
        "days_remaining_after_today_through_target": days_remaining,
        "pace": "on pace" if today_count >= per_day_needed else "behind on receipts at today's live daily rate; layers can still reach 90 if each remaining day adds one dated layer",
    }
    return backfill, moat_audit

def build(ledger_dir, as_of=None, corrections=None):
    files = ledger_files(ledger_dir)
    if not as_of:
        dates_found = [ANY_LEDGER_RE.match(p.name).group(1) for p in files if ANY_LEDGER_RE.match(p.name)]
        as_of = max(dates_found) if dates_found else today()

    # Group files by chronological date so bulk shards for a day stay inside that day's layer.
    by_date = collections.OrderedDict()
    for p in files:
        d = read_json(p)
        m = ANY_LEDGER_RE.match(p.name)
        date = d.get("date")
        if not isinstance(date, str) or not isinstance(d.get("records"), list):
            raise ValueError(f"Invalid ledger: {p}")
        if m and date != m.group(1):
            raise ValueError(f"Ledger date mismatch: {p} ({date})")
        if date > as_of:
            continue
        by_date.setdefault(date, []).append((p, d["records"]))

    days = {}
    cumulative = []
    bulk_records = []
    daily_records = []
    duplicates = 0

    for date in sorted(by_date.keys()):
        seen = set()
        day_records = []
        for p, recs in by_date[date]:
            is_bulk = p.name.startswith("bulk-")
            for r in recs:
                k = canonical(r)
                if k in seen:
                    duplicates += 1
                    continue
                seen.add(k)
                day_records.append(r)
                if is_bulk:
                    bulk_records.append(r)
                else:
                    daily_records.append(r)
        cumulative.extend(day_records)
        day = metrics(day_records, date)
        day["added_today"] = {"combined": day["combined"]}
        day["cumulative"] = {"combined": len(cumulative)}
        day["layers"] = len(days) + 1
        days[date] = public_metrics(day)

    layers = len(days)
    totals = metrics(cumulative, as_of)
    sectors, countries = coverage(cumulative)
    core = {s: rs for s, rs in sectors.items() if s != "network"}
    core_quality = {}
    for s, rs in sorted(core.items()):
        good = sum(r.get("source_tier") in TRUSTED and is_fresh(r, as_of) for r in rs)
        core_quality[s] = {"records": len(rs), "official_or_entity_and_fresh_pct": pct(good, len(rs))}
    quality = bool(core_quality) and all(v["official_or_entity_and_fresh_pct"] >= 70 for v in core_quality.values())

    today_day = days.get(as_of)
    today_added_count = today_day["added_today"]["combined"] if today_day else 0
    backfill, moat_audit = compute_moat_audit(
        cumulative, bulk_records, daily_records, today_added_count, layers, as_of,
        totals["official_source_pct"], totals["checked_within_7_days_pct"],
    )
    honest_total = moat_audit["honest_receipts_excluding_duplicates_and_repeated_listings"]

    current = None
    next_level = THRESHOLDS[0]
    for i, t in enumerate(THRESHOLDS):
        if meets(t, honest_total, layers, len(core), len(countries), quality):
            current = t
            next_level = THRESHOLDS[i + 1] if i + 1 < len(THRESHOLDS) else None
        else:
            next_level = t
            break

    today_day = days.get(as_of)
    added = today_day["added_today"] if today_day else {"combined": 0}
    score = (honest_total * layers *
             (sum(r.get("source_tier") in TRUSTED for r in cumulative) / len(cumulative) if cumulative else 0) *
             (sum(is_fresh(r, as_of) for r in cumulative) / len(cumulative) if cumulative else 0))
    return {
        "name": "Infinitle Data Vault combined daily count",
        "date": as_of,
        "timezone": "Europe/Paris",
        "today_additions": added,
        "totals": public_metrics(totals),
        "combined_total": len(cumulative),
        "honest_total": honest_total,
        "layers": layers,
        "countries": countries,
        "core_sectors": core_quality,
        "core_sector_quality_target_pct": 70,
        "core_sector_quality_met": quality,
        "sellable_score": round(score, 2),
        "current_threshold": current,
        "next_threshold": next_level,
        "days": days,
        "duplicate_records_excluded": duplicates + moat_audit["near_padding_repeated_entity_listings"],
        "backfill": backfill,
        "moat_audit": moat_audit,
        "definitions": {
            "combined": "All stored receipts across dated layers and bulk shards. Exact duplicates within the same day are counted once; repeated entity listings and receipts citing spam_or_parked_source domains are excluded from honest_total and moat_audit.",
            "added_today": "Receipts recorded in that day's ledger.",
            "official_source_pct": "Share of records with source_tier official, entity or entity-confirmed. official_only_pct shows official alone.",
            "freshness": "checked_at is between 0 and 7 days before the reference date. Daily rows use their own date; totals use the report date.",
            "sellable_score": "honest_total × layers × official/entity fraction × freshness fraction.",
            "thresholds": "Sectors exclude the generic network sector. Countries count only explicit two-letter country codes; AE/region is not counted as a specific country. Sellable v1 and above also require at least 70% official or entity records checked within 7 days in every core sector.",
        },
        "corrections": merge_corrections(corrections or []),
    }

def generate(vault_dir, as_of=None, output=None, extra_corrections=None):
    vault_dir = Path(vault_dir)
    output = Path(output) if output else vault_dir / "daily-count.json"
    ordered = []
    for p in (vault_dir / "daily-count.json", output):
        if p.exists():
            ordered.append(read_json(p).get("corrections", []))
    corrections = merge_corrections(*ordered, extra_corrections or [])
    result = build(vault_dir / "ledger", as_of=as_of, corrections=corrections)
    try:
        result["sources_registered"] = len(read_json(vault_dir / "sources.json").get("sources", []))
    except Exception:
        pass
    write_json(output, result)
    return result

def receipt_identity(r):
    return (
        r.get("agent"),
        r.get("entity_id"),
        r.get("field"),
        json.dumps(r.get("value"), sort_keys=True, ensure_ascii=False),
        r.get("source_url"),
        str(r.get("checked_at", ""))[:10],
    )

def missing_records(remote_records, local_records):
    """Return local receipts absent from remote, matching by receipt identity so metadata rewording doesn't duplicate."""
    present = {receipt_identity(r) for r in remote_records}
    missing = []
    for r in local_records:
        k = receipt_identity(r)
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
    """Find durable backups and earlier run outputs on the box (dated daily ledgers only)."""
    root = Path(root)
    copies = collections.defaultdict(list)
    for p in daily_ledger_files(root / "vault" / "ledger"):
        copies[p.stem].append(p)
    for folder in ("output", "archive"):
        base = root / folder
        if base.exists():
            for p in sorted(base.glob("*/*.json")):
                if DAILY_RE.match(p.name):
                    copies[p.stem].append(p)
            for p in sorted(base.glob("*/restored/*.json")):
                if DAILY_RE.match(p.name):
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
                BASE_COLLECTOR: sum(collector(r) == BASE_COLLECTOR for r in lost),
                SPECIALIST_COLLECTOR: sum(collector(r) == SPECIALIST_COLLECTOR for r in lost),
                "records": [{"entity_id": r.get("entity_id"), "field": r.get("field"), "agent": r.get("agent")} for r in lost],
            }
    return restored_days

def save_backups(root, vault_dir):
    """Keep a cumulative box copy of dated daily ledgers; never replace with a smaller history."""
    backup = Path(root) / "vault" / "ledger"
    backup.mkdir(parents=True, exist_ok=True)
    for p in daily_ledger_files(Path(vault_dir) / "ledger"):
        dest = backup / p.name
        text = p.read_text(encoding="utf-8")
        if dest.exists():
            old = dest.read_text(encoding="utf-8")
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
    print(f"Vault count {result['date']}: combined {t['combined']} (honest {result['honest_total']}); layers {result['layers']}")

if __name__ == "__main__":
    main()
