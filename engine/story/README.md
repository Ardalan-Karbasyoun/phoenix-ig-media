## DEC 14, 2026 UPDATE (Ardalan): 2 Reels a day, 20 to 30 seconds, famous money figures, real covers
- LENGTH: every Reel is 20 to 30 seconds (hard max 30). 4 to 5 scenes, one short line per scene. build.py prints the
  seconds; over 30 means cut lines and rebuild before scheduling.
- FAMOUS MONEY FIGURES: build the story around a real HISTORICAL figure (died 50+ years ago) and one money habit they are
  documented for, with Jay/Maya etc. as the modern person who tries it. Cast: ROCKEFELLER (Ledger A, wrote down every
  cent from age 16), FRANKLIN (thrift and small savings, Poor Richard), CARNEGIE (started as a bobbin boy, reading and
  saving), FORD (paid workers enough to buy what they built), WALKER (Madam C.J. Walker, built a business from 1.50 dollars
  a day work), HETTY (Hetty Green, famously frugal). Only facts from a reputable source (biography, museum, archive,
  encyclopedia), written in RESEARCH.md with the source. Never a living person, never a photo, never a quote they did
  not say, never imply they endorse anything. Habits, not riches: no mansions, piles of money or net worth numbers.
  Put the name in the hook "tag" (e.g. "JOHN D. ROCKEFELLER", tag_color gold).
- COVER: every spec has "cover": {"text": "3 to 6 words, the hook", "gold": "the number or twist words", "name": "figure name or empty", "who": "CAST KEY", "mood": "happy"}.
  Build it:  python3 engine/story/build.py SPEC.json x.mp4 --logo engine/logo_emblem.png --cover /tmp/ID_clean.png --cover-only
             python3 engine/thumbnail.py /tmp/ID_clean.png media/DATE/ID_cover.jpg --text "..." --gold "..." --name "..."
  LOOK at the JPG. Schedule it as media[0].thumbnail on both the Instagram and Facebook Reel posts.

## ONE PASS (Dec 16, 2026, Ardalan approved): build.py now draws the captions, speaker chip, STEP badge, cut zoom and cut
light flash inside engine.html, in the same frame as the scenes, so each Reel renders ONCE (the Remotion pass is no longer used).
Frames are drawn by 2 Chrome pages at once (REEL_JOBS, default = CPU count, max 4). Same commands as before.
Measured on a 26 s Reel: 6.5 min before, about 2 min now. --preview is fast too (it draws only the asked frames).
--remotion gives the old two-pass build if ever needed; if the one-pass build fails, build.py falls back to the classic look.
The REMOTION LAYER section below describes the look the one-pass layer copies (engine.html, function onepass).

## FAST HOOK BEATS (Dec 16, 2026, Ardalan approved): every new Reel opens this way (why and rules: GROWTH.md "FAST HOOK")
The hook scene takes "beats", exactly one per spoken line, 3 of them (topic, lean, flip):
  {"type": "hook", "who": "MAYA", "tag": "SAME PAYCHECK",
   "beats": [{"text": "up to 11 words on screen", "hl": ["word to box"], "who": "JAY" or ["JAY","MAYA"], "mood": "shock", "item": "envelope", "bg": "bad"}, ...],
   "lines": [{"spk": "N", "say": "..."}, ...]}
- Every beat needs an "item" (it is drawn big beside the character). New items: envelope (a PAYDAY envelope), question (a gold "?").
- "bg" per beat (bad, good, night, end) changes the background color at the cut. Two people = the item sits between them.
- The engine adds the cuts, zooms and small jumps by itself, about one change a second. Keep each spoken line under about 3 seconds.
- A "jars" scene can hold the secret: {"label": "?", "keep": true} stays empty with "?" and the moral scene names it.
- build.py prints "HOOK CHECK: OK" or "HOOK CHECK: FIX: ...". Fix and rebuild until it says OK.
- Full example: engine/story/examples/fast_hook_third_jar.json (example only, do not post it as is).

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
First run downloads the voice model (~350 MB) from GitHub into ~/.kokoro. Needs google-chrome, playwright (python), ffmpeg, Poppins fonts at /usr/share/fonts/truetype/google-fonts/. Output: 1080x1920 H.264 + AAC, 20 to 30 s (Dec 14, 2026), about 2 MB.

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
- hook: FIRST scene always, with "beats" (see FAST HOOK BEATS). Old single-text form: big text on screen from frame 0. text, hl [words to box in gold], tag, tag_color, mood (shock|think|happy|sad). No subtitles.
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
3. 4 to 5 scenes, 20 to 30 seconds (Dec 14, 2026). Every scene changes something on screen.
4. One lesson, one CTA, rotate CTAs (Save this, Send this to someone, Comment a word, DM us PLAN, Follow for part 2).
5. Recurring cast so followers recognize them. Jay and Maya appear most days; guests rotate.
6. General, well-established facts only. No products, rates, returns, guarantees or "tax-free". No recruiting.
