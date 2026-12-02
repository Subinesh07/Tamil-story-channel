# Assets: licences and ownership record

Kept for YouTube monetization review and copyright disputes. Last reviewed: 2 Dec 2026.
**We do not claim "zero copyright risk".** Each line says what we know, the evidence, and what is still open.

| Asset | Source | Licence / terms | Evidence | Open risk |
|---|---|---|---|---|
| Story scripts, titles, descriptions | Written by Gemini (Google) from our prompts, checked by our scripts | Gemini API Additional Terms: "Some of our Services allow you to generate original content. Google won't claim ownership over that content." Google may generate the same or similar content for others. | https://ai.google.dev/gemini-api/terms (archived versions 2024-2025 carry the same sentence) | Not exclusive; AI text may not be copyrightable by us. Copy check (originality_and_ending_check) and QC plot-overlap check reduce copying risk. |
| Narration voice (Leda) | Gemini TTS | Same Gemini API terms (generated content, no Google ownership claim) | as above | Not exclusive. Voice is synthetic: disclosed (AI label + "Narration by AI"). |
| Story pictures + thumbnails | FLUX.1 [schnell] via Cloudflare Workers AI (main), Pollinations (flux) fallback | FLUX.1 [schnell] model released under Apache-2.0 ("can be used for personal, scientific, and commercial purposes") | https://huggingface.co/black-forest-labs/FLUX.1-schnell ; Cloudflare model page https://developers.cloudflare.com/workers-ai/models/flux-1-schnell (terms link) | Cloudflare / Pollinations service terms not yet archived here (TODO: save copies). AI images may not be copyrightable by us; a generated image could resemble existing art by chance. |
| Background music | Synthesised from scratch with numpy by our own scripts (no samples, no loops from libraries) | Our own work | scripts/make_music.py (drama), scripts/make_themes.py (village, mystery, hopeful): deterministic seeds, re-running them recreates the files. SHA-256 below. | Very low. Content ID could still false-match a generic drone; keep the scripts as proof. |
| Sound effects (bell, chime, whoosh) | Synthesised by src/sfx.py | Our own work | src/sfx.py, commit e4728e0 (19 Nov 2026) | Very low. |
| Brand voice lines (full-story intro/break/outro, Short outro) | Gemini TTS (Leda) | Gemini API terms | assets/brand/*.wav, made by src/compile_series.py voices / src/short_outro.py | as voice |
| Fonts | Noto Sans Tamil, Mukta Malar, Catamaran | SIL Open Font License 1.1 (commercial use allowed) | assets/fonts/OFL-*.txt | none known |
| Channel name / logo | Own | Own | — | — |

## File fingerprints (SHA-256)
```
e8ad9cb8775f252c86842de13b7b46ad089787df529d32d6759f37a8fa4cb453  music.mp3
e8ad9cb8775f252c86842de13b7b46ad089787df529d32d6759f37a8fa4cb453  music/drama.mp3
cc71a51a0bdf77520e174af979dbd0f7de691aad1c291d9dc8de99d7f9178819  music/hopeful.mp3
ae84729eb9948d5a89398f2dab3df815ff7d416d511c02206b0c9748984a9019  music/mystery.mp3
124c291323d42fc26b3661a3695185a524f71b73c7a472e64aa8ce7fc9f0f1f6  music/village.mp3
82c94b6455e7170a6e4d14d60eb24806f6da70df5b784a8778295531a8257248  sfx/bell.wav
81871422f6ad0cfffafa3832f5be227c5e2c2b911ee31116bb31776ff036fd8d  sfx/chime.wav
8b164addde9a5afd360e65242e5843f43cf5fceceb2795e1e95ae98b7e78f2c3  sfx/whoosh.wav
087547d4f9f04f7f916eb07d035e65de83b9ca24e0b811a34c6de01b48915129  brand/full_break.wav
41a9c3b35abbc0e1de88fc6062c61306663acc5ce4ecca9b319ea12e2989e35e  brand/full_intro.wav
c8338ee116a06d16684a6ac9db095de7d3419057c31fef81c72a9c77ab1eb829  brand/full_outro.wav
0c0304c570af97990420dd3577b617900a3203b42590d6b4065ad422074f818e  brand/short_outro.wav
```

## Rules
1. No music, sound, picture or font enters the repo without a line in this table.
2. No downloaded stock media, film clips, songs or other channels' material.
3. Generated pictures are kept per story (release "videos" + cache) so we can show what a video used.
