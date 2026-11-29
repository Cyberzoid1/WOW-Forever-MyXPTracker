"""Project images for XP Tracker Logger: 1280x640 social preview + 512x512 icon.
Original artwork in the addon's own UI style (no Blizzard logos or assets).

    pip install pillow
    python docs/art/make_art.py      # writes docs/images/social-preview.png and icon.png

Uses the DejaVu fonts (standard on Linux; on Windows install them or point SERIF_B/SANS/SANS_B elsewhere)."""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample, then downscale for smooth edges
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

GOLD = (255, 209, 0)
GOLD_SOFT = (214, 172, 56)
KILL = (67, 160, 74)
KILL_HI = (98, 196, 96)
QUEST = (214, 168, 31)
OTHER = (128, 110, 180)
WHITE = (240, 240, 240)
MUTED = (165, 170, 180)
PANEL = (14, 17, 24)
EDGE = (120, 104, 70)


def font(path, px):
    return ImageFont.truetype(path, int(px * S))


def gradient(w, h, top, bottom):
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im


def vignette(im, strength=0.55):
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((-w * 0.25, -h * 0.35, w * 1.25, h * 1.35), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    return Image.composite(im, Image.blend(im, dark, strength), mask)


def eff_color(score):
    stops = [(0, (158, 41, 41)), (25, (199, 107, 20)), (50, (199, 168, 26)), (100, (41, 158, 56))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if score <= b:
            t = (score - a) / (b - a)
            return tuple(int(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))
    return stops[-1][1]


def pace_bar(d, x, y, w, h, fill=0.68):
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=(30, 33, 40))
    fw = int(w * fill)
    for i in range(fw):                     # colour runs red -> green along the filled part
        c = eff_color(100 * i / w)
        d.line((x + i, y, x + i, y + h), fill=c)
    for t in (0.25, 0.5, 0.75):
        tx = x + int(w * t)
        d.line((tx, y, tx, y + h), fill=(255, 255, 255, 140), width=max(1, S))


def dashed(d, x0, x1, y, color, dash=8, gap=6, width=2):
    x = x0
    while x < x1:
        d.line((x, y, min(x + dash * S, x1), y), fill=color, width=width * S)
        x += (dash + gap) * S


def graph(d, x, y, w, h, n=26, label_font=None, seed=7):
    """Bar chart in the addon's style: kills/quests/other bars, trend line, pace lines."""
    rnd = random.Random(seed)
    top = 1.0
    rates, kinds = [], []
    for i in range(n):
        base = 0.34 + 0.16 * math.sin(i / 3.1) + 0.10 * (i / n) + rnd.uniform(-0.07, 0.07)
        kind = "kill"
        if i in (6, 19):
            base, kind = 1.4, "quest"          # quest turn-ins, capped at the top
        elif i in (11, 23):
            kind = "other"
        rates.append(max(0.06, base))
        kinds.append(kind)
    bw = w / n
    # pace lines: score 25 / 50 (target) / 75
    for score, col in ((25, (255, 255, 255, 70)), (50, GOLD + (200,)), (75, (255, 255, 255, 70))):
        ly = y + h - h * (score / 100) * 0.74
        dashed(d, x, x + w, ly, col)
        if label_font:
            lab = {25: "12h", 50: "6h", 75: "4h"}[score]
            d.text((x + w + 8 * S, ly), lab, font=label_font, anchor="lm",
                   fill=GOLD if score == 50 else MUTED)
    pts = []
    for i, r in enumerate(rates):
        bx = x + i * bw + bw * 0.12
        bh = h if r > top else r * h * 0.92
        by = y + h - bh
        col = {"kill": KILL, "quest": QUEST, "other": OTHER}[kinds[i]]
        d.rectangle((bx, by, bx + bw * 0.76, y + h), fill=col)
        if kinds[i] == "kill":                       # light top edge on kill bars
            d.rectangle((bx, by, bx + bw * 0.76, by + 2 * S), fill=KILL_HI)
        if r > top:                                  # clipped: white cap
            d.rectangle((bx - S, y, bx + bw * 0.76 + S, y + 4 * S), fill=WHITE)
    for i in range(n):                               # 4-bar moving average trend
        win = [min(rates[j], 1.0) for j in range(max(0, i - 3), i + 1)]
        avg = sum(win) / len(win)
        pts.append((x + i * bw + bw / 2, y + h - avg * h * 0.92))
    d.line(pts, fill=WHITE, width=3 * S, joint="curve")
    d.line((x, y + h, x + w, y + h), fill=(120, 120, 120), width=S)
    d.line((x, y, x, y + h), fill=(120, 120, 120), width=S)


def frame(d, box, radius):
    d.rounded_rectangle(box, radius=radius, fill=PANEL + (235,), outline=EDGE, width=2 * S)


def banner():
    W, H = 1280 * S, 640 * S
    im = vignette(gradient(W, H, (20, 26, 42), (6, 8, 13)))
    d = ImageDraw.Draw(im, "RGBA")

    # subtle diagonal glow behind the graph
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W * 0.52, H * 0.12, W * 1.05, H * 0.95), fill=(255, 190, 40, 38))
    im.paste(glow.filter(ImageFilter.GaussianBlur(90 * S)), (0, 0), glow.filter(ImageFilter.GaussianBlur(90 * S)))
    d = ImageDraw.Draw(im, "RGBA")

    # left: title block
    lx = 88 * S
    d.text((lx, 118 * S), "XP Tracker", font=font(SERIF_B, 72), fill=GOLD, anchor="ls")
    d.text((lx, 188 * S), "Logger", font=font(SERIF_B, 72), fill=GOLD_SOFT, anchor="ls")
    d.text((lx + 2 * S, 250 * S), "Leveling tracker for WoW Forever", font=font(SANS, 34), fill=WHITE, anchor="ls")
    pace_bar(d, lx, 290 * S, 540 * S, 14 * S)
    d.text((lx, 340 * S), "XP/hr  ·  pace score  ·  time to level", font=font(SANS, 25), fill=MUTED, anchor="ls")
    d.text((lx, 378 * S), "kills & quests  ·  level history", font=font(SANS, 25), fill=MUTED, anchor="ls")

    # mini top bar like in game
    bx, by = lx, 440 * S
    d.rounded_rectangle((bx, by, bx + 540 * S, by + 46 * S), radius=8 * S, fill=(0, 0, 0, 170), outline=EDGE, width=2 * S)
    f = font(SANS_B, 19)
    fm = font(SANS, 19)
    t = bx + 16 * S
    for txt, col, fnt in (("XP/hr", GOLD, f), ("  15m ", MUTED, fm), ("33.6k", GOLD, f), ("   1h ", MUTED, fm),
                          ("26.5k ", GOLD, f), ("22%", (136, 204, 255), f)):
        d.text((t, by + 23 * S), txt, font=fnt, fill=col, anchor="lm")
        t += d.textlength(txt, font=fnt)
    d.line((bx + 408 * S, by + 12 * S, bx + 408 * S, by + 34 * S), fill=(255, 255, 255, 50), width=S)
    d.text((bx + 526 * S, by + 23 * S), "L46  3h 12m", font=font(SANS, 17), fill=(140, 140, 140), anchor="rm")

    # right: graph panel
    px0, py0, px1, py1 = 690 * S, 120 * S, 1196 * S, 520 * S
    frame(d, (px0, py0, px1, py1), 14 * S)
    d.text((px0 + 24 * S, py0 + 34 * S), "XP/hr", font=font(SANS_B, 22), fill=GOLD, anchor="lm")
    d.text((px1 - 24 * S, py0 + 34 * S), "kills  ·  quests", font=font(SANS, 18), fill=MUTED, anchor="rm")
    graph(d, px0 + 34 * S, py0 + 76 * S, (px1 - px0) - 118 * S, (py1 - py0) - 112 * S,
          label_font=font(SANS, 18))
    return im.resize((1280, 640), Image.LANCZOS)


def icon():
    W = 512 * S
    im = vignette(gradient(W, W, (24, 30, 48), (7, 9, 14)), 0.45)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle((10 * S, 10 * S, W - 10 * S, W - 10 * S), radius=70 * S, outline=EDGE, width=6 * S)
    d.text((W // 2, 118 * S), "XP", font=font(SERIF_B, 120), fill=GOLD, anchor="ms")
    graph(d, 70 * S, 170 * S, W - 140 * S, 230 * S, n=14, seed=3)
    pace_bar(d, 70 * S, 430 * S, W - 140 * S, 22 * S)
    # round the corners
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, W - 1), radius=76 * S, fill=255)
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out.resize((512, 512), Image.LANCZOS)


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")
    banner().save(os.path.join(out, "social-preview.png"), optimize=True)
    icon().save(os.path.join(out, "icon.png"), optimize=True)
    print("ok")
