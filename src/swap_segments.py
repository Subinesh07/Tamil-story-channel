"""Fix scene order inside an uploaded video by swapping two neighbouring pieces (owner, 9 Dec 2026:
"7.50 to 12.48 change to 12.48 to 18.00" on the இதயத்தின் தையல் full story).

    python src/swap_segments.py --row 40 --old FEFUCXsJYu8 --video story_40.mp4 \
        --timings story_40_timings.json --cuts 7:50,12:48,18:00 [--dry]

New order: start..A, B..C, A..B, C..end. Each cut is moved to the nearest pause between sentences.
The fixed video is uploaded public with the old title, description, tags and thumbnail, takes the old
one's place in its playlists, its Shorts are re-pointed, and the old upload is made PRIVATE (not deleted)."""
import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("swap")


def secs(t):
    m, s = t.split(":")
    return int(m) * 60 + float(s)


def snap(t, sents, lead):
    """Middle of the pause between two sentences closest to t (video time)."""
    best = None
    for a, b in zip(sents, sents[1:]):
        mid = lead + (a["end"] + b["start"]) / 2
        if best is None or abs(mid - t) < abs(best[0] - t):
            best = (mid, a, b)
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--row", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--timings", required=True)
    ap.add_argument("--cuts", required=True)
    ap.add_argument("--thumb", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--lead", type=float, default=0.0)
    a = ap.parse_args()

    tm = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    sents = tm["sentences"]
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", a.video]).decode().strip())
    lead = a.lead   # narration starts with the video (row 40 has no intro)
    log.info("video %.1fs, narration %.1fs, offset guess %.1fs", dur, tm["total"], lead)
    cuts = []
    for c in a.cuts.split(","):
        t, s1, s2 = snap(secs(c), sents, lead)
        cuts.append(t)
        log.info("cut %s -> %d:%05.2f | before: %s | after: %s", c, int(t // 60), t % 60,
                 s1["text"][:70], s2["text"][:70])
    A, B, C = cuts

    def first_last(x, y):
        inside = [s for s in sents if x <= lead + s["start"] < y]
        return (inside[0]["text"][:80], inside[-1]["text"][:80]) if inside else ("", "")
    for name, (x, y) in {"piece 0..A": (0, A), "piece A..B": (A, B), "piece B..C": (B, C),
                         "piece C..end": (C, dur)}.items():
        f, l = first_last(x, y)
        log.info("%s starts: %s", name, f)
        log.info("%s ends:   %s", name, l)
    if a.dry:
        return

    out = Path("output") / f"story_{a.row}_fixed.mp4"
    out.parent.mkdir(exist_ok=True)
    order = [(0, A), (B, C), (A, B), (C, dur)]
    fc, ins = [], ""
    for i, (x, y) in enumerate(order):
        fc.append(f"[0:v]trim={x:.3f}:{y:.3f},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]atrim={x:.3f}:{y:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,"
                  f"areverse,afade=t=in:d=0.08,areverse[a{i}]")
        ins += f"[v{i}][a{i}]"
    fc.append(f"{ins}concat=n=4:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-filter_complex", ";".join(fc),
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(out)], check=True)
    log.info("fixed video %s (%.1f MB)", out, out.stat().st_size / 1e6)

    from googleapiclient.http import MediaFileUpload
    from youtube_upload import _client, set_thumbnail
    from competitors import client as full_client
    up, yt = _client(), full_client()   # upload client can only upload; the full one reads/edits
    old = yt.videos().list(part="snippet,status", id=a.old).execute()["items"][0]
    sn = {k: old["snippet"][k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage",
                                          "defaultAudioLanguage") if k in old["snippet"]}
    body = {"snippet": sn, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                                      "containsSyntheticMedia": True}}
    req = up.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(out), mimetype="video/mp4",
                                                        chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk(num_retries=5)
    new = resp["id"]
    log.info("NEW VIDEO %s", new)
    if a.thumb and Path(a.thumb).exists():
        set_thumbnail(new, a.thumb)

    # take the old video's place in every playlist
    known = json.loads((ROOT / "playlists.json").read_text(encoding="utf-8"))
    for name, pid in known.items():
        try:
            items = yt.playlistItems().list(part="snippet", playlistId=pid, maxResults=50).execute()["items"]
            for it in items:
                if it["snippet"]["resourceId"]["videoId"] == a.old:
                    yt.playlistItems().insert(part="snippet", body={"snippet": {
                        "playlistId": pid, "position": it["snippet"]["position"],
                        "resourceId": {"kind": "youtube#video", "videoId": new}}}).execute()
                    yt.playlistItems().delete(id=it["id"]).execute()
                    log.info("playlist %s: swapped in %s", name, new)
        except Exception as e:
            log.warning("playlist %s: %s", name, str(e)[:150])
    try:
        from replace_picture import point_shorts
        point_shorts(a.old, new)
    except Exception as e:
        log.warning("Shorts not re-pointed: %s", str(e)[:150])
    yt.videos().update(part="status", body={"id": a.old, "status": {
        "privacyStatus": "private", "selfDeclaredMadeForKids": False}}).execute()
    log.info("old %s is now private (not deleted)", a.old)
    from stories import update_row
    update_row(a.row, video_id=new)


if __name__ == "__main__":
    main()
