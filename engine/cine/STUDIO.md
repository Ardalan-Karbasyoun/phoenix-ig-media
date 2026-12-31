# Story studio: keeps finished 3-part stories on the shelf

Why (Ardalan, Dec 24, 2026: "you should have it set up in a way that it doesn't fail, and make sure those always get posted to Instagram"):
the nightly Reels task runs on a machine whose network settings refuse the drawing models, so its Dec 24 build fell back to cartoon Reels.
Now the work is split. The STUDIO (its own scheduled task, on a machine that can draw) makes stories ahead of time. The NIGHTLY task only
takes the oldest one with `shelf.py take`, which needs no models. One failed build costs nothing while the shelf has stories.
Target: 5 DRAMA stories on the shelf. From Jan 4, 2027 one PART is used a day (GROWTH.md rule 28), so a story lasts 3 days and 5 stories last 15.

## Each studio run
1. `git pull --rebase`, then `python3 engine/cine/shelf.py status`. It says how many stories follow rule 26 (DRAMA FIRST, Ardalan Dec 26, 2026: the older ones are "kind of boring").
   OLD ENDINGS FIRST: a story marked "old endings" SAYS the next part is up right now, which is untrue with one part a day. While a DRAMA story has old endings, this run changes ONE such story instead of making a new one,
   but not one that posts before Jan 4, 2027 (wrong_chris, two_rings and stop_the_wedding stay as they are). First begging_online, then say_no_to_everything. Copy its folder to /tmp/story. In p1.json and p2.json change only the
   last spoken line and its words on screen ("Part two comes tomorrow. Follow so you don't miss it.", "Part three comes tomorrow. Follow so you don't miss it.", keep a guess question that was there), and in both captions
   "Part 2 is on our page now." to "Part 2 goes up tomorrow at 12:30." (same for part 3). Put "ending": "tomorrow" in "series" of all 3 files. The pictures are not kept, so draw parts 1 and 2 again with the same prompts and
   seeds (step 5), build both again with their TikTok versions (step 6), keep the covers and all of part 3, look at them, then copy the files back into the same shelf folder. shelf.py status must say OK without "old endings".
   Then go to step 8. The 4 older stories get this only in a run where 5 or more DRAMA stories are ready and none has old endings.
   5 or more DRAMA stories and no old endings left to change: skip to step 8. Otherwise make ONE story. The older stories stay only as a backup, they are used after every DRAMA story.
