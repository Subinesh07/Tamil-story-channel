"""Phase 1: write original Tamil stories automatically and append them to stories.csv.

python src/generate_stories.py --count 3          # write up to 3 stories now
python src/generate_stories.py --auto             # top up: 30 total at first, then keep >= MIN_PENDING

Each story: plan (JSON) -> script in two halves -> automatic self-check and repair -> saved.
The CSV is saved after every story, so a quota stop never loses finished work.
"""
import argparse
from datetime import datetime
import json
import os
import logging
import random
import re
import sys
from collections import Counter
from pathlib import Path

from config import (GENRE_MIX, IMAGE_STYLE, MAX_SCENES, MAX_WORDS, MAX_WORDS_PER_SENTENCE,
                    MIN_SCENES, MIN_WORDS, OPENING_STYLES, PROMPT_SEP,
                    SENTENCE_SEP, STORY_INDEX)
from llm import LLMError, complete
from strategy import load as load_strategy
from stories import load_rows, save_rows, word_count

log = logging.getLogger("generate")

def write(prompt, **kw):
    """Story text is written ONLY by Gemini: the small free models write broken, bookish Tamil.
    If Gemini is busy the run stops and the next scheduled run tries again."""
    return complete(prompt, providers=("gemini",), **kw)


STYLE_EXAMPLE = """நைட் பதினொன்னே முக்கால் மணி. லேப்ல மீராவைத் தவிர யாருமே இல்ல.
திடீர்னு ஸ்க்ரீன்ல ஒரு ரெட் லைட் மின்னுச்சு.
"என்னடா இது…" மீரா காபி கப்பைக் கீழே வச்சா.
சூரியன் மேல ஒரு பெரிய கரும்புள்ளி. இதுவரை யாருமே பார்க்காத சைஸ்.
அவ கணக்குப் போட்டா. ஒரு தடவை இல்ல, மூணு தடவை. ஒவ்வொரு தடவையும் அதே ஆன்சர்.
இன்னும் ஏழு நாள்ல ஒரு பெரிய சோலார் ஸ்டார்ம் பூமியை அடிக்கப் போகுது.
கரண்ட், போன், இன்டர்நெட், ஹாஸ்பிடல்… எல்லாமே ஒரே செகண்ட்ல ஆஃப் ஆயிடும்.
மீரா முதல்ல நினைச்சது உலகத்தைப் பத்தி இல்ல. சென்னையில இருக்குற அப்பாவையும் தம்பியையும் தான்.
போனை எடுத்தா. "அப்பா, நான் சொல்றதை கவனமா கேளுங்க…"
அப்போ தான் லேப் கதவு மெதுவா திறந்துச்சு."""

RULES = """Hard rules:
- The story must be completely ORIGINAL. Do not copy or closely paraphrase any YouTube channel,
  book, film, TV serial, folk tale or song. No song lyrics at all.
- CASUAL everyday Tamil, the way people in Tamil Nadu actually talk today (light "Tanglish").
  Mix in common English words naturally, as real people do, but WRITE THEM IN TAMIL LETTERS:
    ஆபீஸ், டென்ஷன், சாரி, ஓகே, போன், பிராப்ளம், தேங்க்ஸ், ஹாஸ்பிடல், பஸ், ஸ்கூல், ஆக்சுவலா,
    சூப்பர், ஃப்ரெண்ட், லவ், மிஸ் பண்றேன், கால் பண்ணு, வெயிட் பண்ணு.
  Never pure literary Tamil; never English in Latin letters. Use colloquial verb forms:
    இருக்கு (not உள்ளது), போனா (not சென்றாள்), வந்தான் (not வருகை தந்தான்),
    சொன்னாங்க (not கூறினார்கள்), பார்த்தா (not கண்டாள்), என்ன பண்றது (not என்ன செய்வது),
    ரொம்ப (not மிகவும்), அப்புறம் (not பின்னர்), இல்ல (not இல்லை) in dialogue.
  Light everyday Tamil-English mixing is fine where people really talk that way.
- Sentences of 6-14 words: natural spoken rhythm, not choppy fragments. Never 15 or more.
- Tell it like a friend narrating a gripping story out loud, NOT like a novel:
  * The PLOT must move in almost every line: something happens, someone speaks, a new problem,
    a discovery. At least 35% of the lines are dialogue.
  * NO flowery description: no poetic metaphors, no lines about hair blowing in the wind, mist,
    shivering, heartbeats, the colour of the sky. At most ONE short line to set a scene, then action.
  * A feeling is shown in a few words or a line of dialogue ("மீராவுக்கு கை நடுங்க ஆரம்பிச்சுது."),
    then the story moves on. Never describe the same feeling twice.
  * Simple words a 12-year-old in Chennai understands. No rare or bookish Tamil words.
  * LOGIC, scene by scene: every scene must follow from the one before. Show how people get from
    one place to another and why they act; time of day moves forward sensibly; a character only
    knows what they have seen or been told; ages, relationships, names and looks never change;
    every clue or object that matters is introduced before it is used. No sudden unexplained jumps.
- Write in exactly this voice and rhythm (style sample, do not copy its content):
""" + "\n".join("    " + x for x in STYLE_EXAMPLE.splitlines()) + """
- Hook in the first 30 seconds, rising tension, a turning point around 60%, emotional climax,
  and a satisfying ending that resolves the main conflict with a specific, earned moment
  (not a generic "everything ended well" summary).
- Family-friendly. No graphic violence.
- RELATABLE (6 Dec 2026: a subscriber said our stories are not relatable; hit channels win on this):
  * Real household money and numbers: a pension amount, EB bill, rent, school fees, a hospital deposit, gold in
    sovereigns, a chit fund, an LIC policy - at least 5 concrete rupee amounts, ages, years or days in the story.
  * Show disrespect through small everyday signs first, each a little worse: morning tea no longer brought, a
    chair taken away, eating after everyone, sleeping in the hall, the TV remote snatched, a phone call not
    picked up, silence when the elder walks in. Three such signs before the big humiliation.
  * Past sacrifice in specific objects, not adjectives: bangles sold for a business, a watch sold for a school
    cycle, land mortgaged for college fees, an LIC policy broken for a bike.
  * Places and occasions every Tamil family knows: kitchen, terrace, ration shop, temple festival, seemantham,
    house-warming, wedding hall, bus stand, government hospital ward.
  * One fresh, quotable proverb-like line from the elder that viewers will repeat in comments (your own words).
  * Villains are ordinary people with everyday motives (status, money, convenience, shame), never cartoon evil;
    give the hero one kind ally (a grandchild, maid, neighbour or old friend).
  * The narrator talks to the viewer a few times like an elder friend ('நண்பர்களே…'), and once openly holds back
    the twist, in fresh words each time (never the same sentence in two stories)."""

