"""Money number Reels made ahead (Ardalan, Jan 1, 2027: everything ready through January 31).

python3 engine/story/ready.py status            # which days have a finished Reel
python3 engine/story/ready.py take 2027-01-04   # READY: copies that day's video, cover and TikTok video to media/DATE, the spec to engine/story/specs, and prints
                                                # the three captions as JSON. NONE: nothing is ready for that day, so build one as usual.
Each day is a folder engine/story/ready/DATE with ID.json, ID.mp4, ID_cover.jpg, ID_tiktok.mp4 and ID_tiktok.txt (ID = dN_reel2_slug). take posts nothing and deletes nothing.
To swap two days, swap the folder names and the dN at the start of the file names. To drop a day, delete its folder.
"""
import glob, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
READY = os.path.join(HERE, "ready")


def find(day):
    """The Reel's id for that day, or a reason why it can't be used."""
    specs = [f for f in glob.glob(os.path.join(READY, day, "*.json"))]
    if len(specs) != 1: return None, "no finished Reel"
    rid = os.path.basename(specs[0])[:-5]
    if not rid.startswith("d%d_reel2_" % int(day[8:])): return None, "file names don't match the day"
    for end in (".mp4", "_cover.jpg", "_tiktok.mp4", "_tiktok.txt"):
        p = os.path.join(READY, day, rid + end)
        if not os.path.exists(p) or not os.path.getsize(p): return None, "missing " + rid + end
    return rid, ""


def take(day):
    rid, why = find(day)
    if not rid: return print("NONE: %s for %s, build one as usual" % (why, day))
    src, dst = os.path.join(READY, day), os.path.join(ROOT, "media", day)
    os.makedirs(dst, exist_ok=True)
    for end in (".mp4", "_cover.jpg", "_tiktok.mp4"): shutil.copy(os.path.join(src, rid + end), dst)
    shutil.copy(os.path.join(src, rid + ".json"), os.path.join(HERE, "specs"))
    s = json.load(open(os.path.join(src, rid + ".json")))
    print("READY: " + rid)
    print(json.dumps({"id": rid, "category": s["category"], "topic": s["topic"], "hook_style": s["hook_style"], "hook_id": s["hook_id"],
                      "hook": s["scenes"][0]["beats"][0]["text"], "instagram": s["caption"], "facebook": s["caption_fb"],
                      "tiktok": open(os.path.join(src, rid + "_tiktok.txt")).read().strip()}, ensure_ascii=False, indent=1))


def status():
    for day in sorted(os.listdir(READY)) if os.path.isdir(READY) else []:
        rid, why = find(day)
        print(day, rid or "BROKEN: " + why)


if __name__ == "__main__":
    if sys.argv[1:] == ["status"]: status()
    elif len(sys.argv) == 3 and sys.argv[1] == "take": take(sys.argv[2])
    else: raise SystemExit(__doc__)
