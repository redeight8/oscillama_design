import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SP = "/tmp/claude-0/-home-user/ad31ff4a-ab30-53fc-9063-863d76c37ac0/scratchpad"
FD = SP + "/fonts/"
SERIF_I = FD + "f1.ttf"
SERIF = FD + "f2.ttf"
GROT_L = FD + "f3.ttf"
GROT_B = FD + "f4.ttf"
MONO = FD + "f5.ttf"
JB = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"

W, H = 1080, 1350
random.seed(7); np.random.seed(7)

src = Image.open(SP + "/drive/15.png").convert("RGB")
# crop 3:4 -> 4:5, keep the top (blue circle) and lose a bit of torso
cw, ch = src.size
nh = int(cw * 5 / 4)
y0 = 30
base = src.crop((0, y0, cw, y0 + nh)).resize((W, H), Image.LANCZOS)
S = W / cw
def P(x, y):  # full-res coords -> canvas coords
    return (x * S, (y - y0) * S)

HALO_C = P(646, 702); HALO_R = 405 * S
BLUE_C = P(1384, 237); BLUE_R = 170 * S

def grain(img, amt=18):
    a = np.asarray(img).astype(np.int16)
    n = np.random.normal(0, amt, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype(np.uint8))

def text_mask(txt, font_path, size, tracking=0):
    f = ImageFont.truetype(font_path, size)
    # measure per-char for tracking
    widths = [f.getlength(c) for c in txt]
    tw = int(sum(widths) + tracking * (len(txt) - 1)) + size
    asc, desc = f.getmetrics()
    m = Image.new("L", (tw, asc + desc + size // 4), 0)
    d = ImageDraw.Draw(m)
    x = size // 2
    for c, w in zip(txt, widths):
        d.text((x, size // 8), c, font=f, fill=255)
        x += w + tracking
    bb = m.getbbox()
    return m.crop(bb)

def paste_color(img, mask, xy, color, mode="normal", opacity=1.0):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    full = Image.new("L", img.size, 0)
    full.paste(mask, (int(xy[0]), int(xy[1])))
    full = full.point(lambda v: int(v * opacity))
    col = Image.new("RGB", img.size, color)
    if mode == "normal":
        return Image.composite(col, img, full)
    if mode == "screen":
        blended = ImageChops.screen(img, col)
    elif mode == "difference":
        blended = ImageChops.difference(img, col)
    elif mode == "multiply":
        blended = ImageChops.multiply(img, col)
    return Image.composite(blended, img, full)

def small(img, txt, xy, size=17, color=(235, 225, 230), font=JB, anchor="la", tracking=0):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(font, size)
    if tracking:
        x, y = xy
        for c in txt:
            d.text((x, y), c, font=f, fill=color, anchor=anchor)
            x += f.getlength(c) + tracking
    else:
        d.text(xy, txt, font=f, fill=color, anchor=anchor)

OFF = (236, 228, 232)

# ---------------------------------------------------------------- A. granular slicing
def study_granular():
    img = base.copy()
    m = text_mask("talhr", SERIF_I, 560, tracking=-10)
    mw, mh = m.size
    scale = (W * 1.02) / mw
    m = m.resize((int(mw * scale), int(mh * scale)), Image.LANCZOS)
    mw, mh = m.size
    out = Image.new("L", (W, mh), 0)
    a = np.asarray(m)
    y = 0
    while y < mh:
        h = random.choice([1, 2, 2, 3, 4, 6])
        strip = Image.fromarray(a[y:y + h])
        t = y / mh
        dx = math.sin(t * math.pi * 3.0) * 22 * (0.2 + t) + random.gauss(0, 4)
        if random.random() < 0.035:
            dx += random.choice([-1, 1]) * random.uniform(60, 180)
        if random.random() < 0.12:
            strip = strip.point(lambda v: v // 3)  # dropped grain
        out.paste(strip, (int((W - mw) / 2 + dx), y), strip)
        y += h
    yy = int(H * 0.60)
    img = paste_color(img, out, (-9, yy), (255, 40, 60), "screen", 0.8)
    img = paste_color(img, out, (9, yy + 2), (60, 90, 255), "screen", 0.8)
    img = paste_color(img, out, (0, yy), OFF, "normal", 0.88)
    img = grain(img, 12)
    small(img, "oscillama", (48, 52), 20, OFF)
    small(img, "26.11", (W - 48, 52), 20, OFF, anchor="ra")
    small(img, "ep — em todas as plataformas", (48, H - 52), 15, OFF, anchor="ls")
    return img

# ---------------------------------------------------------------- B. orbit
def text_on_circle(img, txt, c, r, size, font, color, start_deg=-90, spacing=1.0, outward=True):
    f = ImageFont.truetype(font, size)
    circ = 2 * math.pi * r
    ang = math.radians(start_deg)
    for ch in txt:
        w = f.getlength(ch) * spacing
        da = w / r
        a = ang + da / 2
        g = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(g).text((size, size), ch, font=f, fill=255, anchor="mm")
        rot = -math.degrees(a) - 90 if outward else -math.degrees(a) + 90
        g = g.rotate(rot, resample=Image.BICUBIC)
        x = c[0] + r * math.cos(a) - size
        y = c[1] + r * math.sin(a) - size
        col = Image.new("RGB", g.size, color)
        img.paste(col, (int(x), int(y)), g)
        ang += da

def study_orbit():
    img = base.copy()
    phrase = "oscillama · talhr · 26.11 · "
    f = ImageFont.truetype(JB, 15)
    r = HALO_R * 1.02
    unit = sum(f.getlength(c) * 1.35 for c in phrase)
    reps = int(2 * math.pi * r // unit)
    phrase_full = phrase * reps
    text_on_circle(img, phrase_full, HALO_C, r, 15, JB, OFF, start_deg=-90, spacing=1.35)
    small(img, "talhr", (W - 48, 70), 34, OFF, font=SERIF_I, anchor="ra")
    img = grain(img, 10)
    small(img, "26 · 11 · 2026", (48, H - 52), 15, OFF, anchor="ls")
    small(img, "felipe couto", (W - 48, H - 52), 15, OFF, anchor="rs")
    return img

# ---------------------------------------------------------------- C. waveform letters
def study_wave():
    img = base.copy()
    word = "oscillama"
    size = 150
    f = ImageFont.truetype(SERIF, size)
    n = len(word)
    top, bot = 110, H - 150
    step = (bot - top) / (n - 1)
    cx = W * 0.18
    for i, ch in enumerate(word):
        y = top + i * step
        x = cx + math.sin(i / (n - 1) * math.pi * 2.2) * 70
        g = Image.new("L", (size * 2, size * 2), 0)
        ImageDraw.Draw(g).text((size, size), ch, font=f, fill=255, anchor="mm")
        # each letter echoes (delay line) — fading copies to the right
        for k in range(6, -1, -1):
            op = 1.0 if k == 0 else 0.13 * (1 - k / 7)
            dx = k * 26 * (1 + math.sin(i))
            img = paste_color(img, g, (x - size + dx, y - size), OFF, "screen" if k else "normal", op)
    img = grain(img, 12)
    small(img, "talhr", (W - 48, 70), 34, OFF, font=SERIF_I, anchor="ra")
    small(img, "ep  ·  26.11", (W - 48, 112), 15, OFF, anchor="ra")
    return img

# ---------------------------------------------------------------- D. time-stretch / slit
def study_stretch():
    img = base.copy()
    m = text_mask("talhr", SERIF_I, 210)
    mw, mh = m.size
    x0, yb = 70, int(H * 0.80)
    a = np.asarray(m)
    # cut at a column inside the 'h' and stretch that single column to the right edge
    cut = int(mw * 0.86)
    left = Image.fromarray(a[:, :cut])
    col = Image.fromarray(a[:, cut:cut + 1]).resize((W - (x0 + cut), mh), Image.NEAREST)
    # make the stretch flicker: random row dropout = grain
    ca = np.asarray(col).copy().astype(np.float32)
    rows = np.random.rand(mh) < 0.25
    ca[rows] *= 0.25
    fade = np.linspace(1, 0.35, ca.shape[1])[None, :]
    col = Image.fromarray((ca * fade).astype(np.uint8))
    full = Image.new("L", (W, mh), 0)
    full.paste(left, (x0, 0)); full.paste(col, (x0 + cut, 0))
    img = paste_color(img, full, (0, yb - mh), OFF, "normal", 0.92)
    img = grain(img, 12)
    small(img, "oscillama", (x0 + 6, yb + 26), 17, OFF)
    small(img, "26.11", (W - 48, yb + 26), 17, OFF, anchor="ra")
    return img

if __name__ == "__main__":
    out = SP + "/out"
    import os; os.makedirs(out, exist_ok=True)
    for name, fn in [("A_granular", study_granular), ("B_orbita", study_orbit),
                     ("C_onda", study_wave), ("D_esticar", study_stretch)]:
        im = fn()
        im.save(f"{out}/{name}.png")
        im.resize((540, 675), Image.LANCZOS).save(f"{out}/{name}_prev.jpg", quality=85)
    print("done")
