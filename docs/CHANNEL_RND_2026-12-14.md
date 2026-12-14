# Nila Kathaigal – Channel R&D report (14 Dec 2026)

Data: YouTube Studio (last 28 days, 15 Nov – 12 Dec), the channel's own analytics export (`status/analytics.json`),
the story pipeline code and `stories.csv`, and a side-by-side look at the biggest Tamil family-story channel
(வலி மறக்க வழி தேடு, 151K subscribers).

---

## 1. The answer in one paragraph

The channel is **not** short of reach. YouTube showed our long videos **98,400 times** in 28 days.
Only **1.6%** of people clicked, and **0%** of viewers came back. In those 28 days **99%** of the monthly
audience were new viewers and **0%** were regular viewers. The deepest cause was a **bug in the story machine**:
since early December it had been writing **the same story over and over**. Eight near-copies were written,
three were published and five more were queued. The story was always a 62–64-year-old mother pushed to the
hall by her son, her tea stopped, and a bank passbook saves her. Three more problems made it worse:
- packaging that hides the story (cut-off titles, a cluttered thumbnail with a wrong "பகுதி 1" badge);
- far too many thin uploads (2–6 a day: 10-minute parts and 2 Shorts per story);
- a format that YouTube's monetization review is designed to reject. YouTube names
  "narrated stories with only superficial differences" as mass-produced content.

The bug and the wrong labels are fixed today. The format and the packaging need the plan in section 6.

---

## 2. The numbers that matter (last 28 days)

| Metric | Ours | Healthy target | Meaning |
|---|---|---|---|
| Long-video impressions | 98.4K | – | YouTube *is* recommending us |
| Thumbnail click-through rate (CTR) | **1.6%** | 4–8% | People see us and skip |
| CTR of our first 3 videos (19–21 Nov) | 4.5%, 2.7%, 2.8% | – | We *used to* get clicks |
| CTR of recent videos | 0.9–1.8% | – | It fell as the stories started repeating |
| Regular / returning viewers | **0%** | 10%+ | Nobody comes back for a second story |
| Shorts: stayed to watch | 61% | 70%+ | Weak Shorts hooks |
| Shorts share of views | 64% | – | Shorts watch time does not count toward monetization |
| Viewers who watch Shorts only | 68% | – | Shorts are not sending people to the stories |
| Uploads | 82 videos in 26 days | quality over quantity | The 151K competitor has 49 videos in total |
| Watch hours (all time) | 149 | 4,000 (8,000 for new applicants from 1 Feb 2027) | – |
| Audience | 55% aged 55+, 93% on mobile phones | – | Older Tamil viewers on phones |

**Where the watch hours came from:**
- **Full-length stories earn almost all of the hours.**
  - அம்மாவின் வீடு – full story (48 min): 43.0 h. Viewers watched for 7 minutes on average, and 60% were still
    watching at 0:30.
  - நிழல் நிஜமானால் – full story (85 min): 26.6 h.
  - அப்பா எழுதிய அந்த ஒரு வார்த்தை (15 min): 10.4 h.
- **10-minute part videos earn very little.** Each earns 0.5–3 hours, and parts 5–8 got 6–80 views.

---

## 3. Every suspect, tested against the data

| Suspect | Evidence | Verdict |
|---|---|---|
| Wrong posting time | Our viewers are most active from 1:30–3:30 PM and 6:30–9:30 PM IST. We publish at 4 PM. | Not the cause |
| Not posting enough | We post 2–6 videos a day. The 151K channel posts 1–2 long videos a week. | Opposite: we post too much |
| Wrong topic | The competitor's hits are *our* theme: a mother wronged by her children, who wins with dignity. Those videos get 100K–500K views each. | The topic is right |
| Viewers leave early | Our full stories are "above typical" at 0:30 (60% still watching) and are watched for 7+ minutes. | Fine for people who click |
| **Nobody clicks** | 1.6% CTR on 98K impressions. CTR fell from 4.5% to about 1%. | **Major problem** |
| **Same story repeated** | 8 near-copies in the queue. The secret was "a bank passbook" every time. 0% returning viewers. | **Root cause, fixed** |
| Shorts | 64% of views, but they bring no counted watch hours and only 18 subs in 28 days. 2 Shorts per story repeat the same hook. | Helpful only as a trailer |
| Part-series | Part videos get 1–2% CTR and 6–80 views. Viewers don't binge parts. | Stop parts |
| Monetization policy | YouTube refuses to monetize "generic or repetitive content … templated storylines" and AI content "giving the impression of mass production". | **Risk even after 4,000 h** |

---

## 4. The root cause in the code (fixed today)

- Every standalone family story marked the story record as "done". The next story then created a **fresh,
  empty copy** of the record. `series.json` had 10 copies named `golden-1`.
- In each empty copy the counter stayed at 0. Because of that:
  - the story type was always type 0 ("parent pushed to the hall, tea no longer brought");
  - the secret was always `secrets[0]` = **"a bank passbook"**;
  - the list of "earlier stories to avoid" was always empty;
  - standalone stories also skipped the global "premise must be different" check.
- Result: rows 49–56 are near-copies of one another. Three were published:
  - Revathi + room 13 + passbook;
  - Ooty room 13;
  - the watchman.
  The fourth, row 51, is a second "Ooty room 13".

