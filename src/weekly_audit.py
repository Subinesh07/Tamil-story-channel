"""Weekly monetization-risk audit (2 Dec 2026) -> status/weekly_report.md (+ GitHub issue by the workflow).

What changed this week, what remains risky, what needs the owner's decision."""
import csv
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT  # noqa: E402


def git_changes(days=7):
    out = subprocess.run(["git", "log", f"--since={days} days ago", "--pretty=%s", "--no-merges"],
                         capture_output=True, text=True, cwd=ROOT).stdout.splitlines()
    skip = ("Analytics", "Status", "Approved", "status", "[skip ci]", "Thumbnail A/B", "Merge")
    return [l for l in out if not any(k in l for k in skip)][:25]


def main():
    import qc
    import series as S
    risks, decisions = [], []
    inv = json.loads((ROOT / "status" / "inventory.json").read_text(encoding="utf-8")) \
        if (ROOT / "status" / "inventory.json").exists() else []
    public = [v for v in inv if v.get("privacy") == "public"]
    # the API does not return the AI label when read; check new uploads against the disclosure record instead
    rec = (ROOT / "status" / "disclosure.md").read_text(encoding="utf-8") if (ROOT / "status" / "disclosure.md").exists() else ""
    missing = [v["id"] for v in public if v["id"] not in rec]
    if missing:
        risks.append(f"{len(missing)} public uploads not yet in the AI disclosure record (status/disclosure.md): "
                     f"{', '.join(missing[:10])} - check 'AI use' in Studio")
    rows = list(csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8")))
    held = [r for r in rows if r["status"] == "needs_fix"]
    for r in held:
        decisions.append(f"Row {r['id']} held by quality control: {r.get('fail_reason', '')[:200]}")
    data = S.load()
    fam = [s for s in data["series"] if s["genre"].startswith("family") and s["status"] in ("active", "done")][-6:]
    from collections import Counter
    for dim in S.DIMENSIONS:
        c = Counter(s.get(dim) for s in fam if s.get(dim))
        top = c.most_common(1)
        if top and top[0][1] >= 3:
            risks.append(f"{dim}: '{top[0][0]}' in {top[0][1]} of the last {len(fam)} family series")
    qc.catalogue()
    audit = (ROOT / "status" / "catalogue_audit.md").read_text(encoding="utf-8")
    for line in audit.splitlines():
        if "owner decides" in line:
            decisions.append("Old video: " + line.split("|")[2].strip() + " - " + line.split("|")[-2].strip())
    review = (ROOT / "status" / "review" / "README.md")
    if review.exists():
        waiting = [l for l in review.read_text(encoding="utf-8").splitlines() if l.startswith("- [ ]")]
        if waiting:
            decisions.append(f"{len(waiting)} scripts/videos wait for your approval (status/review/README.md)")
    week = datetime.now(timezone.utc).strftime("%d %b %Y")
    md = [f"# Weekly monetization-risk report – {week}", "", "## What changed", ""]
    md += [f"- {c}" for c in git_changes()] or ["- nothing"]
    md += ["", "## What remains risky", ""] + ([f"- {r}" for r in risks] or ["- no new risk found"])
    md += ["", "## Needs your decision", ""] + ([f"- {d}" for d in decisions] or ["- nothing"])
    md += ["", "Full details: status/catalogue_audit.md, status/diversity.md, status/production_log.csv, "
           "ASSETS_LICENCES.md, status/disclosure.md"]
    (ROOT / "status" / "diversity.md").write_text(S.diversity_table(data), encoding="utf-8")
    (ROOT / "status" / "weekly_report.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
