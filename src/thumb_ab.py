"""Thumbnail A/B test for full-story videos (free: story pictures already kept, no AI pictures).

python src/thumb_ab.py make family-7     # 3 new designs -> previews/thumb_ab/<video>/A,B,C.jpg (+ start the test)
python src/thumb_ab.py step              # daily: each design runs 2 days; then the best click rate wins

Each design is shown for 2 full days (set through the API at the day change), click rate is read per day
from YouTube Analytics (impressions click-through rate). After A, B and C, the winner is set for good.
State: thumb_ab.json.
"""
import json
import logging
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import ROOT  # noqa: E402
from thumb_v2 import BLACK, RED, WHITE, YELLOW, _font, heavy, ribbon  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("thumb_ab")
STATE = ROOT / "thumb_ab.json"
WORK = ROOT / "output" / "thumb_ab"
TW, TH = 1280, 720
IST = ZoneInfo("Asia/Kolkata")
DAYS = 2


def gh_get(name):
    WORK.mkdir(parents=True, exist_ok=True)
    p = WORK / name
    if not p.exists():
        subprocess.run(["gh", "release", "download", "videos", "-p", name, "-D", str(WORK), "--clobber"],
                       capture_output=True)
    return p if p.exists() else None


def cover(p, w=TW, h=TH, focus=0.5):
    im = Image.open(p).convert("RGB")
    r = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    x0 = int((im.width - w) * focus)
    y0 = (im.height - h) // 3
    return ImageEnhance.Contrast(ImageEnhance.Color(im.crop((x0, y0, x0 + w, y0 + h))).enhance(1.25)).enhance(1.12)


def fit(d, text, max_w, start, low=40):
    s = start
    while s > low and d.textlength(text, font=_font(s)) > max_w:
        s -= 4
    return _font(s)


def full_badge(d, mins, parts, x=None, y=24):
    """Small yellow badge: 'முழு கதை • 5 பகுதிகள் • 54 நிமி'."""
    txt = f"முழு கதை • {parts} பகுதிகள் • {mins} நிமி"
    f = _font(40)
    w = int(d.textlength(txt, font=f)) + 44
    x = TW - w - 24 if x is None else x
    d.rounded_rectangle([x + 6, y + 6, x + w + 6, y + 70], radius=16, fill=BLACK)
    d.rounded_rectangle([x, y, x + w, y + 64], radius=16, fill=YELLOW, outline=BLACK, width=4)
    d.text((x + 22, y + 4), txt, font=f, fill=BLACK)


def shade(img, side="bottom", strength=225, part=0.55):
    g = Image.new("L", (TW, TH), 0)
    gd = ImageDraw.Draw(g)
    if side == "bottom":
        top = int(TH * (1 - part))
        for y in range(top, TH):
            gd.line([(0, y), (TW, y)], fill=int(strength * (y - top) / (TH - top)))
    else:   # left
        right = int(TW * part)
        for x in range(0, right):
            gd.line([(x, 0), (x, TH)], fill=int(strength * (1 - x / right)))
    img.paste(Image.new("RGB", (TW, TH), BLACK), (0, 0), g)


def design_a(face, hook1, hook2, name, mins, parts):
    """Face close-up, two-line curiosity text bottom (yellow + red), small full-story badge."""
    img = cover(face)
    shade(img, "bottom", 235, 0.6)
    d = ImageDraw.Draw(img)
    full_badge(d, mins, parts, y=118)
    f1 = fit(d, hook1, TW - 80, 96)
    heavy(d, (40, TH - 290), hook1, f1, YELLOW, outline=11, shadow=7)
    f2 = fit(d, hook2, TW - 80, 104)
    heavy(d, (40, TH - 165), hook2, f2, RED, outline=11, shadow=7)
    ribbon(d, 40, 30, name, _font(46))
    return img


