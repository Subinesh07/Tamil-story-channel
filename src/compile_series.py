"""Full-series compilation: when every part of a series is public, join all parts into one long
"full story" video, upload it (scheduled 3 PM IST) and add it to the series playlist.
Uses the finished part videos kept in the GitHub release "videos" - no voice or picture credits.

python src/compile_series.py            # compile every finished series not yet compiled
python src/compile_series.py --dry-run  # only list what would be compiled
python src/compile_series.py --series family-7   # (re)make one series now, even if compiled before
python src/compile_series.py voices     # one-time: Leda voices for the full-story intro / part break / outro

30 Nov 2026 (owner's request): each part's own intro and outro are cut out; the full story gets ONE new
intro, a short "Subscribe + bell" break after every part, ONE new outro, its own thumbnail and description,
and goes into the "முழு கதைகள்" playlist as well as the series playlist.
"""
import csv
import json
import logging
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))
from config import ROOT  # noqa: E402

log = logging.getLogger("compile")
IST = ZoneInfo("Asia/Kolkata")
WORK = ROOT / "output" / "compile"
RELEASE = "videos"


def gh(*args, check=True):
    return subprocess.run(["gh", *args], check=check, capture_output=True, text=True)


def ffprobe_dur(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", str(p)], capture_output=True, text=True).stdout
    return float(out.strip())


def stamp(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def ready_series(only=None):
    data = json.loads((ROOT / "series.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(ROOT / "stories.csv", encoding="utf-8")))
    now = datetime.now(timezone.utc)
    out = []
    for s in data["series"]:
        if only:
            if s["id"] != only:
                continue
        elif s["genre"] == "family emotional" or s.get("compilation_id") or s["parts_total"] < 2:
            continue
        parts = {}
        for r in rows:
            if r.get("series_id") == s["id"] and r.get("status") == "done" and r.get("video_id") \
                    and (r.get("part") or "").isdigit():
                parts[int(r["part"])] = r
        if sorted(parts) != list(range(1, s["parts_total"] + 1)):
            continue
        last = parts[s["parts_total"]]
        if datetime.fromisoformat(last["publish_at"]) > now:
            continue   # final part not public yet
        out.append((s, [parts[k] for k in sorted(parts)]))
    return data, out


BRAND = ROOT / "assets" / "brand"
FULL_PLAYLIST = "முழு கதைகள் – Tamil Full Stories"
VOICES = {   # what Leda says - made ONCE (python src/compile_series.py voices), reused by every full story
    "full_intro": ["வணக்கம்! நிலா கதைகளுக்கு வரவேற்கிறோம்.",
                   "இதோ முழு கதை, ஆரம்பம் முதல் முடிவு வரை, ஒரே வீடியோவில்.",
                   "இது ஒரு கற்பனை கதை. வாங்க, கதைக்குள்ள போகலாம்."],
    "full_break": ["கதை பிடிச்சிருந்தா, சேனலை சப்ஸ்கிரைப் பண்ணி, பெல் பட்டனை அழுத்துங்க.",
                   "இப்போ அடுத்த பகுதி."],
    "full_outro": ["முழு கதையையும் பார்த்ததுக்கு ரொம்ப நன்றி!",
                   "உங்களுக்கு பிடிச்ச பகுதி எது? கமெண்ட்ல சொல்லுங்க.",
                   "சேனலை சப்ஸ்கிரைப் பண்ணி, பெல் பட்டனை அழுத்துங்க. தினமும் ஒரு புது கதை வரும்."],
}
W, H, FPS = 1920, 1080, 30
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]


def make_voices():
    import shutil
    from gemini_voice import synthesize
    BRAND.mkdir(parents=True, exist_ok=True)
    for name, lines in VOICES.items():
        out = BRAND / f"{name}.wav"
        if out.exists():
            log.info("%s already made", out.name)
            continue
        wavs = [str(p[0]) for p in synthesize(lines, name)]
        if len(wavs) == 1:
            shutil.copy(wavs[0], out)
        else:
            lst = out.with_suffix(".txt")
            lst.write_text("".join(f"file '{w}'\n" for w in wavs))
            subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), str(out)], check=True)
            lst.unlink()
        log.info("Made %s (%.1f s)", out.name, ffprobe_dur(out))


