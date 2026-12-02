"""Replace ONE wrong picture in an uploaded (scheduled) video, reusing the voice and every other picture.

2 Dec 2026 (owner): நிழல் நிஜமானால் Part 6 had a man in a saree at 6:41 - redo only that picture.

python src/replace_picture.py --row 24 --at 401 --old H5TaSNvENuE [--index 18]

1. Finds which saved picture is on screen at --at seconds (frame of the kept video vs every saved picture),
   unless --index is given.
2. Moves only that picture aside, so the normal pipeline draws (and checks) just that one again.
3. Renders the video again (saved voice + saved pictures) and uploads it at the same scheduled time,
   with the same thumbnail, playlist and pending comment. Its Shorts are NOT made again: the old Shorts'
   descriptions are pointed at the new video instead.
4. The old upload is left for the owner to delete in Studio (deleting cannot be undone).
"""
import argparse
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("replace_picture")


def frame_at(video, at, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at), "-i", str(video), "-frames:v", "1", str(out)],
                   check=True)
    return out


def best_match(frame, pics):
    """Saved picture closest to the frame (small grey copies; the video has subtitles and slow zoom)."""
    def small(p):
        im = Image.open(p).convert("L").resize((96, 54))
        return im.crop((8, 4, 88, 40))   # middle part: no subtitles, less zoom edge
    f = small(frame)
    scores = sorted((ImageStat.Stat(ImageChops.difference(f, small(p))).mean[0], p) for p in pics)
    for s, p in scores[:4]:
        log.info("  %-28s difference %.1f", p.name, s)
    return scores[0][1]


def point_shorts(old, new):
    """Shorts whose description links the old video now link the new one."""
    from competitors import client
    yt = client()
    pl = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"][
        "relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           yt.playlistItems().list(part="contentDetails", playlistId=pl, maxResults=50).execute().get("items", [])]
    changed = []
    for k in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet", id=",".join(ids[k:k + 50])).execute().get("items", []):
            sn = v["snippet"]
            if old in sn.get("description", "") and v["id"] != new:
                sn["description"] = sn["description"].replace(old, new)
                yt.videos().update(part="snippet", body={"id": v["id"], "snippet": {
                    k2: sn[k2] for k2 in ("title", "description", "categoryId", "tags", "defaultLanguage",
                                          "defaultAudioLanguage") if k2 in sn}}).execute()
                changed.append(v["id"])
    log.info("Shorts now pointing to the new video: %s", ", ".join(changed) or "none")
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--row", required=True)
    ap.add_argument("--at", type=float, required=True, help="seconds into the video where the wrong picture shows")
    ap.add_argument("--old", required=True, help="video id of the upload being replaced")
    ap.add_argument("--index", type=int, default=None, help="picture number, if already known")
    a = ap.parse_args()

    cache = ROOT / "cache" / "images" / f"row_{a.row}"
    pics = sorted(p for p in cache.glob("*.png"))
    if not pics:
        raise SystemExit(f"No saved pictures for row {a.row}")
    if a.index is not None:
        target = next((p for p in pics if p.name.startswith(f"{a.index:02d}_") or p.stem == f"{a.index:02d}"), None)
        if not target:
            raise SystemExit(f"No saved picture number {a.index}: {[p.name for p in pics]}")
    else:
        work = ROOT / "work"
        work.mkdir(exist_ok=True)
        vid = work / f"story_{a.row}.mp4"
        if not vid.exists():
            subprocess.run(["gh", "release", "download", "videos", "-p", vid.name, "-D", str(work), "--clobber"],
                           check=True)
        target = best_match(frame_at(vid, a.at, work / "at.png"), pics)
    log.info("Picture to redo: %s", target.name)
    aside = cache / "replaced"
    aside.mkdir(exist_ok=True)
    for f in cache.glob(target.stem + ".*"):
        shutil.move(str(f), aside / f.name)

    import make_video as MV
    from stories import load_rows
    row = next(r for r in load_rows() if str(r["id"]) == str(a.row))
    MV.make_and_upload_short = lambda r, v: log.info("Shorts not made again (old Shorts are re-pointed)")
    new = MV.produce(row, upload=True)
    if not new:
        raise SystemExit("Nothing uploaded")
    from stories import update_row
    update_row(row["id"], video_id=new, fail_reason=f"replaced {a.old}")
    try:
        point_shorts(a.old, new)
    except Exception as e:
        log.warning("Could not re-point the Shorts: %s", str(e)[:200])
    log.info("NEW VIDEO %s uploaded for %s. Delete the old one (%s) in Studio.", new, row["publish_at"], a.old)


if __name__ == "__main__":
    main()
