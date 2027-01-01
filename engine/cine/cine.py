#!/usr/bin/env python3
"""Cinematic story Reel builder (Ardalan approved the look, the "Run it again!" opening and this music on Dec 22, 2026).

python3 engine/cine/draw.py SPEC.json                                   # pictures first, then LOOK at /tmp/cine_art/sheet.jpg
python3 engine/cine/cine.py SPEC.json /tmp/ID.jpg --preview             # one frame per cut on one sheet, plus the CINE CHECK
python3 engine/cine/cine.py SPEC.json media/DATE/ID.mp4                 # the finished Reel, about 1 minute
python3 engine/cine/cine.py SPEC.json media/DATE/ID_cover.jpg --cover
python3 engine/cine/cine.py SPEC.json media/DATE/ID_tiktok.mp4 --tiktok # TikTok ending, prints its caption
Spec format: README.md in this folder.
"""
import argparse, json, math, os, re, subprocess, sys, tempfile
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = os.path.join(os.path.dirname(HERE), "story")
sys.path[:0] = [HERE, STORY]
import draw as D  # noqa: E402
import ending as E  # noqa: E402
import music  # noqa: E402

cv2.setNumThreads(1)
W, H, FPS, SR = 1080, 1920, 30, 24000
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-ExtraBold.ttf"
if not os.path.exists(FONT):  # the studio machine has no Poppins, use the copy in the repo
    FONT = os.path.join(os.path.dirname(HERE), "fonts", "Poppins-ExtraBold.ttf")
ANTON = os.path.join(os.path.dirname(HERE), "fonts", "Anton-Regular.ttf")
GOLD, WHITE = (255, 200, 61), (255, 255, 255)
EXTRA_VOICES = {"CASHIER": ("af_bella", 1.0), "AGENT": ("af_sarah", 1.0), "CALLER": ("am_adam", 1.05), "ANDRE": ("am_fenrir", 1.03), "BEN": ("am_liam", 1.03)}
ZOOM = [(1.3, 1.06), (1.04, 1.24), (1.28, 1.05), (1.05, 1.3), (1.02, 1.2)]
WORDS = {2: "two", 3: "three"}
band = lambda x, f, kind, o=2: sosfilt(butter(o, f, kind, fs=SR, output="sos"), x)


def looks(spec):
    lib = json.load(open(os.path.join(D.LIB, "library.json")))
    return {**{k: v.get("look", {}) for k, v in lib.items()}, **{k: v.get("look", {}) for k, v in spec.get("art", {}).items()}}


def tiktok(spec):
    """Same story, but the last line sends people to Instagram (GROWTH.md rule 23)."""
    import tiktok_version as T
    part = int(spec["series"]["part"])
    nxt = part + 1 if part < 3 else 0
    spec["caption"] = re.sub(r" ?Part [23] (?:is on our page now|goes up tomorrow at 12:30)\.", "", spec["caption"])  # T.caption adds its own pointer
    spec["last_max"] = 5.2  # this ending is a longer sentence
    follow = "FOLLOW US ON|*INSTAGRAM*|" + T.HANDLE
    last = spec["lines"][-1]
    if nxt:
        day = spec["series"].get("ending") == "tomorrow"  # one part a day, GROWTH.md rule 28
        last["say"] = ("Part %s comes tomorrow. And come follow us on Instagram." if day else "Part %s is on our page. And come follow us on Instagram.") % WORDS[nxt]
        last["text"] = [[("*PART %d* COMES|TOMORROW" if day else "*PART %d* IS ON|OUR PAGE NOW") % nxt, 0], [follow, .42]]
    else:
        last["say"] = "Come follow us on Instagram, at Phoenix Financial Partners."
        last["text"] = [[follow, 0]]
    spec["id"] += "_tiktok"
    spec["tiktok"] = True
    cap = T.caption(spec["caption"], nxt)
    if spec["series"].get("ending") == "tomorrow":  # one part a day: the next part is not on the page yet
        cap = re.sub(r"Part ([23]) is on our page now\.", r"Part \1 goes up tomorrow at 12:30.", cap)
    print("CAPTION_TIKTOK:\n" + cap + "\nEND CAPTION")
    return spec


