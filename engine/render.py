"""Phoenix Financial Partners — v2 Reel/Story renderer.
python3 render2.py content.json outdir [logo.png]
Scene keys: tag, tag_color, text, hl (list of words to highlight), sub, dur, size, big (emoji-free icon text e.g. '72')
"""
import json, sys, os, subprocess, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
NAVY, NAVY2 = (7, 16, 34), (18, 36, 72)
ORANGE, GOLD, WHITE, MUTED = (224, 165, 48), (247, 201, 92), (255, 255, 255), (178, 192, 218)
INK = (9, 20, 42)
GLOWS = [(95, 62, 8), (18, 44, 110), (70, 48, 6)]
TEXTURE = "lines"
THEMES = {
  "midnight": dict(bg1=(7,16,34), bg2=(18,36,72), text=(255,255,255), muted=(178,192,218), accent=(224,165,48), gold=(247,201,92), ink=(9,20,42), glows=[(95,62,8),(18,44,110),(70,48,6)], texture="lines"),
  "ivory":    dict(bg1=(250,246,236), bg2=(236,226,204), text=(14,28,56), muted=(88,98,120), accent=(14,28,56), gold=(186,132,24), ink=(247,206,110), glows=[(0,0,0),(0,0,0),(0,0,0)], texture="dots"),
  "onyx":     dict(bg1=(6,6,8), bg2=(26,22,16), text=(255,255,255), muted=(190,180,160), accent=(224,165,48), gold=(240,196,90), ink=(10,10,12), glows=[(90,60,10),(30,24,10),(60,40,6)], texture="none"),
  "emerald":  dict(bg1=(4,32,30), bg2=(10,66,58), text=(255,255,255), muted=(170,210,198), accent=(224,170,56), gold=(247,205,100), ink=(4,32,30), glows=[(80,60,10),(0,70,60),(50,40,6)], texture="lines"),
  "burgundy": dict(bg1=(40,8,18), bg2=(86,18,36), text=(255,255,255), muted=(220,180,186), accent=(226,170,60), gold=(248,206,106), ink=(40,8,18), glows=[(100,60,10),(90,10,30),(60,40,6)], texture="dots"),
}
def set_theme(name):
    global NAVY, NAVY2, WHITE, MUTED, ORANGE, GOLD, INK, GLOWS, TEXTURE
    t = THEMES[name]
    NAVY, NAVY2, WHITE, MUTED, ORANGE, GOLD, INK = t["bg1"], t["bg2"], t["text"], t["muted"], t["accent"], t["gold"], t["ink"]
    GLOWS, TEXTURE = t["glows"], t["texture"]
    TAGS["orange"] = TAGS["gold"] = ORANGE
TAGS = {"red": (235, 64, 74), "green": (38, 196, 128), "orange": (224, 165, 48), "gold": (224, 165, 48), "blue": (66, 135, 245)}
FD = "/usr/share/fonts/truetype/google-fonts/"
_fc = {}
MONT = FD + "ofl/montserrat/Montserrat[wght].ttf"
def F(name, size):
    k = (name, size)
    if k not in _fc:
        f = ImageFont.truetype(MONT, size); f.set_variation_by_name(name); _fc[k] = f
    return _fc[k]
XB, B, SB, R = b"ExtraBold", b"Bold", b"SemiBold", b"Medium"
LOGO = None
HANDLE = "@phoenix_financial_partners"

