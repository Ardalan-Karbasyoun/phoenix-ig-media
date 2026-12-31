# Cinematic story Reels (Ardalan approved Dec 22, 2026: "I like the video, the new sound too. You can go ahead and post those.")

One story told in 3 Reels, one part a day from Jan 4, 2027 (GROWTH.md rule 28), led by Jay and Maya (rule 29). Parts 1 and 2 stop on a cliffhanger that the next day's part answers. Pictures that look like real photos, drawn for
free on this machine, camera moves in depth, rain and light, character voices, light suspense music. Full example, all 3 parts:
examples/run_it_again_part1.json to part3.json (posted Dec 24, never post it again).

Who does what since Dec 24, 2026: STUDIO.md (the studio makes stories ahead, the nightly task takes one with shelf.py).

## The look: realistic photos since Dec 26, 2026
- CAMERA MOVE (Ardalan, Dec 26, 2026: "when the camera angle shifts, their faces kind of gets eaten up. They get skinnier"): pictures with people zoom and drift as one solid piece. Only a picture whose
  prompt says "no people" gets the depth move, so write "no people" in every prompt without a person, and never in one with a face or a hand.
Ardalan saw realistic samples and said "that looks great", use those for the Reels. Never go back to anime or cartoon pictures in new stories, never write
"anime", "cartoon" or "illustration" in a prompt, and never mix in the old anime pictures from art/. Stories already on the shelf keep their pictures.
- The model reads about 77 word pieces and the photo wording and the cast description take half: keep your own part of a prompt under about 25 words, main thing first.
- LOOK for photo mistakes: rain or steam inside a room (write "rain outside the window"), a lamp or bulb that is lit when the story says the power is out,
  extra fingers or hands, plastic skin, a person who doesn't match the CAST in draw.py. Redraw those.
- ONE person per normal prompt: two people in one prompt mix up their clothes, hair and glasses, and a close-up can come out with the same man twice (start it with
  "solo portrait of one" and give "neg": "two people, second face").
- TWO people in one picture: at most 2 such pictures a story, only with the "left"/"right"/"scene" fields explained at the top of draw.py. Tested Dec 26, 2026 with Marcus + Lily, Maya + Rose
  and Jay + Maya. They stand side by side facing the camera, so use it for calm or together moments. Example:
  {"left": "{MARCUS}, big smile", "right": "{LILY}, big smile", "scene": "sitting together at a kitchen table, sunny morning window", "neg_left": "woman", "neg_right": "man, beard",
   "back": "#8d7d66", "window": "#f3e6c4", "table": "#7a5230", "seed": 618}
- These are made-up people: never copy a real person's face, and never say or hint in a caption that the pictures are real customers.
- AI LABEL: pictures that could pass for real photos must be disclosed. TikTok accepts a line in the description, Instagram stops recommending realistic AI posts
  without its own label (since Dec 2, 2026). So "caption" and "caption_fb" both have the line "Made-up story with AI pictures and voices." right above
  the closing lines; cine.py checks it. Instagram's own label can't be set through GoHighLevel,
  so ig_direct.py posts the Instagram parts of these stories itself (Ardalan's choice, Dec 26, 2026; GROWTH.md rule 25). shelf.py knows a photo story by that caption line.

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
  "series": {"part": 1, "ending": "tomorrow", "cliff": "the question left open", "next": "how part 2 answers it"},
  "cover": {"text": "3 to 6 words, ALL CAPS", "gold": "the number or twist", "art": "a picture with one big face"},   same in all 3 parts
  "caption", "caption_fb",
  "art": {"name": {"prompt": "close-up of {JAY} ...", "seed": 501, "look": {"fx": "rain", "focus": [0.5, 0.3], "face": true}}},
  "lines": [{"spk": "JAY", "say": "No. Run it again!", "gap": 0.1,
             "shots": [["again", 0], ["crowd", 0.5]],          picture, and where in the line it cuts in (0 = start, 0.5 = halfway)
             "text": [["\u201c*RUN IT*|*AGAIN!*\u201d", 0]],             words on screen: | = new line, *gold*
             "quiet": 0.5}] }                                  optional, only before a reveal: the music dips right before that point
```
- Voices: N (narrator), CASHIER, AGENT (woman on the phone), CALLER (man on the phone), ANDRE (Rose's nephew, twenties, yellow jacket), BEN (Sam's worker, curly red hair, mustard t-shirt), and the cast in ../story/build.py (JAY, MAYA, ROSE, MARCUS, LILY, SAM...).
- Prompts: use {JAY}, {MAYA}, {LILY}, {MARCUS}, {ROSE}, {SAM} so people look the same every time. One clear subject, close-up or low angle, a
  strong light, a place. Phones and screens: "blank glowing screen". Never ask for words, money, weapons or real people.
- "look": fx is any mix of dust, embers, rain, bolt, redpulse, leak (warm light), shake. "face": true for close-ups, "focus" = where the face is.
  Words sit low on the picture; "words": "top" moves them up when the important part is low.
- Shared pictures are in art_real/ (art_real/library.json says what each shows; it starts empty, art/ is the old anime set): name them in "shots", no prompt needed.
  Every other picture needs its own prompt, also "agent", "glow" or "rent" from older stories. At most 18 new ones per story.
- 18 to 30 s a part. New picture at least every 1.7 s for the first 6 s, then every 3 s. First line: a character, 9 words or fewer.
- Say numbers as words, show them as digits. Every amount must add up across the 3 parts.