def emojis(spec):
    """Which emojis pop up at the end (GROWTH.md rule 27). TikTok gets only the heart, its words already send people to Instagram."""
    if spec.get("tiktok"): return ["like"]
    return ["like", "comment", "follow"] if int(spec["series"]["part"]) == 3 or spec["series"].get("ending") == "tomorrow" else ["like", "comment"]


def voices(spec):
    import build as B
    k = B.kokoro()
    cast = {**B.VOICES, **EXTRA_VOICES}
    cur, clips, marks = 0, [], []
    for ln in spec["lines"]:
        if ln["spk"] not in cast:
            raise SystemExit("no voice for " + ln["spk"])
        cur += ln.get("gap", .18)
        name, speed = cast[ln["spk"]]
        a, _ = k.create(ln["say"], voice=name, speed=speed * 1.05, lang="en-us")
        nz = np.where(np.abs(a) > .008)[0]
        a = a[max(0, nz[0] - 300):nz[-1] + 1200].astype("f4")
        marks.append(max(0, cur - .08) if marks else 0)
        clips.append((cur, a))
        cur += len(a) / SR
    dur = cur + .75
    wav = np.zeros(int(dur * SR), "f4")
    for s, a in clips:
        i = int(s * SR)
        wav[i:i + len(a)] += a[:len(wav) - i]
    return wav, marks + [dur]


def timeline(spec, marks):
    """Turn the "shots" and "text" of every line into cuts and captions with real times."""
    look, cuts, cards = looks(spec), [], []
    at = lambda i, f: marks[i] + f * (marks[i + 1] - marks[i])
    for i, ln in enumerate(spec["lines"]):
        cuts += [(n, at(i, f)) for n, f in ln.get("shots", [])]
        cards += [(t, at(i, f)) for t, f in ln.get("text", [])]
    end = marks[-1]
    S, C = [], []
    empty = {n for n, a in spec.get("art", {}).items() if "no people" in a.get("prompt", "")}
    for i, (n, t) in enumerate(cuts):
        l, side = look.get(n, {}), 45 if i % 2 == 0 else -45
        S.append(dict(n=n, a=t, b=cuts[i + 1][1] if i + 1 < len(cuts) else end, zoom=(1.06, 1.18) if l.get("face") else ZOOM[i % 5],
                      pan=(side, -side), solid=n not in empty, focus=l.get("focus", (.5, .45)), fx=l.get("fx", "dust"), y=250 if l.get("words") == "top" else 1230))
    for i, (t, a) in enumerate(cards):
        C.append(dict(t=t, a=a, b=cards[i + 1][1] if i + 1 < len(cards) else end))
    return S, C


def check(spec, S, C, dur):
    bad, part = [], int(spec.get("series", {}).get("part", 0))
    say = " ".join(l["say"] for l in spec["lines"])
    shown = " ".join(c["t"] for c in C)
    if part not in (1, 2, 3): bad.append('no "series": {"part": 1, 2 or 3}')
    if not 18 <= dur <= 30: bad.append("runs %.1f s, keep it 18 to 30" % dur)
    if not S or S[0]["a"] > 0: bad.append("no picture on frame 0")
    if not C or C[0]["a"] > 0: bad.append("no words on frame 0")
    for i, s in enumerate(S):
        limit = spec.get("last_max", 4.3) if i == len(S) - 1 else 1.7 if s["a"] < 6 else 3
        if s["b"] - s["a"] > limit: bad.append("%s at %.1f s holds %.1f s, max %.1f, add a shot" % (s["n"], s["a"], s["b"] - s["a"], limit))
        if s["b"] - s["a"] < .35: bad.append("%s at %.1f s is on screen under 0.35 s" % (s["n"], s["a"]))
        if i and S[i - 1]["n"] == s["n"]: bad.append("same picture twice in a row at %.1f s" % s["a"])
    if len(spec["lines"][0]["say"].split()) > 9: bad.append("first line is over 9 words, open on a short tense line")
    if spec["lines"][0]["spk"] == "N": bad.append("open with a character talking, not the narrator")
    for c in C:
        if len(re.sub(r"[*|]", " ", c["t"]).split()) > 9: bad.append("over 9 words on screen: " + c["t"])
        if c["t"].count("*") % 2: bad.append("odd number of * in: " + c["t"])
        if c["b"] - c["a"] < .45: bad.append("words on screen under 0.45 s: " + c["t"])
    if re.search("[\u2014\u2013]| - ", say + shown + spec.get("caption", "") + spec.get("caption_fb", "")): bad.append("a dash (rule G1)")
    if part in WORDS or part == 1:
        nxt = part + 1
        if nxt <= 3 and "part " + WORDS[nxt] not in spec["lines"][-1]["say"].lower(): bad.append("last line must point to part " + WORDS[nxt])
        if nxt <= 3 and not spec["series"].get("cliff"): bad.append('no "cliff" note: the question part %d answers' % nxt)
    if part in (1, 2) and spec["series"].get("ending") == "tomorrow" and "tomorrow" not in spec["lines"][-1]["say"].lower():
        bad.append("last line must say part " + WORDS[part + 1] + " comes tomorrow (GROWTH.md rule 28)")
    if part == 3 and not spec.get("tiktok"):
        end = " ".join(l["say"] for l in spec["lines"][-2:]).lower()
        if "comment" not in end or "follow" not in end: bad.append('part 3 must end with a question to comment on and "follow for tomorrow\'s story" (GROWTH.md rule 27)')
    for key in ("caption", "caption_fb"):
        cap = spec.get(key, "")
        if not cap.rstrip().endswith("#ArdalanKarbasyoun") or "Educational only" not in cap or "Ardalan Karbasyoun, Phoenix Financial Partners" not in cap:
            bad.append(key + " misses a required last line (G3)")
        if "AI pictures" not in cap: bad.append(key + ' misses the line "Made-up story with AI pictures and voices." (README.md, The look)')
    print("CINE CHECK: " + ("OK, %.1f s, %d pictures" % (dur, len(S)) if not bad else "FIX: " + "; ".join(bad)))
    return not bad