def design_b(left, right, name, mins, parts):
    """Before / after split with a big red arrow and 'அம்மா ஜெயிச்சாங்களா?'."""
    img = Image.new("RGB", (TW, TH), BLACK)
    img.paste(cover(left, TW // 2, TH, 0.5), (0, 0))
    img.paste(cover(right, TW // 2, TH, 0.5), (TW // 2, 0))
    shade(img, "bottom", 230, 0.45)
    d = ImageDraw.Draw(img)
    ribbon(d, 30, 30, "வீட்டை இழந்த அம்மா", _font(48))
    ribbon(d, TW // 2 + 30, 30, "கடைசியில்..?", _font(48), bg=(20, 120, 40))
    big = "அம்மா ஜெயிச்சாங்களா?"
    fb = fit(d, big, TW - 60, 120)
    heavy(d, ((TW - int(d.textlength(big, font=fb))) // 2, TH - fb.size - 120), big, fb, YELLOW, outline=12, shadow=8)
    full_badge(d, mins, parts, x=(TW - 640) // 2, y=TH - 96)
    return img


def design_c(face, name, mins, parts):
    """Bold left text block over a darkened side, face on the right: 'மகன் செய்த துரோகம்' + 'முழு கதை'."""
    img = cover(face, focus=0.75)
    shade(img, "left", 245, 0.62)
    d = ImageDraw.Draw(img)
    y = 70
    for text, col, size in (("63 வயசு", WHITE, 92), ("அம்மாவுக்கு", WHITE, 92),
                            ("மகன் செய்த", YELLOW, 100), ("துரோகம்!", RED, 118)):
        f = fit(d, text, TW * 0.56, size)
        heavy(d, (40, y), text, f, col, outline=11, shadow=7)
        y += int(f.size * 1.2)
    full_badge(d, mins, parts, x=40, y=TH - 100)
    return img


def make(series_id):
    import series as S
    import csv
    s = next(x for x in S.load()["series"] if x["id"] == series_id)
    vid = s["compilation_id"]
    rows = [r for r in csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8")) if r["series_id"] == series_id]
    rows.sort(key=lambda r: int(r["part"] or 0))
    ids = [r["id"] for r in rows]
    pics = [p for p in (gh_get(f"row{i}_pic{k}.png") for i in ids for k in (1, 2, 3, 4)) if p]
    if len(pics) < 3:
        raise SystemExit("not enough kept story pictures")
    from competitors import client
    item = client().videos().list(part="contentDetails", id=vid).execute()["items"][0]
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?", item["contentDetails"]["duration"])
    mins = int(m.group(1) or 0) * 60 + int(m.group(2) or 0)
    n, name = len(rows), s["title_ta"]
    out = ROOT / "previews" / "thumb_ab" / vid
    out.mkdir(parents=True, exist_ok=True)
    first, last = pics[1], pics[-1]
    design_a(first, "63 வயசு அம்மாவை ஏமாற்றிய மகன்", "கடைசியில் நடந்த அதிசயம்!", name, mins, n).save(out / "A.jpg", quality=90)
    design_b(pics[0], last, name, mins, n).save(out / "B.jpg", quality=90)
    design_c(pics[len(pics) // 2], name, mins, n).save(out / "C.jpg", quality=90)
    for p in pics:   # which pictures were used, for the record
        log.info("picture: %s", p.name)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if vid in state:   # remade designs: keep the running test
        STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False))
        return
    state[vid] = {"series": series_id, "order": ["A", "B", "C"], "current": None, "since": None, "ctr": {},
                  "done": False}
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    log.info("Designs saved in previews/thumb_ab/%s; test starts at the next step", vid)


def day_ctr(ya, vid, a, b):
    """Impressions + click rate for one video over a..b. The API rejects these metrics without a
    dimension (3 Dec failure), so try video, then day (summed, rate weighted). None = no data yet."""
    m = "videoThumbnailImpressions,videoThumbnailImpressionsClickRate"
    for dim in ("video", "day"):
        try:
            r = ya.reports().query(ids="channel==MINE", startDate=a, endDate=b, filters=f"video=={vid}",
                                   dimensions=dim, metrics=m).execute()
        except Exception as e:
            log.info("CTR query with dimension %s refused: %s", dim, str(e)[:120])
            continue
        rows = r.get("rows") or []
        imp = sum(int(x[1]) for x in rows)
        if not imp:
            return None
        return imp, sum(int(x[1]) * float(x[2]) for x in rows) / imp
    return None


def step():
    if not STATE.exists():
        return
    from research import clients
    from youtube_upload import set_thumbnail
    yt, ya = clients()
    state = json.loads(STATE.read_text())
    today = datetime.now(IST).date()
    for vid, t in state.items():
        if t.get("done"):
            continue
        folder = ROOT / "previews" / "thumb_ab" / vid
        if t["current"]:
            since = date.fromisoformat(t["since"])
            if (today - since).days < DAYS + 2:      # analytics lag ~2 days: wait for the data
                continue
            got = day_ctr(ya, vid, since.isoformat(), (since + timedelta(days=DAYS - 1)).isoformat())
            if not got:
                log.info("%s design %s: no click data yet - keeping it on", vid, t["current"])
                continue
            imp, ctr = got
            t["ctr"][t["current"]] = {"impressions": imp, "ctr": ctr}
            log.info("%s design %s: %d impressions, %.2f%% click rate", vid, t["current"], imp, ctr)
        left = [x for x in t["order"] if x not in t["ctr"]]
        if left:
            nxt = left[0]
            set_thumbnail(vid, folder / f"{nxt}.jpg")
            t["current"], t["since"] = nxt, today.isoformat()
            log.info("%s: design %s on from %s", vid, nxt, today)
        else:
            best = max(t["ctr"], key=lambda k: (t["ctr"][k]["ctr"], t["ctr"][k]["impressions"]))
            set_thumbnail(vid, folder / f"{best}.jpg")
            t["current"], t["done"], t["winner"] = best, True, best
            log.info("%s: WINNER design %s (%s)", vid, best, t["ctr"])
            try:
                import status as ST
                ST.event(f"Thumbnail test {vid}: design {best} won {t['ctr']}")
            except Exception:
                pass
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make(sys.argv[2])
    if sys.argv[1:2] in (["step"], ["make"]) and "--no-step" not in sys.argv:
        step()
