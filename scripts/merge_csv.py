"""git merge driver for stories.csv: three-way merge row by row (keyed by id).

    git config merge.storiescsv.driver "python3 scripts/merge_csv.py %O %A %B"

For each id: a row changed only on one side takes that side; changed on both sides takes OURS (%A, the
commit being replayed, i.e. the job's fresh work); new rows from both sides are kept. Prevents losing
freshly written stories when another job pushed first (5-6 Dec: two generate runs lost their stories)."""
import csv
import sys


def load(p):
    try:
        with open(p, encoding="utf-8", newline="") as f:
            r = csv.DictReader(f)
            return r.fieldnames or [], {row["id"]: row for row in r}
    except FileNotFoundError:
        return [], {}


def main(base_p, ours_p, theirs_p):
    _, base = load(base_p)
    f_ours, ours = load(ours_p)
    f_theirs, theirs = load(theirs_p)
    fields = list(f_theirs) + [c for c in f_ours if c not in f_theirs]
    ids = list(theirs) + [i for i in ours if i not in theirs]
    out, clash = [], []
    for i in ids:
        b, o, t = base.get(i), ours.get(i), theirs.get(i)
        if o is None:
            row = t if b is None or t != b else None      # deleted by us and untouched by them -> drop
        elif t is None:
            row = o if b is None or o != b else None
        elif b is None and o != t:     # both sides added a DIFFERENT row with the same new id
            row = t
            clash.append(o)
        elif o == b:
            row = t
        else:
            row = o
        if row is not None:
            out.append(row)
    top = max([int(r["id"]) for r in out if r["id"].isdigit()] + [0])
    taken = {r.get("publish_at") for r in out if r.get("status") not in ("parked", "failed")}
    for o in clash:                # keep our story under the next free id instead of overwriting theirs
        top += 1
        o = dict(o, id=str(top))
        if o.get("publish_at") in taken:   # same slot as another story: park it rather than post two at once
            o["status"] = "parked"
            o["fail_reason"] = ("duplicate slot (parallel write): " + (o.get("fail_reason") or ""))[:200]
        out.append(o)
    out.sort(key=lambda r: int(r["id"]) if r["id"].isdigit() else 10 ** 9)
    with open(ours_p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