_WHISPER = None


def _norm(t):
    import re
    return re.sub(r"[^஀-௿]", "", t or "")


def _script_sentences(row):
    import re
    txt = (row.get("script_ta") or "").replace(".।", "।")
    out = [re.sub(r"^\s*\d+\.\s*", "", x).strip() for x in re.split(r"[।\n]", txt)]
    return [x for x in out if len(_norm(x)) > 8]


def _best(ws, sentence, from_end):
    """Where Whisper's words best match a known script sentence -> (i, j, ratio)."""
    from difflib import SequenceMatcher
    target = _norm(sentence)
    n = max(3, len(sentence.split()))
    best = (None, None, 0.0)
    for j in range(len(ws)):
        for k in (n - 2, n - 1, n, n + 1, n + 2):
            i = j - k + 1
            if i < 0 or k < 2:
                continue
            cand = _norm("".join(w[2] for w in ws[i:j + 1]))
            r = SequenceMatcher(None, cand, target).ratio()
            if r > best[2] or (r == best[2] and from_end and best[1] is not None and j > best[1]):
                best = (i, j, r)
    return best


TIMINGS = {}   # row id -> (timings, intro sentences, story sentences), filled by exact_span


def exact_span(row):
    """Exact story start/end from the timing file the producing run saved (kept 7 days as an artifact):
    find the produce run whose log mentions this video id, read 'N story sentences (+I intro, +O outro)'
    and story_<id>_timings.json -> start of sentence I, end of sentence I+N-1."""
    import re
    vid = row.get("video_id") or ""
    if not vid:
        return None
    runs = gh("api", "repos/{owner}/{repo}/actions/workflows/produce.yml/runs?per_page=100&status=success",
              "--jq", ".workflow_runs[]|[.id,.run_number]|@tsv", check=False).stdout.split("\n")
    for line in runs:
        if not line.strip():
            continue
        run_id, num = line.split("\t")
        logtxt = gh("run", "view", run_id, "--log", check=False).stdout
        if vid not in logtxt:
            continue
        m = re.search(rf"Row {row['id']} '.*?': (\d+) story sentences \(\+(\d+) intro, \+(\d+) outro\)", logtxt)
        if not m:
            continue
        n, intro = int(m.group(1)), int(m.group(2))
        d = WORK / f"art_{run_id}"
        if not (d / f"story_{row['id']}_timings.json").exists():
            gh("run", "download", run_id, "-n", f"video-{num}", "-D", str(d), check=False)
        tf = d / f"story_{row['id']}_timings.json"
        if not tf.exists():
            log.info("Row %s: run %s has no timing file (expired?)", row["id"], run_id)
            return None
        t = json.loads(tf.read_text(encoding="utf-8"))
        sents = t["sentences"]
        if len(sents) < intro + n:
            return None
        TIMINGS[str(row["id"])] = (t, intro, n)   # kept for the full-story Shorts
        a = 0.0 if intro == 0 else max(0.0, float(sents[intro]["start"]) - 0.15)
        b = float(sents[intro + n - 1]["end"]) + 0.35
        log.info("Row %s: exact story span %.1f -> %.1f s (run %s, %d intro / %d story sentences)",
                 row["id"], a, b, run_id, intro, n)
        return a, b
    return None


