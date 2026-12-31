#!/usr/bin/env python3
"""The shelf: finished, checked 3-part stories waiting to be posted, so one failed build never costs a day. Needs only Python.

python3 engine/cine/shelf.py status                 # how many stories are ready
python3 engine/cine/shelf.py add WORKDIR SLUG       # studio: check p1/p2/p3 .json .mp4 _cover.jpg _tiktok.mp4 _tiktok.txt, put them on the shelf
python3 engine/cine/shelf.py take YYYY-MM-DD        # nightly task: put the day's story part in media/DATE, write its posts to /tmp/posts.json

ONE PART A DAY from Jan 4, 2027 (GROWTH.md rule 28, Ardalan Dec 31, 2026): part 1 today, part 2 tomorrow, part 3 the day after, each at 12:30 PM ET.
Only for stories whose p1, p2 and p3.json have "ending": "tomorrow" in "series", because the older ones SAY the next part is up right now. A story without
it still goes out the old way, all 3 parts on one day, so nothing untrue is ever posted. progress.json in the story's folder remembers which parts are used.
Stories with "drama" in p1.json (GROWTH.md rule 26) are taken before the older ones.
take gives the same story again if that date already has one, so a repeated run never uses up two.
"""
import datetime as dt, glob, json, os, re, shutil, subprocess, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
READY = os.path.join(HERE, "ready")
SPECS = os.path.join(ROOT, "engine", "story", "specs")
RAW = "https://raw.githubusercontent.com/Ardalan-Karbasyoun/phoenix-ig-media/main/"
TAIL = "Ardalan Karbasyoun, Phoenix Financial Partners · Atlanta, GA\nEducational only. Not financial advice."
FILES = [".json", ".mp4", "_cover.jpg", "_tiktok.mp4", "_tiktok.txt"]
SLOT = {3: (12, 10), 2: (12, 20), 1: (12, 30)}
DAILY = (12, 30)            # the one part of the day
START = dt.date(2027, 1, 4)  # first day with one part a day
DATED = r"christmas|new year|holiday|thanksgiving|easter|valentine|january|december|\b20[23]\d\b"


def is_photo(spec):
    """True for stories with realistic pictures (since Dec 26, 2026). Instagram wants its own AI label on them, which only ig_direct.py can set."""
    return "AI pictures" in spec.get("caption", "")


def tomorrow(d):
    """True when all 3 parts were made for one part a day: parts 1 and 2 say the next part comes tomorrow."""
    try:
        return all(json.load(open(os.path.join(d, "p%d.json" % n)))["series"].get("ending") == "tomorrow" for n in (1, 2, 3))
    except (OSError, ValueError, KeyError):
        return False


def used(d):
    """{"1": "2027-01-04"}: which parts of this story already have a day."""
    p = os.path.join(d, "progress.json")
    return json.load(open(p)) if os.path.exists(p) else {}


def one_a_day(text, n):
    """Captions written for 3 parts on one day, made true for one part a day."""
    text = re.sub(r"Part ([23]) is on our page (?:right )?now\.", r"Part \1 goes up tomorrow at 12:30.", text)
    if n > 1 and "Missed part 1?" not in text:
        at = text.find("Made-up story with AI")
        at = at if at >= 0 else text.find(TAIL)
        text = text[:at] + "Missed part 1? It's on our page.\n\n" + text[at:]
    return text