**Fixes (commits 631f305, 9239c41, 57a6bb8):**
- There is now one story record that is never closed. It remembers all 18 earlier stories, so the story type and
  the secret rotate.
- The "premise must be different" list now applies to standalone stories too.
- The 6 unpublished duplicates (rows 51–56) are parked.
- The Generate workflow no longer crashes on merged full stories. It had failed on every run since 13 Dec.
- Complete stories no longer get:
  - a "பகுதி 1" badge on the thumbnail;
  - "பகுதி 1 – நாளைக்கு…" in the pinned comment;
  - a "previous part" link.

  All three told viewers the story was unfinished.

---

## 5. What the winning channel does differently (வலி மறக்க வழி தேடு, 151K subs, 49 videos)

| | Them | Us |
|---|---|---|
| Length | 35 min – 2.5 h, one complete story | 10-min parts, plus some 25–48 min full stories |
| Uploads | 1–2 a week | 2–6 a day |
| Title | One full, clear situation sentence in plain Tamil, with the answer withheld: "6 ஆண்டுகளுக்குப் பிறகு, முன்னாள் மனைவியுடன் ஒரு குழந்தையைக் கண்டு கணவன் அதிர்ச்சியடைந்தான்" | Fragments cut with "…", plus "\| Tamil Family Story" |
| Thumbnail | Bright, realistic, attractive people in a real place (hospital, school office), plus a 2–4 line text that tells the setup as a story | Darker AI faces, a brand box, a "பகுதி 1" badge, a genre tag and 2 text lines |
| Variety | Divorce/ex-spouse with child, rich-poor, a wife in a lowly job seen by her husband, mother vs children | The same mother + passbook story, again and again |

Their best videos earn 11K–27K views **per day**. The difference isn't luck: their packaging tells a whole
story in one look, and every upload is a full, different story.

---

## 6. The plan

### A. Already done today
1. Fixed the repeated-story bug, and parked the duplicates.
2. Fixed the false "Part 1" labels and the Generate crash.
3. Completed the Studio jobs: end screens and pinned comments on the 4 newest long videos, and related videos on
   the Shorts.

### B. Next 2 weeks (in priority order)
1. **Only complete stories, 30–45 minutes, at most one a day.** Retire the 10-minute "part" format and new
   multi-part serials. Every full story must be a different situation. Rotate across the 12 story types:
   - mother vs son;
   - daughter-in-law;
   - divorced couple and a child;
   - an honest worker;
   - a father and his daughters;
   - an elderly couple split between two houses;
   - …and the other story types already in the pipeline.
2. **Titles:** one clear sentence of 60–90 characters, with the situation and the shock, in plain written Tamil.
   - No "…" cut-offs.
   - No "| Tamil Family Story" on the title.
   - Example: "மகனின் கிரஹப்பிரவேசத்தில் வேலைக்காரி என்று ஒதுக்கப்பட்ட அம்மா – அவள் யார் என்று தெரிந்ததும் அதிர்ந்த குடும்பம்"
3. **Thumbnails:** one bright, realistic scene with 1–2 expressive people in a recognisable place.
   - Add 2–4 lines of large text that tell the setup as a sentence.
   - No brand box, no part badge, no genre tag.
   - Run a Test & Compare A/B test on every new long video.
4. **Shorts:** one per full story, not two.
   - Cut it from the most emotional moment, and put the hook in the first 2 seconds (we lose 39% today).
   - End it by pointing to the full story.
   - Stop standalone Shorts that repeat the same hook.
5. **Re-package the 3 best existing full stories** with new titles and thumbnails in the new style:
   அம்மாவின் வீடு, நிழல் நிஜமானால் and இதயத்தின் தையல். YouTube will test them again with fresh impressions.
6. **Make each video feel made, not mass-produced.** This protects monetization later.
   - Keep "Nila" as one consistent storyteller voice and persona.
   - Write an original moral line at the end of each story.
   - Vary the story structure, and never reuse a premise.
   - Add a short human touch where possible, such as the channel owner's own intro or outro line.

### C. Weekly checks (in Studio)
| Check | Target |
|---|---|
| CTR on new long videos | ≥ 4% |
| Regular/returning viewers | > 0%, then rising |
| Average view duration on full stories | ≥ 8 min |
| Watch hours per day | 15+ (needed pace: about 11/day for 4,000 h a year, about 22/day for 8,000 h) |

### D. Honest timeline
- **The full ad-revenue level can't be reached before 1 Feb 2027.** We have 149 of 4,000 hours.
  After 1 Feb 2027, new applicants need 1,000 subscribers and 8,000 hours in 12 months, or 20 million Shorts
  views in 90 days.
- **The realistic first target is the lower tier:** 500 subscribers, 3 uploads in 90 days and 3,000 watch hours.
  That opens fan funding but not ads. It's only reachable if CTR and returning viewers recover.

---

## 7. What I could not check
- Revenue numbers such as RPM: the channel isn't monetized.
- Per-video traffic source with impressions: Studio shows only the top 50 rows without an export.
- Why Shorts views fell after 7 Dec. The timing matches the repeated stories going out, but that is a likely
  link, not a proven one.