def story_span(path, row):
    """(start, end) of the story itself inside a part video, so each part's own intro (older parts:
    spoken title + 'இது ஒரு கற்பனை கதை') and outro (fiction line, quiz/comment lines, subscribe ask) are cut.
    Found by listening: Whisper word times matched against the part's own first and last script sentence."""
    global _WHISPER
    from faster_whisper import WhisperModel
    _WHISPER = _WHISPER or WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
    total = ffprobe_dur(path)

    def words(a, b):
        wav = WORK / "span.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(path),
                        "-ac", "1", "-ar", "16000", str(wav)], check=True)
        segs, _ = _WHISPER.transcribe(str(wav), language="ta", word_timestamps=True, beam_size=1,
                                      condition_on_previous_text=False, vad_filter=False)
        return [(a + w.start, a + w.end, w.word.strip()) for sg in segs for w in (sg.words or [])]

    sents = _script_sentences(row)
    if len(sents) < 5:
        raise RuntimeError(f"row {row.get('id')}: script not found")
    head = words(0, min(40, total))
    i, j, r = _best(head, sents[0], from_end=False)
    start = max(0.0, head[i][0] - 0.2) if i is not None and r >= 0.45 else 0.0
    if start < 1.5:
        start = 0.0
    log.info("%s: first sentence heard at %.1f s (match %.2f)", path.name, start, r)
    tail_from = max(0, total - 95)
    tail = words(tail_from, total)
    i, j, r = _best(tail, sents[-1], from_end=True)
    i2, j2, r2 = _best(tail, sents[-2], from_end=True)
    in_order = i is not None and j2 is not None and r2 >= 0.40 and j2 < i + 2
    c_last = tail[j][1] + 0.35 if i is not None and (r >= 0.45 or (r >= 0.30 and in_order)) else None
    # where the part's own outro begins: its closing lines are known text too
    outro_starts = []
    try:
        ends = json.loads(row.get("end_lines") or "[]")
    except Exception:
        ends = []
    if ends:
        ei, ej, er = _best(tail, ends[0], from_end=False)
        if ei is not None and er >= 0.45:
            outro_starts.append(tail[ei][0] - 0.3)
    fic = [k for k, w in enumerate(tail) if "கற்பன" in w[2] or "கர்பன" in w[2]]
    if fic:
        outro_starts.append(tail[max(0, fic[0] - 2)][0] - 0.3)
    if outro_starts and (c_last is None or min(outro_starts) >= c_last - 1.0):
        end = min(outro_starts)
    elif c_last is not None:
        end = c_last
    elif i is not None and r >= 0.35:     # 6 Dec: a clear ending heard at 0.40 failed the whole compilation
        end = tail[j][1] + 0.35
    else:   # ending not found: keep this part's own short outro rather than skip the whole compilation
        log.warning("%s: end of story not heard (match %.2f) - part kept uncut at the end", path.name, r)
        return start, total
    if not (4 <= total - end <= 95) or end - start < 120:   # 6 Dec: a part with a 6.5 s outro was refused at 10
        log.warning("%s: odd cut %.1f-%.1f of %.1f - part kept uncut at the end", path.name, start, end, total)
        return start, total
    log.info("%s: story %.1f s -> %.1f s (of %.1f s; last-sentence match %.2f)", path.name, start, end, total, r)
    return start, end


def _card(bg_frame, lines, out_png):
    """1920x1080 card: blurred story picture + big Tamil lines."""
    import re
    from PIL import Image, ImageDraw, ImageFilter
    from thumb_v2 import WHITE, YELLOW, _font, heavy
    base = Image.open(bg_frame).convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(26))
    img = Image.blend(base, Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
    d = ImageDraw.Draw(img)
    sizes = [(t, c, sz) for t, c, sz in lines]
    total_h = sum(int(sz * 1.5) for _, _, sz in sizes)
    y = (H - total_h) // 2
    for text, col, size in sizes:
        text = re.sub(r"[^஀-௿\w\s!?.,:–-]", "", text).strip()
        while size > 40 and d.textlength(text, font=_font(size)) > W - 200:
            size -= 4
        f = _font(size)
        x = (W - int(d.textlength(text, font=f))) // 2
        heavy(d, (x, y), text, f, YELLOW if col == "y" else WHITE, outline=8, shadow=5)
        y += int(size * 1.5)
    img.save(out_png)
    return out_png


def _card_clip(png, voice, out, min_secs=4.0):
    if voice.exists():
        secs = max(min_secs, ffprobe_dur(voice) + 0.8)
        audio = ["-i", str(voice)]
        af = f"[1:a]aresample=48000,adelay=300|300,apad,atrim=0:{secs:.2f}[a]"
    else:
        secs = min_secs
        audio = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        af = f"[1:a]atrim=0:{secs:.2f}[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{secs:.2f}", "-i", str(png), *audio,
                    "-filter_complex", f"[0:v]scale={W}:{H},fps={FPS},format=yuv420p,fade=t=in:d=0.4[v];{af}",
                    "-map", "[v]", "-map", "[a]", "-t", f"{secs:.2f}", *ENC, str(out)], check=True)
    return out


