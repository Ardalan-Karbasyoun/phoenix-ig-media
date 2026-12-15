#!/usr/bin/env python3
"""Reel cover maker (Ardalan, Dec 14, 2026: "the thumbnails are terrible, make them very catchy").

python3 engine/thumbnail.py SOURCE OUT.jpg --text "HE TRACKED EVERY PENNY AT 16" --gold "EVERY PENNY" [--name "JOHN D. ROCKEFELLER"] [--at 3.5]

SOURCE is the built Reel .mp4 (a frame is taken at --at seconds, default: 1 s into scene 2, pass it from the spec)
or a .png frame. The cover is 1080x1920. Everything important sits inside the middle 1080x1350, because the
Instagram profile grid crops covers to 4:5 (and to 3:4 in the newer grid).
Rules: 3 to 6 words, ALL CAPS, one gold phrase (the number or the twist), the character's face big, no dollar
sign graphics or money piles (WFG), no dashes.
"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'Anton-Regular.ttf')
POP = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
GOLD, WHITE, INK = (255, 200, 61), (255, 255, 255), (12, 12, 16)
W, H = 1080, 1920
SAFE_TOP, SAFE_BOT = 285, 1635


def grab(src, at):
    if src.lower().endswith(('.png', '.jpg', '.jpeg')):
        return Image.open(src).convert('RGB')
    tmp = tempfile.mktemp(suffix='.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(at), '-i', src, '-frames:v', '1', tmp], check=True)
    return Image.open(tmp).convert('RGB')


def wrap(words, font, maxw, draw):
    lines, cur = [], []
    for w in words:
        t = ' '.join(cur + [w])
        if cur and draw.textlength(t, font=font) > maxw:
            lines.append(cur); cur = [w]
        else:
            cur.append(w)
    if cur: lines.append(cur)
    return lines


def make(src, out, text, gold='', name='', at=3.5, zoom=1.7, head_x=0.5, head_y=0.478):
    fr = grab(src, at).resize((W, H))
    # Zoom on the character so the face reads at thumbnail size: the head (head_x, head_y as a share of the frame)
    # lands at y=1230 on the cover, below the words and inside the 4:5 grid crop.
    cw, ch = int(W / zoom), int(H / zoom)
    hx, hy = int(W * head_x), int(H * head_y)
    left = max(0, min(W - cw, hx - cw // 2)); top = max(0, min(H - ch, hy - int(1230 / zoom)))
    box = (left, top)
    bg = fr.crop((box[0], box[1], box[0] + cw, box[1] + ch)).resize((W, H), Image.LANCZOS)
    bg = ImageEnhance.Contrast(ImageEnhance.Color(bg).enhance(1.25)).enhance(1.12)
    # Blur away anything above the head (frame captions, labels) so only the words and the face read.
    soft = bg.filter(ImageFilter.GaussianBlur(48))
    m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
    for y in range(H):
        md.line([(0, y), (W, y)], fill=255 if y < 930 else max(0, int(255 * (1 - (y - 930) / 140))))
    bg = Image.composite(soft, bg, m)
    # Dark band behind the words so they pop on any background.
    shade = Image.new('L', (W, H), 0); d = ImageDraw.Draw(shade)
    for y in range(H):
        a = 0
        if y < 1000: a = int(200 * (1 - max(0, y - 760) / 240)) if y > 760 else 200
        d.line([(0, y), (W, y)], fill=a)
    bg = Image.composite(Image.new('RGB', (W, H), INK), bg, shade)
    im = bg.copy(); dr = ImageDraw.Draw(im)
    words = text.upper().replace('—', ' ').replace('–', ' ').split()
    gold_words = set(gold.upper().split())
    size = 190
    while size > 90:
        f = ImageFont.truetype(FONT, size)
        lines = wrap(words, f, W - 120, dr)
        if len(lines) <= 3: break
        size -= 10
    lh = int(size * 1.08)
    y = SAFE_TOP + 40 + (60 if name else 0)
    if name:
        pf = ImageFont.truetype(POP, 46); tw = dr.textlength(name.upper(), font=pf)
        x0 = (W - tw) / 2 - 34
        dr.rounded_rectangle([x0, SAFE_TOP - 10, x0 + tw + 68, SAFE_TOP + 66], radius=38, fill=GOLD)
        dr.text((W / 2, SAFE_TOP + 28), name.upper(), font=pf, fill=INK, anchor='mm')
        y = SAFE_TOP + 110
    for ln in lines:
        lw = sum(dr.textlength(w + ' ', font=f) for w in ln) - dr.textlength(' ', font=f)
        x = (W - lw) / 2
        for w in ln:
            col = GOLD if w.strip('.,!?') in gold_words else WHITE
            dr.text((x, y), w, font=f, fill=col, stroke_width=max(6, size // 18), stroke_fill=INK)
            x += dr.textlength(w + ' ', font=f)
        y += lh
    im.save(out, 'JPEG', quality=88)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--text', required=True); ap.add_argument('--gold', default='')
    ap.add_argument('--name', default=''); ap.add_argument('--at', type=float, default=3.5)
    ap.add_argument('--zoom', type=float, default=1.7)
    ap.add_argument('--head-x', type=float, default=0.5, help='head position in the frame, share of width')
    ap.add_argument('--head-y', type=float, default=0.478, help='head position in the frame, share of height')
    a = ap.parse_args()
    print(make(a.src, a.out, a.text, a.gold, a.name, a.at, a.zoom, a.head_x, a.head_y))
