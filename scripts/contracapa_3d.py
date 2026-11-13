"""oscillama — talhr · contracapa animada (card 2), sincronizada com a capa (esticar3d.py)
- mesma órbita de câmera (20x10 px, 10 s), mesmas profundidades, mesmo obturador lento, 12 fps
- fundo com efeito 'esticar' (B) respirando; figura + olhos intactos
- o rastro do 'r' acende junto com o esticar do 'r' na capa (0-60% do ciclo)
- olhos em sequenciador: acendem um por vez num padrão rítmico
uso (da raiz do repositório):
  python3 scripts/contracapa_3d.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/animacoes/02_contracapa_3d
"""
import sys, math, textwrap, subprocess, os
import os
FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fontes")
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PHOTO, MASK, LET, OUT = sys.argv[1:5]
QUADRADO = "quadrado" in sys.argv   # carrossel 1:1 (1080x1080), na proporção da capa do EP
W, H, FPS, N = 1080, 1350, 12, 120
if QUADRADO: H = 1080
CAM = (17, 8.5)        # 15% menos que nos outros cards (pedido: balançava demais)
DEPTH = {"bg": 0.35, "subj": 1.0, "text": 1.7}
INT = 0.85
MONO_L = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")   # legibilidade: blocos em Regular (antes Light)
OFF = np.array([236, 228, 232], np.float32)
rng = np.random.default_rng(4)

def crop45(im):
    w, h = im.size
    if QUADRADO: nh = w; y0 = 520              # quadrado: a fileira de olhos no quarto de cima
    else: nh = int(w * 5 / 4); y0 = int((h - nh) * 0.35)
    return im.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)

photo = np.asarray(crop45(Image.open(PHOTO).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(MASK).convert("L"))).astype(np.float32) / 255
r, g, b = photo[..., 0], photo[..., 1], photo[..., 2]
eyes = ((r > 110) & (r > g * 1.8) & (r > b * 1.3)).astype(np.uint8) * 255
eyes = cv2.GaussianBlur(cv2.dilate(eyes, np.ones((17, 17), np.uint8)), (0, 0), 2).astype(np.float32) / 255
keep = np.maximum(alpha, eyes)