def _frame(path, at, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(path), "-frames:v", "1",
                    str(out)], check=True)
    return out


def build(s, parts):
    WORK.mkdir(parents=True, exist_ok=True)
    files = []
    for r in parts:
        name = f"story_{r['id']}.mp4"
        dest = WORK / name
        if not dest.exists():
            res = gh("release", "download", RELEASE, "-p", name, "-D", str(WORK), "--clobber", check=False)
            if res.returncode or not dest.exists():
                raise FileNotFoundError(f"{name} is not kept in the '{RELEASE}' release")
        files.append(dest)
    spans = [exact_span(r) or story_span(f, r) for f, r in zip(files, parts)]
    n, name = len(files), s["title_ta"]
    segs = []
    # one new intro
    bg = _frame(files[0], spans[0][0] + 30, WORK / "bg_intro.jpg")
    png = _card(bg, [("நிலா கதைகள்", "w", 70), (name, "y", 150), ("முழு கதை", "w", 120),
                     (f"எல்லா {n} பகுதிகளும் ஒரே வீடியோவில்", "w", 70)], WORK / "intro.png")
    segs.append(_card_clip(png, BRAND / "full_intro.wav", WORK / "seg_intro.mp4", 5.0))
    chapters, t = [f"00:00 தொடக்கம்"], ffprobe_dur(segs[0])
    for k, (f, (a, b), r) in enumerate(zip(files, spans, parts), 1):
        out = WORK / f"seg_part{k}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.2f}", "-to", f"{b:.2f}", "-i", str(f),
                        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,"
                               f"setsar=1,fps={FPS},format=yuv420p,fade=t=in:d=0.5,fade=t=out:st={b - a - 0.6:.2f}:d=0.6",
                        "-af", f"aresample=48000,afade=t=in:d=0.3,afade=t=out:st={b - a - 0.6:.2f}:d=0.6",
                        *ENC, str(out)], check=True)
        head = r["title_ta"].split(" | ")[0].replace("டூம்ஸ்டே 😱", "").strip()
        chapters.append(f"{stamp(t)} பகுதி {k} – {head[:60]}")
        segs.append(out)
        t += ffprobe_dur(out)
        if k < n:   # Subscribe + bell break after every part
            bgk = _frame(f, b - 3, WORK / f"bg_break{k}.jpg")
            pngk = _card(bgk, [(f"பகுதி {k} முடிந்தது", "w", 90), ("சேனலை Subscribe பண்ணுங்க", "y", 120),
                               ("பெல் பட்டனை அழுத்துங்க", "y", 110), (f"அடுத்து: பகுதி {k + 1}", "w", 90)],
                         WORK / f"break{k}.png")
            segs.append(_card_clip(pngk, BRAND / "full_break.wav", WORK / f"seg_break{k}.mp4", 4.5))
            t += ffprobe_dur(segs[-1])
    # one new outro
    bgo = _frame(files[-1], spans[-1][1] - 3, WORK / "bg_outro.jpg")
    pngo = _card(bgo, [("முழு கதையும் பார்த்ததுக்கு நன்றி!", "w", 100), ("சேனலை Subscribe பண்ணுங்க", "y", 120),
                       ("பெல் பட்டனை அழுத்துங்க", "y", 110), ("உங்களுக்கு பிடிச்ச பகுதி எது? கமெண்ட்ல சொல்லுங்க", "w", 70)],
                 WORK / "outro.png")
    segs.append(_card_clip(pngo, BRAND / "full_outro.wav", WORK / "seg_outro.mp4", 8.0))
    chapters.append(f"{stamp(t)} நன்றி")
    lst = WORK / f"{s['id']}.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in segs), encoding="utf-8")
    out = WORK / f"{s['id']}_full.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    total = ffprobe_dur(out)
    log.info("Full story: %d parts, intro + %d breaks + outro, %.1f min", n, n - 1, total / 60)
    return out, "\n".join(chapters), total


