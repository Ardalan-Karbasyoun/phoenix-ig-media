#!/usr/bin/env python3
"""The shelf: finished, checked 3-part stories waiting to be posted, so one failed build never costs a day. Needs only Python.

python3 engine/cine/shelf.py status                 # how many stories are ready
python3 engine/cine/shelf.py add WORKDIR SLUG       # studio: check p1/p2/p3 .json .mp4 _cover.jpg _tiktok.mp4 _tiktok.txt, put them on the shelf
python3 engine/cine/shelf.py take YYYY-MM-DD        # nightly task: move the next story to media/DATE, write its 9 posts to /tmp/posts.json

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
DATED = r"christmas|new year|holiday|thanksgiving|easter|valentine|january|december|\b20[23]\d\b"


def is_photo(spec):
    """True for stories with realistic pictures (since Dec 26, 2026). Instagram wants its own AI label on them, which only ig_direct.py can set."""
    return "AI pictures" in spec.get("caption", "")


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


def ready():
    return sorted((d for d in glob.glob(os.path.join(READY, "*")) if os.path.isdir(d)), key=lambda d: (not drama(d), d))


def status():
    good = [d for d in ready() if not problems(d)]
    print("SHELF: %d ready, %d of them DRAMA stories (rule 26)" % (len(good), sum(map(drama, good))))
    for d in ready(): print(" ", os.path.basename(d), ("OK, DRAMA" if drama(d) else "OK, older, backup") if d in good else "BROKEN: " + "; ".join(problems(d)))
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
    have = glob.glob(os.path.join(media, pre + "1_*_cover.jpg"))
    if have:
        slug = os.path.basename(have[0])[len(pre) + 2:-len("_cover.jpg")]
        print("ALREADY TAKEN for", date + ":", slug)
    else:
        good = status()
        if not good: raise SystemExit("SHELF EMPTY")
        d, slug = good[0], os.path.basename(good[0]).split("_", 1)[1]
        os.makedirs(media, exist_ok=True)
        for n in (1, 2, 3):
            i = "%s%d_%s" % (pre, n, slug)
            s = json.load(open(os.path.join(d, "p%d.json" % n)))
            s["id"] = i
            json.dump(s, open(os.path.join(SPECS, i + ".json"), "w"), ensure_ascii=False, indent=1)
            for f in FILES[1:4]: shutil.move(os.path.join(d, "p%d%s" % (n, f)), os.path.join(media, i + f))
            shutil.move(os.path.join(d, "p%d_tiktok.txt" % n), os.path.join(media, i + "_tiktok.txt"))
        shutil.rmtree(d)
    posts = []
    for n in (3, 2, 1):
        i = "%s%d_%s" % (pre, n, slug)
        s = json.load(open(os.path.join(SPECS, i + ".json")))
        at = dt.datetime(day.year, day.month, day.day, *SLOT[n], tzinfo=ZoneInfo("America/New_York"))
        base = RAW + "media/%s/%s" % (date, i)
        for pf, cap, vid, key in (("instagram", s["caption"], ".mp4", "pfp-"), ("facebook", s["caption_fb"], ".mp4", "pfp-fb-"),
                                  ("tiktok", open(os.path.join(media, i + "_tiktok.txt")).read().strip(), "_tiktok.mp4", "pfp-tt-")):
            if pf == "instagram" and is_photo(s): continue
            posts.append({"platform": pf, "part": n, "id": i, "scheduleDate": at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                          "time_et": at.strftime("%-I:%M %p"), "video": base + vid, "cover": base + "_cover.jpg", "summary": cap,
                          "idempotencyKey": "%s%s-%s" % (key, date, i), "log": {k: s.get(k, "") for k in ("topic", "category", "hook_style", "hook_id")},
                          "hook": s["lines"][0]["say"]})
    json.dump(posts, open("/tmp/posts.json", "w"), ensure_ascii=False, indent=1)
    print("TAKEN %s for %s, %d posts in /tmp/posts.json, %d stories left" % (slug, date, len(posts), len(ready())))
    if len(posts) == 6:
        print("PHOTO STORY: only Facebook and TikTok go in GoHighLevel. NEVER create its Instagram Reels there: the task \"Reels | Instagram with AI label\" posts them "
              "at 12:10, 12:20 and 12:30 PM ET with Instagram's AI label. In post_log.csv add 3 rows of type \"reel-ig-direct\", perf \"direct, not in GoHighLevel\".")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["status"]: status()
    elif a[:1] == ["add"] and len(a) == 3: add(*a[1:])
    elif a[:1] == ["take"] and len(a) == 2: take(a[1])
    else: raise SystemExit(__doc__)
