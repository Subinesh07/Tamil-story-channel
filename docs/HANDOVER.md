# Nila Kathaigal – handover (16 Dec 2026)

For whoever runs the channel next (Subinesh, with his own Claude). Read this first.

## What runs by itself (no Claude needed)
Everything is GitHub Actions in this repo. Secrets (API keys, YouTube token) are in GitHub Secrets.
- **generate.yml** – writes new stories every 6 h, keeps about a week queued in `stories.csv`.
- **produce.yml** – hourly + a backup morning schedule; makes the next due story into a video (voice, pictures, thumbnail, Short) and uploads it scheduled for its `publish_at` (4 PM IST).
- **reminder.yml** – daily 7 PM checklist; **weekly-audit.yml**, **analytics.yml** – reports.
- Free limit: ~75 pictures/day ≈ one full story video per day. Picture allowance resets 5:30 AM IST.

## What Claude was doing by hand (needs a new Claude session)
1. **Daily Studio jobs** after each upload: on the new long video – End screen → "Import from latest video" → Save; pin the channel comment. On its Short – set Related video to the long video.
2. **Morning check** (~6 AM IST): is today's video made? If not: Actions → Produce video → Run workflow.
3. Watch Actions for red ❌ runs (GitHub emails the repo owner).

## If no video went up today (do this, ~2 minutes, from a phone)
1. github.com/Subinesh07/Tamil-story-channel → **Actions** → **Produce video** → **Run workflow** → Run. Wait ~2–3 h; it uploads the next ready story.
2. If that run is red ❌: Actions → **Generate stories** → Run workflow (writes new stories, ~10 min), then run **Produce video** again.
3. Still red: open the failed run, copy the last red lines, paste them to Claude with "read docs/HANDOVER.md and fix this".
4. Never delete or edit `stories.csv` by hand.

## Current state
- Stories are written in 2 halves; the second half reads the whole first half (fixes repeated scenes). Changed 16 Dec, **not yet proven** – check the first new story.
- Family stories are no longer blocked by checks (`qc_ok`).
- Banned plot (overused): son/daughter-in-law pushing mother out of the house + hidden passbook/will.
- Missed days: 14 and 15 Dec (no video). 16 Dec: row 61 uploaded for 4 PM.
- Queue: row 63 → 17 Dec, row 64 → 18 Dec. Rows 57–60, 62 parked (needs_fix) – leave them.
- **Row 47** (அப்பாவின் பழைய டயரி full story) on hold: part 2 restarts the story. Owner to decide: drop it or publish part 1 only.

## Growth plan (from docs/CHANNEL_RND_2026-12-14.md)
- Click rate is the weak point (1.6%). Use Studio **Test & Compare** with 2 thumbnails on every new video.
- Share each new story into family WhatsApp groups – audience is 55+ and finds stories there.
- Monetization before Feb 2027 is unlikely (~1 in 20). Next real target: 500 subs + 3,000 hours.

## Rules the owner set
No deleting/privatizing/big edits of existing videos without approval · keys only in GitHub Secrets · free services only · Leda voice only · never store the Google login in GitHub.

History of every bug and fix: `docs/PROBLEMS_AND_FIXES.md`.
