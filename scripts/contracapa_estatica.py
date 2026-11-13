"""oscillama — talhr · contracapa (card 2), foto 01 — efeito só no fundo
uso (da raiz do repositório):
  python3 scripts/contracapa_estatica.py 01.png assets/mascara_01.png assets/lettering_talhr.png arte/estaticas/contracapa esticar
  (fundos: onda | esticar | graos; a versão aprovada é 'esticar')
"""
import sys, math, textwrap
import os
FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fontes")
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PHOTO, MASK, LET, OUT = sys.argv[1:5]
MODES = [m for m in sys.argv[5:] if m != "quadrado"] or ["onda", "esticar", "graos"]
INT = 0.85   # intensidade máxima do efeito de fundo (1.0 = versão anterior)
QUADRADO = "quadrado" in sys.argv   # carrossel 1:1 (1080x1080), na proporção da capa do EP
W, H = 1080, 1350
if QUADRADO: H = 1080
MONO_L = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")   # legibilidade: blocos em Regular (antes Light)
OFF = np.array([236, 228, 232], np.float32)

def crop45(im):
    w, h = im.size
    if QUADRADO: nh = w; y0 = 520              # quadrado: a fileira de olhos no quarto de cima
    else: nh = int(w * 5 / 4); y0 = int((h - nh) * 0.35)
    return im.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)

photo = np.asarray(crop45(Image.open(PHOTO).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(MASK).convert("L"))).astype(np.float32) / 255
# olhos vermelhos: protegidos do efeito
r, g, b = photo[..., 0], photo[..., 1], photo[..., 2]
eyes = ((r > 110) & (r > g * 1.8) & (r > b * 1.3)).astype(np.uint8) * 255
eyes = cv2.GaussianBlur(cv2.dilate(eyes, np.ones((17, 17), np.uint8)), (0, 0), 2).astype(np.float32) / 255
keep = np.maximum(alpha, eyes)[..., None]

