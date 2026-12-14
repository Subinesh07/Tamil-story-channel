"""Weekly story series: each weekday has its own genre and an ongoing serial (Part 1, 2, 3 ...).

Mon Adventure | Tue Horror | Wed Family serial | Thu Real lives | Fri Family moral stories
Sat + Sun: the next part of whichever series is gaining views fastest (family serial and
adventure until there is view data).

series.json keeps every series' "bible": title, premise, fixed characters, the planned arc and
a running summary, so each new part continues the same story.
"""
import json
import re
import logging
import os
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from config import PUBLISH_HOUR, ROOT, TIMEZONE

log = logging.getLogger(__name__)
PATH = ROOT / "series.json"
TZ = ZoneInfo(TIMEZONE)

# Niche plan: horror (4-part stories Mon/Wed/Fri/Sat) + family emotional (3-part Tue/Thu/Sun).
# 26 Nov 2026: FAMILY-ONLY channel (Studio: 68% of viewers are 55+, 60% women; family videos get the
# highest click rates, horror/doomsday the lowest). Horror can become a second channel after monetisation.
WEEKLY = {d: "family serial" for d in range(7)}
WEEKEND_DEFAULT = {5: "family serial", 6: "family serial"}
# The series that were already running finish in full first, on their old days; as each one ends,
# its day switches to the niche plan above.
OLD_WEEKLY = {0: "adventure", 1: "horror", 2: "family serial", 3: "real lives", 4: "family moral",
              5: "family serial", 6: "adventure"}
LEGACY_SERIES = {"adventure": "adventure-2", "family serial": "family-1", "real lives": "real-5",
                 "family moral": "family-6", "horror": "horror-4"}

GENRES = {
    "adventure": {"ta": "சாகசத் தொடர்", "parts": 5,
                  "brief": "a Tamil adventure serial: treasure hunts, forests, seas, hill temples, ancient "
                           "secrets, survival and courage. Family-friendly thrills"},
    "horror": {"ta": "திகில் தொடர்", "parts": 4,
               "brief": "a suspense and horror serial: eerie houses, villages, night journeys, mysteries "
                        "with a satisfying explanation. Scary atmosphere but NO gore, blood or graphic "
                        "violence (advertiser-friendly)"},
    "family serial": {"ta": "குடும்பத் தொடர்", "parts": 3,
                      "brief": "a deeply emotional Tamil family serial: amma, appa, patti, thatha, "
                               "siblings, in-laws; a hidden sacrifice or secret, misunderstandings, a big emotional "
                               "twist and a warm ending that brings tears - the kind of story families share on WhatsApp"},
    "real lives": {"ta": "நிஜ வாழ்க்கைக் கதை", "parts": 4,
                   "brief": "the TRUE life story of one famous person from anywhere in the world and any era, "
                            "told dramatically but strictly based on well-documented facts. Never invent "
                            "events, dates or quotes and present them as real; dialogue may be lightly "
                            "dramatised but must fit known facts. Respectful, no defamation"},
    "family moral": {"ta": "நீதிக் கதைகள்", "parts": 6,
                     "brief": "gentle moral stories for the whole family, framed as a series: the same "
                              "grandparent and grandchildren in one village meet every week and one complete "
                              "moral story is told each part (a full story every time, the frame continues)"},
}


GENRES["doomsday"] = {
    "ta": "டூம்ஸ்டே தொடர்", "parts": 7,
    "brief": "an ORIGINAL realistic sci-fi disaster thriller (fiction): a giant solar storm will black out "
             "Earth in 7 days; each part is one day of the countdown. Suspense, chases, family emotion, "
             "brave ordinary people. NO gore or graphic violence, no real politicians, agencies or brands, "
             "and nothing from Marvel, DC or any film (no superheroes, no famous villain names)"}

