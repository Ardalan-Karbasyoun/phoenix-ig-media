#!/usr/bin/env python3
"""Posts a realistic ("photo") story's Reels of the day straight to Instagram with Instagram's own AI label on. GoHighLevel can't set that label.
Ardalan chose this on Dec 26, 2026. The machine adds the Instagram sign-in to graph.facebook.com by itself: never print, ask for or store a token.

python3 engine/cine/ig_direct.py check DATE    # what is and isn't on Instagram, changes nothing
python3 engine/cine/ig_direct.py post DATE     # one part a day (from Jan 4, 2027): 12:30 PM ET. A story with old endings: part 3 12:10, part 2 12:20, part 1 12:30. Late parts go right away

A part whose caption is already on Instagram is never posted again, so running this twice is safe. Exit code: 0 all of the day's parts live with the label or
nothing to do, 1 something is missing, 2 live but Instagram doesn't show the label.
Runs up to 9 minutes, then says RUN AGAIN: run the same command again until it says DONE.
"""
import datetime as dt, glob, json, os, subprocess, sys, time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from shelf import DAILY, RAW, SLOT, SPECS, is_photo  # noqa: E402

API, USER, ET = "https://graph.facebook.com/v26.0/", "17841475816596730", ZoneInfo("America/New_York")
LIMIT = time.time() + 9 * 60


def call(path, **form):
    cmd = ["curl", "-sS", "-m", "60", API + path]
    for k, v in form.items(): cmd += ["--form-string", "%s=%s" % (k, v)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"error": {"message": "no answer from Instagram: " + (r.stderr or r.stdout)[:200]}}


def key(text):
    return " ".join(text.split())[:200]


def live():
    """Newest Reels on the page by caption. Stops everything if Instagram can't be read, because then nobody can tell what was posted."""
    j = call(USER + "/media?fields=id,caption,timestamp,permalink,is_ai_generated&limit=30")
    if "data" not in j: raise SystemExit("STOP, can't read the page: " + j.get("error", {}).get("message", "?"))
    return {key(m.get("caption", "")): m for m in j["data"]}


def parts(date):
    day, out = dt.date.fromisoformat(date), []
    for n in (3, 2, 1):
        for f in glob.glob(os.path.join(ROOT, "media", date, "d%d_story_p%d_*_cover.jpg" % (day.day, n))):
            i = os.path.basename(f)[:-len("_cover.jpg")]
            s = json.load(open(os.path.join(SPECS, i + ".json")))
            if is_photo(s):
                daily = bool(s.get("one_a_day"))
                out.append(dict(n=n, id=i, daily=daily, caption=s["caption"], at=dt.datetime(day.year, day.month, day.day, *(DAILY if daily else SLOT[n]), tzinfo=ET), url=RAW + "media/%s/%s" % (date, i)))
    return out


def report(ps):
    on, rc = live(), 0
    for p in ps:
        m = on.get(key(p["caption"]))
        if not m: rc = 1
        elif not m.get("is_ai_generated"): rc = rc or 2
        print("part %d: %s" % (p["n"], "MISSING" if not m else "LIVE %s %s, AI label %s" % (m["id"], m["permalink"], "ON" if m.get("is_ai_generated") else "NOT SHOWN")))
    return rc


def upload(p):
    r = call(USER + "/media", media_type="REELS", video_url=p["url"] + ".mp4", cover_url=p["url"] + "_cover.jpg", caption=p["caption"], share_to_feed="true", is_ai_generated="true")
    if "id" not in r: raise SystemExit("part %d upload refused: %s" % (p["n"], r.get("error", {}).get("message", r)))
    while True:
        s = call(r["id"] + "?fields=status_code,status")
        if s.get("status_code") == "FINISHED": return r["id"]
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise SystemExit("part %d upload failed: %s" % (p["n"], s.get("status")))
        if time.time() > LIMIT: return None
        time.sleep(15)


def post(date):
    now = dt.datetime.now(ET)
    if date != now.date().isoformat(): raise SystemExit("STOP, only today's story can be posted, today is " + now.date().isoformat())
    ps = parts(date)
    if not ps:
        print("DONE: today's story has no realistic pictures, GoHighLevel posts it")
        return 0
    want = 1 if ps[0]["daily"] else 3
    if len(ps) != want: raise SystemExit("STOP, found %d of %d parts" % (len(ps), want))
    for p in ps:
        if key(p["caption"]) in live(): continue
        c = upload(p)
        while c and dt.datetime.now(ET) < p["at"] and time.time() < LIMIT: time.sleep(5)
        if not c or dt.datetime.now(ET) < p["at"]:
            print("RUN AGAIN: part %d is not posted yet, its time is %s" % (p["n"], p["at"].strftime("%-I:%M %p")))
            return 1
        if key(p["caption"]) in live(): continue  # someone posted it while we waited
        r = call(USER + "/media_publish", creation_id=c)
        for _ in range(12):  # an error answer can still mean it went out, so only the page itself counts
            if key(p["caption"]) in live(): break
            time.sleep(10)
        else:
            raise SystemExit("part %d is not on the page 2 minutes after publishing, answer: %s. Run 'check' before anything else" % (p["n"], r))
        print("part %d posted at %s" % (p["n"], dt.datetime.now(ET).strftime("%-I:%M %p")), flush=True)
    rc = report(ps)
    print("DONE" if rc == 0 else "NOT COMPLETE" if rc == 1 else "DONE, but the AI label doesn't show")
    return rc


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2 or a[0] not in ("check", "post"): raise SystemExit(__doc__)
    if a[0] == "post": sys.exit(post(a[1]))
    ps = parts(a[1])
    if not ps: print("no realistic story on " + a[1])
    sys.exit(report(ps) if ps else 0)