# 6 Dec 2026 research: where hit Tamil family stories hold viewers (beat positions as a share of the story).
SPIKE_MAP = """SPIKE MAP (where hit family videos make viewers stay): beat 1 = the injustice with concrete details
(age, place, amount) AND the secret object that will be opened later; next ~10% = warm backstory of love and
sacrifice in specific objects; ~15-35% = three small everyday humiliations, each worse; ~35% = the big cruel
decision in front of others; ~45% = first hint the hero is not powerless (the secret object reappears);
~60% = the secret opens in steps; ~80% = public vindication before the same people; last beats = apology,
forgiveness on the hero's terms, a tearful warm ending."""


# ---------------- index of premises and names ----------------

def read_index():
    if not STORY_INDEX.exists():
        return [], set()
    premises, names = [], set()
    for line in STORY_INDEX.read_text(encoding="utf-8").splitlines():
        if line.startswith("- "):
            premises.append(line[2:])
            m = re.search(r"names: (.*)$", line)
            if m:
                names.update(n.strip() for n in m.group(1).split(","))
    return premises, names


def append_index(row_id, genre, title_en, premise, names):
    header = "# Story index\nOne line per story, so no two stories repeat a plot or reuse names.\n\n"
    text = STORY_INDEX.read_text(encoding="utf-8") if STORY_INDEX.exists() else header
    text += f"- {row_id} | {genre} | {title_en} | {premise} | names: {', '.join(names)}\n"
    STORY_INDEX.write_text(text, encoding="utf-8")


# ---------------- choosing what to write ----------------

def next_genre(rows):
    """Keep every block of 30 at the strategy's genre mix (starts at 12 / 8 / 5 / 5)."""
    from strategy import load
    mix = load().get("genre_mix") or GENRE_MIX
    block = rows[-(len(rows) % 30):] if len(rows) % 30 else []
    have = Counter(r["genre"] for r in block)
    need = [g for g, n in mix.items() for _ in range(max(0, n - have[g]))]
    return random.choice(need or list(mix))


def next_opening(rows):
    recent = [r.get("_opening", "") for r in rows[-5:]]
    options = [o for o in OPENING_STYLES if o not in recent] or OPENING_STYLES
    return random.choice(options)


# ---------------- LLM steps ----------------
SCENE_RANGE = [MIN_SCENES, MAX_SCENES]   # beats (pictures) per story; full-story days use FULL_SCENES

def plan_story(genre, opening, premises, used_names, topic=None, series_brief=None,
               minutes="20-25", words="2,650"):
    lo_s, hi_s = SCENE_RANGE
    n_beats = random.randint(lo_s + 1, hi_s)
    avoid = "\n".join(premises[-80:]) or "(none yet)"
    prompt = f"""You are planning {'one part of a Tamil story series' if series_brief else 'an original Tamil ' + genre + ' story'} for a YouTube narration channel.
It will be narrated for {minutes} minutes (about {words} Tamil words).
{series_brief or ''}
The part opens with {opening}.
{('STORY IDEA (build the whole story on this idea, with your own original characters and twists): ' + topic) if topic else ''}
{RULES}
- A parent's sacrifice is welcome, but vary who is wronged (father, mother, daughter-in-law, brother, worker) and the setting
  (village, Chennai flat, small town, bus depot, school, market, hospital, farm, coastal town ...).
- {'Keep the series characters; any NEW characters need fresh names.' if series_brief else 'Use fresh Tamil character names.'} Do not use any of these names: {', '.join(sorted(used_names)) or 'none'}.
- Themes viewers are enjoying right now (use loosely as inspiration, never copy anyone's story):
  {', '.join(load_strategy().get('trending_themes', [])) or 'any'}
{'' if (series_brief and 'STANDALONE' not in series_brief) else '- The premise must be clearly different from every premise already used:' + chr(10) + avoid}
- BANNED (told too often here, the checker rejects it): a son / daughter-in-law pushing a widowed mother out of her house or selling her house, and a hidden passbook / will / house deed that saves her. Choose a different family problem (e.g. a father's lost pride at work, a sister's sacrifice, a grandson and grandfather, an in-law who turns out kind, a village feud, a marriage tested by debt or illness, an elder sibling's broken promise).

Return JSON with exactly these keys:
{{
 "title_ta": "YouTube title (14 Dec R&D, copy the style of the biggest Tamil story channels): ONE complete, clear sentence in plain written Tamil, 60-95 characters, that tells the situation and the shock but hides the answer, e.g. 'மகனின் கிரஹப்பிரவேசத்தில் வேலைக்காரி என்று ஒதுக்கப்பட்ட அம்மா – அவள் யார் என்று தெரிந்ததும் அதிர்ந்த குடும்பம்'. Never end with … or cut a word; no English, no 'Tamil Family Story', no part numbers; title, thumbnail and the story's first line all come from the SAME dramatic moment, but the thumbnail lines must use DIFFERENT words from the title: a conflict or a shocking line plus a concrete detail (an age, a number of days, a status contrast like auto driver vs IPS officer) and a curiosity ending (…என்ன நடந்தது? / கடைசியில் அதிர்ச்சி!). No ending spoilers.",
 "thumb_line1_ta": "thumbnail SETUP line, casual Tamil, 3-5 SHORT words ending with … (older viewers read it on a phone: fewer, bigger words) (e.g. டிரைவர் என்று காதலித்தாள்… / அம்மாவை தனியாக தவிக்கவிட்ட மகன்…)",
 "thumb_line2_ta": "thumbnail REVEAL tease, 2-4 Tamil words that cut off before the answer, ending ..! or ? (e.g. அவன் யார் என்று தெரிந்ததும்..! / கடைசியில் நடந்தது என்ன?)",
 "thumb_ribbon_ta": "optional extra ribbon, 3-5 Tamil words of shocking contrast (e.g. கோடீஸ்வரியாக திரும்பி வந்த அம்மா!), or empty",
 "thumb_title_ta": "HORROR/DOOMSDAY ONLY: a 1-3 word big Tamil title (e.g. கடைசி பேருந்து), else empty",
 "thumb_tagline_ta": "HORROR/DOOMSDAY ONLY: a 4-7 word mystery tagline with a clue (e.g. 14 பயணிகள்… 15 டிக்கெட் யாருக்கு?), else empty",
 "thumb_scene_en": "the thumbnail PICTURE that makes people ask 'how is this possible?'. Family/moral/real-life: a SPLIT composition: LEFT half = the setup moment, RIGHT half = the surprising twist (e.g. left: old mother crying alone at an airport with a suitcase; right: same mother smiling, richly dressed beside a luxury car). Horror: one dark night scene with the scared main character in close-up in the foreground, an eerie figure in the background and a clue object or place sign. Adventure: the hero small in front of a huge danger or discovery. Name the characters and give their positions, faces and strong emotions.",
 "title_en": "English title",
 "premise_en": "one-line English premise",
 "description_ta": "2-3 line Tamil YouTube description that hooks the viewer without spoiling the ending",
 "episode_summary_en": "3-4 sentence summary of what happens in this story/part, including how it ends",
 "characters": [{{"name": "...", "role": "...", "age": 0,
                  "gender": "male/female", "appearance_en": "fixed look: face, hair, facial hair (beard / moustache only / clean-shaven), clothes - identical in every picture"}}],
 "beats": [{{"summary_en": "what happens", "characters": ["names in scene"],
             "setting_en": "place", "time_of_day": "morning/afternoon/evening/night",
             "emotion": "dominant feeling"}}]
}}
Give exactly {n_beats} beats in story order, covering hook, rising tension, turning point
around beat {round(n_beats * 0.6)}, climax and {'the ending or cliffhanger the series brief asks for' if series_brief else 'ending'}.
{SPIKE_MAP if 'STANDALONE' in (series_brief or '') else ''}
Each beat becomes ONE illustration, so describe a simple, paintable moment:
- at most 2 people in the picture, named in "characters"; list [] if nobody is in it
- no small objects held in hands, no vehicles or bicycles in close-up, no written text
- a clear setting and one visible emotion"""
    plan = write(prompt, want_json=True, max_tokens=8000 if hi_s <= 30 else 20000)
    if not lo_s <= len(plan.get("beats", [])) <= hi_s:
        raise LLMError(f"plan has {len(plan.get('beats', []))} beats")
    return plan