def ease_out(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3
def ease_back(t):
    t = max(0, min(1, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def make_bg():
    bw, bh = W + 240, H + 240
    img = Image.new("RGB", (bw, bh))
    d = ImageDraw.Draw(img)
    for y in range(bh):
        t = y / bh
        d.line([(0, y), (bw, y)], fill=tuple(int(NAVY[i] + (NAVY2[i] - NAVY[i]) * t) for i in range(3)))
    glow = Image.new("RGB", (bw, bh), (0, 0, 0)); g = ImageDraw.Draw(glow)
    for (cx, cy, r), col in zip([(bw - 80, bh - 260, 600), (80, 380, 420), (bw - 200, 500, 240)], GLOWS):
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    from PIL import ImageChops
    img = ImageChops.add(img, glow)
    # subtle diagonal lines texture
    tex = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); td = ImageDraw.Draw(tex)
    tc = (255, 255, 255, 7) if sum(NAVY) < 300 else (14, 28, 56, 10)
    if TEXTURE == "lines":
        for x in range(-bh, bw, 46):
            td.line([(x, 0), (x + bh, bh)], fill=tc, width=2)
    elif TEXTURE == "dots":
        for yy in range(0, bh, 40):
            for xx in range((yy // 40 % 2) * 20, bw, 40):
                td.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(tc[0], tc[1], tc[2], tc[3] * 2))
    img = img.convert("RGBA"); img.alpha_composite(tex)
    return img

def header(img):
    d = ImageDraw.Draw(img)
    x = 90
    if LOGO is not None:
        lg = HEADER_LOGO
        img.alpha_composite(lg, (x, 100 + (130 - lg.height) // 2)); x += lg.width + 22
    else:
        d.ellipse([x, 128, x + 74, 202], fill=ORANGE); d.text((x + 37, 165), "P", font=F(XB, 46), fill=WHITE, anchor="mm"); x += 96
    d.text((x, 128), "PHOENIX", font=F(XB, 42), fill=GOLD)
    d.text((x, 176), "FINANCIAL PARTNERS", font=F(SB, 24), fill=WHITE)

def layout_words(text, font, maxw):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    space = d.textlength(" ", font=font)
    lines, cur, curw = [], [], 0
    for w in text.split():
        ww = d.textlength(w, font=font)
        if cur and curw + space + ww > maxw:
            lines.append(cur); cur, curw = [], 0
        cur.append((w, ww)); curw += (space if len(cur) > 1 else 0) + ww
    if cur: lines.append(cur)
    return lines, space

_wc = {}
def word_img(w, font, color, hl):
    k = (w, id(font), color, hl)
    if k in _wc: return _wc[k]
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    bbox = d.textbbox((0, 0), w, font=font)
    pad = 18
    im = Image.new("RGBA", (bbox[2] + pad * 2, int(font.size * 1.35) + pad), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    if hl:
        dd.rounded_rectangle([pad - 12, int(font.size * 0.18), bbox[2] + pad + 12, int(font.size * 1.25)], radius=18, fill=ORANGE + (255,))
    dd.text((pad, 0), w, font=font, fill=INK if hl else color)
    _wc[k] = im
    return im

def draw_scene(scene, t, base):
    """t=None -> final state."""
    img = base.copy()
    d = ImageDraw.Draw(img)
    maxw = W - 190
    y = scene.get("y") or (840 if (scene.get("logo") and LOGO is not None) else None)
    size = scene.get("size", 96)
    mf = F(XB, size)
    lines, space = layout_words(scene["text"], mf, maxw)
    lh = int(size * 1.22)
    blocks_h = (110 if scene.get("tag") else 0) + (scene.get("big") and 330 or 0) + lh * len(lines)
    sub_lines = []
    if scene.get("sub"):
        sf = F(SB, 48); sub_lines = layout_words(scene["sub"], sf, maxw)[0]
        blocks_h += 50 + 64 * len(sub_lines)
    if y is None: y = max(330, (H - blocks_h) // 2 - 60)
    T = 99 if t is None else t
    # tag pill
    if scene.get("tag"):
        p = ease_back(T / 0.35)
        col = TAGS[scene.get("tag_color", "orange")]
        tf = F(XB, 42); tw = d.textlength(scene["tag"], font=tf)
        w_ = int((tw + 70) * min(1, max(0, p)))
        if w_ > 20:
            d.rounded_rectangle([95, y, 95 + w_, y + 82], radius=41, fill=col)
            if p > 0.8: d.text((130, y + 41), scene["tag"], font=tf, fill=INK if scene.get("tag_color", "orange") in ("orange", "gold") else (255, 255, 255), anchor="lm")
        y += 110
    if scene.get("big"):
        p = ease_back((T - 0.15) / 0.45)
        if p > 0:
            bf = F(XB, int(300 * max(0.3, p)))
            d.text((95, y + 150), scene["big"], font=bf, fill=GOLD, anchor="lm")
        y += 330
    hl = set(x.lower().strip(".,!?\"'") for x in scene.get("hl", []))
    k = 0
    for li, line in enumerate(lines):
        x = 95
        for (w, ww) in line:
            start = 0.25 + k * 0.09
            p = ease_back((T - start) / 0.32)
            is_hl = w.lower().strip(".,!?\"'") in hl
            if p > 0:
                im = word_img(w, mf, GOLD if False else WHITE, is_hl)
                s = 0.6 + 0.4 * min(p, 1.08)
                if abs(s - 1) > 0.01:
                    im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
                else:
                    im2 = im
                a = min(1, max(0, (T - start) / 0.15))
                if a < 1:
                    im2 = im2.copy(); im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
                cx, cy = x + ww / 2, y + li * lh + size * 0.6
                img.alpha_composite(im2, (int(cx - im2.width / 2 + (18 * s - 18) * 0), int(cy - im2.height / 2 + 8)))
            x += ww + space; k += 1
    y += lh * len(lines) + 50
    if sub_lines:
        st = 0.35 + k * 0.09
        a = ease_out((T - st) / 0.4)
        if a > 0:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            sf = F(SB, 48)
            for j, ln in enumerate(sub_lines):
                pass
            for j, ln in enumerate(sub_lines):
                ld.text((95, y + j * 64 + int((1 - a) * 30)), " ".join(w for w, _ in ln), font=sf, fill=MUTED + (int(255 * a),))
            img.alpha_composite(layer)
    y_end = y + 64 * len(sub_lines)
    if scene.get("logo") and LOGO is not None:
        p = ease_out((T - 0.1) / 0.6)
        if p > 0:
            fl = FULL_LOGO.copy(); fl.thumbnail((int(400 * (0.85 + 0.15 * p)),) * 2, Image.LANCZOS)
            fl.putalpha(fl.getchannel("A").point(lambda v: int(v * p)))
            img.alpha_composite(fl, (int(W / 2 - fl.width / 2), 540 - fl.height // 2))
    if scene.get("cta"):
        st = 0.5 + k * 0.09
        p = ease_back((T - st) / 0.4)
        if p > 0:
            cf = F(XB, 52); tw = d.textlength(scene["cta"], font=cf)
            bw, bh = (tw + 120) * min(p, 1.05), 128 * min(p, 1.05)
            cx, cy = W / 2, max(1440, y_end + 110)
            d.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=64, fill=ORANGE)
            if p > 0.7: d.text((cx, cy), scene["cta"], font=cf, fill=INK, anchor="mm")
    return img

def frame_base(bg, ts, total):
    ox = int(120 + 100 * math.sin(ts / total * math.pi * 2))
    oy = int(120 + 80 * math.cos(ts / total * math.pi * 2))
    img = bg.crop((ox, oy, ox + W, oy + H))
    header(img)
    d = ImageDraw.Draw(img)
    d.text((95, H - 360), "Educational only. Not financial advice.", font=F(R, 28), fill=MUTED + (190,))
    return img

def render_reel(reel, path, bg):
    scenes = reel["scenes"]; durs = [s.get("dur", 3.5) for s in scenes]; total = sum(durs)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(int(total * FPS)):
        ts = fi / FPS; acc, si = 0, 0
        while si < len(scenes) - 1 and ts >= acc + durs[si]: acc += durs[si]; si += 1
        st = ts - acc
        base = frame_base(bg, ts, total)
        img = draw_scene(scenes[si], st, base)
        # scene fade-out last 0.2s
        rem = durs[si] - st
        d = ImageDraw.Draw(img)
        # progress segments
        x0 = 95; segw = (W - 190 - (len(scenes) - 1) * 12) / len(scenes)
        for i in range(len(scenes)):
            fill = 1 if i < si else (st / durs[si] if i == si else 0)
            d.rounded_rectangle([x0, 70, x0 + segw, 78], radius=4, fill=WHITE + (60,))
            if fill > 0: d.rounded_rectangle([x0, 70, x0 + segw * fill, 78], radius=4, fill=ORANGE)
            x0 += segw + 12
        if rem < 0.18 and si < len(scenes) - 1:
            dark = Image.new("RGBA", (W, H), NAVY + (int(255 * (1 - rem / 0.18) * 0.85),)); img.alpha_composite(dark)
        pr.stdin.write(img.convert("RGB").tobytes())
    pr.stdin.close(); pr.wait()

def render_story(story, path, bg):
    base = frame_base(bg, 0, 1)
    img = draw_scene(story, None, base)
    d = ImageDraw.Draw(img)
    d.text((W / 2, H - 250), HANDLE, font=F(SB, 34), fill=WHITE, anchor="mm")
    img.convert("RGB").save(path, quality=92)

if __name__ == "__main__":
    data = json.load(open(sys.argv[1])); out = sys.argv[2]
    if len(sys.argv) > 3 and os.path.exists(sys.argv[3]):
        LOGO = Image.open(sys.argv[3]).convert("RGBA")
        HEADER_LOGO = LOGO.copy(); HEADER_LOGO.thumbnail((140, 130), Image.LANCZOS)
        FULL_LOGO = Image.open(os.path.join(os.path.dirname(sys.argv[3]) or ".", "logo_full.png")).convert("RGBA")
    os.makedirs(out, exist_ok=True)
    TOPIC_THEME = {
        "protection": "burgundy",   # life insurance, family what-ifs, final expense, beneficiaries
        "saving": "emerald",        # emergency fund, budgeting, pay yourself first
        "debt": "onyx",             # debt payoff, credit cards, credit score
        "growth": "midnight",       # rule of 72, compound interest, retirement, investing basics
        "general": "ivory",         # free check-up CTA, quick quizzes, seasonal/general tips
    }
    _bgs = {}
    def bg_for(item):
        th = item.get("theme") or TOPIC_THEME.get(item.get("category", "general"), "ivory")
        set_theme(th)
        if th not in _bgs: _bgs[th] = make_bg()
        return _bgs[th]
    only = os.environ.get("ONLY")
    for r in data.get("reels", []):
        if only and only not in r["id"]: continue
        render_reel(r, os.path.join(out, r["id"] + ".mp4"), bg_for(r))
    for s in data.get("stories", []):
        if only and only not in s["id"]: continue
        render_story(s, os.path.join(out, s["id"] + ".jpg"), bg_for(s))
