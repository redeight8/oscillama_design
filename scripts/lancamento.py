"""oscillama — talhr · ARTE DE LANÇAMENTO (anúncio da data), foto 11 — 4 propostas de revelação
todas abrem no escuro: as luzes piscam e pegam, como ao entrar numa sala nova. depois:
  A · a sala acende   — um "26.11" gigante aparece na parede atrás do Felipe; as ondas da foto passam por cima
  B · sintonia        — a imagem acende fora de sintonia (onda + cores separadas) e vai assentando até entrar no ar
  C · remontagem      — a imagem acende desmontada em tiras espalhadas que deslizam e se remontam
  D · janela de letras — a foto só aparece dentro de letras "talhr"; as letras esticam até revelar tudo
uso (da raiz do repositório):
  python3 scripts/lancamento.py <saida_sem_ext> A [B C D] [escala=0.5]
"""
import sys, os, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTES = os.path.join(RAIZ, "fontes")
MONO = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")
MONO_M = os.path.join(FONTES, "JetBrainsMono-Medium.ttf")
SERIF = os.path.join(FONTES, "InstrumentSerif-Regular.ttf")   # a data
OUT = sys.argv[1]
ARGS = sys.argv[2:]
SC = 1.0
for a in ARGS:
    if a.startswith("escala="): SC = float(a.split("=")[1])
MODES = [a for a in ARGS if a in "ABCD" and len(a) == 1] or list("ABCD")
STILL = "still" in ARGS
KERN = float(next((a.split("=")[1] for a in ARGS if a.startswith("kern=")), "0.42"))
DATA = next((a.split("=")[1] for a in ARGS if a.startswith("data=")), "trama")   # layout do 26/11 na proposta A
W, H = int(1080 * SC) // 2 * 2, int(1350 * SC) // 2 * 2   # pares (exigência do H.264)
FPS, T = 12, 9.0
N = int(FPS * T)
OFF = np.array([236, 228, 232], np.float32)
px = lambda v: int(round(v * SC))

# ---------------------------------------------------------------- foto 11
def crop45(im):
    w, h = im.size; nh = int(w * 5 / 4); y0 = (h - nh) // 2
    return im.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)
photo = np.asarray(crop45(Image.open(os.path.join(RAIZ, "11.png")).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(os.path.join(RAIZ, "assets", "mascara_11.png")).convert("L"))).astype(np.float32) / 255

# ---------------------------------------------------------------- luz: pisca e pega no início, corta no fim
FLICK = [0, 0, 0, 0.7, 0.05, 0, 0, 0.9, 0.15, 0, 1.0, 0.4, 1.0, 0.75, 1.0]
def luz(k):
    if k < len(FLICK): return FLICK[k]
    if k >= N - 3: return 0.0                     # corta no fim: o loop volta para o escuro
    if k == N - 4: return 0.25
    return 1.0
T_ON = len(FLICK) / FPS                            # ~1,25 s: a partir daqui a sala está acesa

def ease(u): u = min(1, max(0, u)); return 1 - (1 - u) ** 3
def smooth(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)

# ---------------------------------------------------------------- tipografia
def lettering(width):
    m = Image.open(os.path.join(RAIZ, "assets", "lettering_talhr.png"))
    s = width / m.size[0]
    m = m.resize((int(m.size[0] * s), int(m.size[1] * s)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6 * SC))
    return np.asarray(m).astype(np.float32) / 255

def canvas(): t = Image.new("L", (W, H), 0); return t, ImageDraw.Draw(t)
def arr(t): return np.asarray(t).astype(np.float32) / 255
def paste(mask, piece, x, y):
    h, w = piece.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 > x0 and y1 > y0:
        mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], piece[y0 - y:y1 - y, x0 - x:x1 - x])
    return mask

def light_trail(img, L, thresh=110, gain=0.7):
    L = max(2, int(L))
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