small = cv2.resize(photo.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
hole = cv2.dilate(cv2.resize(((alpha > 0.1) | (eyes > 0.1)).astype(np.uint8) * 255, (W // 3, H // 3)), np.ones((9, 9), np.uint8))
fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, hole, 15, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 8)
k3 = keep[..., None]
bg_plate = photo * (1 - k3) + fill.astype(np.float32) * k3

def shift(img, dx, dy, scale=1.0, border=cv2.BORDER_REFLECT):
    M = np.float32([[scale, 0, dx + (1 - scale) * W / 2], [0, scale, dy + (1 - scale) * H / 2]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

def stretch_env(t):
    """sincronizado com a capa: o 'r' estica de 0 a 60% do ciclo (mesma janela de capa.py)"""
    start, length = 0.0, 0.6
    u = (t - start) % 1.0
    if u >= length: return 0.0, 0.0
    u /= length
    return u, 0.5 - 0.5 * math.cos(2 * math.pi * u)

# ---------- olhos: sequenciador — acendem um por vez, num padrão rítmico, como os passos de uma bateria eletrônica
red = ((r > 90) & (r > g * 1.6) & (r > b * 1.2)).astype(np.uint8)
red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
_n, _lab, _st, _ce = cv2.connectedComponentsWithStats(red)
EYE_IDS = sorted([i for i in range(1, _n) if _st[i, cv2.CC_STAT_AREA] > 150], key=lambda i: _ce[i][0])
_soft = cv2.GaussianBlur(cv2.dilate(np.isin(_lab, EYE_IDS).astype(np.uint8) * 255, np.ones((15, 15), np.uint8)).astype(np.float32) / 255, (0, 0), 2)
photo_noeyes = cv2.inpaint(photo.astype(np.uint8), cv2.dilate(red * 255, np.ones((25, 25), np.uint8)), 15, cv2.INPAINT_TELEA).astype(np.float32)
EYES = []
for i in EYE_IDS:
    x, y, w_, h_ = _st[i, :4]
    x0, y0, x1, y1 = x - 18, y - 18, x + w_ + 18, y + h_ + 18
    EYES.append((x0, y0, photo[y0:y1, x0:x1].copy(), _soft[y0:y1, x0:x1].copy()))
SEQ_STEPS = 32                     # passos por ciclo de 10 s (~0,31 s por passo)
SEQ = [0, 3, 6, 8, 2, 9, 5, 7, 1, 4, 6, 9, 0, 2, 5, 8]
SEQ_OFF = 0.18                     # quanto sobra de um olho apagado

def subject_src(t):
    img = photo_noeyes.copy()
    on = SEQ[int(t * SEQ_STEPS) % len(SEQ)] % len(EYES)
    for j, (x0, y0, rgb, a) in enumerate(EYES):
        aa = (a * (1.0 if j == on else SEQ_OFF))[..., None]
        img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] * (1 - aa) + rgb * aa
    return img

# ---------- fundo 'esticar' animado: comprimentos de cada linha respiram com o tempo
rr = np.random.default_rng(5)
ON = np.convolve(rr.normal(0, 1, H + 40), np.ones(9) / 9, "same")[20:20 + H] > -0.05
EDGES = []
for y in range(H):
    xs = np.where(alpha[y] > 0.5)[0]
    if len(xs): EDGES.append((int(xs.min()), int(xs.max())))
    else:
        c = int(W * 0.47 + rr.normal(0, 40)); EDGES.append((c, c))
BASE_L = rr.uniform(120, 700, (H, 2))
PH = rr.uniform(0, 6.28, (H, 2))

def fx_esticar(img, t):
    out = img.copy()
    for y in np.where(ON)[0]:
        xl, xr = EDGES[y]
        osc = 0.7 + 0.3 * np.sin(PH[y] + 2 * math.pi * t)
        Ll, Lr = (INT * BASE_L[y] * osc).astype(int)
        a0 = max(0, xl - Ll)
        if xl > a0:
            k = INT * np.linspace(0.25, 1, xl - a0)[:, None]
            out[y, a0:xl] = img[y, a0:xl] * (1 - k) + img[y, max(0, xl - 4)] * k
        b1 = min(W, xr + Lr)
        if b1 > xr:
            k = INT * np.linspace(1, 0.25, b1 - xr)[:, None]
            out[y, xr:b1] = img[y, xr:b1] * (1 - k) + img[y, min(W - 1, xr + 4)] * k
    return out

def light_trail(img, L, thresh=110, gain=0.7):
    L = int(L)
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

# ---------- texto
m = Image.open(LET); sc = 520 / m.size[0]
m = m.resize((int(m.size[0] * sc), int(m.size[1] * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
let = np.asarray(m).astype(np.float32) / 255
mh, mw = let.shape; cut = int(mw * 0.86); col = let[:, cut - 1:cut + 2].mean(1)
band_top = int(H * 0.80) - mh
ARM_TOP = band_top + int(np.where(col > 0.4)[0].min())
ARM_BOT = band_top + int(np.where(col > 0.4)[0].max())
BLENS = 640 * (0.25 + 0.75 * np.random.default_rng(3).random(mh))
BPH = np.random.default_rng(3).uniform(0, 6.28, mh)
XS = np.arange(W)[None, :]

P1 = ("“talhr” parte de uma expressão informal e popular, funcionando como uma resposta "
      "que habita passado, presente e futuro.")
P2_LINES = ["no intervalo entre osciladores e samples,",
            "o primeiro registro do laboratório",
            "sonoro de oscillama cria forma."]
CONCLUSAO = ""   # removida

def static_text():
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    sl = Image.open(LET); sl = sl.resize((150, int(sl.size[1] * 150 / sl.size[0])), Image.LANCZOS)
    t.paste(255, (52, 46), sl)
    f = ImageFont.truetype(MONO_L, 23); X, CW, LEAD, GAP = 200, 620, 34, 30
    l1 = textwrap.wrap(P1, int(CW // f.getlength("m")))
    end = ARM_TOP - 34
    y = min(int(650 * 1.15), end - (len(l1) + len(P2_LINES)) * LEAD - GAP)
    if QUADRADO: y = 560                        # sem o rastro do 'r': o texto sobre o corpo
    for ln in l1: d.text((X, y), ln, font=f, fill=245, anchor="la"); y += LEAD
    y += GAP
    for ln in P2_LINES: d.text((X, y), ln, font=f, fill=215, anchor="la"); y += LEAD
    d.text((X, ARM_BOT + 40), CONCLUSAO, font=f, fill=245, anchor="la")
    return np.asarray(t).astype(np.float32) / 255
STATIC = static_text()

def text_mask(t):
    if QUADRADO: return STATIC                  # sem o rastro do 'r' no carrossel 1:1
    t2, env = stretch_env(t)
    lens = BLENS * env * (0.7 + 0.3 * np.sin(BPH + 2 * math.pi * t2 * 2))
    band = (XS < lens[:, None]) * col[:, None] * np.clip(0.35 * (1 - XS / np.maximum(lens[:, None], 1)), 0, 1)
    full = np.zeros((H, W), np.float32); full[band_top:band_top + mh] = band
    return np.maximum(STATIC, full)

def frame(t):
    cx = CAM[0] * math.cos(2 * math.pi * t); cy = CAM[1] * math.sin(2 * math.pi * t)
    breath = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    bg = shift(fx_esticar(bg_plate, t), -cx * DEPTH["bg"], -cy * DEPTH["bg"], 1.04 + 0.01 * breath)
    ss = 1.04 + 0.025 * breath
    sj = shift(subject_src(t), -cx * DEPTH["subj"], -cy * DEPTH["subj"], ss)
    sa = shift(keep, -cx * DEPTH["subj"], -cy * DEPTH["subj"], ss)[..., None]
    f = bg * (1 - sa) + sj * sa
    f = light_trail(f, 40 + 30 * math.sin(4 * math.pi * t))
    tm = shift(text_mask(t), -cx * DEPTH["text"], -cy * DEPTH["text"], border=cv2.BORDER_CONSTANT)[..., None]
    return f * (1 - tm) + OFF * tm

acc, frames = None, []
for kk in range(2 * N):
    k = kk % N; t = k / N
    f = frame(t)
    acc = f if acc is None else acc * 0.55 + f * 0.45
    if kk < N: continue
    o = acc * (1 - 0.12 * ((np.arange(H) + k) % 3 == 0)[:, None, None])
    o = o + rng.normal(0, 12, (H, W, 1))
    frames.append(np.clip(o, 0, 255).astype(np.uint8))

mp4, gif = OUT + ".mp4", OUT + ".gif"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                "scale=432:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=5", gif], check=True)
print(OUT, os.path.getsize(mp4) // 1024, "KB mp4,", os.path.getsize(gif) // 1024, "KB gif")
