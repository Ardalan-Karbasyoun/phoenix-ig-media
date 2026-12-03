# Talking cartoon story Reels (Ardalan, Dec 2, 2026)

ALSO READ engine/story/GROWTH.md (growth rules from the biggest finance accounts) and engine/story/RESEARCH.md before writing specs.

Ardalan's call: Reels are short cartoon STORIES with characters who actually talk (voice + lip sync + subtitles), not floating words. Customer side only. Same compliance and NO DASHES rules as PLAYBOOK.md.

## Build one Reel
```
pip install --break-system-packages kokoro-onnx soundfile   # once per session (free, Apache 2.0 voices)
python3 engine/story/build.py engine/story/specs/SPEC.json media/DATE/ID.mp4 --logo engine/logo_emblem.png
python3 engine/story/build.py SPEC.json /tmp/ID.mp4 --logo engine/logo_emblem.png --preview auto   # PNG frame per scene, LOOK at them first
```
First run downloads the voice model (~350 MB) from GitHub into ~/.kokoro. Needs google-chrome, playwright (python), ffmpeg, Poppins fonts at /usr/share/fonts/truetype/google-fonts/. Output: 1080x1920 H.264 + AAC, 30 to 45 s, about 3 MB.

## Spec format (see specs/*.json for 3 full examples)
```
{ "id", "category": protection|saving|debt|growth|general (sets the color theme), "topic", "hook_style", "caption",
  "scenes": [ { "type": ..., "who": "JAY" or ["JAY","MAYA"], "bg": "bad"|"good"|"night"|"end" (optional),
                "lines": [ {"spk": "N"|"JAY"|..., "say": "spoken words", "show": "on-screen subtitle (optional, use digits like $1,800)"} ],
                ...type params } ] }
```
Speakers: N = narrator. Cast (each has its own look and voice): JAY (young guy, blue, makes the mistakes), MAYA (smart saver, orange), LILY (purple, long hair), MARCUS (green, beard), ROSE (older lady, glasses, good for final expense / seniors), SAM (teal, glasses, good for numbers / growth).
Write numbers out in "say" ("eighteen hundred dollars") and as digits in "show" ("$1,800"). Say "D M us PLAN" so the voice spells DM.

Scene types and their params:
- hook: FIRST scene always. Big text on screen from frame 0. text, hl [words to box in gold], tag, tag_color, mood (shock|think|happy|sad). No subtitles.
- intro: character walks in and waves. label, label_color, item.
- talk: one or two characters speak (lip sync). mood, item, label.
- paycheck: money rains, character jumps. label ("PAYCHECK  $3,000").
- drain: money flies to expense tags, bank meter drops. amount, items [{label, amount}], meter.
- items: things pop around the character. items [phone|bag|gift|food|coffee|tv|card|car|house|bill|piggy|calendar|shield|chart], meter, meter_value, meter_text.
- shock: surprise bill or broken car. what ("car" or an item), label, debt (number; card swipe + debt meter on the LAST line).
- save: coins into a jar, meter counts up. jar, label, meter, amount.
- jars: 2 or 3 jars fill (budget split). jars [{label, amount, color, fill}], label.
- relief: same emergency handled calmly, check mark. what, left (jar level after), label.
- versus: two characters with result cards. left/right {title, value, color, mood}.
- knockout: debts crossed out in an order. debts [{label, amount, color}], order [indexes], label.
- number: big number counts up. from, to, prefix, suffix, caption, item.
- skip: "Then January comes..." card. text.
- moral: LAST scene always. moral [{text, hl}], cta_top, cta (one call to action), who. No subtitles.

## Story rules that keep people watching
1. Hook in the first second: a relatable line in the viewer's own words ("Payday Friday. Broke by Wednesday?").
2. Situation, problem, turning point, lesson. One character makes the common mistake, another shows the simple fix.
3. 6 to 7 scenes, 30 to 45 seconds. Every scene changes something on screen.
4. One lesson, one CTA, rotate CTAs (Save this, Send this to someone, Comment a word, DM us PLAN, Follow for part 2).
5. Recurring cast so followers recognize them. Jay and Maya appear most days; guests rotate.
6. General, well-established facts only. No products, rates, returns, guarantees or "tax-free". No recruiting.
