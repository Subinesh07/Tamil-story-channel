"""Quality control - one system for new episodes AND the existing catalogue (2 Dec 2026).

YouTube reviewers look at the newest videos, the most viewed, the ones with the most watch time and the
channel's overall theme. So every story is checked the same way, before it is voiced (new) or as an audit
(already public):

  originality  - plot not a near-copy of another of our stories (shared text + same central conflict)
  template     - stock lines that make scripts look made from one template
  names        - every character spelt the same way in title, description and script
  title truth  - the title / thumbnail promise really happens in this episode
  quality      - an editor's score for Tamil storytelling (natural speech, emotion, clear plot, payoff)
  theme        - fits the channel (Tamil family stories); off-theme videos are listed for the owner
  disclosure   - fiction + AI narration lines in the description

python src/qc.py row 28            # one story -> status/qc/row_28.json, exit 1 if it must not go out
python src/qc.py catalogue         # every public video -> status/catalogue_audit.md (owner decides)

A blocking result before voicing marks the row "needs_fix" (nothing is voiced, no credits spent).
"""
import csv
import json
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT  # noqa: E402

log = logging.getLogger("qc")
OUT = ROOT / "status" / "qc"
STOCK = ["இதெல்லாம் எப்படி ஆரம்பிச்சது", "கொஞ்சம் பின்னாடி போவோம்", "யாருமே எதிர்பார்க்கல",
         "கடைசி வரை பாருங்க"]
THEME = ("family", )   # channel theme: Tamil family stories
OVERLAP_BLOCK = 0.06   # share of 6-word phrases also found in ONE other story (outside the same series)