# Sunday 5 PM "golden shot": one COMPLETE family-emotional story every week, written to be shared
# (our best video so far is a family-emotional story). Same playlist every week.
GENRES["family emotional"] = {
    "ta": "முழு கதை", "parts": 1000,
    # 6 Dec 2026 - owner: "more relatable is missing" (subscriber complaint). Research of 6 hit Tamil family-story
    # channels (Vali Marakka Vazhi Thedu 150k subs, Tamil Story, Voice of Niru, Irunda Ulagam, Redmoon, Tamil Story
    # Star): the 200k-2.8M-view stories are everyday family injustice told with concrete household detail, followed
    # by a dignified reversal. Our audience is 68% aged 55+ and 60% women. This replaces the 2 Dec "light only" rule.
    "brief": "ONE complete, standalone Tamil family drama of about 25 minutes that a 60-year-old Tamil amma or "
             "appa feels could happen in their own street: an elder, a mother, a daughter-in-law or a simple honest "
             "person is quietly disrespected or wronged by their own people (son, daughter-in-law, brother, "
             "co-sister, in-laws, husband) for everyday reasons (status, money, convenience, shame of being poor). "
             "The hero keeps their dignity; a secret planted in the first minute turns everything around in front of the same people "
             "who humiliated them. Justice, not cruel revenge; the wrongdoers realise and apologise; a warm, "
             "tearful, satisfying ending with a line elders will repeat. Give relief with a few warm or gently funny "
             "family moments. Invent everything fresh; never retell an existing film, serial or YouTube story."}
# Story types that older Tamil viewers click and finish (6 Dec 2026 research). One is offered per story, in rotation,
# as a spark only - the plot, names, setting and twist must be original every time.
ELDER_STORY_TYPES = [
    "aged parents slowly pushed aside in the house they built (moved to the hall, tea no longer brought) - and the "
    "late mother's / father's quiet foresight changes who really owns what",
    "a widowed mother treated like a servant in her son's home; a skill, saving or past she never spoke of comes out",
    "a daughter-in-law taunted for her poor family or for having no child; years later the truth shames the in-laws",
    "a simple man humiliated at a wedding or family function for his clothes or job; who he really is comes out "
    "in front of everyone",
    "a son ashamed of his village parents in front of rich in-laws; one day changes him",
    "an honest poor worker (auto driver, maid, watchman) wrongly accused or tempted by money in a family crisis; "
    "honesty wins and changes a rich family",
    "a couple separated by misunderstanding meet again after many years; a child or a letter reveals what really "
    "happened",
    "a father who saw daughters as a burden; the daughters become the ones who stand by him",
    "an elderly husband and wife's 40-year love, tested when the children want to split them between two houses",
    "a brother who gave up his studies for his siblings is forgotten once they settle; a family occasion brings "
    "the sacrifice to light",
    "a widow or elderly couple living alone trusts a sweet-talking tenant, caller or 'helper'; small odd signs, "
    "then the truth - a story that ends in safety and a lesson every lonely elder should hear (awareness story)",
    "parents left at an old-age home 'for just two months'; what they quietly arranged beforehand changes "
    "everything for the children",
]
# 6 Dec 2026 research: ~1/3 of the top-30 videos of the biggest channel are told in FIRST PERSON (the wronged woman
# tells her own story: "நான் பிரியா…"), incl. the 2.8M-view hit. Our narrator voice (Leda) is a woman's.
NARRATIONS = {
    "first": "NARRATION: FIRST PERSON. The wronged woman (mother, widow, daughter-in-law or daughter) tells her own "
             "story in past tense (like 'நான் <her name>, எனக்கு <age> வயசு…', 'அன்னைக்கு நான்…'), with a fresh name every time; others appear through her eyes and in dialogue. "
             "Her name and age come in the first two lines.",
    "friend": "NARRATION: an elder friend tells the story to the viewer in third person, now and then speaking to "
              "them directly ('நண்பர்களே…').",
}