def problems(d):
    bad, specs = [], []
    for n in (1, 2, 3):
        for f in FILES:
            p = os.path.join(d, "p%d%s" % (n, f))
            if not os.path.exists(p) or not os.path.getsize(p):
                bad.append("missing p%d%s" % (n, f))
    if bad:
        return bad
    for n in (1, 2, 3):
        s = json.load(open(os.path.join(d, "p%d.json" % n)))
        specs.append(s)
        tt = open(os.path.join(d, "p%d_tiktok.txt" % n)).read().strip()
        for k, c in (("caption", s.get("caption", "")), ("caption_fb", s.get("caption_fb", "")), ("tiktok caption", tt)):
            if TAIL not in c: bad.append("p%d %s: the two closing lines are missing" % (n, k))
            if c.strip().split("\n")[-1] != "#ArdalanKarbasyoun": bad.append("p%d %s: last line must be #ArdalanKarbasyoun" % (n, k))
            if re.search(r"[—–]| - ", c): bad.append("p%d %s: has a dash" % (n, k))
        if s["series"]["part"] != n: bad.append("p%d: series part is %s" % (n, s["series"]["part"]))
        words = " ".join([s["caption"]] + [l["say"] for l in s["lines"]]).lower()
        m = re.search(DATED, words)
        if m: bad.append("p%d: '%s' ties the story to a date, shelf stories must work any day" % (n, m.group()))
        for f in (".mp4", "_tiktok.mp4"):
            p = os.path.join(d, "p%d%s" % (n, f))
            if os.path.getsize(p) > 48e6: bad.append("p%d%s is over 48 MB" % (n, f))
            if shutil.which("ffprobe"):
                j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", p],
                                              capture_output=True, text=True).stdout or "{}")
                v = [x for x in j.get("streams", []) if x.get("codec_type") == "video"]
                if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920): bad.append("p%d%s is not a 1080x1920 video" % (n, f))
                if not [x for x in j.get("streams", []) if x.get("codec_type") == "audio"]: bad.append("p%d%s has no sound" % (n, f))
                if not 12 < float(j.get("format", {}).get("duration", 0)) < 40: bad.append("p%d%s has a wrong length" % (n, f))
    if len({s["series"].get("ending") for s in specs}) != 1: bad.append('"ending" in "series" must be the same in all 3 parts')
    if specs[0]["series"].get("ending") == "tomorrow":
        for n in (1, 2):
            if "tomorrow" not in specs[n - 1]["lines"][-1]["say"].lower(): bad.append("p%d: the last line must say the next part comes tomorrow (GROWTH.md rule 28)" % n)
    if len({json.dumps(s.get("cover"), sort_keys=True) for s in specs}) != 1: bad.append("the cover text and picture must be the same in all 3 parts")
    return bad


DRAMA = ("secret", "first_line", "flip_1", "flip_2", "cliff_1", "cliff_2", "cost", "last_line")


def drama(d):
    """True when p1.json has every note of GROWTH.md rule 26 (Ardalan, Dec 26, 2026: the older stories are "kind of boring")."""
    try:
        got = json.load(open(os.path.join(d, "p1.json"))).get("drama") or {}
    except (OSError, ValueError):
        return False
    return all(str(got.get(k, "")).strip() for k in DRAMA)


def ready(day=None):
    """Next one first: a story already begun, then the ones whose endings fit that day's way of posting, then DRAMA, then the oldest."""
    daily = (day or dt.date.today()) >= START
    return sorted((d for d in glob.glob(os.path.join(READY, "*")) if os.path.isdir(d)), key=lambda d: (not used(d), tomorrow(d) != daily, not drama(d), d))


def status(day=None):
    good = [d for d in ready(day) if not problems(d)]
    print("SHELF: %d ready, %d of them DRAMA stories (rule 26)" % (len(good), sum(map(drama, good))))
    left = sum(3 - len(used(d)) for d in good if tomorrow(d))
    print("ONE PART A DAY: %d days of parts ready, %d stories still need their endings changed (STUDIO.md, OLD ENDINGS)" % (left, sum(not tomorrow(d) for d in good)))
    for d in ready(day):
        print(" ", os.path.basename(d), ("OK, DRAMA" if drama(d) else "OK, older, backup") if d in good else "BROKEN: " + "; ".join(problems(d)),
              "" if tomorrow(d) else "(old endings, all 3 parts on one day)", "parts used: " + ", ".join(sorted(used(d))) if used(d) else "")
    return good


