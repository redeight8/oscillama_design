"""oscillama — talhr · ARTE DE LANÇAMENTO (anúncio da data), foto 11 — 4 propostas de revelação
todas abrem com as luzes (vermelha e azul) pegando, piscando, como ao entrar numa sala nova — sem ficar preto. depois:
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
MODES = [a for a in ARGS if a in "ABCDE" and len(a) == 1] or list("ABCD")
STILL = "still" in ARGS
CAM = next((a.split("=")[1] for a in ARGS if a.startswith("cam=")), "dolly")   # B: dolly | subida | foco | respira
DATA = next((a.split("=")[1] for a in ARGS if a.startswith("data=")), "esticado")   # layout do 26/11 na proposta A
W, H = int(1080 * SC) // 2 * 2, int(1350 * SC) // 2 * 2   # pares (exigência do H.264)
FPS = 12
T = float(next((a.split("=")[1] for a in ARGS if a.startswith("dur=")), "9"))   # duração (s)
N = int(FPS * T)
OFF = np.array([236, 228, 232], np.float32)
px = lambda v: int(round(v * SC))

# ---------------------------------------------------------------- foto 11
def crop45(im):
    w, h = im.size; nh = int(w * 5 / 4); y0 = (h - nh) // 2
    return im.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)
photo = np.asarray(crop45(Image.open(os.path.join(RAIZ, "11.png")).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(os.path.join(RAIZ, "assets", "mascara_11.png")).convert("L"))).astype(np.float32) / 255

# ---------------------------------------------------------------- luzes: entrar na sala
# como o teste do carrossel: a luz vermelha e a azul pegam cada uma no seu tempo, piscando.
# "apagada" não é preto: o fundo fica em ~25% e o Felipe em ~60% da luz daquela cor.
LUZ_BASE, SUJ_AMT, LOW = 0.30, 0.4, 0.25      # mais claro: luz baixa ~45% no fundo, ~70% no Felipe
EXPO = 1.08                                         # leve aumento de exposição na imagem acesa
INTRO_R = [LOW, LOW, LOW, LOW, 0.85, 0.2, LOW, LOW, 1.0, 0.35, LOW, 1.0, 0.6, 1, 1, 1, 1, 1]
INTRO_B = [LOW, LOW, LOW, LOW, LOW, LOW, 0.75, 0.1, LOW, LOW, 1.0, 0.4, 1.0, 0.8, 1, 1, 1, 1]
OUTRO = [1.0, 0.6, 0.25, LOW]                             # no fim as luzes baixam (sem apagar) e o loop recomeça
LUZ_MODO = next((a.split("=")[1] for a in ARGS if a.startswith("luz=")), "lenta")   # lenta (padrão) | pisca

def luzes(k):
    if LUZ_MODO == "nenhuma": return 1.0, 1.0
    if LUZ_MODO == "lenta":
        # as luzes sobem devagar, em camadas: o vermelho primeiro, o azul logo depois; no fim, baixam juntas
        t = k / FPS
        out = 1 - smooth((t - (T - 1.2)) / 1.1)
        r = LOW + (1 - LOW) * smooth(t / 1.0) * out
        b = LOW + (1 - LOW) * smooth((t - 0.3) / 1.0) * out
        return r, b
    if k < len(INTRO_R): return INTRO_R[k], INTRO_B[k]
    j = k - (N - len(OUTRO))
    if j >= 0: return OUTRO[j], OUTRO[j]
    return 1.0, 1.0
T_ON = (len(INTRO_R) / FPS) if LUZ_MODO == "pisca" else 1.1   # a partir daqui a sala está acesa

def luz_gain(img, sa, r, b):
    if r == 1 and b == 1: return None
    sm = cv2.GaussianBlur(img, (0, 0), 25 * SC)
    wr = (sm[..., 0] / (sm[..., 0] + sm[..., 2] + 1e-3))[..., None]
    wb = 1 - wr
    g_bg = LUZ_BASE + (1 - LUZ_BASE) * (wr * r + wb * b)
    g_sj = 1 - SUJ_AMT * (wr * (1 - r) + wb * (1 - b))
    return g_bg * (1 - sa) + g_sj * sa

def saida(t):
    """o texto sai no fim, junto com a baixa das luzes (senão o obturador traz um fantasma para o começo do loop)"""
    return 1 - smooth((t - (T - 0.95)) / 0.55)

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
    elif DATA == "esticado":            # o "11" esticado na horizontal até a largura do "26" (anima no tempo)
        d.text((left - b26[0], top - b26[1]), "26", font=f, fill=255)
        g11 = Image.new("L", (w11 + 4, b11[3] - b11[1] + 4), 0)
        ImageDraw.Draw(g11).text((2 - b11[0], 2 - b11[1]), "11", font=f, fill=255)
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
    front_osc = arr(t)
    lt = lettering(px(400))
    front_talhr = paste(np.zeros((H, W), np.float32), lt, M_, H - px(120) - lt.shape[0])
    front = np.maximum(front_osc, front_talhr)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    S = dict(bg=bg, ph=ph, al=al, date=date, info=info, front=front, yy=yy, xx=xx,
             front_osc=front_osc, front_talhr=front_talhr)
    if DATA == "esticado":
        S.update(g11=g11, w11=w11, w26=w26, left=int(left), y11=int(y11))
    # região das ondas (à direita do rosto), onde a distorção da foto flui
    S["wave_ramp"] = (np.clip((xx / W - 0.33) / 0.30, 0, 1) ** 1.2)
    return S

def date_mask(S, t):
    """o "11" nasce com a largura natural e estica até a do "26" depois que a sala acende; volta no fim"""
    if "g11" not in S: return S["date"]
    e = 1.0          # o "11" fica sempre na forma esticada aprovada (animar a largura engrossava as hastes)
    wid = int(S["w11"] + (S["w26"] - S["w11"]) * e) + 4
    g = np.asarray(S["g11"].resize((wid, S["g11"].size[1]), Image.LANCZOS)).astype(np.float32) / 255
    m = S["date"].copy()
    return paste(m, g, S["left"] - 2, S["y11"] - 2)

def m11_only(S):
    if "_m11" not in S:
        S["_m11"] = np.clip(date_mask(S, 0) - S["date"], 0, 1)
    return S["_m11"]

def warp_date(S, t, m=None):
    """as ondas modulam os números: deslocamento horizontal que cresce para a direita, como as ondas da foto"""
    yy, xx = S["yy"], S["xx"]
    m = S["date"] if m is None else m
    ramp = np.clip((xx / W - 0.35) / 0.65, 0, 1) ** 1.3
    ph = 2 * math.pi * t / T
    # o deslocamento depende só da altura (y): os traços se deslocam sem engrossar nem afinar
    rampy = ramp[:, int(W * 0.8):int(W * 0.8) + 1]
    dx = px(22) * rampy * (np.sin(2 * np.pi * yy / px(190) + ph * 2)
                           + 0.25 * np.sin(2 * np.pi * yy / px(61) - ph * 3))
    return cv2.remap(m, (xx + dx).astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def frame_A(S, k):
    t = k / FPS
    # ordem de entrada: "talhr" → "26" → "11" → "oscillama" e as plataformas
    r_talhr = ease((t - T_ON - 0.1) / 0.7) * saida(t)
    r26 = ease((t - T_ON - 0.9) / 0.6) * saida(t)
    r11 = ease((t - T_ON - 1.5) / 0.6) * saida(t)
    r_info = smooth((t - T_ON - 2.1) / 0.7) * saida(t)
    push = smooth((t - T_ON) / 6.0)                       # depois, câmera avança bem devagar
    zout = max(1 - ease(t / 2.8), smooth((t - (T - 0.8)) / 0.8))   # abre na entrada; fecha de novo no fim (o loop emenda)
    cx = px(14) * math.sin(2 * math.pi * t / T); cy = px(6) * math.cos(2 * math.pi * t / T)
    sc = 1.02 + 0.10 * zout + 0.02 * push
    bg = shift(S["bg"], -cx * 0.3, -cy * 0.3, sc - 0.02)
    nums = warp_date(S, t, S["date"] * r26 + m11_only(S) * r11)
    dmask = np.maximum(nums, S["info"] * r_info)
    dm = shift(dmask, -cx * 0.6, -cy * 0.6, sc - 0.01, cv2.BORDER_CONSTANT)[..., None] * 0.94
    sj = shift(S["ph"], -cx, -cy, sc); sa = shift(S["al"], -cx, -cy, sc)[..., None]
    f = bg * (1 - sa) + sj * sa
    # as ondas da foto fluem: deslocamento que corre na região à direita do rosto (2 ciclos por loop)
    ph = 2 * math.pi * t / T
    yy, xx = S["yy"], S["xx"]
    dxw = px(16) * S["wave_ramp"] * (np.sin(2 * np.pi * yy / px(170) + ph * 2) + 0.4 * np.sin(2 * np.pi * yy / px(57) - ph * 4))
    f = cv2.remap(f, (xx + dxw).astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # a data fica na parede, mas as ondas passam através dela (onde há figura, ela fica a 50%)
    de = dm * (1 - 0.5 * sa)
    tm = shift(np.maximum(S["front_talhr"] * r_talhr, S["front_osc"] * r_info),
               -cx * 1.4, -cy * 1.4, 1.0, cv2.BORDER_CONSTANT)[..., None]
    # o rastro da B, reforçado só no texto: um borrão vertical para baixo, por trás das letras
    L = px(60)
    allm = np.maximum(de[..., 0], tm[..., 0])
    c = np.cumsum(allm, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    trail = ((c - sh) / L)[..., None] * 0.55
    f = f * (1 - trail) + OFF * trail
    f = f * (1 - de) + OFF * de
    f = f * (1 - tm) + OFF * tm
    S["_sa"], S["_tm"] = sa, np.maximum(de, tm)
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
    # fundo sem o Felipe, para cada camada poder ondular por conta própria
    small = cv2.resize(photo.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    hole = cv2.dilate(cv2.resize((alpha > 0.15).astype(np.uint8) * 255, (W // 3, H // 3)), np.ones((9, 9), np.uint8))
    fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, hole, 12, cv2.INPAINT_TELEA), (W, H)), (0, 0), 6 * SC)
    a3 = cv2.GaussianBlur(alpha, (0, 0), 3 * SC)[..., None]
    bg = photo * (1 - a3) + fill.astype(np.float32) * a3
    rr = np.random.default_rng(13); strips, yy0 = [], 0
    while yy0 < H:
        h = max(1, int(rr.choice([3, 4, 6, 9, 14, 20]) * SC * 1.4))
        strips.append((yy0, min(H, yy0 + h), rr.normal(0, px(110)), rr.uniform(0, 6.28))); yy0 += h
    return dict(text=m, veil=veil, bg=bg, strips=strips)

# distorção LÍQUIDA, no caráter da própria foto 11: ondas curvas (variam em x e em y), com um leve
# arrasto do pixel na direção da onda. cada camada tem escala, velocidade e tempo próprios, e elas se
# resolvem do fundo para a frente:
#   fundo  — ondas largas e lentas, saindo do desfoque para o foco
#   felipe — a distorção da foto cobre a figura inteira e RECUA para a direita, até ficar só onde ela
#            existe na foto original (e continua fluindo ali, devagar)
#   texto  — ondas finas e rápidas; é a última a assentar e fica limpa
YY = None
def resolve(t, t0, tau):
    """1 = distorção total; a partir de t0 decai com constante tau"""
    return 1.0 if t < t0 else math.exp(-(t - t0) / tau)

def liquid(t, ly, lx, w, p):
    """campo de deslocamento ondulado e curvo (sem linhas retas), normalizado (~±1)"""
    y, x = YY
    dx = (np.sin(2 * np.pi * y / px(ly) + 1.8 * np.sin(2 * np.pi * x / px(lx) + w * t + p) + 0.7 * w * t + p * 1.7)
          + 0.35 * np.sin(2 * np.pi * y / px(ly * 0.37) + 1.2 * np.sin(2 * np.pi * x / px(lx * 0.6) - 1.3 * w * t + p * 2.3) - 1.6 * w * t))
    dy = 0.2 * np.sin(2 * np.pi * x / px(lx * 0.8) + 1.5 * np.sin(2 * np.pi * y / px(ly) + p * 0.7) + 0.5 * w * t)
    return dx.astype(np.float32), dy.astype(np.float32)

def warp_liquid(img, dx, dy, chroma=0.0, border=cv2.BORDER_REFLECT):
    """aplica o campo com um leve arrasto (média de 3 amostras ao longo da onda) e cores que seguem a curva"""
    y, x = YY
    def samp(im, k):
        acc = 0
        for f in (0.75, 1.0, 1.2):
            acc = acc + cv2.remap(im, x + dx * f * k, y + dy * f * k, cv2.INTER_LINEAR, borderMode=border)
        return acc / 3
    if img.ndim == 2 or chroma == 0:
        return samp(img, 1.0)
    out = np.empty_like(img)
    for c, k in ((0, 1 + chroma), (1, 1.0), (2, 1 - chroma)):
        out[..., c] = samp(np.ascontiguousarray(img[..., c]), k)
    return out

def glitch_strips(img, strips, e, t, frac=0.35, chroma_px=0):
    """o glitch reto, só numa parte das tiras (frac), deslocadas por cima da onda"""
    if e < 0.02: return img
    out = img.copy()
    for (y0, y1, amp, ph) in strips:
        if (ph / 6.28) > frac: continue                   # só ~frac das tiras participam
        d = int(amp * e * (0.8 + 0.2 * math.sin(t * 6 + ph)))
        if d: out[y0:y1] = np.roll(img[y0:y1], d, 1)
    if chroma_px and out.ndim == 3:
        sp = int(chroma_px * e)
        if sp: out[..., 0] = np.roll(out[..., 0], sp, 1); out[..., 2] = np.roll(out[..., 2], -sp, 1)
    return out

# câmera da B: o TEXTO FICA FIXO E CENTRALIZADO; só a imagem atrás se move. 4 ideias de profundidade:
#   dolly   — o fundo se aproxima enquanto o Felipe se afasta (efeito vertigo)
#   subida  — a câmera sobe: o Felipe desce mais rápido que o fundo (paralaxe vertical)
#   foco    — o foco passa do fundo para o Felipe (profundidade pela lente)
#   respira — fundo e Felipe se aproximam e se afastam em ritmos diferentes (dois osciladores)
def shift_at(img, dx, dy, scale, cx, cy, border=cv2.BORDER_REFLECT):
    """escala em torno de (cx, cy) e desloca"""
    M = np.float32([[scale, 0, dx + (1 - scale) * cx], [0, scale, dy + (1 - scale) * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

def camera_B(t):
    """devolve, por camada, (dx, dy, escala) + desfoque do fundo e do Felipe"""
    u = smooth(t / (T - 0.4))
    if CAM == "dolly":
        return dict(bg=(0, 0, 1.0 + 0.14 * u), sj=(0, 0, 1.14 - 0.14 * u), blur_bg=px(1.5), blur_sj=0)
    if CAM == "subida":
        return dict(bg=(0, px(10) - px(24) * u, 1.04), sj=(0, px(36) - px(90) * u, 1.10), blur_bg=px(1.5), blur_sj=0)
    if CAM == "foco":
        f = smooth((t - T_ON - 0.3) / 1.6)
        return dict(bg=(0, 0, 1.03 + 0.03 * u), sj=(0, 0, 1.03 + 0.07 * u), blur_bg=px(0.5) + px(7) * f, blur_sj=px(9) * (1 - f))
    # respira
    ph = 2 * math.pi * t / T
    return dict(bg=(0, 0, 1.05 + 0.035 * math.sin(ph)), sj=(0, 0, 1.08 + 0.05 * math.sin(2 * ph + 1.3)), blur_bg=px(1.5), blur_sj=0)

def frame_B(S, k):
    global YY
    if YY is None: YY = np.mgrid[0:H, 0:W].astype(np.float32)
    y, x = YY
    t = k / FPS
    C = camera_B(t)
    FACE = (W * 0.42, H * 0.30)
    t0 = T_ON * 0.4
    # fundo: onda líquida + algumas tiras retas, do desfoque ao foco
    eb = resolve(t, t0, 0.6)
    dx, dy = liquid(t, 300, 520, 1.4, 0.0)
    ab = px(70) * (0.1 + 0.9 * eb)
    bg = warp_liquid(S["bg"], dx * ab, dy * ab, chroma=0.25 * eb)
    bg = glitch_strips(bg, S["strips"], resolve(t, t0, 0.35), t, frac=0.25)
    sig = C["blur_bg"] + px(20) * eb
    if sig > 0.6: bg = cv2.GaussianBlur(bg, (0, 0), sig)
    bx, by, bs = C["bg"]
    bg = shift_at(bg, bx, by, bs, W / 2, H / 2)
    # Felipe: a distorção líquida recua para a direita; o glitch reto corta por cima e some antes
    es = resolve(t, t0 + 0.25, 0.7)
    edge = -0.35 + (0.55 + 0.35) * (1 - es)
    ramp = np.clip((x / W - edge) / 0.28, 0, 1) ** 1.3
    dx, dy = liquid(t, 180, 330, 2.2, 1.3)
    amp = px(85) * ramp * (0.35 + 0.65 * es)
    sj = warp_liquid(photo, dx * amp, dy * amp, chroma=0.3 * es + 0.08)
    sa = warp_liquid(alpha, dx * amp, dy * amp)
    eg = resolve(t, t0 + 0.1, 0.4)
    sj = glitch_strips(sj, S["strips"], eg, t, frac=0.35, chroma_px=px(12))
    sa = glitch_strips(sa, S["strips"], eg, t, frac=0.35)
    if C["blur_sj"] > 0.6:
        sj = cv2.GaussianBlur(sj, (0, 0), C["blur_sj"]); sa = cv2.GaussianBlur(sa, (0, 0), C["blur_sj"])
    jx, jy, js = C["sj"]
    sj = shift_at(sj, jx, jy, js, *FACE); sa = shift_at(sa, jx, jy, js, *FACE)[..., None]
    img = (bg * (1 - sa) + sj * sa) * (1 - 0.45 * S["veil"])
    # texto: fixo e centralizado; onda fina + glitch, assenta por último e fica limpo
    et = resolve(t, t0 + 0.7, 0.35)
    tm = S["text"]
    if et > 0.01:
        dx, dy = liquid(t, 110, 210, 3.5, 2.4)
        at = px(70) * et
        tm = warp_liquid(tm, dx * at, dy * at, border=cv2.BORDER_CONSTANT)
        tm = glitch_strips(tm, S["strips"], resolve(t, t0 + 0.7, 0.25), t, frac=0.4)
    tm = tm[..., None] * smooth((t - T_ON * 0.6) / 0.5) * saida(t)
    S["_sa"], S["_tm"] = sa, tm
    img = img * (1 - tm) + OFF * tm
    return light_trail(img, px(55))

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

# ================================================================ E · edição (B + dolly, com cortes)
# 0-1 s: detalhe do ombro · 1-2 s: o rosto cortado ao meio pela borda direita · 2 s: corte para a imagem
# inteira (dolly) · 4 s: o texto entra (talhr → 26.11 → oscillama e plataformas) · até o fim, tudo legível.
# cada corte é marcado por 2 quadros de glitch reto; sem luzes. use com dur=20 luz=nenhuma.
E_CUT1, E_CUT2, E_TEXT = 1.0, 2.0, 4.0
E_OMBRO = (150, 1360, 670, 2010)          # recortes na foto 11 (proporção 4:5)
E_ROSTO = (482, 610, 932, 1172)           # a borda direita passa pelo meio do rosto (recorte mais fechado)

def setup_E():
    S = setup_B()
    src = Image.open(os.path.join(RAIZ, "11.png")).convert("RGB")
    S["d1"] = np.asarray(src.crop(E_OMBRO).resize((W, H), Image.LANCZOS)).astype(np.float32)
    S["d2"] = np.asarray(src.crop(E_ROSTO).resize((W, H), Image.LANCZOS)).astype(np.float32)
    # textos separados para entrarem um de cada vez
    lt = lettering(px(560))
    S["tx_talhr"] = paste(np.zeros((H, W), np.float32), lt, (W - lt.shape[1]) // 2, H - px(470) - lt.shape[0] // 2)
    t, d = canvas()
    d.text((W // 2, H - px(230)), "26.11", font=ImageFont.truetype(SERIF, px(124)), fill=255, anchor="ms")
    S["tx_data"] = arr(t)
    t, d = canvas()
    d.text((W // 2, H - px(180)), "em todas as plataformas digitais", font=ImageFont.truetype(MONO_M, px(20)), fill=245, anchor="ms")
    d.text((M_, px(86)), "oscillama", font=ImageFont.truetype(MONO_M, px(20)), fill=255, anchor="la")
    S["tx_info"] = arr(t)
    return S

def detalhe(S, img, tl, glitch):
    """um plano de detalhe: onda líquida fluindo e uma leve aproximação"""
    global YY
    if YY is None: YY = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = liquid(tl + 3.0, 260, 420, 1.6, 0.8)
    a = px(26)
    f = warp_liquid(img, dx * a, dy * a, chroma=0.15)
    f = shift_at(f, 0, 0, 1.0 + 0.06 * tl, W / 2, H / 2)
    if glitch: f = glitch_strips(f, S["strips"], 1.0, tl * 7, frac=0.45, chroma_px=px(14))
    return f

def frame_E(S, k):
    global YY
    if YY is None: YY = np.mgrid[0:H, 0:W].astype(np.float32)
    y, x = YY
    t = k / FPS
    S["_tm"] = 0; S["_sa"] = alpha[..., None]
    c1, c2 = int(E_CUT1 * FPS), int(E_CUT2 * FPS)
    if t < E_CUT1:
        return light_trail(detalhe(S, S["d1"], t, k >= c1 - 1), px(55))
    if t < E_CUT2:
        return light_trail(detalhe(S, S["d2"], t - E_CUT1, k <= c1 or k >= c2 - 1), px(55))
    tl = t - E_CUT2                                       # tempo dentro do plano inteiro
    u = smooth(tl / (T - E_CUT2))                         # dolly (vertigo) até o fim
    bs, js = 1.0 + 0.14 * u, 1.14 - 0.14 * u
    FACE = (W * 0.42, H * 0.30)
    # fundo
    eb = resolve(tl, 0.0, 0.6)
    dx, dy = liquid(t, 300, 520, 1.4, 0.0)
    ab = px(70) * (0.1 + 0.9 * eb)
    bg = warp_liquid(S["bg"], dx * ab, dy * ab, chroma=0.25 * eb)
    bg = glitch_strips(bg, S["strips"], resolve(tl, 0.0, 0.35), t, frac=0.25)
    bg = cv2.GaussianBlur(bg, (0, 0), px(1.5) + px(20) * eb)
    bg = shift_at(bg, 0, 0, bs, W / 2, H / 2)
    # Felipe
    es = resolve(tl, 0.25, 0.8)
    edge = -0.35 + (0.55 + 0.35) * (1 - es)
    ramp = np.clip((x / W - edge) / 0.28, 0, 1) ** 1.3
    dx, dy = liquid(t, 180, 330, 2.2, 1.3)
    amp = px(85) * ramp * (0.35 + 0.65 * es)
    sj = warp_liquid(photo, dx * amp, dy * amp, chroma=0.3 * es + 0.08)
    sa = warp_liquid(alpha, dx * amp, dy * amp)
    eg = resolve(tl, 0.1, 0.4)
    if k <= c2: eg = 1.0                                  # o primeiro quadro do corte é glitch
    sj = glitch_strips(sj, S["strips"], eg, t, frac=0.35, chroma_px=px(12))
    sa = glitch_strips(sa, S["strips"], eg, t, frac=0.35)
    sj = shift_at(sj, 0, 0, js, *FACE); sa = shift_at(sa, 0, 0, js, *FACE)[..., None]
    img = (bg * (1 - sa) + sj * sa) * (1 - 0.45 * S["veil"])
    # texto: fixo e centralizado; cada parte entra no seu tempo, saindo da onda até ficar limpa
    tm = np.zeros((H, W), np.float32)
    for key, t_in in (("tx_talhr", E_TEXT), ("tx_data", E_TEXT + 0.4), ("tx_info", E_TEXT + 0.8)):
        if t < t_in: continue
        m = S[key]
        et = resolve(t, t_in, 0.35)
        if et > 0.01:
            dxt, dyt = liquid(t, 110, 210, 3.5, 2.4)
            m = warp_liquid(m, dxt * px(70) * et, dyt * px(70) * et, border=cv2.BORDER_CONSTANT)
            m = glitch_strips(m, S["strips"], resolve(t, t_in, 0.25), t, frac=0.4)
        tm = np.maximum(tm, m * smooth((t - t_in) / 0.45))
    tm = tm[..., None]
    S["_sa"], S["_tm"] = sa, tm
    img = img * (1 - tm) + OFF * tm
    return light_trail(img, px(55))

# ================================================================ render
SETUP = {"A": setup_A, "B": setup_B, "C": setup_C, "D": setup_D, "E": setup_E}
FRAME = {"A": frame_A, "B": frame_B, "C": frame_C, "D": frame_D, "E": frame_E}
for mode in MODES:
    S = SETUP[mode]()
    if STILL:
        k = int(float(next((a.split("=")[1] for a in ARGS if a.startswith("t=")), "7.4")) * FPS)
        f = FRAME[mode](S, k) + np.random.default_rng(4).normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{mode}.png")
        print(mode, "still ok"); continue
    rng = np.random.default_rng(4)
    acc, frames = None, []
    for kk in range(N + 6):                               # 6 quadros de aquecimento do obturador
        k = (kk - 6) % N
        f = FRAME[mode](S, k)
        corte = mode == "E" and k in (0, int(E_CUT1 * FPS), int(E_CUT2 * FPS))
        acc = f if (acc is None or corte) else acc * 0.5 + f * 0.5
        if kk < 6: continue
        r_, b_ = luzes(k)                                 # as luzes entram depois do obturador: cortes secos
        g = luz_gain(acc, S.get("_sa", alpha[..., None]), r_, b_)
        o = acc if g is None else acc * (g * (1 - S.get("_tm", 0)) + S.get("_tm", 0))
        o = o * EXPO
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
