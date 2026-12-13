## STORY LOOP (Dec 11, 2026): every spec follows the 4-beat loop in GROWTH.md rule 0 (stakes, big question, head fake, rehook)
and carries a top-level "loop" object naming each beat. build.py ignores the object; it is for writing and the second check.

## ATTENTION ARC + STICKY CHECK (Dec 12, 2026): GROWTH.md rules 0b and 0c. Specs carry an "arc" object; the SECOND CHECK (C5b)
must confirm the 70 by 5 s, the 90 by 10 s, no gap over 8 s between peaks, and a sticky score of 7/9 or more, or send the spec back.

## REMOTION LAYER (Dec 10, 2026, Ardalan: "use it from now on")
build.py now renders the scenes with engine.html WITHOUT subtitles, then Remotion (engine/remotion) adds:
word-by-word captions (2 to 4 words, gold active word, numbers always gold), a speaker chip (JAY, MAYA...),
a warm light leak and a zoom punch on every scene cut. Hook, skip and moral scenes keep the engine's own big text.
Same command as before; --classic gives the old burned-in subtitles. If Remotion fails, build.py falls back to classic
by itself and prints "REMOTION FAILED". First run does `npm ci` in engine/remotion (a minute or two).
Remotion is free for individuals and companies of up to 3 people (remotion.dev/license); keep it that way.
STEP BADGE (Dec 10, 2026, Ardalan approved): when a Reel teaches numbered steps, a "STEP 2 OF 3" badge with dots shows top right
while those steps play. Write step lines with "show" starting "1. ", "2. ", "3. " (or add "step": n to the line or scene).
Every Reel that teaches 2 to 5 steps should mark them this way. No marked steps = no badge.
Captions sit at the top third (paddingTop 300 in src/Reel.tsx) so they never cover the characters or Instagram's buttons.

# Talking cartoon story Reels (Ardalan, Dec 2, 2026)

CINEMATIC LOOK (Ardalan approved Dec 9, 2026, "this looks a lot better, apply this to the build"): engine.html now renders every Reel in a 2.5D cinematic style: camera punch-in at each cut and slow push through the scene, parallax background with soft depth of field, lit city windows and a receding stage floor, warm key light, light rays, bokeh, vignette, film grain and drop shadows. It is the default; nothing to switch on. Money imagery was removed from the engine (WFG): bill() is now a paycheck envelope and coin() a plain gold token, no $ signs. Output is encoded at CRF 23 to stay well under 50 MB (about 20 to 27 MB). Do not go back to the flat look.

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
