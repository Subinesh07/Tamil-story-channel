"""Editorial review (2 Dec 2026): automation produces, the owner approves.

Stage 1 - script: every upcoming story gets status/review/row_N.md (premise, six story dimensions, QC result,
          full Tamil script). Approve: Actions -> "Approve script" -> row ids.
Stage 2 - pictures + final video: uploaded PRIVATE without a schedule; watch it in Studio, then
          Actions -> "Approve video" -> row id (schedules it and its Shorts).

python src/review.py           # writes the review files + status/review/README.md (the to-do list)
python src/review.py approve 28,29
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT  # noqa: E402

OUT = ROOT / "status" / "review"


def main():
    import series as S
    rows = list(csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8")))
    smap = {s["id"]: s for s in S.load()["series"]}
    OUT.mkdir(parents=True, exist_ok=True)
    scripts, videos = [], []
    for r in sorted(rows, key=lambda r: r.get("publish_at") or ""):
        fr = r.get("fail_reason") or ""
        if r["status"] in ("pending", "needs_fix") and "script_ok" not in fr:
            ser = smap.get(r.get("series_id"), {})
            qc = OUT.parent / "qc" / f"row_{r['id']}.json"
            qcs = json.loads(qc.read_text(encoding="utf-8")) if qc.exists() else {}
            dims = " / ".join(ser.get(d) or "?" for d in S.DIMENSIONS)
            (OUT / f"row_{r['id']}.md").write_text(
                f"# Row {r['id']} - {ser.get('title_ta', '')} part {r.get('part')} ({r.get('publish_at', '')[:16]})\n\n"
                f"**Title:** {r['title_ta']}\n\n**Series premise:** {ser.get('premise_en', '')}\n\n"
                f"**Story dimensions:** {dims}\n\n**Quality control:** score {qcs.get('score', '-')}, "
                f"blocks: {qcs.get('block') or 'none'}, notes: {qcs.get('notes') or '-'}\n\n"
                f"**Status:** {r['status']} {fr}\n\n---\n\n{r['script_ta']}\n", encoding="utf-8")
            scripts.append(f"- [ ] Row {r['id']} ({r.get('publish_at', '')[:10]}) {r['title_ta'][:70]} -> status/review/row_{r['id']}.md")
        if r["status"] == "done" and ("needs_approval" in fr or " hold" in f" {fr}"):
            videos.append(f"- [ ] Row {r['id']} https://studio.youtube.com/video/{r['video_id']}/edit {r['title_ta'][:60]}")
    (OUT / "README.md").write_text(
        "# Editorial review - to do\n\n## Scripts to approve (Actions -> Approve script)\n" +
        ("\n".join(scripts) or "none") + "\n\n## Finished videos to watch and approve (Actions -> Approve video)\n" +
        ("\n".join(videos) or "none") + "\n", encoding="utf-8")
    print((OUT / "README.md").read_text(encoding="utf-8"))


def approve(ids):
    from stories import load_rows, update_row
    rows = {r["id"]: r for r in load_rows()}
    for rid in [x.strip() for x in ids.split(",") if x.strip()]:
        r = rows.get(rid)
        if not r:
            print("no row", rid)
            continue
        fr = (r.get("fail_reason") or "").replace("qc_rewritten", "").strip()
        st = "pending" if r["status"] == "needs_fix" else r["status"]
        update_row(rid, status=st, fail_reason=f"{fr} script_ok qc_ok".strip() if r["status"] == "needs_fix"
                   else f"{fr} script_ok".strip())
        print("script approved:", rid)


if __name__ == "__main__":
    if sys.argv[1:2] == ["approve"]:
        approve(sys.argv[2])
    else:
        main()