PARTS = 4  # smaller pieces suit free models with short output limits


def retention_lesson():
    """What the daily analytics report says about where viewers leave -> one instruction for the writer."""
    try:
        from config import ROOT
        d = json.loads((ROOT / "status" / "retention.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    if d["at_10"] < 0.5:
        return ("VIEWER DATA: most viewers leave in the first minute of our videos. The first 60 seconds must be "
                "fast and gripping - no slow description, no introductions, a question the viewer needs answered. ")
    if d["at_50"] < 0.3:
        return ("VIEWER DATA: viewers stay for the opening but leave in the middle. Put a new twist, secret or "
                "danger every 2 minutes and never let a scene drag. ")
    if d["at_75"] < 0.25:
        return ("VIEWER DATA: viewers leave before the end. Keep tension rising to the last scene and hint early "
                "that the ending holds a big reveal. ")
    return ""


def write_part(plan, part, previous_text="", final_note=None, parts=PARTS, part_words="660-720"):
    PARTS = parts
    beats = plan["beats"]
    size = -(-len(beats) // PARTS)
    chunk = beats[part * size:(part + 1) * size]
    chars = "\n".join(f"- {c['name']}: {c['role']}, {c.get('age', '')}" for c in plan["characters"])
    beat_text = "\n".join(f"{i + 1}. {b['summary_en']} ({b['emotion']})" for i, b in enumerate(chunk))
    lesson = retention_lesson()
    # 28 Nov 2026 research (whole channel): half the viewers left between 12 and 40 seconds - right where the old
    # bridge line "இதெல்லாம் எப்படி ஆரம்பிச்சது? கொஞ்சம் பின்னாடி போவோம்" sent the story backwards into slow backstory.
    keep = ("KEEP THEM WATCHING (viewers are mostly Tamil grandmothers watching on a phone): about every 15 sentences end "
            "a moment on a small cliffhanger (a secret, a knock at the door, a paper nobody has read yet). Once in the "
            "middle, the narrator asks the viewer one warm, relatable question, e.g. 'உங்க வீட்டுலயும் இப்படி "
            "நடந்திருக்கா?'. Short sentences, clear who is speaking, no English words. "
            "Mix sentence lengths: very short lines in tense moments, slightly longer, gentle lines in emotional ones. "
            "Put '…' just before every reveal or shock so the narrator pauses (e.g. 'அந்த பேப்பர்ல இருந்தது… அவங்க "
            "கையெழுத்து!'). "
            "Use Tamil words, never two English loanwords in a row (write 'பத்திரத்துல கையெழுத்து போட பதிவு "
            "அலுவலகத்துக்கு', not 'டாக்குமெண்ட் சைன் பண்ண ரெஜிஸ்டர் ஆபீஸ்க்கு'). ")
    context = (lesson + keep + "OPENING (first 30 seconds decide everything): sentence 1 names the hero and her pain in "
               "plain words a grandmother instantly understands (e.g. '63 வயசு காமாட்சி அம்மாவை, சொந்த மகனே வீட்டை "
               "விட்டு வெளியே அனுப்ப நினைச்சான்.'). Then 2-3 gripping lines from the most dramatic moment of THIS "
               "episode. Then ONE promise line, written fresh for THIS story and naming its own object or secret "
               "(e.g. 'ஒரு சின்ன கடிதம்… இருபது வருஷ ரகசியத்தையும் ஒரே நாள்ல உடைச்சுப் போட்டுச்சு.'). NEVER use "
               "stock lines: 'யாருமே எதிர்பார்க்கல', 'கடைசி வரை பாருங்க', 'கொஞ்சம் பின்னாடி போவோம்', 'இதெல்லாம் "
               "எப்படி ஆரம்பிச்சது'. After the promise, continue forward with tension; give backstory only in one or two "
               "sentences when it is needed."
               if part == 0 else
               keep + "ALREADY TOLD in earlier parts (never show these again: no second knock at the door, no second "
               "arrival, no second reveal of the same paper; move FORWARD):\n"
               + "\n".join(f"- {b['summary_en']}" for b in beats[:part * size]) +
               "\nTHE WHOLE STORY SO FAR (read it all; continue seamlessly from its last line):\n" + previous_text)
    last = part == PARTS - 1
    if last:   # 16 Dec: the "cliffhanger every 15 sentences" rule made final parts start a second climax
        context += ("\nTHIS IS THE LAST PART: no cliffhangers here. After the main reveal, bring in NO new problem, "
                    "visitor, lawyer, phone call or paper. Resolve, show the family changed, and end within about "
                    "25 sentences of the reveal.")
    ending = ((final_note or "Finish the story with these beats and give it a satisfying, complete ending.")
              if last else "Stop at the end of these beats, mid-story; do not conclude.")
    prompt = f"""Write part {part + 1} of {PARTS} of this Tamil story script, in Tamil.
Title: {plan['title_ta']} ({plan['title_en']})
Premise: {plan['premise_en']}
Characters:
{chars}
Beats for this part:
{beat_text}
{context}
{RULES}
Length: about {part_words} Tamil words for this part (count carefully). Write the full narration, not an outline.
Format: ONE sentence per line. No numbering, no headings, no stage directions, no English
translation. Dialogue is fine inside a sentence. {ending}"""
    return write(prompt, max_tokens=60000 if PARTS == 1 else 16000)


def fix_long_sentences(sentences):
    """Split at commas; ask the model to shorten whatever is still too long; hard-split last."""
    out, todo = [], []
    for s in sentences:
        if word_count(s) <= MAX_WORDS_PER_SENTENCE:
            out.append(s)
            continue
        pieces = [p.strip() for p in re.split(r"[,،]\s*", s) if p.strip()]
        if len(pieces) > 1 and all(3 <= word_count(p) <= MAX_WORDS_PER_SENTENCE for p in pieces):
            out.extend(pieces)
        else:
            out.append(s)
            todo.append(s)
    if todo:
        try:
            fixed = complete(
                "Rewrite each Tamil sentence below as 2 or 3 shorter natural spoken-Tamil "
                f"sentences, each under {MAX_WORDS_PER_SENTENCE} words, keeping the meaning. "
                "Return JSON: a list of lists of strings, same order.\n"
                + json.dumps(todo, ensure_ascii=False), want_json=True, max_tokens=8000)
            mapping = dict(zip(todo, fixed)) if len(fixed) == len(todo) else {}
        except (LLMError, ValueError):
            mapping = {}
        result = []
        for s in out:
            if s in mapping and all(word_count(x) <= MAX_WORDS_PER_SENTENCE for x in mapping[s]):
                result.extend(x.strip() for x in mapping[s] if x.strip())
            elif word_count(s) > MAX_WORDS_PER_SENTENCE:
                w = s.split()
                result.extend(" ".join(w[i:i + 12]) for i in range(0, len(w), 12))
            else:
                result.append(s)
        out = result
    return out


def to_sentences(text):
    sents = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(\d+[.)]|[-*•])\s*", "", line).strip().strip("\"“”")
        if not line or line.startswith("#"):
            continue
        for s in re.split(r"(?<=[.!?।])\s+", line):
            s = s.strip().rstrip(".।").strip()
            if s:
                sents.append(s)
    return sents


SEG_MIN, SEG_MAX = 4, 7       # sentences per picture (~20-40 s of narration at ~5 s per sentence)


def segment_scenes(plan, sentences):
    """Ask the model where the picture must change (new place, time or characters) and
    what each picture shows, based on the ACTUAL script. Returns [(start_idx, prompt)]."""
    from characters import card
    chars = {c["name"]: c for c in plan["characters"]}
    looks = {n: card(c) for n, c in chars.items()}
    numbered = "\n".join(f"{i}: {x}" for i, x in enumerate(sentences))
    data = write(
        f"""Below is a Tamil story script, one numbered sentence per line.
Split it into picture segments for an illustrated video. Start a NEW segment whenever the
place, time of day or the people present change (e.g. beach -> house), and otherwise every
{SEG_MIN}-{SEG_MAX} sentences. The first segment starts at sentence 0.
Characters (keep their look identical in every picture): {json.dumps(looks, ensure_ascii=False)}
For each segment return the sentence number where it starts and an English description of ONE
simple, paintable moment from that part: who is visible (max 2 people, by name), the place,
time of day and the mood. No text, no small objects held in hands, no vehicles in close-up.
Ages must stay logical: draw each character at the age on their card. Only if the script shows a
character at a DIFFERENT age (a flashback to childhood, years later), give that age in "ages".
Return JSON: [{{"start": 0, "characters": ["Name"], "ages": {{"Name": 8}}, "setting": "...",
"time_of_day": "...", "moment": "...", "mood": "..."}}]

{numbered}""", want_json=True, max_tokens=12000)
    segs, last = [], -1
    for d in data:
        st = int(d.get("start", -1))
        if st <= last or st >= len(sentences):
            continue
        names = (d.get("characters") or [])[:2]
        ages = d.get("ages") or {}
        who = (f"Only these people in the picture: "
               f"{', '.join(card(chars[n], ages.get(n)) if n in chars else n for n in names)}. "
               "No other people") if names else "No people in the picture"
        p = (f"{d.get('moment', '')}. {who}. Setting: {d.get('setting', '')}, "
             f"{d.get('time_of_day', '')}. Mood: {d.get('mood', '')}. "
             f"Simple composition, natural hands and faces. {IMAGE_STYLE}")
        segs.append((st, p.replace(PROMPT_SEP, "/").replace("::", ":")))
        last = st
    if not segs or segs[0][0] != 0:
        raise LLMError("scene segmentation returned no usable segments")
    # split segments that are too long so a picture never stays more than SEG_MAX sentences
    fixed = []
    for k, (st, p) in enumerate(segs):
        end = segs[k + 1][0] if k + 1 < len(segs) else len(sentences)
        for sub in range(st, end, SEG_MAX):
            fixed.append((sub, p))
    return fixed


def thumb_prompt(plan):
    from thumbnail import THUMB_STYLE
    from characters import card
    looks = "; ".join(card(c) for c in plan["characters"])
    scene = plan.get("thumb_scene_en", "")
    return f"{scene}. Characters look: {looks}. South Indian setting. {THUMB_STYLE}".replace(PROMPT_SEP, "/") if scene else ""


def scene_prompts(plan):
    from characters import card
    looks = {c["name"]: card(c) for c in plan["characters"]}
    prompts = []
    for b in plan["beats"]:
        names = b.get("characters", [])[:2]
        if names:
            who = (f"Only these people in the picture: {', '.join(looks.get(n, n) for n in names)}. "
                   "No other people")
        else:
            who = "No people in the picture"
        p = (f"{b['summary_en']}. {who}. Setting: {b['setting_en']}, {b['time_of_day']}. "
             f"Mood: {b['emotion']}. Simple composition, natural hands and faces. {IMAGE_STYLE}")
        prompts.append(p.replace(PROMPT_SEP, "/"))
    return prompts


def self_check(plan, sentences, lo=MIN_WORDS, hi=MAX_WORDS):
    words = sum(word_count(s) for s in sentences)
    problems = []
    if not lo * 0.85 <= words <= hi:   # 16 Dec: a 2,930-word (24 min) story was thrown away for being 270 short
        problems.append(f"{words} words (need {lo}-{hi})")
    long_ = [s for s in sentences if word_count(s) > MAX_WORDS_PER_SENTENCE]
    if len(long_) > 3:   # one long line is not worth a whole new story
        problems.append(f"{len(long_)} sentences over {MAX_WORDS_PER_SENTENCE} words")
    if not SCENE_RANGE[0] <= len(plan["beats"]) <= SCENE_RANGE[1]:
        problems.append("scene count out of range")
    return words, problems


def tamil_letters_for_english(sentences):
    """Tanglish stays Tanglish: English words written in A-Z letters are rewritten in Tamil letters
    (office -> ஆபீஸ், phone -> போன்) so Leda says them the Tamil way. Nothing is rejected for this."""
    idx = [i for i, s in enumerate(sentences) if re.search(r"[A-Za-z]{2,}", s)]
    if not idx:
        return sentences
    try:
        out = write("Rewrite ONLY the English words that are written in English (A-Z) letters into Tamil letters, "
                    "the way Tamil people say them (office -> ஆபீஸ், phone -> போன், sorry -> சாரி). Keep every "
                    "other word exactly the same. Return JSON {\"lines\": [exactly %d strings]}.\n\n" % len(idx)
                    + "\n".join(sentences[i] for i in idx), want_json=True, max_tokens=4000)
        new = [str(x).strip() for x in out.get("lines", [])]
        if len(new) == len(idx) and all(new):
            sentences = list(sentences)
            for i, s in zip(idx, new):
                sentences[i] = s
    except Exception as e:
        log.warning("Could not convert English letters (%s); keeping the lines as they are", str(e)[:100])
    return sentences


def logic_check_and_fix(plan, sentences):
    """Gemini reads the whole script for plot holes and fixes serious ones in place
    (same number of lines, so pictures and timings stay valid). Returns (sentences, problems_left)."""
    chars = "; ".join(f"{c['name']} ({c.get('age', '')}, {c.get('role', '')})" for c in plan.get("characters", []))
    numbered = "\n".join(f"{i}: {s}" for i, s in enumerate(sentences))
    try:
        v = write(
            "You are a strict story editor. Read this Tamil story script (numbered lines) and list LOGIC "
            "problems only: events that do not follow from what came before, unexplained jumps in place "
            "or time, a character knowing something they could not know, changed ages/relations/names, "
            "objects or clues used before they were introduced, contradictions. Ignore style.\n"
            f"Characters: {chars}\n"
            'Return JSON {"problems": [{"from": line, "to": line, "issue": "short", "serious": true/false}]}\n\n'
            + numbered, want_json=True, max_tokens=6000)
    except Exception as e:
        log.warning("Logic check could not run: %s", str(e)[:120])
        return sentences, []
    serious = [p for p in v.get("problems", []) if p.get("serious")][:6]
    sentences = list(sentences)
    for p in serious:
        try:
            a = max(0, int(p["from"]) - 1)
            b = min(len(sentences) - 1, int(p["to"]) + 1)
        except (KeyError, ValueError, TypeError):
            continue
        part = sentences[a:b + 1]
        try:
            out = write(
                f"Fix this logic problem in a Tamil story: {p.get('issue', '')}\n"
                f"Rewrite these {len(part)} lines so the story is logical. Keep the same casual spoken "
                f"Tanglish style, the same events around it, and exactly {len(part)} lines.\n"
                f'Return JSON {{"lines": [exactly {len(part)} strings]}}\n\n' + "\n".join(part),
                want_json=True, max_tokens=4000)
            new = [str(x).strip() for x in out.get("lines", [])]
            if len(new) == len(part) and all(new):
                sentences[a:b + 1] = new
                log.info("Logic fix (lines %d-%d): %s", a, b, str(p.get("issue", ""))[:100])
        except Exception as e:
            log.warning("Logic fix failed: %s", str(e)[:100])
    return sentences, serious


LAST_CHECKS = {}


def style_check(sentences):
    """Gemini scores a sample of the script; bookish or flowery scripts are rewritten."""
    n = len(sentences)
    sample = sentences[:30] + ["…"] + sentences[n // 2:n // 2 + 20] + ["…"] + sentences[-25:]
    v = write(
        "You judge Tamil YouTube story narration for a casual Tamil Nadu audience. Score 1-10:\n"
        "spoken: casual spoken Tanglish (இருக்கு/போனா/ரொம்ப, English words in Tamil letters), not bookish Tamil;\n"
        "pace: the plot moves in almost every line, plenty of dialogue, no flowery description;\n"
        "clear: every sentence is correct, meaningful Tamil a 12-year-old understands.\n"
        'Return JSON {"spoken": n, "pace": n, "clear": n, "worst_problem": "short reason"}.\n\n'
        + "\n".join(sample), want_json=True, max_tokens=1500)
    scores = [int(v.get(k, 0) or 0) for k in ("spoken", "pace", "clear")]
    problems = []
    if min(scores) < 7:
        problems.append(f"style {scores} ({str(v.get('worst_problem', ''))[:100]})")
    log.info("Style scores spoken/pace/clear: %s", scores)
    LAST_CHECKS["style"] = scores
    return problems


def originality_and_ending_check(plan, sentences, must_resolve=True, true_story=False):
    ending = " ".join(sentences[-25:])
    verdict = write(
        "Answer as JSON {\"resolves_conflict\": true/false, \"resembles_known_work\": "
        "\"name of a specific film/book/serial whose PLOT AND CHARACTERS this story copies almost "
        "scene by scene, or empty\"}. Sharing a genre, a common trope or a theme (treasure maps, "
        "property disputes, haunted villages, family drama) is NOT copying: answer empty for that.\n"
        f"Premise: {plan['premise_en']}\nEnding (Tamil): {ending}",
        want_json=True, max_tokens=1000)
    problems = []
    if must_resolve and not verdict.get("resolves_conflict", False):
        problems.append("ending does not resolve the conflict")
    if verdict.get("resembles_known_work") and not true_story:
        problems.append(f"too close to: {verdict['resembles_known_work']}")
    return problems


def _rewrite_passage(sentences, lo, hi, instruction):
    """Rewrite sentences[lo:hi] in place. The same events stay in the same order, so the story can't
    jump back and forth (9 Dec 2026: filler written from only the passage before it was inserted
    mid-story and repeated/contradicted later scenes, so a full story played scenes out of order)."""
    passage = sentences[lo:hi]
    out = write(
        f"{instruction}\nRULES: keep EVERY event of the passage, in EXACTLY the same order. Do not add any "
        "new event, discovery, twist or scene, and nothing that happens later in the story. Only add or "
        "remove detail, feelings and dialogue inside these same moments. Same characters, same names, "
        f"same spoken Tamil style, one sentence per line, every sentence under {MAX_WORDS_PER_SENTENCE} words.\n\n"
        "STORY SO FAR (context only, do not rewrite):\n" + "\n".join(sentences[max(0, lo - 12):lo]) +
        "\n\nPASSAGE TO REWRITE:\n" + "\n".join(passage) +
        "\n\nWHAT COMES RIGHT AFTER (context only, must still follow naturally):\n" +
        "\n".join(sentences[hi:hi + 8]), max_tokens=16000)
    new = fix_long_sentences(to_sentences(out))
    return sentences[:lo] + new + sentences[hi:] if len(new) >= 3 else sentences


def _norm(x):
    return re.sub(r"[\W\d_]+", "", x)


def drop_repeats(sentences, window=60):
    """16 Dec: parts and length passes repeated whole lines (the coffee scene twice in a row). Drop any sentence
    that is nearly the same as one of the previous `window` sentences."""
    from difflib import SequenceMatcher
    out = []
    for x in sentences:
        n = _norm(x)
        if len(n) > 25 and any(SequenceMatcher(None, n, _norm(y)).ratio() > 0.82 for y in out[-window:]):
            log.info("Dropped repeated line: %s", x[:60])
            continue
        out.append(x)
    return out


def precheck(row, rows, plan, rounds=2):
    """Run the same checker produce uses; cut repeated / out-of-order passages it finds, else rewrite the story."""
    import qc
    for r in range(rounds + 1):
        res = qc.check_row(row, rows, use_llm=True)
        hard = [b for b in res["block"] if not b.startswith("template lines")]
        if not hard:
            row["fail_reason"] = "qc_ok"
            return row
        log.warning("Pre-check found: %s", hard)
        if r == rounds or any(b.startswith(("plot repeats", "shares ")) for b in hard):
            raise LLMError("pre-check failed: " + " | ".join(hard)[:300])
        sents = [re.sub(r"^\d+\.\s*", "", x).strip() for x in row["script_ta"].split(SENTENCE_SEP) if x.strip()]
        numbered = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(sents))
        rep = write("A checker found these problems in a Tamil story script:\n" + "\n".join(hard) +
                    "\n\nReturn JSON only: {\"delete\": [line numbers], \"replace\": {\"line number\": \"new Tamil "
                    "sentence\"}}. Delete every line that repeats an event already told, every line of a second "
                    "climax / new problem after the story is resolved, and use replace to fix a misspelt name or to "
                    "smooth a join. Change nothing else.\n\n" + numbered, want_json=True)
        dele = {int(i) for i in rep.get("delete", []) if str(i).isdigit()}
        repl = {int(k): v for k, v in (rep.get("replace") or {}).items() if str(k).isdigit() and isinstance(v, str)}
        if len(dele) > len(sents) * 0.25:
            raise LLMError("pre-check repair wanted to delete too much")
        sents = [repl.get(i + 1, x) for i, x in enumerate(sents) if i + 1 not in dele]
        row["script_ta"] = " ".join(f"{i + 1}. {x}{SENTENCE_SEP}" for i, x in enumerate(sents))
    return row


def _expand(plan, sentences, need):
    """Make the middle passage longer by enriching the scenes already there (no inserted filler)."""
    lo, hi = int(len(sentences) * 0.30), int(len(sentences) * 0.70)
    have = sum(word_count(x) for x in sentences[lo:hi])
    return _rewrite_passage(sentences, lo, hi,
                            f"Rewrite this passage of a Tamil story at about {have + need} words "
                            f"(it is {have} words now) by enriching the moments already in it.")


def _trim(sentences, max_words=MAX_WORDS):
    """Shorten the middle by tightening its scenes in place (never the hook or the ending)."""
    words = sum(word_count(x) for x in sentences)
    if words <= max_words - 50:
        return sentences
    lo, hi = int(len(sentences) * 0.10), int(len(sentences) * 0.75)
    have = sum(word_count(x) for x in sentences[lo:hi])
    try:
        short = _rewrite_passage(sentences, lo, hi,
                                 f"Rewrite this passage of a Tamil story at about {have - (words - max_words + 100)} "
                                 f"words (it is {have} words now) by tightening the moments already in it.")
        if sum(word_count(x) for x in short) <= max_words:
            return short
    except Exception as e:
        log.warning("Passage tightening failed: %s", str(e)[:120])
    while sum(word_count(x) for x in sentences) > max_words - 50 and hi - lo > 5:
        del sentences[hi - 1]   # last resort: drop from the end of the middle, one block, no scattered holes
        hi -= 1
    return sentences


def adjust_length(plan, sentences, passes=3, lo=MIN_WORDS, hi=MAX_WORDS):
    """Expand (up to `passes` times) until long enough, then trim to the maximum."""
    for _ in range(passes):
        words = sum(word_count(x) for x in sentences)
        if words >= lo:
            break
        sentences = _expand(plan, sentences, lo + 150 - words)
    return _trim(sentences, hi)


TOPICS = Path(__file__).resolve().parent.parent / "topics.json"


def next_topic():
    """Next unused hand-picked topic from topics.json (None when the list is used up)."""
    if not TOPICS.exists():
        return None
    for i, t in enumerate(json.loads(TOPICS.read_text(encoding="utf-8"))):
        if not t.get("used"):
            return i, t
    return None


def mark_topic_used(i):
    data = json.loads(TOPICS.read_text(encoding="utf-8"))
    data[i]["used"] = True
    TOPICS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_story(rows, doomsday=False, redo=None, force=None):
    """Write the next part of whichever series owns the next publish date
    (doomsday=True: the next weekend 12 PM Doomsday part instead)."""
    import series as S
    from config import DOOM_HOUR, DOOM_MAX_WORDS, DOOM_MIN_WORDS
    premises, used_names = read_index()
    data = S.load()
    if redo:
        doomsday = redo["genre"] == "doomsday"
        ser = next(s for s in data["series"] if s["id"] == redo["series_id"])
    if redo:
        day, genre, why = datetime.fromisoformat(redo["publish_at"]).date(), redo["genre"], "rewrite"
        if doomsday:
            lo, hi, n_parts, part_words, mins, approx = DOOM_MIN_WORDS, DOOM_MAX_WORDS, 2, "620-700", "10-12", "1,300"
        else:
            lo, hi, n_parts, part_words, mins, approx = MIN_WORDS, MAX_WORDS, 2, "620-700", "10-12", "1,300"
    elif doomsday:
        ser = S.doomsday_series(data, complete, used_names)
        if not ser:
            raise LLMError("NO_DOOMSDAY: season finished")
        day, genre, why = S.next_doom_date(rows), "doomsday", "weekend 12 PM"
        lo, hi, n_parts, part_words, mins, approx = DOOM_MIN_WORDS, DOOM_MAX_WORDS, 2, "620-700", "10-12", "1,300"
    elif force:   # a chosen series at a chosen time (e.g. the 8:30 PM special family serial)
        ser = next(s for s in data["series"] if s["id"] == force[0])
        day, genre, why = datetime.fromisoformat(force[1]).date(), ser["genre"], "forced"
        lo, hi, n_parts, part_words, mins, approx = MIN_WORDS, MAX_WORDS, 2, "620-700", "10-12", "1,300"
    else:
        day = S.next_publish_date(rows)
        genre, why = S.genre_for(day, rows, data)
        lo, hi, n_parts, part_words, mins, approx = MIN_WORDS, MAX_WORDS, 2, "620-700", "10-12", "1,300"
    SCENE_RANGE[:] = [MIN_SCENES, MAX_SCENES]
    if genre == "family emotional":   # full-story day: one complete ~25 min story
        from config import FULL_MAX_WORDS, FULL_MIN_WORDS, FULL_SCENES
        lo, hi, n_parts, part_words, mins, approx = FULL_MIN_WORDS, FULL_MAX_WORDS, 9, "380-430", "28-32", "3,700"  # 16 Dec: the writer returns ~400 words per call whatever we ask, so 9 parts; each part reads the WHOLE story so far (that was the repeat cause, not the part count)
        SCENE_RANGE[:] = list(FULL_SCENES)
    if genre == "horror" and not doomsday:   # longer horror episodes (experiment from 26 Nov)
        from config import HORROR_MAX_WORDS, HORROR_MIN_WORDS
        lo, hi, n_parts, part_words, mins, approx = HORROR_MIN_WORDS, HORROR_MAX_WORDS, 3, "640-740", "15-18", "2,000"
    prefer = why.split(":", 1)[1] if why.startswith("weekend:") else None
    if not doomsday and not redo and not force:
        ser = (S.golden_series(data) if genre == "family emotional" else
               S.active_series(data, genre, prefer) or S.create_series(genre, data, complete, used_names))
    part = int(redo["part"]) if redo else ser["parts_done"] + 1
    brief_ser = ser
    if redo:   # same part again: same outline and the same events, so later parts still follow on
        brief_ser = {**ser, "parts_done": part - 1, "so_far": ser["so_far"][:part - 1]}
    final = part >= ser["parts_total"] or genre == "family emotional"
    opening = next_opening(rows)
    log.info("%s %s -> %s part %d/%d (%s)", day, day.strftime("%a"), ser["title_en"], part,
             ser["parts_total"], why)
    series_names = {c["name"] for c in ser.get("characters") or []}
    brief = S.episode_brief(brief_ser)
    if redo and len(ser["so_far"]) >= part:
        brief += ("\nThis part has ALREADY been outlined. Tell exactly these events, in this order, "
                  "with the same ending/cliffhanger: " + ser["so_far"][part - 1])
    plan = plan_story(genre, opening, premises, used_names - series_names, series_brief=brief,
                      minutes=mins, words=approx)
    plan["characters"] = (ser.get("characters") or []) + [c for c in plan.get("characters", [])
                                                           if c["name"] not in series_names]
    names = [c["name"] for c in plan["characters"]]
    final_note = (None if final else "End on a strong cliffhanger: the main conflict continues in the next part.")
    text = ""
    for p in range(n_parts):
        text += "\n" + write_part(plan, p, text, final_note=final_note, parts=n_parts, part_words=part_words)
    sentences = drop_repeats(fix_long_sentences(to_sentences(text)))
    one_pass = genre == "family emotional"   # 16 Dec (owner): get the writing right, don't police it afterwards
    if not one_pass:
        sentences = drop_repeats(fix_long_sentences(adjust_length(plan, sentences, lo=lo, hi=hi)))
        sentences = _trim(sentences, hi)
    sentences = tamil_letters_for_english(sentences)
    sentences, logic_issues = logic_check_and_fix(plan, sentences)
    LAST_CHECKS["logic"] = len(logic_issues)
    from text_fix import bad_lines
    garbled = len(bad_lines(sentences))
    if garbled > max(8, len(sentences) * 0.06):
        raise LLMError(f"model mixed other scripts into {garbled} sentences; rewriting with a new plan")
    words, problems = self_check(plan, sentences, lo, hi)
    problems += style_check(sentences)
    problems += originality_and_ending_check(plan, sentences, must_resolve=final,
                                             true_story=(genre == "real lives"))
    if problems and one_pass:
        log.info("Notes only (not blocking): %s", "; ".join(problems))
    elif problems:
        raise LLMError("self-check failed: " + "; ".join(problems))
    next_id = int(redo["id"]) if redo else max([int(r["id"]) for r in rows if r["id"].isdigit()] or [0]) + 1
    script = " ".join(f"{i + 1}. {s}{SENTENCE_SEP}" for i, s in enumerate(sentences))
    try:
        segs = segment_scenes(plan, sentences)
        prompts_field = f" {PROMPT_SEP} ".join(f"{st}::{p}" for st, p in segs)
        n_pics = len(segs)
    except (LLMError, ValueError, TypeError) as e:
        log.warning("Scene segmentation failed (%s); using beat-based pictures", str(e)[:120])
        prompts_field = f" {PROMPT_SEP} ".join(scene_prompts(plan))
        n_pics = len(plan["beats"])
    gta = S.GENRES[genre]["ta"]
    suffix = f" | {ser['title_ta']} - பகுதி {part}"
    title = plan["title_ta"].strip()
    # the series name and part number go in the suffix only - never twice in a title
    for name in {ser.get("title_ta", ""), ser.get("title_ta", "").split(":")[0], ser.get("title_tag", ""), "டூம்ஸ்டே"}:
        if name:
            title = re.sub(r"^\s*" + re.escape(name) + r"\s*(?:Part|பாகம்|பகுதி)?\s*\d*\s*[:：|-]?\s*", "", title)
    title = re.sub(r"^\s*(?:Part|பாகம்|பகுதி)\s*\d+\s*[:：|-]\s*", "", title).strip() or plan["title_ta"].strip()
    if genre == "doomsday":   # people search "doomsday": the word leads the title and the thumbnail
        tag = ser.get("title_tag") or "டூம்ஸ்டே"
        suffix = f" | {tag} பகுதி {part}"
        title = f"{tag} 😱 " + title
    if genre == "family emotional":   # standalone story: no series name, no part number
        suffix = ""
    if len(title) + len(suffix) > 100:   # cut at a word boundary, never mid-word
        title = title[:100 - len(suffix) - 1].rsplit(" ", 1)[0].rstrip(" ,:-") + "…"
    title += suffix
    desc = plan.get("description_ta", "")
    if genre == "doomsday":
        desc += (f"\n\n⏳ {ser.get('title_tag') or 'டூம்ஸ்டே'} தொடர்: ஒவ்வொரு சனி, ஞாயிறு காலை 11 மணிக்கு புதிய பகுதி!"
                 "\n(இது முழுக்க கற்பனைக் கதை / This is a work of fiction)")
    if genre == "real lives":
        desc += "\n\n(நிஜ வாழ்க்கை நிகழ்வுகளை அடிப்படையாகக் கொண்ட நாடகமாக்கல் / Dramatised from documented real events)"
    row = {"id": str(next_id), "genre": genre, "title_ta": title,
           "title_en": plan['title_en'] if genre == "family emotional" else f"{plan['title_en']} | {ser['title_en']} Part {part}", "script_ta": script,
           "scene_prompts": prompts_field,
           "publish_at": redo["publish_at"] if redo else force[1] if force else S.publish_at(day, DOOM_HOUR if doomsday else None),
           "status": "pending", "video_id": "", "fail_reason": "",
           "description_ta": desc, "series_id": ser["id"], "part": str(part),
           "thumb_quote_ta": plan.get("thumb_line1_ta", ""), "thumb_hook_ta": plan.get("thumb_line2_ta", ""),
           "thumb_text": json.dumps({**{k: plan.get(f"thumb_{k}_ta", "") for k in
                                        ("line1", "line2", "ribbon", "title", "tagline")},
                                     **({"title": ser.get("title_tag") or "டூம்ஸ்டே"} if genre == "doomsday" else {})},
                                    ensure_ascii=False),
           "thumb_prompt": thumb_prompt(plan)}
    if genre == "family emotional":   # written in one pass; produce does not re-check it
        row["fail_reason"] = "qc_ok"
    from text_fix import foreign, repair_row
    repair_row(row, write)   # fix the few stray foreign-letter words before saving (Gemini only)
    if foreign(row["script_ta"]):
        raise LLMError("story still has foreign letters after repair")
    import status as ST
    ST.stage(row["id"], "script", "done", f"written; style {LAST_CHECKS.get('style')}, "
             f"{LAST_CHECKS.get('logic', 0)} logic problems fixed, foreign letters checked")
    ST.event(f"Story written: {row['title_ta'][:80]}", row["id"])
    if redo:
        return row, None, names
    if ser.get("last_style"):   # remember which story type / narration this row used (story_learning.py)
        try:
            from config import ROOT
            f = ROOT / "status" / "story_types.json"
            m = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            m[row["id"]] = ser.pop("last_style")
            f.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        except Exception as e:
            log.warning("story type not recorded: %s", e)
    ser["so_far"].append(plan.get("episode_summary_en") or plan.get("premise_en", ""))
    ser["parts_done"] = part
    if final and genre != "family emotional":   # the standalone-stories record is never closed (see golden_series)
        ser["status"] = "done"
    S.save(data)
    log.info("Story %s ok (%s %s part %d): %d words, %d sentences, %d pictures", next_id, gta,
             ser["title_en"], part, words, len(sentences), n_pics)
    return row, f"[{ser['title_en']} part {part}] " + plan["premise_en"], names



def rewrite_rows(rows, ids):
    """Rewrite held stories in the current style (same events). Returns how many were rewritten."""
    done = 0
    for rid in ids:
        old = next((r for r in rows if r["id"] == rid), None)
        if not old or old["status"] not in ("pending", "hold", "needs_fix"):
            continue
        for attempt in range(3):
            try:
                new, _, _ = write_story(rows, redo=old)
                break
            except LLMError as e:
                log.warning("Rewrite of %s failed (%s)", rid, str(e)[:200])
                if str(e).startswith(("RATE_LIMIT", "BUSY")):
                    return done
        else:
            continue
        keep_hold = "Studio" in (old.get("fail_reason") or "")
        new["status"] = "hold" if keep_hold else "pending"
        new["video_id"] = old.get("video_id", "") if keep_hold else ""
        new["fail_reason"] = old.get("fail_reason", "") if keep_hold else ""
        if old["status"] == "needs_fix":   # quality control rewrite: one chance, then the owner decides
            new["fail_reason"] = "qc_rewritten"
        rows[rows.index(old)] = {**old, **new}
        save_rows(rows)
        done += 1
        log.info("Row %s rewritten in the new style", rid)
    return done

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=0)
    ap.add_argument("--auto", action="store_true",
                    help="30 stories in total at first, then refill to 20 pending when below 10")
    ap.add_argument("--max-per-run", type=int, default=5)
    ap.add_argument("--redo", default="", help="comma-separated row ids to rewrite in the new style")
    ap.add_argument("--logic", default="", help="comma-separated row ids: run the logic check and fix in place")
    ap.add_argument("--series", default="", help="write parts of this series id at the times in --at")
    ap.add_argument("--at", default="", help="comma-separated ISO publish times, one part each, in order")
    args = ap.parse_args()
    if args.series:
        rows = load_rows()
        for at in [x.strip() for x in args.at.split(",") if x.strip()]:
            if any(r.get("series_id") == args.series and r.get("publish_at") == at for r in rows):
                log.info("%s at %s already written", args.series, at)
                continue
            for attempt in range(3):
                try:
                    row, premise, names = write_story(rows, force=(args.series, at))
                    break
                except LLMError as e:
                    log.warning("Part at %s failed (%s), attempt %d", at, str(e)[:150], attempt + 1)
                    if str(e).startswith(("RATE_LIMIT", "BUSY")) or attempt == 2:
                        return 1
            rows.append(row)
            save_rows(rows)
            append_index(row["id"], row["genre"], row["title_en"], premise, names)
            log.info("Wrote %s for %s", row["title_ta"][:60], at)
        return 0
    if args.logic:
        import series as S
        from stories import split_sentences
        data = S.load()
        rows = load_rows()
        for rid in [x.strip() for x in args.logic.split(",") if x.strip()]:
            r = next(x for x in rows if x["id"] == rid)
            ser = next((s for s in data["series"] if s["id"] == r.get("series_id")), {})
            sents = split_sentences(r["script_ta"])
            fixed, issues = logic_check_and_fix({"characters": ser.get("characters", [])}, sents)
            fixed = tamil_letters_for_english(fixed)
            r["script_ta"] = " ".join(f"{i + 1}. {s}{SENTENCE_SEP}" for i, s in enumerate(fixed))
            if r["status"] == "hold" and "logic check" in (r.get("fail_reason") or ""):
                r["status"], r["fail_reason"] = "pending", ""
            save_rows(rows)
            changed = sum(a != b for a, b in zip(sents, fixed))
            log.info("Row %s: %d serious logic problems found, %d lines changed", rid, len(issues), changed)
            for p in issues:
                log.info("  - lines %s-%s: %s", p.get("from"), p.get("to"), str(p.get("issue", ""))[:150])
        return 0
    if args.redo:
        rewrite_rows(load_rows(), [x.strip() for x in args.redo.split(",") if x.strip()])
        return 0

    rows = load_rows()
    if args.auto:
        held = sorted((r for r in rows if r["status"] == "hold" and "rewritten" in (r.get("fail_reason") or "")),
                      key=lambda r: r["publish_at"])
        if held:
            n = rewrite_rows(rows, [r["id"] for r in held[:2]])
            log.info("Rewrote %d held stories this run (%d still waiting)", n, len(held) - n)
            rows = load_rows()
        # stories held by quality control get one rewrite (same events, fixed problems)
        # merged full stories (no series) can't be rewritten part-by-part: they stay held for the owner
        qc = [r["id"] for r in rows if r["status"] == "needs_fix" and "qc_rewritten" not in (r.get("fail_reason") or "")
              and r.get("series_id") and "merged:" not in (r.get("fail_reason") or "")]
        if qc:
            n = rewrite_rows(rows, qc[:2])
            log.info("Rewrote %d stories held by quality control", n)
            rows = load_rows()
    pending = sum(r["status"] == "pending" for r in rows)
    if args.auto:
        # keep about a week of parts written ahead (each part depends on the one before)
        want = max(0, 7 - pending)
    else:
        want = args.count
    want = min(want, args.max_per_run)
    log.info("%d rows, %d pending -> writing %d stories this run", len(rows), pending, want)

    written, failures, stopped_early = 0, 0, False
    while written < want and failures < 3:
        try:
            row, premise, names = write_story(rows)
        except LLMError as e:
            if str(e).startswith(("RATE_LIMIT", "BUSY")):
                log.warning("Stopping: %s. The next scheduled run will continue.", str(e)[:200])
                stopped_early = True
                break
            failures += 1
            log.warning("Story attempt failed (%s); trying a new plan", e)
            continue
        rows.append(row)
        save_rows(rows)
        append_index(row["id"], row["genre"], row["title_en"], premise, names)
        written += 1
    from config import FAMILY_ONLY
    if args.auto and not stopped_early and os.environ.get("DOOMSDAY", "on") != "off" and not FAMILY_ONLY:
        import series as S
        doom_pending = sum(r["status"] == "pending" and S.is_doom(r) for r in rows)
        if doom_pending < 2:
            try:
                row, premise, names = write_story(rows, doomsday=True)
                rows.append(row)
                save_rows(rows)
                append_index(row["id"], row["genre"], row["title_en"], premise, names)
                written += 1
            except LLMError as e:
                log.warning("Doomsday part not written this run: %s", str(e)[:200])
    log.info("Wrote %d stories", written)
    # quota / busy servers are temporary: not a failure, the next run continues
    return 0 if written or want == 0 or stopped_early else 1


if __name__ == "__main__":
    sys.exit(main())