def thumbnail(s, parts, total):
    """Own design: two story pictures (start and end of the story), series name, a huge 'முழு கதை',
    'all N parts in one video' and the length."""
    from PIL import Image, ImageDraw, ImageFilter
    from thumb_v2 import BLACK, RED, WHITE, YELLOW, _font, heavy
    TW, TH = 1280, 720
    pics = []
    for r, k in ((parts[0], 2), (parts[-1], 4)):
        nm = f"row{r['id']}_pic{k}.png"
        if gh("release", "download", RELEASE, "-p", nm, "-D", str(WORK), "--clobber", check=False).returncode == 0:
            pics.append(WORK / nm)
    if len(pics) < 2:   # fall back to frames from the parts
        pics = [_frame(WORK / f"story_{parts[0]['id']}.mp4", 60, WORK / "t1.jpg"),
                _frame(WORK / f"story_{parts[-1]['id']}.mp4", 300, WORK / "t2.jpg")]
    img = Image.new("RGB", (TW, TH), BLACK)
    for i, p in enumerate(pics[:2]):
        im = Image.open(p).convert("RGB")
        r = max(TW / 2 / im.width, TH / im.height)
        im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1))
        x0 = (im.width - TW // 2) // 2
        img.paste(im.crop((x0, 0, x0 + TW // 2, TH)), (i * TW // 2, 0))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(TH // 2, TH):   # dark bottom so the text stands out
        d.line([(0, y), (TW, y)], fill=(0, 0, 0, int(215 * (y - TH // 2) / (TH // 2))))
    name = s["title_ta"]
    f = _font(64)
    w = int(d.textlength(name, font=f))
    d.rectangle([30, 26, 30 + w + 50, 26 + 100], fill=RED, outline=BLACK, width=5)
    heavy(d, (55, 30), name, f, WHITE, outline=6, shadow=0)
    mins = int(round(total / 60))
    f2 = _font(46)
    badge = f"{mins} நிமிடம்"
    bw = int(d.textlength(badge, font=f2))
    d.rectangle([TW - bw - 80, 30, TW - 30, 112], fill=YELLOW, outline=BLACK, width=5)
    d.text((TW - bw - 55, 36), badge, font=f2, fill=BLACK)
    big = "முழு கதை"
    size = 200
    while d.textlength(big, font=_font(size)) > TW - 80:
        size -= 6
    fb = _font(size)
    heavy(d, ((TW - int(d.textlength(big, font=fb))) // 2, TH - size - 150), big, fb, YELLOW, outline=14, shadow=9)
    sub = f"எல்லா {len(parts)} பகுதிகளும் ஒரே வீடியோவில்"
    ss = 58
    while ss > 30 and d.textlength(sub, font=_font(ss)) > TW - 120:
        ss -= 3
    fs = _font(ss)
    heavy(d, ((TW - int(d.textlength(sub, font=fs))) // 2, TH - 108), sub, fs, WHITE, outline=7, shadow=4)
    out = WORK / f"{s['id']}_full_thumb.jpg"
    img.save(out, quality=92)
    return out


def description(s, parts, total):
    """Tamil description written from the parts' own descriptions (no spoilers of the ending)."""
    import re
    from engage import FICTION_DESC

    def first(txt):
        txt = re.split(r"\n", (txt or "").strip())[0]
        return re.split(r"(?<=[.?!।])\s", txt)[0].strip()

    name, n = s["title_ta"], len(parts)
    hook = first(parts[0].get("description_ta")) or first(parts[0].get("title_ta"))
    lines = [f"🎬 {name} – முழு கதை, ஆரம்பம் முதல் முடிவு வரை ({int(round(total / 60))} நிமிடங்கள்).",
             f"எல்லா {n} பகுதிகளும் ஒரே வீடியோவில் – இடைவேளை இல்லாம நிம்மதியா பாருங்க!", "", hook, "",
             "📌 பகுதிகள்:"]
    for k, r in enumerate(parts, 1):
        lines.append(f"பகுதி {k}: {first(r.get('description_ta')) or r['title_ta'].split(' | ')[0]}")
    lines += ["", "🔔 இது போல குடும்பக் கதைகளுக்கு சேனலை Subscribe பண்ணி பெல் பட்டனை அழுத்துங்க.",
              "📂 மற்ற முழு கதைகள்: \"முழு கதைகள்\" playlist-ல பாருங்க.", "", FICTION_DESC]
    return "\n".join(lines)


def add_to_full_playlist(vid):
    try:
        import time
        from channel_tools import PLAYLIST_FILE, _find_or_create, _load, _yt
        yt, known = _yt(), _load()
        pid = _find_or_create(yt, FULL_PLAYLIST, known)
        for attempt in range(4):
            try:
                yt.playlistItems().insert(part="snippet", body={"snippet": {
                    "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(15)
        PLAYLIST_FILE.write_text(json.dumps(known, ensure_ascii=False, indent=1), encoding="utf-8")
        log.info("Added %s to playlist %s", vid, FULL_PLAYLIST)
    except Exception as e:
        log.warning("Full-stories playlist add failed: %s", str(e)[:200])


def full_shorts(s, parts, vid, full_when):
    """2 Dec 2026 (owner): Shorts for the full story too. Two Shorts cut from the parts already kept in the
    release (no voice or picture credits): Part 1's opening hook and the middle part's strongest stretch,
    each sending people to the full-story video. The Related video button is set in Studio afterwards."""
    from shorts import make_short, pick_segment, upload_short, window_at
    WORK.mkdir(parents=True, exist_ok=True)
    name, n = s["title_ta"], len(parts)
    picks = [(parts[0], "open", " – முழு கதை ஒரே வீடியோவில் 🎬", full_when + timedelta(hours=2)),
             (parts[n // 2], "mid", " – எல்லா பகுதிகளும் ஒரே வீடியோவில் 🔥",
              (full_when + timedelta(days=1)).replace(hour=13, minute=0))]
    made = []
    for r, kind, ending, when in picks:
        f = WORK / f"story_{r['id']}.mp4"
        if not f.exists():
            gh("release", "download", RELEASE, "-p", f.name, "-D", str(WORK), "--clobber", check=False)
        if str(r["id"]) not in TIMINGS:
            exact_span(r)
        if not f.exists() or str(r["id"]) not in TIMINGS:
            log.warning("Full-story Short (%s) skipped: no video or timing file for row %s", kind, r["id"])
            continue
        t, intro, cnt = TIMINGS[str(r["id"])]
        seg = pick_segment(t, intro) if kind == "open" else (window_at(t, intro + cnt // 2, intro) or [None, None])[:2]
        if not seg or seg[0] is None:
            log.warning("Full-story Short (%s) skipped: no 30-55 s window", kind)
            continue
        hook = parts[0]["title_ta"].split(" | ")[0].split(" – ")[0].strip(" .…")
        out = WORK / f"{s['id']}_full_short_{kind}.mp4"
        path = make_short(f, t, intro, f"{name} – முழு கதை", out, seg=tuple(seg),
                          cta="எல்லா பகுதிகளும் ஒரே வீடியோவில்!")
        if not path:
            continue
        row = {"title_ta": f"{name}: {hook}", "description_ta": f"{name} – முழு கதை, எல்லா {n} பகுதிகளும் ஒரே வீடியோவில்.",
               "script_ta": "", "genre": s["genre"], "series_id": ""}
        sid = upload_short(path, row, vid, None, when=when, ending=ending)
        made.append(sid)
        log.info("Full-story Short (%s): %s -> set Related video = %s in Studio", kind, sid, vid)
    s["compilation_shorts"] = s.get("compilation_shorts", []) + made
    return made


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if "voices" in sys.argv:
        make_voices()
        return
    dry = "--dry-run" in sys.argv
    only = sys.argv[sys.argv.index("--series") + 1] if "--series" in sys.argv else None
    if "--shorts-only" in sys.argv:   # Shorts for a full story already uploaded
        import series as S
        data = S.load()
        rows = {}
        with open(ROOT / "stories.csv", encoding="utf-8", newline="") as fh:
            import csv
            for r in csv.DictReader(fh):
                rows.setdefault(r["series_id"], []).append(r)
        for s in data["series"]:
            if s["id"] != only or not s.get("compilation_id"):
                continue
            parts = sorted([r for r in rows.get(s["id"], []) if r.get("video_id")], key=lambda r: int(r["part"] or 0))
            last = datetime.fromisoformat(parts[-1]["publish_at"]).astimezone(IST)
            when = max((last + timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0),
                       datetime.now(IST))
            full_shorts(s, parts, s["compilation_id"], when)
            S.save(data)
        return
    data, todo = ready_series(only)
    if not todo:
        log.info("No finished series waiting for a compilation")
        return
    for s, parts in todo:
        log.info("Compiling %s (%d parts)%s", s["title_en"], len(parts), " [dry run]" if dry else "")
        if dry:
            continue
        try:
            video, chapters, total = build(s, parts)
        except Exception as e:
            log.warning("Compilation of %s skipped: %s", s["id"], str(e)[:200])
            if only:
                raise
            continue
        last = datetime.fromisoformat(parts[-1]["publish_at"]).astimezone(IST)
        when = (last + timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
        when = max(when, datetime.now(IST) + timedelta(hours=1))
        name, n = s["title_ta"], len(parts)
        hook = parts[0]["title_ta"].split(" | ")[0].split(" – ")[0].strip(" .…")
        title = f"{hook}… | {name} – முழு கதை (எல்லா {n} பகுதிகளும்)"
        if len(title) > 100:
            room = 100 - len(f"… | {name} – முழு கதை (எல்லா {n} பகுதிகளும்)")
            title = f"{hook[:max(15, room)].rsplit(' ', 1)[0]}… | {name} – முழு கதை (எல்லா {n} பகுதிகளும்)"[:100]
        row = {"title_ta": title, "description_ta": description(s, parts, total), "script_ta": "",
               "chapters": chapters, "publish_at": when.isoformat(), "genre": s["genre"], "series_id": "",
               "publish_note": "full"}
        from youtube_upload import set_thumbnail, upload
        vid = upload(video, row)
        try:
            set_thumbnail(vid, thumbnail(s, parts, total))
        except Exception as e:
            log.warning("Full-story thumbnail failed: %s", str(e)[:150])
        from channel_tools import add_to_playlist, post_comment
        add_to_playlist(dict(row, series_id=s["id"]), vid)
        add_to_full_playlist(vid)
        post_comment({"series_id": ""}, vid, f"இந்த கதையில உங்களுக்கு பிடிச்ச பகுதி எது? ({n} பகுதிகள்)")
        try:
            full_shorts(s, parts, vid, when)
        except Exception as e:
            log.warning("Full-story Shorts failed: %s", str(e)[:200])
        old = s.get("compilation_id")
        s["compilation_id"] = vid
        if old and old != vid:
            s.setdefault("old_compilations", []).append(old)
        import series as S
        S.save(data)
        try:
            import status as ST
            ST.event(f"Full-story compilation of {s['title_en']} uploaded: {vid} (public {when:%d %b %I:%M %p})")
        except Exception:
            pass
        log.info("Compilation uploaded: %s (public %s)%s", vid, when.isoformat(),
                 f" - replaces {old} (delete that one in Studio)" if old and old != vid else "")


if __name__ == "__main__":
    main()
