# Weekly monetization-risk report – 07 Dec 2026

## What changed

- Compile: odd tail cut -> keep the part uncut at the end instead of skipping the series
- Compile: accept last-sentence matches from 0.35; if a part's end is not heard keep it uncut instead of skipping the series
- Row 40 unblocked: merged/QC markers survive picture pauses, merged rows also recognised via merged_into; compile accepts outros from 4 s (family-1 Part 5 has 6.5 s)
- Rewrite 49-52 (all used an old box as the secret)
- Rotate the story's secret object (4 of 5 new stories used an old box)
- Owner 6 Dec: delete unmade standalone scripts 37, 48-51 (rewrite with research rules); series endings 40, 44, 47 kept
- Bright picture style (owner 6 Dec: pictures too dark): well-lit, soft even light, light backgrounds, lamp-lit nights; old dark style text stripped from stored prompts; fix full-style check
- Trending themes: drop filler words
- Competitor themes: drop filler words
- Story research round 2: first-person narration (1 in 3), awareness + old-age-home story types, learning loop (story type/narration -> retention, best types favoured), family-only competitor tracking
- family-12 (அப்பாவின் பழைய டயரி): parts 39,45,46 merged into one full story (row 47) for 12 Dec 4 PM; series done
- Relatable family drama for 55+ viewers: new brief, 10 rotating story types, real-life detail rules, spike map; relax 2 Dec light-only caps
- Writing runs get their own queue so GitHub stops dropping them
- Row 40 back to pending
- Never lose written stories again: row-by-row merge driver for stories.csv in every workflow (two writing runs lost their stories to push conflicts); refused voice key (403) now skips to the next key; VOICE_API_KEY_3 moved last (its project has no billing)
- Full-story builds: faster decode check for long videos (full decode took ~1 h) and 355-min job limit (row 40 hit the 4 h limit at the last step)
- Picture check v7: per-person gender/clothes question; any picture not confirmed free of men in women's clothing is rejected (owner saw men in sarees again)
- Use owner's billed Leda key VOICE_API_KEY_3 first (owner 6 Dec); free keys stay as backup
- Owner 6 Dec: zero cost - full stories ~25 min (2850-3300 words, 58-68 pictures) so one fits the free daily credits
- Row 35 (இதயத்தின் தையல் P1) stays published as made (owner: already-scheduled parts post as they are)
- Owner 6 Dec: full stories only from Monday. Every day is a full-story day; merge_parts.py joins unpublished parts into one full video; இதயத்தின் தையல் parts 1-3 merged into row 40 (8 Dec 4 PM)
- Publish times from our own Studio heatmap (6 Dec): 4 PM Mon-Sat, 11 AM Sun, full-story compilations noon; Shorts stay 7:30 PM
- Stop stock-line blocks at the source: writer prompt no longer suggests the banned hook; fixed stock lines in rows 34/37; after one rewrite, editor-model-only objections no longer stall a day (rule checks still block)
- Row 29 (நிழல் நிஜமானால் P8 finale): replaced the one stock hook line; rest of script reviewed by hand - QC complaints were not in the text; qc_ok

## What remains risky

- 8 public uploads not yet in the AI disclosure record (status/disclosure.md): ysWSnnnTehU, dkhpdEC1UHM, KEhQRK7kOgA, b7d6EYAE8o4, rBgTCbwZG0U, oB6LFIrjXTE, Og4eZu-CVBk, yO5S5hLzEZY - check 'AI use' in Studio

## Needs your decision

- Old video: பாட்டி கொடுத்த பனை ஓலை ரகசியம்… மர நடுவுல மறைஞ்சிருந்த… (cQ3rhliRRpU) - review: improve or replace (owner decides)
- Old video: டூம்ஸ்டே 😱 7 நாள்ல உலகமே இருட்டாகும்! மீரா கண்டுபிடிச்ச (I-sDuTRqbpw) - off-theme and little watch time: consider private (owner decides)
- Old video: 20 வயதில் ராஜாவான அலெக்சாண்டர்: 48,000… - off-theme and little watch time: consider private (owner decides)
- Old video: டூம்ஸ்டே 😱 மலையிலிருந்து தப்பித்த மீரா! 6 நாளில் அழியும (zhaPl2ODEPA) - off-theme and little watch time: consider private (owner decides)
- Old video: போன பகுதியில என்ன ஆச்சு? இனியாவை மிரட்டிய… - review: improve or replace (owner decides)
- 5 scripts/videos wait for your approval (status/review/README.md)

Full details: status/catalogue_audit.md, status/diversity.md, status/production_log.csv, ASSETS_LICENCES.md, status/disclosure.md