# Spec format (render.py)

```json
{
 "lines": [{"text": "They paid him to eat poison toads.", "start": 0, "dur": 2.77}],
 "caption_words": 3,
 "music": {"mood": "quirky", "bpm": 120, "seed": 1, "level": 0.16},
 "scenes": [
  {"start": 0, "end": 2.77, "bg": "tent",
   "title": ["PAID TO EAT", "*POISON TOADS*"],
   "fx": ["punch"],
   "actors": [{"x": 330, "y": 1900, "body": "green", "skin": "light", "face": "shock", "arm": "eat"}],
   "props":  [{"type": "toad", "x": 720, "y": 1250, "anim": "pop_float"}]}
 ]
}
```

- Title: `*yellow words*`, `^red words^`; a scene without `title` keeps the previous one.
- Backgrounds: room, tent, brick, outdoor, river, night, palace, plain, sea, mine.
- Actor: x, y (feet; 1900 = default framing), scale (1.2), body color, skin (light/mid/tan/dark/pale),
  face (neutral/happy/smug/shock/scared/sad/angry/sick/dead), arm (down/point/wave/up/hips/hold/shrug/cover/eat/cheer/think),
  hat (tophat/crown/jester/cap/helmet/wig/hood), anim (bob/shake/jump/walk/tremble/fall), sweat, flip, delay.
- Props: toad, potion, coins, coin, skull, bars, swan, rat, leech, cannon, fire, bucket, scroll, card(lines, footer),
  sign(text,color), bignum(text), crowd(n), arrow(angle), x, check, table, plate, steam, image(src png, w).
  Common: x, y, scale, rot, flip, z, delay, glow, anim (pop/float/pop_float/drop/slide/spin/pulse/shake/none).
- Scene fx: punch, zoomin, facezoom (+ "focus": [x,y]), shake (adds boom sfx). Transition: swipe (default), flash, none.
- Scene: caption_y, no_caption.
- Add new props as `p_<name>` functions in render.py when a topic needs them.
