"""TikTok copy of a finished Reel spec (Ardalan, Dec 22, 2026): same story, but it ends on "come follow us on Instagram".
python3 engine/story/tiktok_version.py SPEC.json OUT.json
Then build OUT.json with build.py exactly like the Instagram one. Only the last spoken line, the end card and the caption
change, so the hook, story and compliance lines stay as reviewed. The TikTok caption is written to "caption_tiktok"."""
import json, re, sys

HANDLE = "@phoenix_financial_partners"
FOLLOW = "Come follow us on Instagram: " + HANDLE
MAX_TAGS = 5  # TikTok allows 5 hashtags per post
WORDS = {2: "two", 3: "three"}


def caption(src, nxt):
    """Instagram caption -> TikTok caption: calls to action that only work on Instagram go, everything else stays."""
    out, tags = [], []
    for ln in src.split("\n"):
        if ln.strip().startswith("#"):
            tags += ln.split()
            continue
        if re.search(r"\bCLASS\b|\bDM me\b|\bfollow\b", ln):
            continue
        out.append(ln)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    lead = ("Part %d is on our page now. " % nxt if nxt else "") + FOLLOW
    sign = text.find("Ardalan Karbasyoun, Phoenix")
    if sign < 0:
        raise SystemExit("caption has no 'Ardalan Karbasyoun, Phoenix Financial Partners' line, fix the spec first")
    text = text[:sign] + lead + "\n\n" + text[sign:]
    own = "#ArdalanKarbasyoun"
    keep = [t for t in dict.fromkeys(tags) if t != own][:MAX_TAGS - 1]
    text = "%s\n\n%s\n%s" % (text, " ".join(keep), own)
    if "Educational only" not in text:
        raise SystemExit("caption lost its 'Educational only' line")
    # shows up in every nightly build, cine.py uses this function too (the Dec 24, 2026 build forgot the step)
    print("REMINDER: log today's TIKTOK results line in RESEARCH.md (GROWTH.md rule 23, LEARN)", file=sys.stderr)
    return text


def convert(spec):
    end = spec["scenes"][-1]
    if end["type"] != "moral":
        raise SystemExit("last scene is not the moral end card")
    part = int((spec.get("series") or {}).get("part") or 0)
    nxt = part + 1 if part in (1, 2) else 0
    say = "Come follow us on Instagram, at Phoenix Financial Partners."
    end["cta_top"], end["cta"] = HANDLE, "FOLLOW US ON INSTAGRAM"
    if nxt:  # keep the pointer to the next part, it is what makes people watch all three
        say = "Part %s is on our page. And come follow us on Instagram." % WORDS[nxt]
        end["cta_top"], end["cta"] = "Part %d is on our page now." % nxt, "INSTAGRAM: " + HANDLE
    line = {"spk": "N", "say": say}
    end["lines"] = (end["lines"][:-1] if len(end["lines"]) > 1 else end["lines"]) + [line]
    spec["id"] += "_tiktok"
    spec["caption_tiktok"] = caption(spec["caption"], nxt)
    return spec


if __name__ == "__main__":
    s = convert(json.load(open(sys.argv[1])))
    json.dump(s, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    print(s["caption_tiktok"])
