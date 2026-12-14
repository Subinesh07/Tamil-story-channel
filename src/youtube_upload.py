"""Phase 6: upload as a private video with a scheduled publish time."""
import logging
import os
import re
from datetime import datetime, timezone

from config import CHANNEL_NAME_EN, CHANNEL_NAME_TA, DISCLOSURE_LINE, HASHTAGS, YT_CATEGORY_ID

log = logging.getLogger(__name__)
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _client():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"].strip(),
        client_id=os.environ["YT_CLIENT_ID"].strip(),
        client_secret=os.environ["YT_CLIENT_SECRET"].strip(),
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def seo_title(row):
    """From EXPERIMENT_START: add English search words people type ("Tamil Horror Story"),
    like the top Tamil story channels. Never claims the story is real."""
    from config import EN_TAGS, EXPERIMENT_START
    title = row["title_ta"].strip()
    if row.get("genre") == "family emotional":   # 14 Dec R&D: the tag forced "…" cuts; one clear full sentence wins
        return title[:100]
    tag = EN_TAGS.get(row.get("genre", ""), "Tamil Story")
    if (row.get("publish_at") or "")[:10] < EXPERIMENT_START or re.search(r"Tamil .*Story", title):
        return title[:100]
    room = 100 - len(tag) - 3
    if len(title) > room:   # shorten the Tamil hook at a word boundary, keep the series/part suffix
        head, sep, tail = title.partition(" | ")
        keep = room - (len(sep) + len(tail))
        head = head[:max(20, keep - 1)].rsplit(" ", 1)[0].rstrip(" ,:-") + "…"
        title = (head + sep + tail)[:room]
    return f"{title} | {tag}"


def build_metadata(row):
    title = seo_title(row)
    script = re.sub(r"\d+\.\s*", "", row["script_ta"]).replace("।", ".").strip()
    intro = (row.get("description_ta") or "").strip() or f"{script[:200].rstrip()}…"
    chapters = f"\n\n{row['chapters']}" if row.get("chapters") else ""
    share = ("\n\n📲 இந்த கதை உங்க மனசை தொட்டா, அம்மா அப்பா குடும்பத்தோட WhatsApp-ல Share பண்ணுங்க 🙏"
             if (row.get("genre") or "").startswith("family") else "")
    try:   # the exact next-part time, for serials
        from channel_tools import next_part_line
        share += "\n" + next_part_line(row) if row.get("series_id") else ""
    except Exception:
        pass
    description = (f"{intro}{chapters}{share}\n\n{CHANNEL_NAME_TA} ({CHANNEL_NAME_EN}) - தினமும் ஒரு புது குடும்பக் கதை.\n"
                   f"{DISCLOSURE_LINE}\n\n{HASHTAGS}")
    publish = datetime.fromisoformat(row["publish_at"]) if row.get("publish_at") else None
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
              "containsSyntheticMedia": True}
    if os.environ.get("HOLD_FOR_APPROVAL"):
        log.warning("Held for approval: uploaded as private WITHOUT a schedule (approve to schedule it)")
    elif publish and publish > datetime.now(timezone.utc):
        status["publishAt"] = publish.isoformat()
    else:
        log.warning("No future publish_at (%s); uploading as private without a schedule",
                    row.get("publish_at") or "empty")
    return {
        "snippet": {"title": title, "description": description, "categoryId": YT_CATEGORY_ID,
                    "defaultLanguage": "ta", "defaultAudioLanguage": "ta",
                    "tags": series_tags(row) + ["Tamil story", "Tamil kathaigal", "Nila Kathaigal"]},
        "status": status,
    }


GENRE_TAGS = {
    "doomsday": ["doomsday", "doomsday tamil", "doomsday tamil story", "end of the world tamil",
                 "solar storm story", "tamil sci-fi story"],
    "horror": ["tamil horror story", "tamil ghost story", "pei kathai"],
    "adventure": ["tamil adventure story", "treasure story tamil"],
    "family serial": ["tamil family story", "tamil serial story", "kudumba kathai"],
    "family moral": ["tamil moral story", "neethi kathaigal"],
    "real lives": ["tamil biography", "real life story tamil"],
}


def series_tags(row):
    """Search tags of the row's series (e.g. a weekend season's theme), else the genre's."""
    try:
        import series as S
        for ser in S.load()["series"]:
            if ser["id"] == row.get("series_id") and ser.get("search_tags"):
                return list(ser["search_tags"])
    except Exception:
        pass
    return GENRE_TAGS.get(row.get("genre"), [])


def upload(video_path, row):
    from googleapiclient.http import MediaFileUpload
    yt = _client()
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=16 * 1024 * 1024,
                            resumable=True)
    req = yt.videos().insert(part="snippet,status", body=build_metadata(row), media_body=media)
    response = None
    while response is None:
        status, response = req.next_chunk(num_retries=5)
        if status:
            log.info("Upload %d%%", int(status.progress() * 100))
    log.info("Uploaded video id %s", response["id"])
    return response["id"]


def set_thumbnail(video_id, jpg_path):
    """Custom thumbnails need a phone-verified channel; failure is only a warning."""
    from googleapiclient.http import MediaFileUpload
    try:
        _client().thumbnails().set(videoId=video_id,
                                   media_body=MediaFileUpload(str(jpg_path), mimetype="image/jpeg")
                                   ).execute()
        log.info("Thumbnail set")
    except Exception as e:
        log.warning("Thumbnail not set (verify the channel at youtube.com/verify): %s", str(e)[:200])
