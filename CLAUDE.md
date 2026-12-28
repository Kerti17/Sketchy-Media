# Sketchy History Media – production repo

Channel: Sketchy History Media (@sketchyhistorymedia), YouTube channelId `UCU4HLt8L_Yf4pb-sPfdX2Hg`, linked in vidIQ.
Owner speaks Turkish; reply in Turkish, plain chat text (no card/widget UIs where avoidable).
Stickman-only channel. Current series: **Worst Jobs in History**. 3 Shorts/day.

## Setup in a fresh session
```
pip install --break-system-packages -q cairocffi librosa resemblyzer
mkdir -p ~/.fonts && cp pipeline/fonts/*.ttf ~/.fonts/ && fc-cache -f
```

## Production workflow (one Short)
1. Pick topic → owner approves.
2. Script 4 beats per the template below (~20-23 s, 5 lines).
3. `vidiq_voiceover_generate` with `scriptLines` (one per beat), voice **Liam** `TX3LPaxmHKxFdv7VOQHJ`.
   Read `lines[].startSeconds/durationSeconds` → put into spec `lines`.
4. Write `shorts/<slug>/spec.json` (format in pipeline/README.md); preview stills:
   `python3 pipeline/render.py spec.json pv --preview 0.2,3,8,14,19` and look at them.
5. Render bed (visuals + burned captions + music + sfx, NO voice):
   `python3 pipeline/render.py spec.json v/<slug>_bed.mp4`
6. Commit + push bed; use raw URL `https://raw.githubusercontent.com/Kerti17/Sketchy-Media/main/v/<slug>_bed.mp4`
   in `vidiq_compose` (format vertical, one video scene with keepNativeAudio true, duration = bed length,
   voiceover.audioUrl = the voiceover mcpJobId, captions style none).
7. Download result (assets.vidiq.com is allowed) → `v/<slug>_final.mp4`; check stills + audio.
8. Thumbnail: `python3 pipeline/thumb.py spec.json <scene> <t> t/thumb_<slug>.jpg "LINE ONE" "*YELLOW LINE*"`
   Keep this cover style unless the owner approves a change.
9. Deliver: video, thumbnail, high-CTR title, algorithm-friendly description + tags. Upload private, set thumbnail.

## Fixed Short template (no deviation)
- 0-2 s HOOK: viewer gets topic + why interesting in 2 s; surprising contrast; motion, striking visual,
  big readable title. Whatever the title promises must be visible in the very first frame.
- 2-6 s RISK/TENSION: seriousness/consequence in one sentence → "what happened next?"
- 6-15 s FAST CONTEXT: only 1-2 details (date/name/place); change visual/angle every 2-3 s.
- 15-23 s TWIST: end on an unexpected fact, cut right after the last sentence.
- No explanation/mechanism lines after the hook; concrete surprising numbers hold retention.
- No "like/follow/comment" CTA lines in narration. Comment prompt (e.g. "Would you survive 7 years?")
  can be big on-screen text at the twist. Vary endings between videos.
- Checklist: no silent/static moment >1 s; captions centered, readable, no typos; voice clearly over music.
- One story per video, broad-appeal curiosity, clear emotion (shock/awe/anger/smile).

## TOI style rules (Dec 28 2026, both channels, permanent)
- Hook: "you/POV" (당신 / Your job...), concrete number in first line, never repeat title.
- Recurring mascot in EVERY scene + cover. Korean: ref/mascot_ko.jpg (white round head, black topknot,
  royal-blue jeogori, yellow sash). Image URL for referenceImages:
  https://ai-thumbnails.s3.amazonaws.com/editor/ebb65fde-915f-4c6e-9393-322540b942cf/661b5887-9042-46b2-95cb-f3a5c55bbb35.jpeg
- English mascot "Payroll": ref/mascot_en.jpg (white round head, red flat cap, brown waistcoat; outfit
  changes per era). referenceImages URL:
  https://ai-thumbnails.s3.amazonaws.com/editor/ebb65fde-915f-4c6e-9393-322540b942cf/929faed1-ea79-46d6-9224-6b00e67b09c9.jpeg
- English channel now uses the storybook style (Korean-style pipeline: render.py SEG/OV), not stickman.
- Thumbnail: mascot big in action + ONE huge number/contrast + reacting/chasing side character,
  max ~4 words, ultra saturated. Escalating beats, callback twist ending. No romance topics.
- Titles: "~하면 생긴 일" pattern works on Korean channel.

## LOOP HOOK (Dec 28 2026, both channels, permanent – owner's rule)
- End and beginning are connected so the Short loops seamlessly:
  A) last line = a question, first line = its answer  (end "...who opened the gate?" → start "The king did.")
  or B) first line = a question, last line = its answer.
- The last sentence must flow grammatically straight into the first sentence on replay; viewer is
  caught off guard at the end and rewatches. No outro, no pause at the end (cut right on the question).
- Still: first line never repeats the title; you/POV + concrete number rules stay.
- Publish at the same time every day.
