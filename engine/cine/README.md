# Cinematic story Reels (Ardalan approved Dec 22, 2026: "I like the video, the new sound too. You can go ahead and post those.")

One story a day, told in 3 Reels. Parts 1 and 2 stop on a cliffhanger that the next part answers. Detailed anime pictures drawn for
free on this machine, camera moves in depth, rain and light, character voices, light suspense music. Full example, all 3 parts:
examples/run_it_again_part1.json to part3.json (posted Dec 24, never post it again).

Who does what since Dec 24, 2026: STUDIO.md (the studio makes stories ahead, the nightly task takes one with shelf.py).

## What Ardalan wants (his words)
- "Over exaggerate a little bit", scenarios "more dire" and "more intense", "more visually stimulating".
- Opening: characters talking in a tense moment. He picked "It says declined." "Run it again!" "I did. Twice." over two narrator hooks.
- Music: the old upbeat beds were "very mellow", a horror style score was "too loud and too much, we're not doing a scary movie".
  music.py sits between the two. Never add heartbeats, screeching strings or booms, and never turn it up.

## Build a story (about 45 minutes, most of it drawing)
```
pip install --break-system-packages kokoro-onnx soundfile opencv-python-headless scipy
nohup python3 engine/cine/draw.py P1.json P2.json P3.json > /tmp/draw.log 2>&1 &     # run in the background, check the log
```
draw.py installs torch and diffusers and downloads the free models the first time (7 GB). A picture takes 1 to 3 minutes, depending on the machine, all are
saved at the end. If it stops, run the same command again, finished pictures are kept. Don't render while it draws.
Then LOOK at /tmp/cine_art/sheet.jpg. Redraw a picture (new "seed", clearer prompt, --redraw name) when: the wrong person or clothes, a
weapon, readable fake words in the middle, broken hands or face, two of the same person, or it doesn't show what the line says.
```
python3 engine/cine/cine.py P1.json /tmp/p1.jpg --preview        # LOOK: words over a face? picture and words agree? CINE CHECK must say OK
python3 engine/cine/cine.py P1.json media/DATE/ID.mp4            # about 40 seconds each
python3 engine/cine/cine.py P1.json media/DATE/ID_cover.jpg --cover
python3 engine/cine/cine.py P1.json media/DATE/ID_tiktok.mp4 --tiktok   # also prints the TikTok caption
```

## Spec
```
{ "id": "d25_story_p1_slug", "topic", "category", "hook_style", "hook_id" (HOOKS.md),
  "series": {"part": 1, "cliff": "the question left open", "next": "how part 2 answers it"},
  "cover": {"text": "3 to 6 words, ALL CAPS", "gold": "the number or twist", "art": "a picture with one big face"},   same in all 3 parts
  "caption", "caption_fb",
  "art": {"name": {"prompt": "close-up of {JAY} ...", "seed": 501, "look": {"fx": "rain", "focus": [0.5, 0.3], "face": true}}},
  "lines": [{"spk": "JAY", "say": "No. Run it again!", "gap": 0.1,
             "shots": [["again", 0], ["crowd", 0.5]],          picture, and where in the line it cuts in (0 = start, 0.5 = halfway)
             "text": [["\u201c*RUN IT*|*AGAIN!*\u201d", 0]],             words on screen: | = new line, *gold*
             "quiet": 0.5}] }                                  optional, only before a reveal: the music dips right before that point
```
- Voices: N (narrator), CASHIER, AGENT (woman on the phone), CALLER (man on the phone), ANDRE (Rose's nephew, twenties, yellow jacket), and the cast in ../story/build.py (JAY, MAYA, ROSE, MARCUS, LILY, SAM...).
- Prompts: use {JAY}, {MAYA}, {LILY}, {MARCUS}, {ROSE}, {SAM} so people look the same every time. One clear subject, close-up or low angle, a
  strong light, a place. Phones and screens: "blank glowing screen". Never ask for words, money, weapons or real people.
- "look": fx is any mix of dust, embers, rain, bolt, redpulse, leak (warm light), shake. "face": true for close-ups, "focus" = where the face is.
  Words sit low on the picture; "words": "top" moves them up when the important part is low.
- Reuse the shared pictures in art/ (art/library.json says what each shows): name them in "shots", no prompt needed. At most 18 new ones per story.
- 18 to 30 s a part. New picture at least every 1.7 s for the first 6 s, then every 3 s. First line: a character, 9 words or fewer.
- Say numbers as words, show them as digits. Every amount must add up across the 3 parts.