def story_style(s, data_dir=None):
    """Which story type and narration the next standalone story uses. Rotates through every type first; once
    status/story_learning.json has results, 2 of 3 stories use the best-retaining types (the third keeps exploring)."""
    n = s.get("parts_done", 0)
    idx, narration = n % len(ELDER_STORY_TYPES), ("first" if n % 3 == 0 else "friend")
    try:
        from config import ROOT
        learn = json.loads((ROOT / "status" / "story_learning.json").read_text(encoding="utf-8"))
        best = [t for t in learn.get("best_types", []) if 0 <= t < len(ELDER_STORY_TYPES)]
        if best and n % 3 != 2:
            idx = best[(n // 3) % len(best)]
        if learn.get("best_narration") in NARRATIONS and n % 3 != 2:
            narration = learn["best_narration"]
    except Exception:
        pass
    return idx, narration

GOLDEN_BIBLE = {
    "id": "golden-1", "genre": "family emotional", "status": "active", "parts_total": 1000, "parts_done": 0,
    "so_far": [], "title_ta": "தமிழ் குடும்ப கதைகள்", "title_en": "Tamil Family Stories",
    "premise_en": "Standalone emotional family stories, a new family every week.", "characters": [], "arc": []}


def golden_series(data):
    """The ONE standalone-stories record. Bug found 14 Dec: every story marked it "done", so each new story got
    a fresh empty copy - parts_done stayed 0, so the story type and the secret ("a bank passbook") never rotated
    and the "different from earlier stories" list was always empty. Result: 8 near-identical "mother pushed to
    the hall + passbook" stories. Now all copies are merged into one record that is never closed."""
    gold = [x for x in data["series"] if x["genre"] == "family emotional" and x["id"].startswith("golden")]
    if not gold:
        data["series"].append(json.loads(json.dumps(GOLDEN_BIBLE)))
        return data["series"][-1]
    keep = gold[0]
    for x in gold[1:]:
        keep["so_far"] += [t for t in x.get("so_far", []) if t not in keep["so_far"]]
        data["series"].remove(x)
    keep["parts_done"] = max(keep.get("parts_done", 0), len(keep["so_far"]))
    keep["status"] = "active"
    return keep


# Pre-written bible (approved sample), so no AI tokens are spent creating it
DOOMSDAY_BIBLE = {
    "id": "doomsday-1", "genre": "doomsday", "status": "active", "parts_total": 7, "parts_done": 0,
    "so_far": [], "title_ta": "டூம்ஸ்டே: கடைசி 7 நாட்கள்", "title_en": "Doomsday: The Last 7 Days",
    "premise_en": "Meera, a young astronomer at a Kodaikanal observatory, discovers that a giant solar "
                  "storm will black out the whole world in 7 days. Nobody believes her, secretive "
                  "officials try to silence her, and she races to Chennai to protect her father and "
                  "little brother, and finally to save the city's power grid.",
    "characters": [
        {"name": "மீரா", "role": "young astronomer, brave and clever heroine", "age": 28,
         "appearance_en": "slim Tamil woman, black hair in a loose braid, round black glasses, "
                          "maroon kurta with a grey hoodie, ID card lanyard"},
        {"name": "செல்வம்", "role": "Meera's father, a kind Chennai auto-rickshaw driver", "age": 58,
         "appearance_en": "thin Tamil man, grey moustache, short grey hair, khaki shirt, white veshti"},
        {"name": "அர்ஜுன்", "role": "Meera's 10-year-old brother, curious and funny", "age": 10,
         "appearance_en": "small Tamil boy, messy hair, blue school t-shirt, red backpack"},
        {"name": "ராகவன்", "role": "cold, secretive senior official who wants the news hidden", "age": 50,
         "appearance_en": "tall Tamil man, neat grey beard, black coat, rimless glasses"},
        {"name": "கார்த்திக்", "role": "Meera's journalist friend who slowly believes her", "age": 30,
         "appearance_en": "Tamil man, short beard, checked shirt, camera bag"},
    ],
    "arc": [
        "Day 7: at night in the Kodaikanal lab Meera finds a giant sunspot; her maths says a solar storm "
        "hits in 7 days and every light, phone and hospital machine will die. She calls her father. Two "
        "men in black coats walk in and order her to stop. Cliffhanger: she escapes with a copy of the data.",
        "Day 6: a tense escape down the misty ghat road to Chennai; the men follow; small strange signs "
        "begin (phones glitching, a faint red glow in the sky). Cliffhanger: Raghavan is waiting at her home.",
        "Day 5: Raghavan says the panic would be worse than the storm. Meera and journalist Karthik "
        "try to warn the public; their video vanishes. Cliffhanger: Arjun overhears something terrible.",
        "Day 4: the family prepares while neighbours laugh at them; Arjun finds a secret list of the "
        "few people who will be protected. Cliffhanger: their names are not on it, and Raghavan's is.",
        "Day 3: the sky turns red at night and people start to believe; panic in the city. Meera learns "
        "why Raghavan hid the truth. Cliffhanger: Selvam goes missing in the crowd.",
        "Day 2: Meera finds the real hope: if the city switches off its grid just before the storm, the "
        "transformers survive. She must reach the control centre. Cliffhanger: Raghavan blocks the door.",
        "Day 1 to zero hour: Raghavan finally helps; the switch-off happens seconds before the storm; "
        "the whole world goes dark, but Chennai's lights come back first. The family is together, "
        "Selvam is a hero, and a final quiet twist about the next storm sets up a possible season 2.",
    ],
}


def load():
    if PATH.exists():
        return json.loads(PATH.read_text(encoding="utf-8"))
    return {"series": []}


def save(data):
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_doom(r):
    return (r.get("series_id") or "").startswith("doomsday") or r.get("genre") == "doomsday"


def next_publish_date(rows):
    """The day after the last scheduled 7 PM story (never today after 15:00, never in the past)."""
    now = datetime.now(TZ)
    earliest = now.date() if now.hour < 15 else now.date() + timedelta(days=1)
    taken = {datetime.fromisoformat(r["publish_at"]).date() for r in rows
             if r.get("publish_at") and not is_doom(r) and r.get("status") != "parked"}
    day = earliest
    while day in taken:   # first free day (fills gaps, e.g. after a story was parked)
        day += timedelta(days=1)
    return day


def next_doom_date(rows):
    """Next free Saturday/Sunday after the last Doomsday part (12 PM slot)."""
    now = datetime.now(TZ)
    earliest = now.date() if now.hour < 6 else now.date() + timedelta(days=1)
    taken = [datetime.fromisoformat(r["publish_at"]).date() for r in rows if r.get("publish_at") and is_doom(r)]
    day = max(max(taken) + timedelta(days=1), earliest) if taken else earliest
    while day.weekday() not in (5, 6):
        day += timedelta(days=1)
    return day


# Weekend 11 AM serial: after Doomsday, a new original season on a theme people already search for.
# tag = Tamil word that leads every title and the thumbnail; search = English YouTube search tags.
WEEKEND_THEMES = [
    {"tag": "ஜாம்பி", "search": ["zombie tamil story", "zombie tamil", "zombie outbreak story"],
     "brief": "a zombie-virus outbreak spreading through a Tamil Nadu town; a family and strangers try to "
              "survive and reach safety"},
    {"tag": "ஏலியன்", "search": ["alien tamil story", "alien invasion tamil", "ufo tamil story"],
     "brief": "mysterious alien ships appear over Chennai; ordinary people uncover what the visitors want"},
    {"tag": "சுனாமி", "search": ["tsunami tamil story", "survival story tamil", "disaster story tamil"],
     "brief": "a giant tsunami warning for the Tamil Nadu coast; a fishing family races to save their village"},
    {"tag": "டைம் லூப்", "search": ["time loop tamil story", "time travel tamil", "sci fi tamil story"],
     "brief": "a young woman keeps reliving the same day before a disaster and must find how to stop it"},
    {"tag": "கடைசி மனிதன்", "search": ["last man on earth tamil", "apocalypse tamil story", "survival tamil"],
     "brief": "a man wakes up to find Chennai completely empty and slowly discovers who else survived and why"},
    {"tag": "வைரஸ்", "search": ["virus outbreak tamil story", "pandemic story tamil", "thriller tamil story"],
     "brief": "a strange new virus makes people forget who they are; a doctor and her brother search for the cure"},
    {"tag": "எரிமலை", "search": ["volcano tamil story", "disaster survival tamil", "end of the world tamil"],
     "brief": "an ancient volcano wakes under the Western Ghats; a hill-station family must escape in time"},
]


def doomsday_series(data, complete=None, used_names=()):
    """The active weekend serial. Season 1 is the approved Doomsday bible; when a season ends, a new
    original season starts on a popular theme that has not been used yet."""
    for s in data["series"]:
        if s["genre"] == "doomsday" and s["status"] == "active":
            return s
    if not any(s["genre"] == "doomsday" for s in data["series"]):
        s = json.loads(json.dumps(DOOMSDAY_BIBLE))
        s.update({"title_tag": "டூம்ஸ்டே", "search_tags": ["doomsday", "doomsday tamil", "doomsday tamil story",
                                                         "end of the world tamil"]})
        data["series"].append(s)
        return s
    if complete is None:
        return None
    used = {s.get("title_tag") for s in data["series"] if s["genre"] == "doomsday"}
    theme = next((t for t in WEEKEND_THEMES if t["tag"] not in used), WEEKEND_THEMES[len(used) % len(WEEKEND_THEMES)])
    old = GENRES["doomsday"]["brief"]
    GENRES["doomsday"]["brief"] = (f"an ORIGINAL weekend survival thriller series (fiction): {theme['brief']}. "
                                   "Each part ends on a cliffhanger. Suspense, chases, family emotion, brave "
                                   "ordinary people. No gore, no real politicians, agencies or brands, nothing "
                                   "from any film or series")
    try:
        s = create_series("doomsday", data, complete, set(used_names))
    finally:
        GENRES["doomsday"]["brief"] = old
    s.update({"title_tag": theme["tag"], "search_tags": theme["search"]})
    log.info("New weekend season: %s (%s)", s.get("title_en"), theme["tag"])
    return s


def publish_at(day, hour=None):
    """Day-wise time from config.PUBLISH_HOURS, shifted by the weekly auto-tuner (max +-2 h)."""
    if hour is None:
        from config import PUBLISH_HOURS
        try:
            from strategy import load as load_strategy
            shift = int(load_strategy().get("publish_hour", PUBLISH_HOUR)) - PUBLISH_HOUR
        except Exception:
            shift = 0
        hour = PUBLISH_HOURS[day.weekday()]   # fixed research-based day times (tuner shift paused, 26 Nov)
    return datetime.combine(day, time(hour), TZ).isoformat()


def views_per_day_by_series(rows):
    """{series_id: views/day} over our recent videos, via the YouTube API (readonly)."""
    vids = {r["video_id"]: r.get("series_id") for r in rows
            if r.get("video_id") and r.get("series_id") and not is_doom(r)}
    if not vids or not os.environ.get("YT_REFRESH_TOKEN"):
        return {}
    try:
        from competitors import client
        yt = client()
        out, now = {}, datetime.now(TZ)
        ids = list(vids)
        for k in range(0, len(ids), 50):
            for v in yt.videos().list(part="statistics,snippet", id=",".join(ids[k:k + 50])).execute()["items"]:
                pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
                days = max(0.5, (now - pub).total_seconds() / 86400)
                if days > 21:
                    continue
                s = vids[v["id"]]
                out.setdefault(s, []).append(int(v["statistics"].get("viewCount", 0)) / days)
        return {s: sum(v) / len(v) for s, v in out.items()}
    except Exception as e:
        log.warning("Could not read view counts: %s", str(e)[:150])
        return {}


def genre_for(day, rows, data):
    # 6 Dec 2026 (owner): from Monday only complete full-length stories - no more part-by-part serials.
    return "family emotional", "full stories only (owner, 6 Dec)"
    wd = day.weekday()
    g_old = OLD_WEEKLY[wd]
    sid = LEGACY_SERIES.get(g_old)
    leg = next((x for x in data["series"] if x["id"] == sid), None) if sid else None
    if leg and leg["status"] == "active" and leg["parts_done"] < leg["parts_total"] and g_old.startswith("family"):
        return g_old, "finishing a started series"
    # 2 Dec 2026 (owner): alternate days - a serial part one day, a complete 30-35 min story the next
    if day.toordinal() % 2 == 1:
        return "family emotional", "full-story day"
    if wd in WEEKLY:
        return WEEKLY[wd], "weekday"
    speed = views_per_day_by_series(rows)
    active = {s["id"]: s for s in data["series"] if s["status"] == "active" and s["genre"] != "family emotional"}
    ranked = [sid for sid in sorted(speed, key=speed.get, reverse=True) if sid in active]
    if ranked:
        log.info("Weekend pick: fastest-growing series %s (%.0f views/day)", ranked[0], speed[ranked[0]])
        return active[ranked[0]]["genre"], f"weekend:{ranked[0]}"
    return WEEKEND_DEFAULT[wd], "weekend-default"


def active_series(data, genre, prefer_id=None):
    for s in data["series"]:
        if s["status"] == "active" and (s["id"] == prefer_id if prefer_id else s["genre"] == genre):
            return s
    return None


CONFLICTS = ["property or inheritance", "marriage and in-laws", "parent and child", "siblings (not property)",
             "friendship and loyalty", "education or career", "illness and caregiving", "village or community",
             "hidden past or identity", "love and romance", "city life and migration", "old age and loneliness",
             "money, debt or business (not land or house)", "adoption or found family", "honesty and conscience",
             "childhood and growing up", "everyday family comedy", "festival or celebration", "dreams and ambition"]
PROPERTY = re.compile(r"ancestral|inherit|property|propert|\bwill\b|deed|house|home|land|estate|evict", re.I)


# 2 Dec 2026 - owner's direction for every new family story: NOT straight family fights and dramas.
# Be diverse and creative (invent freely), never copy or retell another channel's / film's / serial's story.
TONES = ["family comedy", "heartwarming", "motivational (struggle to success)", "children's world",
         "romantic comedy", "light drama with humour", "village fun", "emotional drama", "suspense"]
OWNER_SPARKS = """Kinds of stories the owner wants (sparks for imagination - invent your own, never reuse these exactly):
""" + "\n".join("- " + t for t in ELDER_STORY_TYPES) + """
Mix in warm or gently funny family moments, but the spine is an everyday family wrong set right with dignity."""
FIGHT = re.compile(r"property|inherit|ancestral|will\b|deed|evict|betray|revenge|conspir|fraud|forg", re.I)

DIMENSIONS = {   # story diversity tracker (2 Dec 2026): six dimensions + tone
    "core_conflict": CONFLICTS,
    "relationship": ["mother-son", "mother-daughter", "father-son", "father-daughter", "siblings",
                     "husband-wife", "in-laws", "grandparent-grandchild", "friends", "neighbours/community",
                     "employer-worker", "teacher-student", "strangers"],
    "setting": ["village", "small town", "temple town", "city", "hill station", "coastal", "farm",
                "workplace", "school/college", "hospital", "abroad/returning"],
    "emotional_theme": ["betrayal", "sacrifice", "forgiveness", "loyalty", "guilt", "pride", "loneliness",
                        "hope", "courage", "gratitude", "justice", "first love", "grief"],
    "antagonist": ["relative", "spouse", "child", "outsider/stranger", "society/custom", "circumstance (illness, "
                   "poverty, disaster)", "own flaw", "no villain"],
    "resolution": ["reconciliation", "justice served", "sacrifice revealed", "new beginning", "bittersweet loss",
                   "self-discovery", "community comes together", "open ending", "happy celebration",
                   "success after struggle"],
    "tone": TONES,
}


def diversity_clash(plan, data, genre, recent=6, max_same=3):
    """Refuse a series that shares 3+ of the six dimensions with any of the last 6 series of its genre,
    repeats the central conflict of the last 3, or is another property story while 2 of the last 4 were."""
    same = [s for s in data["series"] if s.get("genre", "").split()[0] == genre.split()[0]][-recent:]
    for s in same:
        hits = [d for d in DIMENSIONS if plan.get(d) and s.get(d) and plan[d].lower() == s[d].lower()]
        if len(hits) >= max_same:
            return f"shares {', '.join(hits)} with '{s.get('title_en')}'"
    tone = (plan.get("tone") or "").lower()
    if genre.startswith("family"):
        if tone in ("emotional drama", "suspense") and all((s.get("tone") or "emotional drama").lower() in
                                                           ("emotional drama", "suspense") for s in same[-3:]) and len(same) >= 3:
            return "three heavy dramas in a row - give this one a warmer tone"
        if FIGHT.search(plan.get("premise_en", "")) and sum(bool(FIGHT.search(s.get("premise_en") or ""))
                                                          for s in same[-3:]) >= 2:
            return "2 of the last 3 were property / betrayal stories - pick another kind of family wrong"
    conflict = (plan.get("core_conflict") or "").lower()
    if conflict and conflict in [(s.get("core_conflict") or "").lower() for s in same[-3:]]:
        return f"core conflict '{conflict}' was used in the last 3 series"
    if PROPERTY.search(plan.get("premise_en", "")) and sum(bool(PROPERTY.search(s.get("premise_en") or ""))
                                                         for s in same[-4:]) >= 2:
        return "another house/property story (2 of the last 4 already were)"
    return ""


_too_similar = diversity_clash


def diversity_table(data=None):
    """Markdown table of every series on the six dimensions (status/diversity.md)."""
    data = data or load()
    head = "| Series | Status | " + " | ".join(DIMENSIONS) + " |"
    lines = ["# Story diversity tracker", "", head, "|" + "---|" * (len(DIMENSIONS) + 2)]
    for s in data["series"]:
        lines.append(f"| {s.get('title_ta') or s.get('title_en')} | {s.get('status')} | " +
                     " | ".join(s.get(d) or "?" for d in DIMENSIONS) + " |")
    return "\n".join(lines)


def create_series(genre, data, complete, used_names):
    g = GENRES[genre]
    done = [s["title_en"] + (f" ({s.get('person')})" if s.get("person") else "") +
            (f": {s.get('premise_en')[:160]}" if s.get("premise_en") else "") for s in data["series"]]
    person_rule = ("Pick ONE famous real person (anywhere in the world, any era) whose life is very well "
                   "documented and dramatic, and who is NOT in the list of done series. Include \"person\" "
                   "and \"key_facts_en\" (10-15 well-documented facts in life order). Characters must be "
                   "the real people in their life.") if genre == "real lives" else (
                   "Invent original characters with fresh Tamil names (not: "
                   f"{', '.join(sorted(used_names)) or 'none'}). Fully original: do not copy any film, "
                   "serial, book or YouTube story.")
    recent_conf = [" / ".join(s.get(d) or "?" for d in DIMENSIONS) for s in data["series"]
                   if s.get("core_conflict")][-6:]
    for attempt in range(3):
        plan = _plan_series(g, genre, done, person_rule, recent_conf, complete, attempt)
        why = "" if genre == "real lives" else _too_similar(plan, data, genre)
        if not why:
            break
        log.info("Series idea refused (%s): %s", why, plan.get("title_en"))
        done.append(f"REFUSED ({why}): {plan.get('premise_en', '')[:160]}")
    else:
        raise ValueError(f"no sufficiently different series idea: {why}")
    if len(plan.get("arc", [])) < 2:
        raise ValueError("series plan has no arc")
    sid = f"{genre.split()[0]}-{len(data['series']) + 1}"
    s = {"id": sid, "genre": genre, "status": "active", "parts_total": len(plan["arc"]),
         "parts_done": 0, "so_far": [], **{k: plan.get(k) for k in
                                            ("title_ta", "title_en", "premise_en", "characters", "arc", "person",
                                             "key_facts_en", *DIMENSIONS)}}
    data["series"].append(s)
    log.info("New %s series: %s (%d parts, conflict: %s)", genre, s["title_en"], s["parts_total"],
             s.get("core_conflict"))
    return s


def _plan_series(g, genre, done, person_rule, recent_conf, complete, attempt):
    return complete(f"""Create a new Tamil YouTube story SERIES: {g['brief']}.
It will run for {g['parts']} weekly parts of about 22 minutes each.
Series already done - the new one must have a DIFFERENT central conflict, setting, kind of characters and
kind of ending, not a variation of any of these: {'; '.join(done) or 'none'}.
Recent series as conflict / relationship / setting / emotional theme / antagonist / resolution / tone - the
new one must differ in at least 5 of these 7 from each: {'; '.join(recent_conf) or 'none'}.
{OWNER_SPARKS if genre.startswith('family') else ''}
Be original and highly imaginative; never copy, adapt or retell any existing film, serial, book or YouTube story.
{person_rule}
Return JSON:
{{"title_ta": "short catchy Tamil series name (max 30 characters)",
  "title_en": "English series name",
  "premise_en": "2-3 sentence premise",
  {'"person": "full name", "key_facts_en": ["..."],' if genre == 'real lives' else ''}
  "characters": [{{"name": "...", "role": "...", "age": 0,
                   "gender": "male/female", "appearance_en": "fixed look: face, hair, facial hair (beard / moustache only / clean-shaven), clothes - identical in every picture"}}],
  "core_conflict": "exactly one of: {' | '.join(CONFLICTS)}",
  "relationship": "the central relationship, one of: {' | '.join(DIMENSIONS['relationship'])}",
  "setting": "one of: {' | '.join(DIMENSIONS['setting'])}",
  "emotional_theme": "one of: {' | '.join(DIMENSIONS['emotional_theme'])}",
  "antagonist": "one of: {' | '.join(DIMENSIONS['antagonist'])}",
  "resolution": "how it ends, one of: {' | '.join(DIMENSIONS['resolution'])}",
  "tone": "one of: {' | '.join(TONES)}",
  "arc": ["one-line outline of part 1", "... part 2", "... (exactly {g['parts']} items)"]}}""",
                    want_json=True, max_tokens=6000)


def episode_brief(s):
    """Prompt text that makes the next part continue the series."""
    if s["genre"] == "family emotional":
        done = "; ".join(t[:120] for t in s["so_far"][-12:]) or "none yet"
        idx, narration = story_style(s)
        s["last_style"] = {"type": idx, "narration": narration}
        secrets = ["a bank passbook", "a registered will at the sub-registrar office", "a voice recording on an old phone",
                   "a letter left with the family lawyer", "a diary", "a land document in someone else's name",
                   "a photo from 30 years ago", "a hidden skill or past job nobody knew", "an LIC policy",
                   "a promise made to a dying friend"]
        secret = secrets[s.get("parts_done", 0) % len(secrets)]
        return (f"STANDALONE STORY (not a serial): {GENRES['family emotional']['brief']}.\n"
                f"Story type for this one (a spark only; invent your own characters, setting and twist): "
                f"{ELDER_STORY_TYPES[idx]}.\n{NARRATIONS[narration]}\n"
                f"The secret that turns the story is {secret} (NOT an old box or trunk - recent stories overused it).\n"
                f"A NEW family, new names and a clearly different situation from these earlier stories: {done}.\n"
                "No recap, no 'part', no cliffhanger: the story is complete and resolved in this one video.")
    n, total = s["parts_done"] + 1, s["parts_total"]
    g = GENRES[s["genre"]]
    chars = "\n".join(f"- {c['name']}: {c.get('role', '')}, {c.get('age', '')}, look: {c.get('appearance_en', '')}"
                      for c in s.get("characters") or [])
    so_far = "\n".join(f"Part {i + 1}: {t}" for i, t in enumerate(s["so_far"])) or "(this is the first part)"
    facts = ("\nWell-documented facts to stay true to:\n- " + "\n- ".join(s.get("key_facts_en") or [])
             if s["genre"] == "real lives" else "")
    ending = ("This is the FINAL part: resolve every thread with a satisfying, earned ending."
              if n >= total else
              "End this part on a strong cliffhanger that makes viewers want the next part "
              "(the main conflict continues).")
    recap = ("" if n == 1 else
             "Start with a short 2-3 sentence recap of the previous part (\"போன பகுதியில…\"), then continue.")
    return f"""SERIES: {s['title_ta']} ({s['title_en']}), {g['ta']}: {g['brief']}.
This is PART {n} of {total}.
Series premise: {s['premise_en']}
Tone: {s.get('tone') or 'warm family story'} - {'keep it light: real humour, warm family moments, funny everyday scenes, an uplifting turn; no endless quarrels' if (s.get('tone') or '') not in ('emotional drama', 'suspense') else 'drama with heart; still give relief with warm or funny moments'}. Invent fresh situations; never retell an existing film, serial or YouTube story.
Main characters (keep names and looks identical; you may add minor characters):
{chars}
Story so far:
{so_far}
Planned outline for this part: {s['arc'][min(n, total) - 1]}{facts}
{recap}
{ending}"""