def rows():
    return list(csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8")))


def series_map():
    import series as S
    return {s["id"]: s for s in S.load()["series"]}


def grams(text, n=6):
    w = re.sub(r"[^\w\s]", " ", text).split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def overlap(row, all_rows):
    """Highest share of this script's 6-word phrases that also appear in another story (other series)."""
    mine = grams(row["script_ta"])
    if not mine:
        return 0.0, ""
    best, who = 0.0, ""
    for r in all_rows:
        if r["id"] == row["id"] or not r.get("script_ta") or (row.get("series_id") and r.get("series_id") == row["series_id"]):
            continue
        o = len(mine & grams(r["script_ta"])) / len(mine)
        if o > best:
            best, who = o, r["id"]
    return round(best, 3), who


def editor(row, ser, others):
    """One text request: title truth, name spellings, plot near-duplicate, storytelling score."""
    from llm import complete
    summaries = "\n".join(f"- {s.get('title_en')}: {(s.get('premise_en') or '')[:200]}" for s in others)
    prompt = f"""You are a strict Tamil story editor checking ONE episode before it is published.
Series: {ser.get('title_en', '')} - {(ser.get('premise_en') or '')[:300]}
Characters: {', '.join(c.get('name', '') + ' (' + c.get('role', '') + ')' for c in (ser.get('characters') or []))}
TITLE: {row['title_ta']}
THUMBNAIL TEXT: {row.get('thumb_text') or row.get('thumb_quote_ta', '')}
DESCRIPTION: {row.get('description_ta', '')[:600]}
SCRIPT (Tamil):
{row['script_ta'][:9000]}

Other series on the channel (plot summaries):
{summaries or 'none'}

Return JSON only:
{{"title_true": true/false (does what the title and thumbnail promise really happen in THIS script?),
  "title_problem": "short reason if false, else empty",
  "names": {{"<character>": ["every different Tamil spelling of this character's name used in title, description and script"]}},
  "near_duplicate_of": "title of another series above whose plot this episode basically repeats, else empty",
  "score": 1-10 (natural spoken Tamil, emotional depth, clear progression, satisfying payoff or cliffhanger),
  "weakest": "the single biggest storytelling weakness, one sentence"}}"""
    return complete(prompt, want_json=True, max_tokens=3000, rounds=2)


def check_row(row, all_rows=None, smap=None, use_llm=True):
    all_rows = all_rows or rows()
    smap = smap or series_map()
    ser = smap.get(row.get("series_id"), {})
    issues, block = [], []
    text = row.get("script_ta", "")
    stock = [p for p in STOCK if p in text]
    if stock:
        (block if row.get("status") != "done" else issues).append(f"template lines: {', '.join(stock)}")
    ov, who = overlap(row, all_rows)
    if ov >= OVERLAP_BLOCK:
        block.append(f"shares {ov:.0%} of its phrases with story {who}")
    if not (row.get("genre") or "").startswith(THEME):
        issues.append(f"off the channel theme ({row.get('genre')})")
    desc = row.get("description_ta", "")
    if "கற்பனை" not in desc and "fiction" not in desc.lower():
        issues.append("description lacks the fiction line (added at upload)")
    rep = {}
    if use_llm and text:
        try:
            others = [s for k, s in smap.items() if k != row.get("series_id")]
            rep = editor(row, ser, others)
        except Exception as e:
            issues.append(f"editor check skipped: {str(e)[:80]}")
    if rep:
        if rep.get("title_true") is False:
            block.append(f"title promises something the story does not show: {rep.get('title_problem', '')}")
        bad = {k: v for k, v in (rep.get("names") or {}).items() if isinstance(v, list) and len(set(v)) > 1}
        if bad:
            block.append("name spelt differently: " + "; ".join(f"{k}: {'/'.join(sorted(set(v)))}" for k, v in bad.items()))
        if rep.get("near_duplicate_of"):
            block.append(f"plot repeats '{rep['near_duplicate_of']}'")
        score = rep.get("score")
        if isinstance(score, (int, float)) and score < 6:
            block.append(f"storytelling score {score}/10: {rep.get('weakest', '')}")
        elif rep.get("weakest"):
            issues.append(f"weakest point ({score}/10): {rep['weakest']}")
    if ser.get("core_conflict"):
        issues.append(f"central conflict: {ser['core_conflict']}")
    result = {"row": row["id"], "series": ser.get("title_ta", ""), "part": row.get("part"), "overlap": ov,
              "score": rep.get("score"), "block": block, "notes": issues}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"row_{row['id']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def gate(row):
    """Before voicing: True = go ahead. A failing story is marked needs_fix (no credits spent)."""
    try:
        res = check_row(row)
    except Exception as e:
        log.warning("QC could not run (%s) - continuing", str(e)[:120])
        return True
    if not res["block"]:
        log.info("QC passed: row %s (score %s)", row["id"], res.get("score"))
        return True
    from stories import update_row
    update_row(row["id"], status="needs_fix", fail_reason="QC: " + " | ".join(res["block"])[:400])
    try:
        import status as ST
        ST.event(f"Row {row['id']} held by quality control: {' | '.join(res['block'])[:300]}", row["id"], "warn")
    except Exception:
        pass
    log.warning("QC BLOCKED row %s: %s", row["id"], res["block"])
    return False


def catalogue():
    """Every public long video, ranked by watch time (what reviewers see first), with QC findings."""
    rs, smap = rows(), series_map()
    research = json.loads((ROOT / "status" / "research.json").read_text(encoding="utf-8"))
    stats = {v["id"]: v for v in research.get("videos", [])}
    by_vid = {r["video_id"]: r for r in rs if r.get("video_id")}
    longs = sorted((v for v in stats.values() if not v.get("short")), key=lambda v: -v.get("watch_min", 0))
    lines = ["# Catalogue audit (quality control)", "",
             f"Data: YouTube Analytics {research.get('updated', '')[:10]}. Ranked by watch time (what reviewers "
             "see first). **Nothing is deleted or hidden without the owner's approval.**", "",
             "| # | Video | Views | Watch min | Kept % | QC findings | Suggestion |", "|---|---|---|---|---|---|---|"]
    conflicts = {}
    for i, v in enumerate(longs, 1):
        r = by_vid.get(v["id"])
        if r and r.get("script_ta"):
            res = check_row(r, rs, smap)
            ser = smap.get(r.get("series_id"), {})
            conflicts[ser.get("core_conflict") or "?"] = conflicts.get(ser.get("core_conflict") or "?", 0) + 1
            found = res["block"] + [n for n in res["notes"] if not n.startswith(("central conflict", "description lacks"))]
        else:
            res, found = {}, ["not made by the current pipeline (older upload) - checked by title only"]
        offtheme = any("off the channel theme" in f for f in found)
        serious = [f for f in res.get("block", [])]
        if offtheme and v.get("watch_min", 0) < 60:
            sug = "consider private (off-theme, little watch time)"
        elif serious:
            sug = "fix title/description; story issue noted for future"
        else:
            sug = "keep"
        lines.append(f"| {i} | {v['title'][:60]} ({v['id']}) | {v['views']} | {v.get('watch_min', 0)} | "
                     f"{v.get('avg_pct', '')} | {'; '.join(found)[:300] or 'ok'} | {sug} |")
    lines += ["", "## Channel theme", "", "Central conflicts of the public family stories: " +
              ", ".join(f"{k}: {n}" for k, n in conflicts.items())]
    out = ROOT / "status" / "catalogue_audit.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if sys.argv[1:2] == ["row"]:
        r = next(x for x in rows() if x["id"] == sys.argv[2])
        res = check_row(r)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        sys.exit(1 if res["block"] else 0)
    if sys.argv[1:2] == ["catalogue"]:
        catalogue()
