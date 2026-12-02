"""Permanent production log (2 Dec 2026): one line per published video, never rewritten.

story premise, script version (SHA-256 of the exact script voiced), image assets (where they are kept and
a fingerprint of the set), music track, AI disclosure and publication status.  status/production_log.csv
"""
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from config import ROOT

LOG = ROOT / "status" / "production_log.csv"
FIELDS = ["logged_at", "row_id", "video_id", "kind", "series_id", "series", "part", "premise",
          "script_sha256", "script_words", "images", "images_sha256", "image_model", "music", "voice",
          "ai_label", "fiction_line", "publish_at", "status", "notes"]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def images_fingerprint(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        try:
            h.update(Path(p).read_bytes())
        except OSError:
            h.update(str(p).encode())
    return h.hexdigest()[:16]


def record(row, video_id, kind="long", images=(), music="", ai_label=True, status="scheduled", notes=""):
    import series as S
    ser = next((s for s in S.load()["series"] if s.get("id") == row.get("series_id")), {})
    new = not LOG.exists()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "logged_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "row_id": row.get("id"),
            "video_id": video_id, "kind": kind, "series_id": row.get("series_id", ""),
            "series": ser.get("title_ta", ""), "part": row.get("part", ""),
            "premise": (ser.get("premise_en") or "")[:300], "script_sha256": sha(row.get("script_ta", "")),
            "script_words": len(row.get("script_ta", "").split()),
            "images": f"{len(images)} pictures: release 'videos' row{row.get('id')}_pic*, cache/images/row_{row.get('id')}",
            "images_sha256": images_fingerprint(images) if images else "",
            "image_model": "FLUX.1 [schnell] (Cloudflare Workers AI / Pollinations)",
            "music": Path(music).name if music else "", "voice": "Gemini TTS - Leda",
            "ai_label": "yes" if ai_label else "no", "fiction_line": "yes",
            "publish_at": row.get("publish_at", ""), "status": status, "notes": notes})
