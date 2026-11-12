"""oscillama — talhr · protótipos de loop (gif/mp4)
uso: python3 -I loops.py <pasta_das_fotos> <pasta_saida> <pasta_letterings>
"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PHOTOS, OUT, LET = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1350
FPS = 12
OFF = np.array([236, 228, 232], np.float32)
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
rng = np.random.default_rng(11)

# ------------------------------------------------------------------ material
def load(name, bias=0.3):
    im = Image.open(f"{PHOTOS}/{name}.png").convert("RGB")
    w, h = im.size
    nh = int(w * 5 / 4)
    if nh <= h:
        y = int((h - nh) * bias); im = im.crop((0, y, w, y + nh))
    else:
        nw = int(h * 4 / 5); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32)

def lettering(name, width):
    m = Image.open(f"{LET}/lettering_{name}.png")
    s = width / m.size[0]
    m = m.resize((int(m.size[0] * s), int(m.size[1] * s)), Image.LANCZOS)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255

def mono_mask(lines):
    """lines: list of (text, (x,y), anchor, size) -> alpha mask"""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for t, xy, anc, sz in lines:
        d.text(xy, t, font=ImageFont.truetype(MONO, sz), fill=255, anchor=anc)
    return np.asarray(m).astype(np.float32) / 255

# ------------------------------------------------------------------ efeitos / overlays
def over(img, mask, x, y, color=OFF, op=1.0):
    """pinta a máscara (0-1) na posição x,y"""
    h, w = mask.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return img
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + color * m
    return img

def fx_grain(img, amt=14):
    return img + rng.normal(0, amt, (H, W, 1)).astype(np.float32)

def fx_rgb_split(img, dx, dy=0):
    """separa vermelho e azul em direções opostas — a paleta da capa"""
    o = img.copy()
    o[..., 0] = np.roll(img[..., 0], (dy, dx), (0, 1))
    o[..., 2] = np.roll(img[..., 2], (-dy, -dx), (0, 1))
    return o

def fx_scanlines(img, period=3, strength=0.18, phase=0):
    rows = ((np.arange(H) + phase) % period == 0).astype(np.float32)[:, None, None]
    return img * (1 - strength * rows)

def fx_vignette(img, k=0.55):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return img * (1 - k * np.clip(r - 0.55, 0, 1)[..., None])

_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
def fx_orbit_light(img, t, color, r=260, orbit=330, cx=W / 2, cy=H * 0.42, phase=0.0, amt=0.55):
    """luz difusa girando em órbita (o halo / a lua azul das fotos), em modo screen"""
    a = 2 * math.pi * t + phase
    x = cx + orbit * math.cos(a); y = cy + orbit * 0.6 * math.sin(a)
    g = np.exp(-(((_XX - x) ** 2 + (_YY - y) ** 2) / (2 * r * r)))[..., None] * amt
    c = np.array(color, np.float32)
    return 255 - (255 - img) * (255 - c * g) / 255

def fx_echo(img, prev, amt=0.35):  # (substituído pelo Shutter)
    """delay visual: soma o quadro anterior"""
    return img if prev is None else img * (1 - amt) + prev * amt

class Shutter:
    """obturador lento: cada quadro é a soma de exposições anteriores.
    o que fica parado continua nítido; o que se move vira fantasma/rastro."""
    def __init__(self, keep=0.6): self.keep, self.acc = keep, None
    def __call__(self, f):
        self.acc = f.copy() if self.acc is None else self.acc * self.keep + f * (1 - self.keep)
        return self.acc.copy()

def fx_light_trail(img, length, axis=1, gain=1.0, thresh=110):
    """rastro de luz: as áreas claras arrastam numa direção (lighten), como exposição longa"""
    L = int(abs(length))
    if L < 2: return img
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=axis)
    sh = np.roll(c, L, axis=axis)
    if axis == 1: sh[:, :L] = 0
    else: sh[:L] = 0
    smear = (c - sh) / L
    if length < 0: smear = np.flip(smear, axis)  # direção oposta (aproximação)
    return np.maximum(img, smear * gain + img * 0.0)

def strips(seed, minh=2, maxh=9):
    r = np.random.default_rng(seed); out = []; y = 0
    while y < H:
        h = int(r.choice([minh, 2, 3, 4, 6, maxh])); out.append((y, min(H, y + h))); y += h
    return out

def fx_granular_mix(A, B, p, strips_, seed, amp=110):
    """transição em tiras: cada tira troca de foto num instante diferente (onda + ruído),
    e escorrega na horizontal perto do instante da troca — um sampler granular de imagem"""
    r = np.random.default_rng(seed)
    out = np.empty_like(A)
    ph = r.uniform(0, 6.28)
    for (y0, y1) in strips_:
        yc = (y0 + y1) / 2 / H
        th = 0.5 + 0.36 * math.sin(yc * math.pi * 3 + ph) + r.normal(0, 0.05)
        th = min(0.95, max(0.05, th))
        src = B if p > th else A
        d = int(amp * math.exp(-((p - th) / 0.07) ** 2) * (1 if r.random() > 0.5 else -1))
        out[y0:y1] = np.roll(src[y0:y1], d, 1) if d else src[y0:y1]
    return out

# ------------------------------------------------------------------ export
def export(name, frames, fps=FPS):
    mp4 = f"{OUT}/{name}.mp4"; gif = f"{OUT}/{name}.gif"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "16",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                    "scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=4", gif], check=True)
    print(name, os.path.getsize(gif) // 1024, "KB gif,", os.path.getsize(mp4) // 1024, "KB mp4")

TALHR = lettering("talhr", 380)
OSC = lettering("oscillama", 330)
CORNERS = mono_mask([("oscillama", (48, H - 52), "ls", 17), ("26.11", (W - 48, H - 52), "rs", 17)])

# ------------------------------------------------------------------ 1. grãos
def loop_graos():
    seq = [("15", .02), ("10", .25), ("11", .3), ("12", .3), ("08", .3), ("01", .35)]
    imgs = [load(n, b) for n, b in seq]
    HOLD, TR = 9, 15
    frames = []
    for i in range(len(imgs)):
        A, B = imgs[i], imgs[(i + 1) % len(imgs)]
        st = strips(i)
        for k in range(HOLD): frames.append(A)
        for k in range(TR): frames.append(fx_granular_mix(A, B, (k + 1) / (TR + 1), st, seed=100 + i))
    sh = Shutter(0.62)
    out = []
    n = len(frames)
    for rep in range(2):  # 1ª volta só aquece o obturador -> loop sem emenda
        for k, f in enumerate(frames):
            t = k / n
            f = fx_light_trail(f, 70 + 60 * math.sin(2 * math.pi * t * 3), axis=1, gain=0.9)
            f = over(f.copy(), TALHR, 64, H - 52 - 60 - TALHR.shape[0])
            f = sh(f)
            if rep == 1:
                f = fx_grain(f, 13)
                f = over(f, CORNERS, 0, 0)
                out.append(f)
    export("01_graos", out)

# ------------------------------------------------------------------ 2. esticar
def loop_esticar():
    base = load("15", .02)
    N = 60
    m = lettering("talhr", 520)
    mh, mw = m.shape
    cut = int(mw * 0.80)
    col = m[:, cut:cut + 3].mean(1)
    x0, yb = 70, int(H * 0.83)
    rowph = np.random.default_rng(3).uniform(0, 6.28, mh)
    out = []
    sh = Shutter(0.55)
    for kk in range(2 * N):  # 1ª volta aquece o obturador
        k = kk % N
        t = k / N
        f = base.copy()
        # zoom lento e respirado
        s = 1 + 0.025 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
        if s > 1.0005:
            im = Image.fromarray(f.astype(np.uint8)).resize((int(W * s), int(H * s)), Image.BILINEAR)
            ox, oy = (im.size[0] - W) // 2, (im.size[1] - H) // 2
            f = np.asarray(im.crop((ox, oy, ox + W, oy + H))).astype(np.float32)
        # o 'r' esticado: cada linha tem seu comprimento, oscilando como forma de onda
        Lmax = W - (x0 + cut)
        env = 0.5 - 0.5 * math.cos(2 * math.pi * t)
        lens = Lmax * env * (0.55 + 0.45 * np.sin(rowph + 2 * math.pi * t * 2))
        xs = np.arange(Lmax)[None, :]
        st = (xs < lens[:, None]).astype(np.float32) * col[:, None]
        st *= np.linspace(1, 0.35, Lmax)[None, :]
        full = np.zeros((mh, W), np.float32)
        full[:, x0:x0 + cut] = m[:, :cut]; full[:, x0 + cut:] = st
        f = over(f, full, 0, yb - mh, op=0.93)
        f = fx_light_trail(f, 40 + 30 * math.sin(2 * math.pi * t), axis=0, gain=0.7)
        f = sh(f)
        if kk < N: continue
        f = fx_scanlines(f, 3, 0.12, phase=k)
        f = fx_grain(f, 12)
        f = over(f, mono_mask([("oscillama", (x0 + 6, yb + 30), "la", 17),
                               ("26.11", (W - 48, yb + 30), "ra", 17)]), 0, 0)
        out.append(f)
    export("02_esticar", out)

# ------------------------------------------------------------------ 3. estrobo
def loop_estrobo():
    seq = [("03", .2), ("04", .2), ("06", .2), ("07", .2), ("13", .75), ("18", .75), ("09", .5), ("14", .3)]
    imgs = {n: load(n, b) for n, b in seq}
    order = ["03", "04", "03", "04", "06", "07", "06", "07", "13", "18", "13", "18", "09", "14", "09", "14"]
    HOLD = 3
    N = len(order) * HOLD
    jr = np.random.default_rng(5)
    out = []
    sh = Shutter(0.58)
    TAL_S = lettering("talhr", 150)
    for kk in range(2 * N):
        k = kk % N
        t = k / N
        f = imgs[order[k // HOLD]].copy()
        if k % HOLD == 0:
            jx, jy = jr.integers(-10, 11), jr.integers(-8, 9)
        f = np.roll(f, (jy, jx), (0, 1))
        f = fx_light_trail(f, 90 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2)), axis=0, gain=0.85)
        f = over(f, OSC, 48, 48)
        f = over(f, TAL_S, W - 48 - 150, 52)
        f = sh(f)
        if kk < N: continue
        f = fx_orbit_light(f, t, (255, 30, 50), r=230, phase=0)
        f = fx_orbit_light(f, t, (40, 70, 255), r=200, phase=math.pi)
        f = fx_rgb_split(f, int(14 * math.sin(2 * math.pi * t * 4)))
        f = fx_vignette(f, 0.5)
        f = fx_grain(f, 15)
        f = over(f, mono_mask([("26.11", (W - 48, H - 52), "rs", 17)]), 0, 0)
        out.append(f)
    export("03_estrobo", out)

if __name__ == "__main__":
    which = sys.argv[4:] or ["1", "2", "3"]
    if "1" in which: loop_graos()
    if "2" in which: loop_esticar()
    if "3" in which: loop_estrobo()