def add(work, slug):
    slug = re.sub(r"[^a-z0-9]+", "_", slug.lower()).strip("_")
    bad = problems(work)
    if not drama(work): bad.append('p1.json needs "drama" with ' + ", ".join(DRAMA) + " (GROWTH.md rule 26)")
    if bad: raise SystemExit("NOT ADDED, fix first:\n  " + "\n  ".join(bad))
    if glob.glob(os.path.join(READY, "*_" + slug)) or glob.glob(os.path.join(SPECS, "*_story_p1_%s.json" % slug)): raise SystemExit("NOT ADDED: %s was already made" % slug)
    d = os.path.join(READY, dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M") + "_" + slug)
    os.makedirs(d)
    for n in (1, 2, 3):
        for f in FILES: shutil.copy(os.path.join(work, "p%d%s" % (n, f)), d)
    print("ADDED", os.path.relpath(d, ROOT))
    status()


def take(date):
    day = dt.date.fromisoformat(date)
    pre = "d%d_story_p" % day.day
    media = os.path.join(ROOT, "media", date)
    have = sorted(glob.glob(os.path.join(media, pre + "[123]_*_cover.jpg")))
    if have:
        slug = os.path.basename(have[0])[len(pre) + 2:-len("_cover.jpg")]
        nums = [int(os.path.basename(h)[len(pre)]) for h in have]
        print("ALREADY TAKEN for", date + ":", slug, "part", ", ".join(map(str, nums)))
    else:
        good = status(day)
        if not good: raise SystemExit("SHELF EMPTY")
        d, slug = good[0], os.path.basename(good[0]).split("_", 1)[1]
        done, daily = used(d), day >= START and tomorrow(d)
        nums = [min(n for n in (1, 2, 3) if str(n) not in done)] if daily else [1, 2, 3]
        os.makedirs(media, exist_ok=True)
        for n in nums:
            i = "%s%d_%s" % (pre, n, slug)
            s = json.load(open(os.path.join(d, "p%d.json" % n)))
            s["id"] = i
            tt = open(os.path.join(d, "p%d_tiktok.txt" % n)).read().strip()
            if daily:
                s["one_a_day"] = True
                s["caption"], s["caption_fb"], tt = (one_a_day(c, n) for c in (s["caption"], s["caption_fb"], tt))
            json.dump(s, open(os.path.join(SPECS, i + ".json"), "w"), ensure_ascii=False, indent=1)
            for f in FILES[1:4]: shutil.copy(os.path.join(d, "p%d%s" % (n, f)), os.path.join(media, i + f))
            open(os.path.join(media, i + "_tiktok.txt"), "w").write(tt + "\n")
            done[str(n)] = date
        if len(done) == 3: shutil.rmtree(d)
        else: json.dump(done, open(os.path.join(d, "progress.json"), "w"))
    posts = []
    for n in sorted(nums, reverse=True):
        i = "%s%d_%s" % (pre, n, slug)
        s = json.load(open(os.path.join(SPECS, i + ".json")))
        at = dt.datetime(day.year, day.month, day.day, *(DAILY if s.get("one_a_day") else SLOT[n]), tzinfo=ZoneInfo("America/New_York"))
        base = RAW + "media/%s/%s" % (date, i)
        for pf, cap, vid, key in (("instagram", s["caption"], ".mp4", "pfp-"), ("facebook", s["caption_fb"], ".mp4", "pfp-fb-"),
                                  ("tiktok", open(os.path.join(media, i + "_tiktok.txt")).read().strip(), "_tiktok.mp4", "pfp-tt-")):
            if pf == "instagram" and is_photo(s): continue
            posts.append({"platform": pf, "part": n, "id": i, "scheduleDate": at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                          "time_et": at.strftime("%-I:%M %p"), "video": base + vid, "cover": base + "_cover.jpg", "summary": cap,
                          "idempotencyKey": "%s%s-%s" % (key, date, i), "log": {k: s.get(k, "") for k in ("topic", "category", "hook_style", "hook_id")},
                          "hook": s["lines"][0]["say"]})
    json.dump(posts, open("/tmp/posts.json", "w"), ensure_ascii=False, indent=1)
    print("TAKEN %s part %s for %s, %d posts in /tmp/posts.json, %d stories left" % (slug, ", ".join(map(str, sorted(nums))), date, len(posts), len(ready(day))))
    if not any(p["platform"] == "instagram" for p in posts):
        print("PHOTO STORY: only Facebook and TikTok go in GoHighLevel. NEVER create its Instagram Reels there: the task \"Reels | Instagram with AI label\" posts them "
              "at %s ET with Instagram's AI label. In post_log.csv add %d row(s) of type \"reel-ig-direct\", perf \"direct, not in GoHighLevel\"."
              % ("12:30 PM" if len(nums) == 1 else "12:10, 12:20 and 12:30 PM", len(nums)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["status"]: status()
    elif a[:1] == ["add"] and len(a) == 3: add(*a[1:])
    elif a[:1] == ["take"] and len(a) == 2: take(a[1])
    else: raise SystemExit(__doc__)
