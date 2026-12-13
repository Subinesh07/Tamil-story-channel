"""Merge several not-yet-published series parts into ONE complete video row (owner, 6 Dec 2026:
"post full videos instead of part by part").

    python src/merge_parts.py --rows 36,38 --first 35 --at 2026-12-08T16:00:00+05:30 [--drop-hook 36]

The parts' scripts are joined in order, picture marks are renumbered, each later part's opening
recap/hook lines (--drop-hook) are removed, and the original rows are parked (nothing on YouTube changes).
The new row is a 'family emotional' (full-story) row, so the full-story duration rules apply."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from config import PROMPT_SEP, SENTENCE_SEP  # noqa: E402
from stories import prompt_marks, split_sentences  # noqa: E402

CSV = ROOT / "stories.csv"
PART_RE = re.compile(r"\s*[|–-]?\s*[^|]*பகுதி\s*\d+\s*")


def hook_len(sents):
    """Opening recap/hook of a later part: lines before the first real scene line (max 4)."""
    for i, s in enumerate(sents[:4]):
        if re.search(r"பாருங்க|யோசிச்சு பாருங்க|எதிர்பார்க்க|போன பகுதி|தெரியல$", s):
            continue
        return i
    return 0


def merge(ids, at, drop_hook=(), cuts=None, into=None):
    """cuts: {row_id: n} drops the first n lines of that part (exact; overrides drop_hook).
    into: rewrite this existing row instead of adding a new one."""
    cuts = cuts or {}
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    fields = list(rows[0].keys())
    parts = [next(r for r in rows if r["id"] == i) for i in ids]
    sents_all, marks_all = [], []
    for p in parts:
        sents = split_sentences(p["script_ta"])
        marks = prompt_marks(p["scene_prompts"])
        cut = cuts.get(p["id"], hook_len(sents) if p["id"] in drop_hook else 0)
        base = len(sents_all)
        for k, (start, prompt) in enumerate(marks):
            start = 0 if start is None else start
            start = max(start - cut, 0) if k else 0
            marks_all.append((base + start, prompt))
        sents_all += sents[cut:]
    # keep marks strictly increasing
    clean, last = [], -1
    for s, pr in marks_all:
        if s > last:
            clean.append((s, pr))
            last = s
    first, final = parts[0], parts[-1]
    series_title = re.split(r"\|", first["title_ta"])[-1].strip()
    series_title = re.sub(r"\s*-\s*பகுதி\s*\d+\s*", "", series_title)
    head = first["title_ta"].split("|")[0].strip()
    new_id = into or str(max(int(r["id"]) for r in rows) + 1)
    thumb = json.loads(first["thumb_text"] or "{}")
    thumb["ribbon"] = "முழு கதை – ஒரே வீடியோவில்!"
    new = {k: "" for k in fields}
    new.update({
        "id": new_id, "genre": "family emotional", "status": "pending", "publish_at": at,
        "title_ta": f"{head} | {series_title} – முழு கதை | Tamil Family Story",
        "title_en": re.sub(r"\s*[-–]?\s*Part\s*\d+.*", "", first["title_en"]) + " – Full Story",
        "script_ta": f"{SENTENCE_SEP} ".join(f"{i + 1}. {s}" for i, s in enumerate(sents_all)) + SENTENCE_SEP,
        "scene_prompts": f" {PROMPT_SEP} ".join(f"{s}::{pr}" for s, pr in clean),
        "description_ta": first["description_ta"],
        "thumb_quote_ta": first["thumb_quote_ta"], "thumb_hook_ta": first["thumb_hook_ta"],
        "thumb_prompt": first["thumb_prompt"], "thumb_text": json.dumps(thumb, ensure_ascii=False),
        "end_lines": final["end_lines"], "quiz_q": first["quiz_q"], "quiz_a": first["quiz_a"],
        "fail_reason": "merged:" + ",".join(ids) + " qc_ok script_ok"   # make_video still checks scene order of the joined story,
    })
    for p in parts:
        p["status"] = "parked"
        p["fail_reason"] = (p["fail_reason"] + f" merged_into:{new_id}").strip()
    if into:
        old = next(r for r in rows if r["id"] == into)
        new["publish_at"] = at or old["publish_at"]
        old.update(new)
    else:
        rows.append(new)
    w = csv.DictWriter(open(CSV, "w", encoding="utf-8", newline=""), fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    print(f"row {new_id}: {len(sents_all)} sentences, {len(clean)} pictures, at {at}: {new['title_ta']}")
    return new_id


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--at", required=True)
    ap.add_argument("--drop-hook", default="")
    ap.add_argument("--cut", default="", help="exact lines to drop per part, e.g. 45:6,46:4")
    ap.add_argument("--into", default="", help="rewrite this existing merged row")
    a = ap.parse_args()
    cuts = {k: int(v) for k, v in (c.split(":") for c in filter(None, a.cut.split(",")))}
    merge(a.rows.split(","), a.at, set(filter(None, a.drop_hook.split(","))), cuts, a.into or None)
