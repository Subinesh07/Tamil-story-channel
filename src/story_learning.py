"""Learning loop for standalone family stories (6 Dec 2026).

Joins status/story_types.json (which story type and narration each row used, written by generate_stories.py)
with status/analytics.json (per-video views and average % viewed, written by tracker.py), and writes
status/story_learning.json + reports/story-learning.md. series.story_style() then gives 2 of every 3 new
stories the best-retaining types and narration; the third keeps exploring.

python src/story_learning.py
"""
import csv
import json
import logging
import statistics
from datetime import date

from config import ROOT

log = logging.getLogger("story_learning")
MIN_VIDEOS = 2          # a type needs at least this many published videos before it can be called "best"
MIN_AGE_DAYS = 3        # ignore videos younger than this (numbers still settling)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    import series as S
    st = ROOT / "status"
    types = json.loads((st / "story_types.json").read_text(encoding="utf-8")) if (st / "story_types.json").exists() else {}
    stats = json.loads((st / "analytics.json").read_text(encoding="utf-8")).get("videos", [])
    by_vid = {v["id"]: v for v in stats}
    rows = {r["id"]: r for r in csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8"))}
    today = date.today()
    seen = []
    for rid, style in types.items():
        r = rows.get(rid) or {}
        vid = (r.get("video_id") or "").split()[0] if r.get("video_id") else ""
        v = by_vid.get(vid)
        if not v or not v.get("published"):
            continue
        if (today - date.fromisoformat(v["published"])).days < MIN_AGE_DAYS:
            continue
        seen.append({"row": rid, "type": style["type"], "narration": style["narration"], "pct": v["pct"],
                     "avg_sec": v["avg_sec"], "views": v["views"], "title": v["title"][:60]})

    def table(key):
        out = {}
        for x in seen:
            out.setdefault(x[key], []).append(x)
        return {k: {"videos": len(v), "pct": round(statistics.mean(i["pct"] for i in v), 1),
                    "avg_sec": int(statistics.mean(i["avg_sec"] for i in v)), "views": sum(i["views"] for i in v)}
                for k, v in out.items()}

    t, n = table("type"), table("narration")
    ranked = sorted((k for k, v in t.items() if v["videos"] >= MIN_VIDEOS), key=lambda k: -t[k]["avg_sec"])
    best_n = max((k for k, v in n.items() if v["videos"] >= MIN_VIDEOS), key=lambda k: n[k]["avg_sec"], default="")
    result = {"updated": str(today), "videos": len(seen), "by_type": t, "by_narration": n,
              "best_types": ranked[:3], "best_narration": best_n}
    (st / "story_learning.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = [f"# Story learning – {today}", "",
             f"{len(seen)} published standalone stories with a recorded type (older than {MIN_AGE_DAYS} days).",
             "Ranked by average watch time per viewer (seconds); a type needs "
             f"{MIN_VIDEOS}+ videos to count as best.", "",
             "| Story type | Videos | Avg watch (s) | Avg % viewed | Views |", "|---|---|---|---|---|"]
    for k in sorted(t, key=lambda k: -t[k]["avg_sec"]):
        lines.append(f"| {S.ELDER_STORY_TYPES[int(k)][:70]}… | {t[k]['videos']} | {t[k]['avg_sec']} | {t[k]['pct']} | {t[k]['views']} |")
    lines += ["", "| Narration | Videos | Avg watch (s) | Avg % viewed |", "|---|---|---|---|"]
    for k, v in n.items():
        lines.append(f"| {k} | {v['videos']} | {v['avg_sec']} | {v['pct']} |")
    lines += ["", f"Next stories favour types {ranked[:3] or 'none yet (still rotating)'} and narration "
              f"'{best_n or 'alternating'}'; every third story keeps exploring."]
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "story-learning.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log.info("Story learning: %d videos, best types %s, best narration %s", len(seen), ranked[:3], best_n or "-")


if __name__ == "__main__":
    main()
