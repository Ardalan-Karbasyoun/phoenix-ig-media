#!/usr/bin/env python3
"""Emoji row (like, comment, follow) that pops up at the end of a Reel (Ardalan, Dec 27, 2026: "Follow and like towards the end of it", "Like the emojis").

python3 engine/cine/ending.py IN.mp4 OUT.mp4 like,follow          # puts the row on the last seconds of a finished Reel, sound untouched
python3 engine/cine/ending.py IN.mp4 OUT.mp4 like,comment --low   # row lower down, when the words of the last shot are at the top
Add --seconds 2 to show it for a shorter time. cine.py adds the row to every new story by itself, never run this on those a second time.
The three emoji pictures in art/emoji come from Noto Color Emoji (SIL Open Font License, the plus is recolored blue), so any machine can draw them.
"""
import argparse, json, math, os, subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(os.path.dirname(HERE), "fonts", "Poppins-ExtraBold.ttf")
NAMES = ("like", "comment", "follow")
W, FPS, ROW_H, SIZE = 1080, 30, 230, 132
SECONDS, STAGGER = 2.6, .22  # the row shows for the last 2.6 s, one emoji after the other
TOP, LOW = 215, 1250         # under the "PART 1 OF 3" pill, or where the words usually are


def badge(name):
    im = Image.new("RGBA", (300, ROW_H), (0, 0, 0, 0))
    e = Image.open(os.path.join(HERE, "art", "emoji", name + ".png")).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    im.alpha_composite(e, ((300 - SIZE) // 2, 14))
    ImageDraw.Draw(im).text((150, 184), name.upper(), font=ImageFont.truetype(FONT, 46), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(10, 10, 14))
    return im


def row(badges, t):
    """The row t seconds after it starts, as a transparent 1080 wide strip."""
    out, step = Image.new("RGBA", (W, ROW_H), (0, 0, 0, 0)), 300
    left = (W - step * len(badges)) // 2
    for i, b in enumerate(badges):
        lt = t - i * STAGGER
        if lt < 0: continue
        k = min(1.0, lt / .1) * (1 + .16 * math.exp(-lt * 7) * math.cos(lt * 20)) * (.93 + .04 * math.sin(lt * 5))
        s = b.resize((max(1, int(300 * k)), max(1, int(ROW_H * k))), Image.BILINEAR)
        x, y = left + step * i + (300 - s.width) // 2, (ROW_H - s.height) // 2
        out.alpha_composite(s.crop((0, max(0, -y), s.width, min(s.height, ROW_H - y))), (max(0, x), max(0, y)))
    return out


def add(src, dst, names, low=False, seconds=SECONDS):
    if not names or set(names) - set(NAMES): raise SystemExit("emojis must be from " + ", ".join(NAMES))
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "json", src], capture_output=True, text=True, check=True)
    start = float(json.loads(probe.stdout)["streams"][0]["duration"]) - seconds
    bs = [badge(n) for n in names]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (W, ROW_H),
                          "-r", str(FPS), "-i", "-", "-filter_complex", "[1:v]setpts=PTS+%.3f/TB[r];[0:v][r]overlay=0:%d:eof_action=repeat:enable='gte(t,%.3f)'[v]" % (start, LOW if low else TOP, start), "-map", "[v]", "-map", "0:a",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    for i in range(int(seconds * FPS) + 2): p.stdin.write(np.asarray(row(bs, i / FPS)).tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg failed on " + src)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("emojis"); ap.add_argument("--low", action="store_true")
    ap.add_argument("--seconds", type=float, default=SECONDS)
    a = ap.parse_args()
    add(a.src, a.dst, a.emojis.split(","), a.low, a.seconds)
    print("built", a.dst)