def sound(spec, wav, marks, S):
    """Voices on top, light suspense music about 12 dB under them, soft hits on the cuts. Never horror: no heartbeat, screeches or booms."""
    n, rs = len(wav), np.random.default_rng(2)
    t = np.arange(n) / SR
    drops = []
    for i, ln in enumerate(spec["lines"]):
        if "quiet" in ln:  # the music dips for 0.2 s right before a reveal; the value is where in the line
            x = marks[i] + float(ln["quiet"]) * (marks[i + 1] - marks[i])
            drops.append((x - .2, x))
    bed = music.suspense(n / SR + .01, drops)[:n]
    env = np.array([np.abs(wav[i:i + 800]).max() * 3 for i in range(0, n, 800)])
    talk = np.repeat(env > .08, 800)[:n].astype("f4")
    talk = np.clip(np.convolve(talk, np.ones(3600) / 3600, "same") * 1.4, 0, 1)
    vr, br = np.sqrt((wav[talk > .9] ** 2).mean()), np.sqrt((bed ** 2).mean())
    bed = bed * vr / br * (.42 - .17 * talk)
    print("voices over music: %.1f dB (target 11 to 14)" % (20 * np.log10(vr / np.sqrt((bed[talk > .9] ** 2).mean()))))
    mix = wav + bed
    x = np.arange(int(.35 * SR)) / SR
    thud = np.sin(2 * np.pi * (48 * x + 5 * (1 - np.exp(-x * 22)))) * np.exp(-x * 11) * .21
    w = np.arange(int(.5 * SR)) / SR
    riser = band(rs.normal(size=len(w)), [400, 5000], "band") * (w / .5) ** 2 * .064
    for s in S:
        i = int(s["a"] * SR)
        mix[i:i + len(thud)] += thud[:n - i]
        if i > len(riser): mix[i - len(riser):i] += riser
    fo = int(.25 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    mix = mix / np.abs(mix).max() * .93
    rain, bolt = np.zeros(n), np.zeros(n)
    for s in S:
        if "rain" in s["fx"]: rain += np.clip((t - s["a"]) / .15, 0, 1) * np.clip((s["b"] - t) / .15, 0, 1)
        if "bolt" in s["fx"]: bolt += (t >= s["a"]) * np.exp(-np.clip(t - s["a"], 0, None) * 2.2)
    mix += .015 * band(rs.normal(size=n), [700, 6000], "band") * rain + .12 * band(rs.normal(size=n), 110, "low") * bolt
    return (mix / np.abs(mix).max() * .95).astype("f4")


def card(txt):
    lines = txt.split("|")
    size = {1: 170, 2: 170}.get(len(lines), 118)
    im = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    d, y = ImageDraw.Draw(im), 30
    fits = lambda ln, z: d.textlength(ln.replace("*", ""), font=ImageFont.truetype(FONT, z)) <= W - 100
    while size > 60 and not all(fits(ln, size) for ln in lines if not ln.startswith("@")): size -= 2
    for ln in lines:
        z = size
        while not fits(ln, z): z -= 2
        f = ImageFont.truetype(FONT, z)
        x = (W - d.textlength(ln.replace("*", ""), font=f)) / 2
        for i, p in enumerate(ln.split("*")):
            d.text((x, y), p, font=f, fill=(GOLD if i % 2 else WHITE) + (255,), stroke_width=max(6, z // 13), stroke_fill=(10, 10, 14, 255))
            x += d.textlength(p, font=f)
        y += int(z * 1.12)
    a = np.array(im)
    sh = cv2.GaussianBlur(cv2.resize(a[:, :, 3], (W // 4, 130)), (0, 0), 6)
    return a, cv2.resize(sh, (W, 520)), y


def pill(part):
    im = Image.new("RGBA", (300, 76), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 299, 75), 38, fill=(200, 30, 30, 235))
    d.text((150, 38), "PART %d OF 3" % part, font=ImageFont.truetype(FONT, 38), fill=WHITE, anchor="mm")
    return np.array(im)


class Scene:
    """Draws any frame of a moving still picture, with rain, dust, light and captions on top.
    Pictures with people move as one solid piece: the depth move pulls near and far parts apart, which made faces skinnier (Ardalan, Dec 26, 2026).
    Only pictures whose prompt says "no people" move in depth."""

    def __init__(self, spec, S, C, dur, art):
        self.S, self.C, self.dur = S, C, dur
        self.cards = {c["t"]: card(c["t"]) for c in C}
        self.pill = pill(int(spec["series"]["part"]))
        self.art = {n: self.load(n, art) for n in {s["n"] for s in S}}
        self.row = [E.badge(n) for n in emojis(spec)]
        # the emojis never sit on the words: they start with the last shot when the words jump between top and bottom
        jump = any(s["y"] != S[-1]["y"] for s in S if s["b"] > dur - E.SECONDS)
        self.row_at = max(dur - E.SECONDS, S[-1]["a"] if jump else 0)
        self.row_y = E.LOW if S[-1]["y"] == 250 else E.TOP
        self.yy, self.xx = np.mgrid[0:H, 0:W].astype("f4")
        v = 1 - .62 * np.clip(np.hypot((self.xx - W / 2) / (W * .78), (self.yy - H / 2) / (H * .66)) - .35, 0, 1)
        self.vig = cv2.merge([(255 * v * (1 - .34 * np.clip(1 - self.yy / 760, 0, 1))).astype("u1")] * 3)
        g = np.random.default_rng(3)
        self.grain = [g.integers(0, 9, (H // 2, W // 2), dtype="u1") for _ in range(5)]
        self.motes = [(g.random(), g.random(), g.random(), g.random() * 6.28) for _ in range(70)]
        self.drops = [(g.random(), g.random(), .5 + g.random()) for _ in range(260)]

    @staticmethod
    def load(name, art):
        src = D.find(name, art)
        dp = os.path.join(D.LIB if src and src.startswith(D.LIB) else art, "d_" + name + ".png")
        if not src or not os.path.exists(dp):
            raise SystemExit("picture '%s' is missing, run draw.py first" % name)
        im, d = cv2.imread(src), cv2.imread(dp, 0)
        d = cv2.resize(d, (im.shape[1], im.shape[0]))
        d = cv2.GaussianBlur(cv2.dilate(d, np.ones((13, 13))), (0, 0), 16)
        k = max(W / im.shape[1], H / im.shape[0])
        w, h = round(im.shape[1] * k), round(im.shape[0] * k)
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_LANCZOS4)
        im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 2), -.35, 0)
        x, y = (w - W) // 2, (h - H) // 2
        return im[y:y + H, x:x + W].copy(), (cv2.resize(d, (w, h))[y:y + H, x:x + W] / 255.).astype("f4")

    def frame(self, i):
        t = i / FPS
        s = next((q for q in self.S if q["a"] <= t < q["b"]), self.S[-1])
        fx, lt, (im, d) = s["fx"], t - s["a"], self.art[s["n"]]
        u = min(1, lt / (s["b"] - s["a"]))
        e = 1 - (1 - u) ** 2 * .6 - .4 * (1 - u)
        z = s["zoom"][0] + (s["zoom"][1] - s["zoom"][0]) * e
        px = s["pan"][0] + (s["pan"][1] - s["pan"][0]) * u
        if s["a"] > 0 and lt < .2: z *= 1 + .16 * (1 - lt / .2) ** 2
        sx = sy = 0
        if "shake" in fx:
            a = 16 * math.exp(-lt * 4) + 3
            sx, sy = a * math.sin(t * 71), a * math.cos(t * 57)
        cx, cy = s["focus"][0] * W, s["focus"][1] * H
        if s["solid"]:
            k = 1 / z  # the drift uses half of the room the zoom leaves, so the picture's edge never shows
            dx = px / 45 * .5 * min(cx, W - cx) * (1 - k)
            M = np.float32([[k, 0, cx * (1 - k) - dx + sx], [0, k, cy * (1 - k) + sy]])
            o = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
        else:
            zz = z * (1 + .10 * (u - .5) * (d - .5))
            o = cv2.remap(im, (self.xx - cx) / zz + cx - px * (d - .5) + sx, (self.yy - cy) / zz + cy + sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        L = np.zeros((H // 2, W // 2, 3), "u1")
        if "rain" in fx:
            for a, b, c in self.drops:
                y, x = ((b + t * 2.6 * c) % 1.1) * H / 2, ((a + t * .12) % 1.05) * W / 2
                cv2.line(L, (int(x), int(y)), (int(x - 5 * c), int(y + 34 * c)), (int(80 * c), int(72 * c), int(66 * c)), 1, cv2.LINE_AA)
        if "dust" in fx or "embers" in fx:
            col = (150, 170, 190) if "dust" in fx else (40, 120, 255)
            for a, b, c, p in self.motes[:35 if "dust" in fx else 70]:
                x, y = (a + .03 * math.sin(t * 1.3 + p)) * W / 2, ((b - t * (.05 + .16 * c)) % 1) * H / 2
                k = .5 + .5 * math.sin(t * 5 * c + p)
                cv2.circle(L, (int(x), int(y)), 1 + int(3 * c), tuple(int(q * k) for q in col), -1, cv2.LINE_AA)
            L = cv2.add(L, cv2.GaussianBlur(L, (0, 0), 5))
        o = cv2.add(o, cv2.resize(L, (W, H)))
        tint = lambda o, bgr, k, gain=1: cv2.addWeighted(o, gain, np.full_like(o, bgr), k, 0)
        if "redpulse" in fx: o = tint(o, (20, 10, 255), (.13 + .13 * math.sin(t * 11)) * .55)
        if "bolt" in fx:
            k = math.exp(-lt * 9) * .75 + math.exp(-abs(lt - .62) * 16) * .5
            o = tint(o, (255, 225, 205), k * .35, 1 + k * .7)
        if "leak" in fx: o = tint(o, (60, 140, 255), .16 + .08 * math.sin(t * 4))
        o = cv2.multiply(o, self.vig, scale=1 / 255)
        g = cv2.resize(self.grain[i % 5], (W, H), interpolation=cv2.INTER_NEAREST)
        o = cv2.subtract(cv2.add(o, cv2.merge([g] * 3)), (4, 4, 4, 0))
        if s["a"] > 0 and lt < .1: o = tint(o, (255, 255, 255), .35 * (1 - lt / .1))
        for c in self.C:
            if c["a"] <= t < c["b"]: self.caption(o, c, t, s["y"])
        cv2.rectangle(o, (0, 0), (int(W * t / self.dur), 9), (61, 200, 255), -1)
        self.paste(o[120:196, (W - 300) // 2:(W + 300) // 2], self.pill)
        if t >= self.row_at: self.paste(o[self.row_y:self.row_y + E.ROW_H], np.asarray(E.row(self.row, t - self.row_at)))
        return o

    def caption(self, o, c, t, y):
        im, sh, h = self.cards[c["t"]]
        lt = t - c["a"]
        k = 1 + .35 * math.exp(-lt * 16) * math.cos(lt * 22) if c["a"] > 0 else 1 + .04 * math.sin(t * 20) * math.exp(-t * 4)
        M = cv2.getRotationMatrix2D((W / 2, h / 2), 0, k)
        roi, shade = o[y:y + 520], cv2.warpAffine(sh, M, (W, 520))
        roi[:] = (roi * (1 - .55 * (shade[..., None] / 255.))).astype("u1")
        self.paste(roi, cv2.warpAffine(im, M, (W, 520)))

    @staticmethod
    def paste(roi, rgba):
        a = rgba[..., 3:] / 255.
        roi[:] = (roi * (1 - a) + rgba[..., 2::-1] * a).astype("u1")


def render_part(job):
    k, n, tmp = job
    a, b = n * k // 4, n * (k + 1) // 4
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "fast", "-crf", "27", "-threads", "1", "-pix_fmt", "yuv420p", "%s/%d.mp4" % (tmp, k)], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(SCENE.frame(i).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg failed on part %d" % k)


def cover(spec, art, out):
    """One cover for the whole story, only the part number changes. Words and badge stay inside the 4:5 profile crop."""
    c, part = spec["cover"], int(spec["series"]["part"])
    im = Image.fromarray(cv2.cvtColor(Scene.load(c["art"], art)[0], cv2.COLOR_BGR2RGB))
    shade = Image.new("L", (1, H))
    shade.putdata([int(215 * min(1, max(0, (y - 900) / 330))) for y in range(H)])
    im = Image.composite(Image.new("RGB", (W, H), (12, 12, 16)), im, shade.resize((W, H)))
    d, gold = ImageDraw.Draw(im), set(c["gold"].upper().split())
    words, size = c["text"].upper().split(), 200
    while True:
        f, lines = ImageFont.truetype(ANTON, size), [[]]
        for w in words:
            if lines[-1] and d.textlength(" ".join(lines[-1] + [w]), font=f) > W - 120: lines.append([])
            lines[-1].append(w)
        if len(lines) <= 2 and all(d.textlength(" ".join(l), font=f) <= W - 120 for l in lines): break
        size -= 6
    y = 1600 - int(size * 1.12) * len(lines)
    for l in lines:
        x = (W - d.textlength(" ".join(l), font=f)) / 2
        for w in l:
            d.text((x, y), w, font=f, fill=GOLD if w in gold else WHITE, stroke_width=max(6, size // 18), stroke_fill=(12, 12, 16))
            x += d.textlength(w + " ", font=f)
        y += int(size * 1.12)
    d.rounded_rectangle((W // 2 - 210, 320, W // 2 + 210, 450), 65, fill=(200, 30, 30))
    d.text((W // 2, 385), "PART %d" % part, font=ImageFont.truetype(ANTON, 96), fill=WHITE, anchor="mm")
    im.save(out, "JPEG", quality=88)


def main():
    global SCENE
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out")
    ap.add_argument("--art", default="/tmp/cine_art")
    ap.add_argument("--preview", action="store_true"); ap.add_argument("--cover", action="store_true"); ap.add_argument("--tiktok", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    if a.cover: return cover(spec, a.art, a.out)
    if a.tiktok: spec = tiktok(spec)
    wav, marks = voices(spec)
    dur = marks[-1]
    S, C = timeline(spec, marks)
    ok = check(spec, S, C, dur)
    SCENE = Scene(spec, S, C, dur, a.art)
    if a.preview:
        fs = [cv2.resize(SCENE.frame(int((min(s["b"], s["a"] + 1.2) + s["a"]) / 2 * FPS)), (270, 480), interpolation=cv2.INTER_AREA) for s in S]
        fs += [np.zeros_like(fs[0])] * (-len(fs) % 6)
        cv2.imwrite(a.out, np.vstack([np.hstack(fs[i:i + 6]) for i in range(0, len(fs), 6)]))
        return
    if not ok: raise SystemExit("not built, fix the lines above first")
    import soundfile as sf
    with tempfile.TemporaryDirectory() as tmp:
        sf.write(tmp + "/a.wav", sound(spec, wav, marks, S), SR)
        with Pool(4) as p: p.map(render_part, [(k, int(dur * FPS), tmp) for k in range(4)])
        open(tmp + "/l.txt", "w").write("".join("file '%s/%d.mp4'\n" % (tmp, k) for k in range(4)))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", tmp + "/l.txt", "-i", tmp + "/a.wav", "-c:v", "copy",
                        "-af", "loudnorm=I=-15:TP=-1.2:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
    print("built %s, %.1f s, %.1f MB" % (a.out, dur, os.path.getsize(a.out) / 1e6))


if __name__ == "__main__":
    main()
