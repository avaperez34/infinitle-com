#!/usr/bin/env python3
"""Prepare a daily Infinitle Data Vault update from the latest public GitHub main.
This script never pushes. An agent pushes the generated ledger through the GitHub connector."""
import argparse, collections, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile
import urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "vault"))
import collect_specialists as cs
import count as vc

REPO = "avaperez34/infinitle-com"
PROTECTED = ["vault/collect.py", "vault/schema.json", "vault/sources.json",
             "eval.json", "scorecard.json", "agents.html", "wire.json"]

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": cs.UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def snapshot():
    head = json.loads(fetch("https://api.github.com/repos/%s/branches/main" % REPO))["commit"]["sha"]
    tree = json.loads(fetch("https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (REPO, head)))
    if tree.get("truncated"):
        raise RuntimeError("remote tree is truncated")
    files = {t["path"]: t for t in tree["tree"] if t["type"] == "blob"}
    return head, files

def remote_file(head, files, path):
    data = fetch("https://raw.githubusercontent.com/%s/%s/%s" % (REPO, head, path))
    if blob(data) != files[path]["sha"]:
        raise RuntimeError("remote file hash mismatch: " + path)
    return data

def load_remote(work, date):
    head, files = snapshot()
    v = work / "vault"
    (v / "ledger").mkdir(parents=True, exist_ok=True)
    wanted = ["vault/collect.py", "vault/schema.json", "vault/sources.json"]
    wanted += sorted(p for p in files if p.startswith("vault/ledger/") and
                     cs.re.fullmatch(r"vault/ledger/\d{4}-\d{2}-\d{2}\.json", p) and
                     Path(p).stem <= date)
    # Include any later ledger days in the integrity check as well.
    wanted += sorted(p for p in files if p not in wanted and
                     cs.re.fullmatch(r"vault/ledger/\d{4}-\d{2}-\d{2}\.json", p))
    if "vault/daily-count.json" in files:
        wanted.append("vault/daily-count.json")
    for p in wanted:
        (work / p).write_bytes(remote_file(head, files, p))
    protected = {p: files[p]["sha"] for p in PROTECTED if p in files}
    protected.update({p: files[p]["sha"] for p in wanted if p.startswith("vault/ledger/") and Path(p).stem < date})
    return head, protected

def save_json(path, obj):
    cs.write_atomic(str(path), json.dumps(obj, indent=2, ensure_ascii=False) + "\n")

def run_base(work, date):
    """Run the unchanged base collector in an isolated directory and retain only its new records."""
    v = work / "vault"
    f = cs.Fetcher()
    for p in ("agents.json", "wire.json", "eval.json", "sitemap.xml"):
        ok, why = f.allowed(cs.urllib.parse.urljoin("https://infinitle.com/", p))
        if not ok:
            return "Base collector skipped: robots.txt for %s: %s" % (p, why)
    path = v / "ledger" / (date + ".json")
    original = cs.read_text(str(path)) if path.exists() else None
    with tempfile.TemporaryDirectory(prefix="infinitle-base-") as td:
        tmp = Path(td) / "vault"
        shutil.copytree(v, tmp)
        env = dict(os.environ, TZ="Europe/Paris")
        try:
            p = subprocess.run([sys.executable, str(tmp / "collect.py")], env=env,
                               text=True, capture_output=True, timeout=150)
        except subprocess.TimeoutExpired:
            return "Base collector timed out; specialist collection continued"
        print(p.stdout, end="")
        if p.returncode:
            return "Base collector failed; specialist collection continued: " + p.stderr.strip()[-1000:]
        result = json.loads(cs.read_text(str(tmp / "ledger" / (date + ".json"))))
    old = json.loads(original)["records"] if original is not None else []
    seen = {cs.key(r) for r in old}
    added = [r for r in result["records"] if cs.key(r) not in seen]
    merged, _ = cs.merge_text(original, added, date)
    cs.write_atomic(str(path), merged)
    return None

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--skip-base", action="store_true", help="run only the specialist collector")
    ap.add_argument("--rebase", action="store_true", help="merge the last prepared additions into latest remote main without collecting again")
    ap.add_argument("--count-only", action="store_true", help="check integrity and regenerate counts from latest remote ledgers without collecting")
    args = ap.parse_args()
    if args.count_only and args.rebase:
        ap.error("--count-only and --rebase cannot be combined")
    date = cs.today_paris()
    out = ROOT / "output" / date
    pending = None
    if args.rebase:
        pending = json.loads(cs.read_text(str(out / "additions.json")))
        if pending["date"] != date:
            raise RuntimeError("pending run is for another date")

    with tempfile.TemporaryDirectory(prefix="infinitle-vault-") as td:
        work = Path(td)
        head, protected = load_remote(work, date)
        v = work / "vault"
        path = v / "ledger" / (date + ".json")
        original = cs.read_text(str(path)) if path.exists() else None
        integrity = vc.restore_integrity(ROOT, v)
        restored_today = []
        if date in integrity:
            restored_today = vc.missing_records(
                json.loads(original)["records"] if original is not None else [],
                json.loads(cs.read_text(str(path)))["records"])
        schema = json.loads(cs.read_text(str(v / "schema.json")))
        previous = [json.loads(cs.read_text(str(p))) for p in sorted((v / "ledger").glob("*.json")) if p.stem < date]
        problems = []

        if args.count_only:
            additions = []
            report = {"sources": [], "network": [], "problems": []}
        elif pending is not None:
            additions = pending["records"]
            report = pending["report"]
            problems = pending.get("problems", [])
            cs.apply_diff(additions, previous)
        else:
            if not args.skip_base:
                problem = run_base(work, date)
                if problem:
                    problems.append(problem)
            after_base = cs.read_text(str(path)) if path.exists() else None
            sources = json.loads(cs.read_text(str(v / "sources.json")))
            records, report = cs.collect(sources, schema, date)
            cs.apply_diff(records, previous)
            merged, _ = cs.merge_text(after_base, records, date)
            initial_count = len(json.loads(original)["records"]) if original is not None else 0
            additions = json.loads(merged)["records"][initial_count:]
            problems.extend(report.get("problems", []))

        # Restored historical receipts are preserved exactly as previously recorded.
        restored_keys = {vc.canonical(r) for r in restored_today}
        additions = [r for r in additions if vc.canonical(r) not in restored_keys]
        for r in additions:
            cs.validate(r, schema)
        base_text = original
        if date in integrity:
            if original is None:
                base_text = json.dumps({"name": "Infinitle Data Vault daily ledger", "date": date, "records": restored_today}, indent=2)
            else:
                base_text = vc.append_restored(original, restored_today, date)
        merged, fresh = cs.merge_text(base_text, additions, date)
        fresh = restored_today + fresh
        additions = restored_today + additions
        if original is not None or merged is not None:
            if fresh or original is not None:
                cs.write_atomic(str(path), merged)
        final = json.loads(merged)
        initial = json.loads(original)["records"] if original is not None else []
        assert final["records"][:len(initial)] == initial

        if out.exists() and not args.rebase:
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            archive = ROOT / "archive" / (date + "-" + stamp)
            archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(out), str(archive))
        out.mkdir(parents=True, exist_ok=True)

        target = out / (date + ".json")
        if original is not None or fresh:
            cs.write_atomic(str(target), merged)
        cs.write_atomic(str(out / "remote-before.json"), original if original is not None else "null\n")
        save_json(out / "additions.json", {"date": date, "records": additions, "report": report, "problems": problems})

        changes = []
        for r in final["records"]:
            if r.get("change_type") in ("changed", "removed"):
                changes.append({k: r.get(k) for k in ("agent", "entity_id", "field", "previous_value", "value", "source_url", "source_tier", "change_type")})
        current_keys = {cs.key(r) for r in final["records"]}
        missing = []
        if previous:
            for r in previous[-1]["records"]:
                if cs.key(r) not in current_keys:
                    missing.append({"agent": r["agent"], "entity_id": r["entity_id"], "field": r["field"]})
        counts = collections.Counter(r["agent"] for r in fresh)
        summary = {
            "date": date,
            "timezone": "Europe/Paris",
            "repository": REPO,
            "branch": "main",
            "base_commit": head,
            "target_path": "vault/ledger/%s.json" % date,
            "merged_file": str(target),
            "merged_bytes": len(merged.encode("utf-8")),
            "merged_git_sha": blob(merged.encode("utf-8")),
            "previous_date": previous[-1]["date"] if previous else None,
            "baseline": not previous,
            "existing_records": len(initial),
            "added_records": len(fresh),
            "total_records": len(final["records"]),
            "added_per_specialist": {a: counts.get(a, 0) for a in cs.SITES},
            "change_type_counts": dict(collections.Counter(r["change_type"] for r in final["records"])),
            "changes": changes,
            "missing_from_today": missing,
            "wire": {
                "modified": False,
                "review_required": bool(changes),
                "note": "No Wire entry is written automatically. A change must be independently verified and reviewed before publishing."
            },
            "protected_remote_git_sha": protected,
            "sources": report.get("sources", []),
            "network": report.get("network", []),
            "problems": problems,
        }
        restored_dir = out / "restored"
        if restored_dir.exists():
            shutil.rmtree(restored_dir)
        push_files = []
        if fresh:
            push_files.append({"path": "vault/ledger/%s.json" % date, "local_file": str(target)})
        for day in sorted(integrity):
            if day == date:
                continue
            dest = restored_dir / (day + ".json")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(v / "ledger" / (day + ".json"), dest)
            push_files.append({"path": "vault/ledger/%s.json" % day, "local_file": str(dest)})

        local_count = ROOT / "vault" / "daily-count.json"
        corrections = []
        if (v / "daily-count.json").exists():
            corrections.extend(vc.read_json(v / "daily-count.json").get("corrections", []))
        if local_count.exists():
            corrections.extend(vc.read_json(local_count).get("corrections", []))
        corrections = vc.merge_corrections(corrections)
        for day, info in sorted(integrity.items()):
            corrections = vc.merge_corrections(corrections, [{
                "date": date,
                "file": "vault/ledger/%s.json" % day,
                "old_value": "remote ledger missing %d receipt(s)" % info["restored_records"],
                "new_value": "restored %d receipt(s) from box copy" % info["restored_records"],
                "evidence": {"base_commit": head, "remote_file_missing": info["remote_file_missing"],
                             "base_collector": info["base_collector"], "specialist_collector": info["specialist_collector"]},
            }])
        # Start from the remote correction log plus local corrections.
        if (v / "daily-count.json").exists():
            (v / "daily-count.json").unlink()
        count_output = out / "daily-count.json"
        if count_output.exists():
            count_output.unlink()
        daily_count = vc.generate(v, as_of=date, output=count_output, extra_corrections=corrections)
        shutil.copyfile(count_output, local_count)
        private_attr = Path("/workspace/infinitle-vault/private/attribution.py")
        if private_attr.exists():
            subprocess.run([sys.executable, str(private_attr), "--vault-dir", str(v),
                            "--date", date, "--public-count", str(count_output),
                            "--public-count", str(local_count)], check=False)
        vc.save_backups(ROOT, v)
        push_files.append({"path": "vault/daily-count.json", "local_file": str(count_output)})
        summary["integrity"] = integrity
        summary["daily_count_file"] = str(count_output)
        summary["files_to_push"] = push_files

        save_json(out / "diff.json", summary)
        for name in ("collect.py", "schema.json", "sources.json"):
            shutil.copyfile(v / name, ROOT / "vault" / name)
        print(json.dumps({k: summary[k] for k in ("date", "base_commit", "merged_file", "existing_records", "added_records", "total_records", "added_per_specialist", "previous_date")}, indent=2))
        print("Diff summary:", out / "diff.json")
        if problems:
            print("Problems:", len(problems), "(see diff.json)")

if __name__ == "__main__":
    main()
