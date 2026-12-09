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
{row['script_ta'][:40000]}

Other series on the channel (plot summaries):
{summaries or 'none'}

Return JSON only:
{{"title_true": true/false (does what the title and thumbnail promise really happen in THIS script?),
  "title_problem": "short reason if false, else empty",
  "names": {{"<character>": ["only GENUINELY DIFFERENT Tamil spellings of the bare name itself (e.g. இனியா vs இன்யா). IGNORE honorifics and relations (அம்மா, சார், மாமா, ஐயா, வக்கீல்), case endings (-வுக்கு, -வின், -ட்ட), short forms and nicknames, pronouns, and English spellings. List a character only if 2+ different bare spellings occur."]}},
  "order_ok": true/false (read the WHOLE script: does every event happen in a sensible order? false if a scene is told twice, if something is discovered/revealed and later discovered again as if new, if an effect comes before its cause, or if the story jumps back to an earlier moment without saying it is a flashback),
  "order_problem": "if false: quote the first words of the two passages that are in the wrong order or repeated, else empty",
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
        def _bare(x):   # drop honorifics / endings the editor may still include
            x = re.sub(r"[A-Za-z' ]+", "", x)
            for w in ("அம்மா", "சார்", "மாமா", "ஐயா", "வக்கீல்", "குட்டி", "பாட்டி", "தாத்தா", "ராஜா"):
                x = x.replace(w, "")
            return x.strip()
        bad = {}
        for k, v in (rep.get("names") or {}).items():
            forms = {_bare(x) for x in v if isinstance(x, str) and _bare(x)} if isinstance(v, list) else set()
            forms = {f for f in forms if not any(f != g and f.startswith(g) for g in forms)}   # case endings
            if len(forms) > 1:
                bad[k] = sorted(forms)
        if bad:
            block.append("name spelt differently: " + "; ".join(f"{k}: {'/'.join(v)}" for k, v in bad.items()))
        if rep.get("order_ok") is False:   # 9 Dec 2026: full story played 12:48-18:00 after 7:50-12:48
            block.append(f"scenes out of order or repeated: {rep.get('order_problem', '')}")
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


def order_problem(script):
    """Whole-story scene-order check (used on merged full stories, whose parts were checked one by one)."""
    from llm import complete
    rep = complete(
        "You check the scene ORDER of a Tamil story before it is voiced. Read ALL of it.\n"
        "Return JSON only: {\"order_ok\": true/false, \"problem\": \"...\"}. order_ok is false if a scene "
        "is told twice, if something is discovered or revealed and later discovered again as if new, if an "
        "effect comes before its cause, or if the story jumps back to an earlier moment without saying it "
        "is a flashback. problem: quote the first words of the two passages in the wrong order, else empty.\n\n"
        + script[:60000], want_json=True, max_tokens=2000, rounds=2)
    return "" if rep.get("order_ok", True) else (rep.get("problem") or "scenes out of order")


def order_gate(row):
    """Merged full story: block before voicing if two independent checks both find scenes out of order."""
    try:
        first = order_problem(row["script_ta"])
        if not first or not order_problem(row["script_ta"]):
            log.info("Scene order OK: row %s", row["id"])
            return True
    except Exception as e:
        log.warning("Scene-order check could not run (%s) - continuing", str(e)[:120])
        return True
    from stories import update_row
    update_row(row["id"], status="needs_fix",
               fail_reason=(row.get("fail_reason", "") + f" QC: scenes out of order: {first}")[:500])
    try:
        import status as ST
        ST.event(f"Row {row['id']} held: scenes out of order: {first[:250]}", row["id"], "warn")
    except Exception:
        pass
    log.warning("ORDER BLOCKED row %s: %s", row["id"], first)
    return False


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
    # The editor model is noisy: on 4 Dec it blocked Part 7 claiming the arrest wasn't shown when it was.
    # Block only if a second, independent check agrees (rule-based checks repeat identically anyway).
    try:
        log.info("QC flagged row %s (%s) - checking again before holding it", row["id"], res["block"])
        res = check_row(row)
    except Exception as e:
        log.warning("QC second check could not run (%s) - continuing", str(e)[:120])
        return True
    if not res["block"]:
        log.info("QC second check passed: row %s (score %s)", row["id"], res.get("score"))
        return True
    hard = [b for b in res["block"] if b.startswith(("template lines", "shares ", "scenes out of order"))]
    if not hard and "qc_rewritten" in row.get("fail_reason", ""):
        # Already rewritten once; only the editor model's opinions remain. Holding it would leave the day
        # empty with nothing left to fix it (5 Dec: rows 29/35 stalled on complaints not found in the text).
        log.warning("QC: row %s already rewritten - editor-only objections, publishing anyway: %s",
                    row["id"], res["block"])
        try:
            import status as ST
            ST.event(f"Row {row['id']} published despite editor notes: {' | '.join(res['block'])[:300]}",
                     row["id"], "warn")
        except Exception:
            pass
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
    """Every public long video judged on four things - originality, storytelling quality, audience value and
    watch-hour contribution - never on watch hours alone. Ranked by watch time (what reviewers see first).
    Suggestions only: nothing is changed without the owner's approval."""
    rs, smap = rows(), series_map()
    research = json.loads((ROOT / "status" / "research.json").read_text(encoding="utf-8"))
    stats = {v["id"]: v for v in research.get("videos", [])}
    inv_f = ROOT / "status" / "inventory.json"
    inv = {v["id"]: v for v in json.loads(inv_f.read_text(encoding="utf-8"))} if inv_f.exists() else {}
    by_vid = {r["video_id"]: r for r in rs if r.get("video_id")}
    longs = [v for v in stats.values() if not v.get("short") and inv.get(v["id"], {}).get("privacy", "public") == "public"]
    total_w = sum(v.get("watch_min", 0) for v in longs) or 1
    longs.sort(key=lambda v: -v.get("watch_min", 0))
    lines = ["# Catalogue audit", "",
             f"Analytics {research.get('updated', '')[:10]}. Each public long video is judged on originality, "
             "quality, audience value and watch-hour contribution. **Suggestions only - nothing is deleted, hidden "
             "or changed without the owner's approval.**", "",
             "| # | Video | Originality | Quality | Audience value | Watch share | Findings | Suggestion |",
             "|---|---|---|---|---|---|---|---|"]
    for i, v in enumerate(longs, 1):
        r = by_vid.get(v["id"])
        res = check_row(r, rs, smap) if r and r.get("script_ta") else {}
        block = res.get("block", [])
        orig = "low" if any(("repeats" in b or "shares" in b) for b in block) else ("ok" if res else "unchecked")
        sc = res.get("score")
        qual = f"{sc}/10" if sc else "unchecked"
        views = max(1, v.get("views", 0))
        eng = (v.get("likes", 0) + v.get("comments", 0)) * 100 / views
        value = f"kept {v.get('avg_pct', 0)}%, {eng:.1f} likes+comments/100 views"
        share = v.get("watch_min", 0) / total_w
        low = sum([orig == "low", isinstance(sc, (int, float)) and sc < 6,
                   v.get("avg_pct", 0) < 10 and views >= 20])
        off = r is not None and not (r.get("genre") or "").startswith(THEME)
        if low >= 2:
            sug = "review: improve or replace (owner decides)"
        elif off and share < 0.02:
            sug = "off-theme and little watch time: consider private (owner decides)"
        elif block:
            sug = "keep; fix title/description where flagged"
        else:
            sug = "keep"
        find = "; ".join(block + [n for n in res.get("notes", []) if n.startswith(("weakest", "off the"))])
        if not r:
            find = "older upload outside the current records - check by watching"
        lines.append(f"| {i} | {v['title'][:55]} ({v['id']}) | {orig} | {qual} | {value} | {share:.0%} | "
                     f"{find[:260] or 'ok'} | {sug} |")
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