def shift(img, dx, dy, scale=1.0, border=cv2.BORDER_REFLECT):
    M = np.float32([[scale, 0, dx + (1 - scale) * W / 2], [0, scale, dy + (1 - scale) * H / 2]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

M_ = px(92)

# ---------------------------------------------------------------- "26" com a perna do 2 entrelaçada no 6
def _glyph(f, ch):
    b = f.getbbox(ch); w, h = b[2] - b[0], b[3] - b[1]
    g = Image.new("L", (w + 20, h + 20), 0); ImageDraw.Draw(g).text((10 - b[0], 10 - b[1]), ch, font=f, fill=255)
    return np.asarray(g).astype(np.float32) / 255

def ligature_26(f, kern_frac=0.22, ext_frac=0.45, rise_frac=0.30, gap_frac=0.02, taper=0.18, curve=1.7):
    """a perna (base) do 2 sai deitada, sobe em curva e atravessa o 6:
    por cima do lado esquerdo da barriga, por baixo do lado direito. devolve (máscara, largura do par 2+6)"""
    g2, g6 = _glyph(f, "2"), _glyph(f, "6")
    Hc = max(g2.shape[0], g6.shape[0])
    kern = int(g6.shape[1] * kern_frac); ext = int(g6.shape[1] * ext_frac)
    x6 = g2.shape[1] - kern
    pair_w = x6 + g6.shape[1]
    Wc = pair_w + ext + 4
    m2 = np.zeros((Hc, Wc), np.float32); m6 = np.zeros((Hc, Wc), np.float32)
    m2[Hc - g2.shape[0]:, :g2.shape[1]] = g2
    m6[Hc - g6.shape[0]:, x6:x6 + g6.shape[1]] = g6
    rows = np.where(m2.max(1) > 0.5)[0]; top2, bot2 = rows.min(), rows.max()
    foot = np.arange(int(bot2 - (bot2 - top2) * 0.13), bot2 + 1)
    thick, fy = len(foot), foot.mean()
    xs = np.where(m2[int(fy)] > 0.5)[0]
    x_start = int(xs.min() + (xs.max() - xs.min()) * 0.45)
    x_end = pair_w + ext
    y_end = fy - Hc * rise_frac
    big = 4                                                  # desenha a perna em 4x para bordas limpas
    leg = Image.new("L", (Wc * big, Hc * big), 0); dl = ImageDraw.Draw(leg)
    pts_top, pts_bot = [], []
    for i in range(121):
        u = i / 120
        x = x_start + (x_end - x_start) * u
        yc = fy + (y_end - fy) * u ** curve
        th = thick * (1 - (1 - taper) * u ** 0.8)
        pts_top.append((x * big, (yc - th / 2) * big)); pts_bot.append((x * big, (yc + th / 2) * big))
    dl.polygon(pts_top + pts_bot[::-1], fill=255)
    leg = np.asarray(leg.resize((Wc, Hc), Image.LANCZOS)).astype(np.float32) / 255
    gap = max(2, int(f.size * gap_frac))
    k = np.ones((2 * gap + 1, 2 * gap + 1), np.uint8)
    c6 = x6 + g6.shape[1] / 2
    left = (np.arange(Wc)[None, :] < c6).astype(np.float32)
    leg_d = cv2.dilate((leg > 0.4).astype(np.uint8), k).astype(np.float32)
    six_d = cv2.dilate((m6 > 0.4).astype(np.uint8), k).astype(np.float32)
    m6c = m6 * (1 - leg_d * left)
    legc = leg * (1 - six_d * (1 - left))
    return np.maximum(np.maximum(m2, legc), m6c), pair_w

def interlace_26(f, kern_frac=0.42, gap_frac=0.018):
    """o 2 e o 6 aproximados até as formas originais se cruzarem; em cada cruzamento uma máscara
    decide quem passa na frente, alternando (2 por cima, 6 por cima, ...), como uma trama.
    devolve (máscara, largura do par)"""
    g2, g6 = _glyph(f, "2"), _glyph(f, "6")
    Hc = max(g2.shape[0], g6.shape[0])
    x6 = g2.shape[1] - int(g6.shape[1] * kern_frac)
    Wc = x6 + g6.shape[1]
    m2 = np.zeros((Hc, Wc), np.float32); m6 = np.zeros((Hc, Wc), np.float32)
    m2[Hc - g2.shape[0]:, :g2.shape[1]] = g2
    m6[Hc - g6.shape[0]:, x6:x6 + g6.shape[1]] = g6
    gap = max(2, int(f.size * gap_frac))
    k = np.ones((2 * gap + 1, 2 * gap + 1), np.uint8)
    inter = ((m2 > 0.4) & (m6 > 0.4)).astype(np.uint8)
    n, lab, st, ce = cv2.connectedComponentsWithStats(inter)
    comps = sorted([i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 4], key=lambda i: ce[i][0])
    m2d = cv2.dilate((m2 > 0.4).astype(np.uint8), k).astype(np.float32)
    m6d = cv2.dilate((m6 > 0.4).astype(np.uint8), k).astype(np.float32)
    kz = np.ones((6 * gap + 1, 6 * gap + 1), np.uint8)
    for j, i in enumerate(comps):
        zone = cv2.dilate((lab == i).astype(np.uint8), kz).astype(np.float32)
        if j % 2 == 0: m6 = m6 * (1 - zone * m2d)      # o 2 passa por cima
        else:          m2 = m2 * (1 - zone * m6d)      # o 6 passa por cima
    return np.maximum(m2, m6), Wc

# ================================================================ A · a sala acende
# zoom de 1,55x: o rosto quase na borda esquerda, as ondas ocupando ~2/3 da peça (recorte direto da foto original)
A_BOX = (696, 248, 2038, 1926)                        # x0, y0, x1, y1 na foto 11 (proporção 4:5)
def crop_A(path, mode):
    return np.asarray(Image.open(path).convert(mode).crop(A_BOX).resize((W, H), Image.LANCZOS)).astype(np.float32)

def setup_A():
    ph = crop_A(os.path.join(RAIZ, "11.png"), "RGB")
    al = crop_A(os.path.join(RAIZ, "assets", "mascara_11.png"), "L") / 255
    small = cv2.resize(ph.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    hole = cv2.dilate(cv2.resize((al > 0.15).astype(np.uint8) * 255, (W // 3, H // 3)), np.ones((9, 9), np.uint8))
    fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, hole, 12, cv2.INPAINT_TELEA), (W, H)), (0, 0), 6 * SC)
    a3 = cv2.GaussianBlur(al, (0, 0), 3 * SC)[..., None]
    bg = ph * (1 - a3) + fill.astype(np.float32) * a3
    # data: "26" / "11" na Instrument Serif, à direita, dentro das ondas
    t, d = canvas()
    f = ImageFont.truetype(SERIF, px(440))
    b26 = f.getbbox("26")
    w26, h26 = b26[2] - b26[0], b26[3] - b26[1]
    right = W - M_
    left = right - w26
    top = px(360)
    y11 = top + h26 + px(46)
    b11 = f.getbbox("11"); w11 = b11[2] - b11[0]
    if DATA == "ponto":                 # "26" / ".11": o ponto da data ocupa o vão
        bp = f.getbbox(".11")
        d.text((left - b26[0], top - b26[1]), "26", font=f, fill=255)
        d.text((right - bp[2], y11 - b11[1]), ".11", font=f, fill=255)
    elif DATA == "centro":              # os dois no mesmo eixo central
        cxd = (left + right) / 2
        d.text((cxd - w26 / 2 - b26[0], top - b26[1]), "26", font=f, fill=255)
        d.text((cxd - w11 / 2 - b11[0], y11 - b11[1]), "11", font=f, fill=255)
    elif DATA == "esquerda":            # alinhados pela esquerda
        d.text((left - b26[0], top - b26[1]), "26", font=f, fill=255)
        d.text((left - b11[0], y11 - b11[1]), "11", font=f, fill=255)
    elif DATA in ("esticado_lig", "trama"):   # "26" entrelaçado + "11" esticado até a largura do par
        lig, pair_w = ligature_26(f) if DATA == "esticado_lig" else interlace_26(f, KERN)
        x0d = int(right - lig.shape[1])
        lm = Image.fromarray((lig * 255).astype(np.uint8))
        t.paste(255, (x0d, int(top)), lm)
        h26 = lig.shape[0]
        y11 = top + h26 + px(46)
        g = Image.new("L", (w11 + 4, b11[3] - b11[1] + 4), 0)
        ImageDraw.Draw(g).text((2 - b11[0], 2 - b11[1]), "11", font=f, fill=255)
        g = g.resize((pair_w + 4, g.size[1]), Image.LANCZOS)
        t.paste(255, (x0d - 2, int(y11) - 2), g)
    elif DATA == "esticado":            # o "11" esticado na horizontal até a largura do "26"
        d.text((left - b26[0], top - b26[1]), "26", font=f, fill=255)
        g = Image.new("L", (w11 + 4, b11[3] - b11[1] + 4), 0)
        ImageDraw.Draw(g).text((2 - b11[0], 2 - b11[1]), "11", font=f, fill=255)
        g = g.resize((w26 + 4, g.size[1]), Image.LANCZOS)
        t.paste(255, (int(left) - 2, int(y11) - 2), g)
    else:                               # "espacado": os dois 1 nas bordas do bloco
        d.text((left - b26[0], top - b26[1]), "26", font=f, fill=255)
        b1 = f.getbbox("1")
        d.text((left - b1[0], y11 - b1[1]), "1", font=f, fill=255)
        d.text((right - b1[2], y11 - b1[1]), "1", font=f, fill=255)
    date = arr(t)
    bottom = y11 + (b11[3] - b11[1])
    # a informação colada na data (não deforma), em duas linhas alinhadas à direita
    t, d = canvas()
    fi = ImageFont.truetype(MONO_M, px(20))
    d.text((right, bottom + px(40)), "em todas as", font=fi, fill=250, anchor="ra")
    d.text((right, bottom + px(66)), "plataformas digitais", font=fi, fill=250, anchor="ra")
    info = arr(t)
    # textos da frente
    t, d = canvas()
    d.text((M_, px(86)), "oscillama", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="la")
    front = arr(t)
    lt = lettering(px(400))
    front = paste(front, lt, M_, H - px(120) - lt.shape[0])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return dict(bg=bg, ph=ph, al=al, date=date, info=info, front=front, yy=yy, xx=xx)

def warp_date(S, t):
    """as ondas modulam os números: deslocamento horizontal que cresce para a direita, como as ondas da foto"""
    yy, xx = S["yy"], S["xx"]
    ramp = np.clip((xx / W - 0.35) / 0.65, 0, 1) ** 1.3
    ph = 2 * math.pi * t / T
    dx = px(22) * ramp * (np.sin(2 * np.pi * yy / px(190) + ph * 2 + xx / px(300))
                          + 0.25 * np.sin(2 * np.pi * yy / px(61) - ph * 3))
    return cv2.remap(S["date"], (xx + dx).astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def frame_A(S, k):
    t = k / FPS
    rev = ease((t - T_ON) / 0.6)                          # a data acende com a sala
    push = smooth((t - T_ON) / 6.0)                       # câmera avança devagar
    cx = px(14) * math.sin(2 * math.pi * t / T); cy = px(6) * math.cos(2 * math.pi * t / T)
    sc = 1.02 + 0.04 * push
    bg = shift(S["bg"], -cx * 0.3, -cy * 0.3, sc - 0.02)
    dmask = np.maximum(warp_date(S, t), S["info"])
    dm = shift(dmask, -cx * 0.6, -cy * 0.6, sc - 0.01, cv2.BORDER_CONSTANT)[..., None] * rev * 0.94
    sj = shift(S["ph"], -cx, -cy, sc); sa = shift(S["al"], -cx, -cy, sc)[..., None]
    f = bg * (1 - sa) + sj * sa
    # a data fica na parede, mas as ondas passam através dela (onde há figura, ela fica a 50%)
    de = dm * (1 - 0.5 * sa)
    tf = smooth((t - T_ON - 1.4) / 0.8)
    tm = shift(S["front"], -cx * 1.4, -cy * 1.4, 1.0, cv2.BORDER_CONSTANT)[..., None] * tf
    # o rastro da B, reforçado só no texto: um borrão vertical para baixo, por trás das letras
    L = px(60)
    allm = np.maximum(de[..., 0], tm[..., 0])
    c = np.cumsum(allm, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    trail = ((c - sh) / L)[..., None] * 0.55
    f = f * (1 - trail) + OFF * trail
    f = f * (1 - de) + OFF * de
    f = f * (1 - tm) + OFF * tm
    return light_trail(f, px(55))

# ================================================================ B · sintonia
def setup_B():
    t, d = canvas()
    d.text((M_, px(86)), "oscillama", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="la")
    # data (menor, na Instrument Serif) colada a "em todas as plataformas digitais"
    fd = ImageFont.truetype(SERIF, px(124))
    d.text((W // 2, H - px(230)), "26.11", font=fd, fill=255, anchor="ms")
    d.text((W // 2, H - px(180)), "em todas as plataformas digitais", font=ImageFont.truetype(MONO_M, px(20)), fill=245, anchor="ms")
    m = arr(t)
    lt = lettering(px(560))
    m = paste(m, lt, (W - lt.shape[1]) // 2, H - px(470) - lt.shape[0] // 2)
    veil = np.zeros((H, W), np.float32); veil[int(H * 0.55):] = 1
    veil = cv2.GaussianBlur(veil, (0, 0), px(90))[..., None]
    return dict(text=m, veil=veil)

YY = None
def frame_B(S, k):
    global YY
    if YY is None: YY = np.mgrid[0:H, 0:W].astype(np.float32)
    t = k / FPS
    u = max(0.0, t - T_ON * 0.6)
    A = px(150) * math.exp(-u / 1.1) * (0.6 + 0.4 * math.cos(u * 5.5))   # oscilador que estabiliza
    A = 0 if A < 0.4 else A
    y, x = YY
    dx = A * (np.sin(2 * np.pi * y / px(210) + t * 9) + 0.45 * np.sin(2 * np.pi * y / px(47) - t * 17))
    img = photo * (1 - 0.45 * S["veil"])
    tm = S["text"][..., None] * smooth((t - T_ON - 0.2) / 0.6)
    img = img * (1 - tm) + OFF * tm                      # o texto também está fora de sintonia
    out = np.empty_like(img)
    split = A * 0.35
    for c, off in ((0, split), (1, 0), (2, -split)):
        out[..., c] = cv2.remap(img[..., c], (x + dx + off).astype(np.float32), y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return light_trail(out, px(55))

# ================================================================ C · remontagem
def setup_C():
    t, d = canvas()
    d.text((M_, px(86)), "oscillama", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="la")
    d.text((W - M_, px(86)), "novo ep", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="ra")
    d.text((W - M_, H - px(190)), "26.11", font=ImageFont.truetype(MONO_M, px(128)), fill=255, anchor="rs")
    d.text((W - M_, H - px(110)), "em todas as plataformas digitais", font=ImageFont.truetype(MONO_M, px(19)), fill=245, anchor="rs")
    m = arr(t)
    lt = lettering(px(420))
    m = paste(m, lt, M_, H - px(330) - lt.shape[0])
    veil = np.zeros((H, W), np.float32); veil[int(H * 0.62):] = 1
    veil = cv2.GaussianBlur(veil, (0, 0), px(80))[..., None]
    img = photo * (1 - 0.45 * veil)
    tm = m[..., None]
    composed = img * (1 - tm) + OFF * tm
    rr = np.random.default_rng(7)
    strips, y = [], 0
    while y < H:
        h = int(rr.choice([2, 3, 4, 6, 9, 14]) * max(1, SC * 1.5)); h = max(1, h)
        strips.append((y, min(H, y + h), rr.uniform(0.35, 1.2) * W * rr.choice([-1, 1]),
                       T_ON + 0.1 + rr.uniform(0, 3.0) * (0.4 + 0.6 * abs(math.sin(y / H * 3.1)))))
        y += h
    return dict(img=composed, strips=strips)

def frame_C(S, k):
    t = k / FPS
    out = np.zeros_like(S["img"])
    for (y0, y1, dx0, ta) in S["strips"]:
        u = ease((t - (ta - 1.2)) / 1.2)                  # cada tira chega no seu tempo
        d = int(dx0 * (1 - u))
        out[y0:y1] = np.roll(S["img"][y0:y1], d, 1)
    return light_trail(out, px(70))

# ================================================================ D · janela de letras
def setup_D():
    lt = lettering(px(470))
    win = np.zeros((H, W), np.float32)
    rows = 7
    pitch = H / rows
    bands = []
    for r in range(rows):
        y = int(r * pitch + (pitch - lt.shape[0]) / 2)
        x = -int((r * 0.37 % 1) * lt.shape[1]) - px(40)
        while x < W:
            win = paste(win, lt, x, y); x += lt.shape[1] + px(70)
        bands.append((max(0, int(r * pitch)), min(H, int((r + 1) * pitch))))
    t, d = canvas()
    d.text((M_, px(86)), "oscillama", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="la")
    d.text((W - M_, px(86)), "novo ep", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="ra")
    d.text((M_, H - px(150)), "26.11", font=ImageFont.truetype(MONO_M, px(150)), fill=255, anchor="ls")
    d.text((M_ + px(4), H - px(105)), "em todas as plataformas digitais", font=ImageFont.truetype(MONO_M, px(19)), fill=245, anchor="la")
    veil = np.zeros((H, W), np.float32); veil[int(H * 0.66):] = 1
    veil = cv2.GaussianBlur(veil, (0, 0), px(80))[..., None]
    rr = np.random.default_rng(11)
    return dict(win=win, bands=bands, mult=rr.uniform(0.75, 1.25, rows), text=arr(t), veil=veil)

def frame_D(S, k):
    t = k / FPS
    g = ease((t - T_ON - 0.9) / 3.2)                     # as letras esticam até cobrir tudo
    mask = np.zeros((H, W), np.float32)
    for (y0, y1), m in zip(S["bands"], S["mult"]):
        L = int(W * 1.1 * min(1, g * m)) + 1
        band = S["win"][y0:y1]
        if L > 1:
            band = cv2.dilate(band, np.ones((1, L), np.uint8), anchor=(L - 1, 0))
        mask[y0:y1] = band
    if g > 0.97: mask[:] = 1
    img = photo * (1 - 0.45 * S["veil"] * smooth((t - T_ON - 3.6) / 0.8))
    f = light_trail(img, px(55)) * mask[..., None]
    tm = S["text"][..., None] * smooth((t - T_ON - 3.9) / 0.8)
    return f * (1 - tm) + OFF * tm

# ================================================================ render
SETUP = {"A": setup_A, "B": setup_B, "C": setup_C, "D": setup_D}
FRAME = {"A": frame_A, "B": frame_B, "C": frame_C, "D": frame_D}
for mode in MODES:
    S = SETUP[mode]()
    if STILL:
        k = int(7.4 * FPS)
        f = FRAME[mode](S, k) + np.random.default_rng(4).normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{mode}.png")
        print(mode, "still ok"); continue
    rng = np.random.default_rng(4)
    acc, frames = None, []
    for kk in range(N + 6):                               # 6 quadros de aquecimento do obturador
        k = (kk - 6) % N
        f = FRAME[mode](S, k)
        acc = f if acc is None else acc * 0.5 + f * 0.5
        if kk < 6: continue
        o = acc * luz(k)                                  # a luz entra depois do obturador: cortes secos
        o = o * (1 - 0.12 * ((np.arange(H) + k) % 3 == 0)[:, None, None])
        o = o + rng.normal(0, 12, (H, W, 1))
        frames.append(np.clip(o, 0, 255).astype(np.uint8))
    out = f"{OUT}_{mode}"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", out + ".mp4"], stdin=subprocess.PIPE)
    for fr in frames: p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    gw = min(W, 432)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + ".mp4", "-vf",
                    f"scale={gw}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=5", out + ".gif"], check=True)
    print(mode, "ok")