# fundo sem a figura (preenchido) — base para deformar
small = cv2.resize(photo.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
hole = cv2.dilate(cv2.resize(((alpha > 0.1) | (eyes > 0.1)).astype(np.uint8) * 255, (W // 3, H // 3)), np.ones((9, 9), np.uint8))
fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, hole, 15, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 8)
bg = photo * (1 - keep) + fill.astype(np.float32) * keep

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def fx_onda(img):
    """oscilação: cada linha do fundo desloca na horizontal por uma soma de senoides"""
    y = YY[:, :1]
    dx = INT * (55 * np.sin(2 * np.pi * y / 260 + 0.7) + 22 * np.sin(2 * np.pi * y / 61 + 2.1) + 6 * np.sin(2 * np.pi * y / 13))
    return cv2.remap(img, XX + dx, YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def fx_esticar(img, seed=5):
    """a mesma linguagem do 'r': linhas do fundo esticadas a partir das bordas da silhueta"""
    rr = np.random.default_rng(seed)
    out = img.copy()
    on = np.convolve(rr.normal(0, 1, H + 40), np.ones(9) / 9, "same")[20:20 + H] > -0.05
    for y in range(H):
        if not on[y]: continue
        xs = np.where(alpha[y] > 0.5)[0]
        if len(xs):
            xl, xr = xs.min(), xs.max()
        else:
            xl = xr = int(W * 0.47 + rr.normal(0, 40))
        Ll, Lr = int(INT * rr.uniform(120, 700)), int(INT * rr.uniform(120, 700))
        a0, a1 = max(0, xl - Ll), xl
        if a1 > a0:
            k = INT * np.linspace(0.25, 1, a1 - a0)[:, None]
            out[y, a0:a1] = img[y, a0:a1] * (1 - k) + img[y, max(0, xl - 4)] * k
        b0, b1 = xr, min(W, xr + Lr)
        if b1 > b0:
            k = INT * np.linspace(1, 0.25, b1 - b0)[:, None]
            out[y, b0:b1] = img[y, b0:b1] * (1 - k) + img[y, min(W - 1, xr + 4)] * k
    return out

def fx_graos(img, seed=7):
    """sampler granular: tiras finas do fundo deslocadas"""
    rr = np.random.default_rng(seed); out = img.copy(); y = 0
    while y < H:
        h = int(rr.choice([2, 3, 4, 6, 9, 14])); d = int(INT * rr.normal(0, 70))
        out[y:y + h] = np.roll(img[y:y + h], d, 1); y += h
    return out

def light_trail(img, L, thresh=110, gain=0.7):
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

# ---------- texto: só o bloco principal + lettering pequeno + rastro do 'r' vindo da capa
m = Image.open(LET); sc = 520 / m.size[0]
m = m.resize((int(m.size[0] * sc), int(m.size[1] * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
let = np.asarray(m).astype(np.float32) / 255
mh, mw = let.shape; cut = int(mw * 0.86); col = let[:, cut - 1:cut + 2].mean(1)
band_top = int(H * 0.80) - mh
lens = 640 * (0.25 + 0.75 * np.random.default_rng(3).random(mh))
xs = np.arange(W)[None, :]
band = (xs < lens[:, None]) * col[:, None] * np.clip(0.35 * (1 - xs / lens[:, None]), 0, 1)

P1 = ("\u201ctalhr\u201d parte de uma expressão informal e popular, funcionando como uma resposta "
      "que habita passado, presente e futuro.")
# quebras manuais: a pausa principal cai nos dois-pontos, sem palavra órfã
P2_LINES = ["no intervalo entre osciladores e samples,",
            "o primeiro registro do laboratório",
            "sonoro de oscillama cria forma."]
CONCLUSAO = ""   # removida

ARM_TOP = band_top + int(np.where(col > 0.4)[0].min())
ARM_BOT = band_top + int(np.where(col > 0.4)[0].max())

def text_mask():
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    small_l = Image.open(LET); small_l = small_l.resize((150, int(small_l.size[1] * 150 / small_l.size[0])), Image.LANCZOS)
    t.paste(255, (52, 46), small_l)
    f = ImageFont.truetype(MONO_L, 23); X, CW, LEAD = 200, 620, 34
    wrap = lambda s: textwrap.wrap(s, int(CW // f.getlength("m")))
    l1, l2 = wrap(P1), P2_LINES
    GAP = 30
    # o corpo acima do rastro: termina 34 px antes dele, começando ~15% mais abaixo que antes (650 -> ~748)
    end = ARM_TOP - 34
    start = min(int(650 * 1.15), end - (len(l1) + len(l2)) * LEAD - GAP)
    if QUADRADO: start = 560                    # sem o rastro do 'r': o texto sobre o corpo
    y = start
    for ln in l1: d.text((X, y), ln, font=f, fill=245, anchor="la"); y += LEAD
    y += GAP
    for ln in l2: d.text((X, y), ln, font=f, fill=215, anchor="la"); y += LEAD
    # o rastro do 'r' separa; a conclusão vem logo abaixo dele
    yc = ARM_BOT + 40
    for i, ln in enumerate(wrap(CONCLUSAO)):
        d.text((X, yc + i * LEAD), ln, font=f, fill=245, anchor="la")
    print(f"corpo {start}..{y}; rastro {ARM_TOP}..{ARM_BOT}; conclusão {yc}")
    a = np.asarray(t).astype(np.float32) / 255
    if QUADRADO: return a                       # no carrossel 1:1 a capa animada não vem antes: sem o rastro do 'r'
    full = np.zeros((H, W), np.float32); full[band_top:band_top + mh] = band
    return np.maximum(a, full)

TM = text_mask()[..., None]
FX = {"onda": fx_onda, "esticar": fx_esticar, "graos": fx_graos, "nenhum": lambda x: x}
for mode in MODES:
    rng = np.random.default_rng(21)
    f = FX[mode](bg)
    f = f * (1 - keep) + photo * keep                 # figura e olhos intactos por cima
    f = light_trail(f, 55)
    f = f * (1 - TM) + OFF * TM
    f = f + rng.normal(0, 12, (H, W, 1))
    Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{mode}.png")
    print(mode, "ok")
