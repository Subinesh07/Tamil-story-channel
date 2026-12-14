# Weekly monetization-risk report – 14 Dec 2026

## What changed

- Full stories: 10 smaller parts (model wrote ~1,900 of 3,000 asked words), minimum 3,200 words (~27 min)
- Row 40: new clear title (renamed in Studio)
- R&D plan: ~30-min complete stories, clear one-sentence titles (no tag, no … cuts), clean thumbnails (no brand box), one Short per story
- Channel R&D report 14 Dec
- Complete stories: no "பகுதி 1" badge, no "next part tomorrow" comment, no "previous part" link
- Generate: don't try to rewrite merged full stories (crashed every run since 13 Dec)
- Fix repeat-story bug: one never-closed standalone record; premise-avoid list for standalone stories; park duplicate rows 51-56
- Row 47: rebuild full story from parts 1+2 (part 3 restarts story); merge_parts --cut/--into
- Long full stories: skip the 1-second English pass (row 47 hit the 6-h limit); rows left 'processing' by a killed run go back in line; row 47 rescheduled to 14 Dec 11 AM
- relinkcomments mode
- relinkin mode: point given videos' descriptions to a new link
- Preview set for the family-friendly picture rules
- Family-friendly pictures: men and women stand apart (never a man close behind a woman), homely faces without make-up, everyday TV-serial emotions; thumbnails show two people side by side with a gap; picture checker rejects close/suggestive poses and sultry looks (check v8 re-checks saved pictures)
- Bright, decent pictures and thumbnails: family-friendly daylight style, automatic brightness lift (value channel only, natural skin), no dark backgrounds or heavy black shading on thumbnails
- Problems log: playlist order and out-of-order scenes (root cause + prevention)
- pladd mode: add a video to given playlists
- Root cause of out-of-order scenes: length filler was inserted mid-story; now scenes are enriched/tightened in place, the editor checks scene order on the whole script, and merged full stories get a scene-order gate before voicing
- fix-order: no queue lock
- Tool to fix scene order inside an uploaded video (swap two pieces)
- Keep series playlists in Part 1,2,3 order (Play all was starting at Part 2)

## What remains risky

- 26 public uploads not yet in the AI disclosure record (status/disclosure.md): UcFqaepF27s, ZI_fwBNC_yQ, G4n12gLAxgc, q5RtBx8CLvE, mDfbk5Mibg8, hzrbXCeGVmo, q-6YIu_OyJM, wiezQBXp_rU, epbXPHGouCY, zDewI-tNAHw - check 'AI use' in Studio
- relationship: 'father-daughter' in 3 of the last 6 family series
- setting: 'small town' in 3 of the last 6 family series
- tone: 'emotional drama' in 3 of the last 6 family series

## Needs your decision

- Row 47 held by quality control: merged:39,45 qc_ok script_ok QC: scenes out of order: "அந்த மர்ம மனிதர் இப்போ ஒரு பெரிய உண்மையை உடைக்கப் போறாரு!" / "இயல் காலையில எழுந்து பார்த்தப்போ அவளோட சோஷியல் மீடியா பேஜே திணறிப் போயிருந்தது"
- Row 57 held by quality control: QC: scenes out of order or repeated: 3. ஒரு பழைய எல்ஐசி பாலிசி… / 218. தன்னுடைய பழைய பையில் இருந்து அசல் பாலிசியை வெளியே எடுத்தார்கள். | plot repeats 'Amma's House' | storytelling score 4/10: The scri
- Old video: அப்பா மறைச்சு வச்ச அந்த உயில்… இனியா கண்டுபிடிச்சது என் (lq1zJYm8sVc) - review: improve or replace (owner decides)
- Old video: பாட்டி கொடுத்த பனை ஓலை ரகசியம்… மர நடுவுல மறைஞ்சிருந்த… (cQ3rhliRRpU) - review: improve or replace (owner decides)
- Old video: 62 வயசுல நடுத்தெருவில் நின்ற ரேவதி... ரூம் நம்பர் 13-ல் (epbXPHGouCY) - review: improve or replace (owner decides)
- Old video: ₹12 கோடி பத்திரம் வைத்திருந்த வாட்ச்மேன் அப்பா! அதிர்ச் (gnpaUwUiRUA) - review: improve or replace (owner decides)
- Old video: டூம்ஸ்டே 😱 7 நாள்ல உலகமே இருட்டாகும்! மீரா கண்டுபிடிச்ச (I-sDuTRqbpw) - off-theme and little watch time: consider private (owner decides)
- Old video: அம்மா வீட்டை பறித்த மருமகள்.. கடைசியில் நடந்த… - review: improve or replace (owner decides)
- Old video: 20 வயதில் ராஜாவான அலெக்சாண்டர்: 48,000… - off-theme and little watch time: consider private (owner decides)
- Old video: வீட்டை விற்க துடித்த மருமகள்… கோர்ட் உத்தரவால் வந்த திர (SrpwF8m5eqo) - review: improve or replace (owner decides)
- Old video: அம்மாவை வீட்டை விட்டு வெளியேற்றிய மகன்: 4வது… - review: improve or replace (owner decides)
- Old video: டூம்ஸ்டே 😱 மலையிலிருந்து தப்பித்த மீரா! 6 நாளில் அழியும (zhaPl2ODEPA) - off-theme and little watch time: consider private (owner decides)
- Old video: போன பகுதியில என்ன ஆச்சு? இனியாவை மிரட்டிய… - review: improve or replace (owner decides)
- Old video: மருத்துவக் கல்லூரியில் சேர்ந்த மகளின் வெற்றியைக் கண்டுக (2tAG77SNQqc) - review: improve or replace (owner decides)
- Old video: அவசரத்தில் உடைந்த களிமண் பறவை… காணாமல் போன பித்தளை அச்ச (GVK5nfdhBBU) - review: improve or replace (owner decides)
- 2 scripts/videos wait for your approval (status/review/README.md)

Full details: status/catalogue_audit.md, status/diversity.md, status/production_log.csv, ASSETS_LICENCES.md, status/disclosure.md