2. READ engine/cine/NEXT_STORIES.md (take the top story that fits, delete it from the list when it's on the shelf), engine/cine/README.md, GROWTH.md (rules 0 to 0d, 2, 9, 11, 12, 19 to 21, 23, 27 and 28 for the endings, 29 for the leads, and 26, which wins), HOOKS.md, the top of RESEARCH.md (NEXT HOOKS, LESSONS, the last 7 days),
   and the specs of the last 10 stories (engine/story/specs/*_story_p1_*, engine/cine/ready/*/p1.json). Jay and Maya lead every story
   (rule 29), so the variety comes from the rest: a new topic, a new hook, a new kind of secret and a new place, none of them used in the last 10 stories. If Google Calendar is available, rule 22 (training lessons) applies too.
3. LIST EMPTY? Write 5 storylines of two sentences each, throw out every one a stranger would call a chore, and keep the one with the best secret and flips.
   WRITE p1.json, p2.json, p3.json in /tmp/story (id "story_p1_slug" and so on). The story must work on ANY day: no dates, months, holidays or "this year". Each part must
   also make sense alone. Amounts add up across the parts. Real-life, fixable trouble with a secret and two flips (rule 26); true, useful steps in every caption, spoken only in part 3.
   Parts 1 and 2 stop on a question; the next part answers it in its first 6 seconds. Parts 2 and 3 come a day later, so each one says in its first 8 seconds, in the characters' own words, what happened before.
   All 3 files have "ending": "tomorrow" in "series" (rule 28). Part 1 uses OPENING WORDS from HOOKS.md: a character says it, and a plain dollar amount is heard or on screen in the first 6 seconds.
4. REVIEW before drawing: one Agent call, model "opus", with the 3 specs and captions and README.md, GROWTH.md and the COMPLIANCE lines below. The reviewer also answers: is it boring, where would you guess the ending, does each cliff make you open the next part? A "boring" or a guessed ending means rewrite. Fix, resend only what failed,
   at most 3 rounds; then the reviewer writes the final wording. No Agent tool: review as a strict outsider and log "review: self".
5. DRAW: `nohup python3 engine/cine/draw.py /tmp/story/p1.json /tmp/story/p2.json /tmp/story/p3.json > /tmp/draw.log 2>&1 &`, check the log every few minutes (keep the turn going, never end the
   run while it draws). LOOK at /tmp/cine_art/sheet.jpg and redraw bad pictures.
   Pictures look like real photos since Dec 26, 2026 (README.md "The look"), with one person per picture. A slow machine needs about 5 minutes a picture, so up to 90 minutes: keep waiting.
6. BUILD each part with cine.py: --preview (LOOK at it), then /tmp/story/pN.mp4, pN_cover.jpg (--cover), pN_tiktok.mp4 (--tiktok; save what it prints between CAPTION_TIKTOK: and END CAPTION as pN_tiktok.txt).
   LOOK at frames taken from the finished mp4s and at one cover. The last 2 seconds must show the emoji row (rule 27) and it must not cover eyes or words. For 3 shots with faces compare the first and the last frame: the face must keep its shape, never get thinner or lose an ear or cheek. Then the finished-Reel viewer review (rule 21). Fix real flaws, never the shelf check itself.
7. `python3 engine/cine/shelf.py add /tmp/story SLUG` must say ADDED. Commit and push (pull --rebase first; if the push is refused, pull --rebase and push again). Add one RESEARCH.md line:
   "STUDIO [date time ET]: added SLUG, shelf N, review rounds R, what was redrawn". Fewer than 3 on the shelf after this and time left: make a second one.
8. INSTAGRAM BACKUP (afternoon run only, 3 PM to 9 PM ET). First run `python3 engine/cine/ig_direct.py check TODAY` (YYYY-MM-DD). It lists the day's one part (all 3 for a story with old endings). If it lists any, today's story is a photo story: a MISSING part
   means run `python3 engine/cine/ig_direct.py post TODAY` (never posts twice, sets Instagram's AI label; again while it says RUN AGAIN), write the result in the RESEARCH.md line and skip the rest of this step.
   If it says "no realistic story", do the rest of this step: `curl -s "https://graph.facebook.com/v21.0/17841475816596730/media?fields=id,caption,timestamp,permalink&limit=15"` (the machine adds the sign-in;
   never print, ask for or store a token, never put one in a URL). Today's story parts are the "reel" rows for today in engine/post_log.csv with "_story_p" in the id. Compare each spec's caption with
   today's posts. All there: say so in the RESEARCH.md line. One missing: `git pull`, check post_log.csv and (when connected) GoHighLevel get-posts for the same Reel again,
   so nothing is ever posted twice; if it isn't published, publishing or scheduled there, publish it once: POST /17841475816596730/media with media_type=REELS, video_url, cover_url, caption, share_to_feed=true
   (every field with --form-string), poll ?fields=status_code every 20 s until FINISHED, then POST /media_publish with creation_id. Log it in post_log.csv as "backup posted [time] [media id]". Never a post
   that isn't in today's log, and never more than one try per part.
9. PROBLEM or shelf under 2 at the end: one line in today's all-day event "Ardalan alerts (do not delete)" in Google Calendar (create it if missing, only add lines), starting "URGENT" if the shelf is 0 or a
   part is missing from Instagram: "[time ET] Story studio: [what happened, how many stories are left]". No phone pushes, no other messages.

## COMPLIANCE (state rules, Ardalan Dec 22, 2026)
True and not misleading, in fact or by impression; no promised results; stories are clearly stories; facts need a source in RESEARCH.md, otherwise leave the number out. No products, providers, rates, returns,
"tax-free", income claims, recruiting, client testimonials, politics or religion. Never the team leader. Never "planner", "advisor" or "consultant" for Ardalan. No death or illness shock, no urgency.
No dashes (—, –, " - "). Parts 1 and 2 carry no offer; part 3 ends with one calm CTA. Every caption ends with the two closing lines and "#ArdalanKarbasyoun" alone on the last line.
Mark is not approved for the stories yet: never use him until Ardalan says yes.
