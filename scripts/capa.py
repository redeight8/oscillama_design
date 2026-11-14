"""oscillama — talhr · CAPA (card 1 do carrossel), foto 15
- lettering "talhr" extraído da capa do EP; o braço do 'r' estica (time-stretch) e volta inteiro
- o olho do Felipe estica com o mesmo gesto, alternando com o 'r' (r: 0-5 s, olho: 5-10 s)
- zoom 15%: olho na linha do terço superior
- luzes: o halo vermelho e a esfera azul falham (mau contato), e o Felipe sente a falha
- 3d: parallax em 3 camadas (fundo / Felipe / texto), câmera em órbita 20x10 px, 10 s, 12 fps, slow shutter
uso (da raiz do repositório):
  python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/animacoes/01_capa_3d 3d olho=esticar luzes
  python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/estaticas/capa still olho=esticar luzes
"""
import sys, math, subprocess, os
import os
FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fontes")
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PHOTO, MASK, LET, OUT = sys.argv[1:5]
PARALLAX = "3d" in sys.argv[5:]
W, H, FPS, N = 1080, 1350, 12, 120   # 10 s: câmera dá 1 volta; 'r' estica na 1ª metade, o olho na 2ª
CUT = 0.86                      # posição do corte dentro da palavra (0-1)
CAM = (20, 10)                  # amplitude da câmera (px) em x, y
DEPTH = {"bg": 0.35, "subj": 1.0, "text": 1.7}
MONO = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")
MONO_L = os.path.join(FONTES, "JetBrainsMono-Light.ttf")
MONO_M = os.path.join(FONTES, "JetBrainsMono-Medium.ttf")   # legibilidade: textos pequenos em Medium
OFF = np.array([236, 228, 232], np.float32)
rng = np.random.default_rng(4)

# zoom na foto: o olho do Felipe vai para a linha do terço superior (regra dos terços)
EYE_OLD = (530, 496)            # olho no enquadramento anterior (sem zoom)
ZOOM = 1.15
EYE = (530, round(H / 3))       # (530, 450): terço superior

def crop45(im, y0=2):
    w, h = im.size
    S0 = W / w                                   # escala do enquadramento anterior
    tot = S0 * ZOOM
    R = im.resize((round(w * tot), round(h * tot)), Image.LANCZOS)
    ox = ZOOM * EYE_OLD[0] - EYE[0]
    oy = ZOOM * S0 * y0 + ZOOM * EYE_OLD[1] - EYE[1]
    return R.crop((round(ox), round(oy), round(ox) + W, round(oy) + H))

def zoom_y(y_old): return ZOOM * (y_old - EYE_OLD[1]) + EYE[1]

photo = np.asarray(crop45(Image.open(PHOTO).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(MASK).convert("L"))).astype(np.float32) / 255

# fundo sem o Felipe (preenchido), para revelar o que fica atrás quando a câmera se move
if True:
    small = cv2.resize(photo.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
    hole = cv2.resize((alpha > 0.15).astype(np.uint8) * 255, (W // 3, H // 3))
    hole = cv2.dilate(hole, np.ones((9, 9), np.uint8))
    filled = cv2.inpaint(small, hole, 12, cv2.INPAINT_TELEA)
    filled = cv2.GaussianBlur(cv2.resize(filled, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 6)
    a3 = cv2.GaussianBlur(alpha, (0, 0), 3)[..., None]
    bg_plate = photo * (1 - a3) + filled.astype(np.float32) * a3

# ---------------- luzes falhando: o halo vermelho e a esfera azul piscam como mau contato
# cada falha dura de 1 a 5 quadros (0,08-0,4 s a 12 fps), em momentos irregulares do loop.
# o fundo cai até LUZ_BASE; o Felipe perde só SUJ_AMT da luz daquela cor (ele também é iluminado por ela).
LUZES = "luzes" in sys.argv[5:]
LUZ_BASE = 0.10
SUJ_AMT = 0.5
RED = np.ones(N); BLUE = np.ones(N)
for k, v in {17: 0.15, 18: 0.9, 19: 0.05, 20: 0.1, 21: 0.6,
             41: 0.2, 42: 0.85, 43: 0.1,
             66: 0.1, 67: 0.05, 68: 0.35, 69: 0.05, 70: 0.7,
             101: 0.25,
             113: 0.1, 114: 0.5}.items(): RED[k] = v
for k, v in {29: 0.1, 30: 0.6,
             53: 0.2, 54: 0.05, 55: 0.5,
             79: 0.1, 80: 0.9, 81: 0.05, 82: 0.7,
             93: 0.15,
             109: 0.2, 110: 0.05, 111: 0.6}.items(): BLUE[k] = v

def luz_vermelha(t): return RED[int(round(t * N)) % N]
def luz_azul(t):     return BLUE[int(round(t * N)) % N]

def luz_gain(img, sa, t):
    """mapa de ganho para um quadro: pesa vermelho/azul pela cor da própria imagem"""
    r, b = luz_vermelha(t), luz_azul(t)
    if r == 1 and b == 1: return None
    sm = cv2.GaussianBlur(img, (0, 0), 25)
    wr = (sm[..., 0] / (sm[..., 0] + sm[..., 2] + 1e-3))[..., None]
    wb = 1 - wr
    g_bg = LUZ_BASE + (1 - LUZ_BASE) * (wr * r + wb * b)
    g_sj = 1 - SUJ_AMT * (wr * (1 - r) + wb * (1 - b))
    return g_bg * (1 - sa) + g_sj * sa

def lit_bg(t):
    return bg_plate                                     # (as luzes agem depois do obturador)

def shift(img, dx, dy, scale=1.0, border=cv2.BORDER_REFLECT):
    M = np.float32([[scale, 0, dx + (1 - scale) * W / 2], [0, scale, dy + (1 - scale) * H / 2]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

# ---------------- texto
m = Image.open(LET)
sc = 520 / m.size[0]
m = m.resize((int(m.size[0] * sc), int(m.size[1] * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
let = np.asarray(m).astype(np.float32) / 255
mh, mw = let.shape
# o 'r' da capa termina num corte reto: vira ponta de pincel (fios irregulares que somem)
def brush_tip(a, frac=0.11, seed=8):
    a = a.copy(); r = np.random.default_rng(seed)
    rows = np.where(a[:, -int(mw * 0.04):].max(1) > 0.3)[0]
    if len(rows) == 0: return a
    n = len(rows); taper = int(mw * frac)
    prof = np.sin(np.linspace(0, np.pi, n)) ** 0.6           # meio do traço vai mais longe
    noise = np.convolve(r.normal(0, 1, n + 6), np.ones(4) / 4, "same")[3:3 + n]
    for i, y in enumerate(rows):
        reach = taper * (1 - prof[i] * 0.85) + abs(noise[i]) * taper * 0.35
        end = int(mw - reach)
        fl = 6 + int(r.integers(0, 10))
        ramp = np.clip((end - np.arange(mw)) / fl, 0, 1)
        a[y] *= np.where(np.arange(mw) < end - fl, 1, ramp)
    return a
# let = brush_tip(let)   # desativado: o corte reto é o da capa original
cut = int(mw * CUT)
col = let[:, cut - 1:cut + 2].mean(1)
x0, yb = 92, int(H * 0.80)          # margem lateral de 92 px, como na ficha
Lmax = W - (x0 + cut)
rowph = np.random.default_rng(3).uniform(0, 6.28, mh)

arm = np.where(col > 0.4)[0]           # linhas do braço do 'r' (a faixa que estica)
ARM_TOP = yb - mh + int(arm.min())

def f_(path, size): return ImageFont.truetype(path, size)

def info_mask():
    # cada informação aparece UMA vez (post da semana anterior ao lançamento):
    # talhr · oscillama · 26.11 | lançamento em todas as plataformas digitais
    # · gêneros · laboratório de criação sonora
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    M = 92
    d.text((M, 86), "oscillama", font=f_(MONO_M, 19), fill=255, anchor="la")
    # base (post da semana anterior): 26.11 | lançamento em todas as / plataformas digitais — mesma altura
    fl = f_(MONO_M, 16)
    top = yb + 30
    l1 = ("lançamento em todas as", top)
    l2 = ("plataformas digitais", top + 23)
    bx_top = top + fl.getbbox(l1[0], anchor="la")[1]
    bx_bot = l2[1] + fl.getbbox(l2[0], anchor="la")[3]
    hb = bx_bot - bx_top
    size = 20
    while f_(MONO, size + 1).getbbox("26.11", anchor="la")[3] - f_(MONO, size + 1).getbbox("26.11", anchor="la")[1] <= hb:
        size += 1
    fd = f_(MONO, size); bb = fd.getbbox("26.11", anchor="la")
    dx = x0 + 4
    d.text((dx - bb[0], bx_top - bb[1]), "26.11", font=fd, fill=255, anchor="la")
    lx = dx + (bb[2] - bb[0]) + 18
    d.line([(lx, bx_top), (lx, bx_bot)], fill=220, width=1)
    for txt, y in (l1, l2):
        d.text((lx + 18, y), txt, font=fl, fill=240, anchor="la")
    # frase vertical: lida de baixo para cima, centralizada entre a esfera azul e o rastro do 'r'
    SPHERE_BOTTOM = round(zoom_y(350))      # a esfera sobe com o zoom
    frase = "ambient / idm / house / techno  ·  laboratório de criação sonora"
    fv = f_(MONO_M, 12)
    L = int(fv.getlength(frase)) + 4
    v = Image.new("L", (L, 22), 0)
    ImageDraw.Draw(v).text((L // 2, 11), frase, font=fv, fill=195, anchor="mm")
    v = v.rotate(90, expand=True)
    cyv = (SPHERE_BOTTOM + ARM_TOP - 30) / 2
    t.paste(v, (W - 92 + 4, int(cyv - L / 2)), v)
    print(f"frase vertical: {int(cyv - L/2)}..{int(cyv + L/2)} (centro {cyv:.0f}); espaço {SPHERE_BOTTOM}..{ARM_TOP}")
    return np.asarray(t).astype(np.float32) / 255
INFO = info_mask()

EYE_H = 124              # altura da faixa que estica (intensificado: antes 74)
EYE_L = 470              # comprimento máximo do rastro
eye_ph = np.random.default_rng(9).uniform(0, 6.28, EYE_H)
EYE_MODE = "esticar"
for a in sys.argv[5:]:
    if a.startswith("olho="): EYE_MODE = a[5:]

# janelas dos efeitos no ciclo (início, duração): cada um ocupa 60% do loop, e eles se sobrepõem
# na entrada e na saída — quando o 'r' está quase voltando, o olho já começa a distorcer (e vice-versa)
JANELA = {"r": (0.0, 0.6), "olho": (0.45, 0.6)}

def stretch_env(t, who="r"):
    start, length = JANELA["r" if who == "r" else "olho"]
    u = (t - start) % 1.0
    if u >= length: return 0.0, 0.0
    u /= length
    return u, 0.5 - 0.5 * math.cos(2 * math.pi * u)

def eye_fx(img, t, center=None):
    """o olho sofre o mesmo gesto do 'r': uma coluna de pixels esticada para a direita"""
    t2, env = stretch_env(t, 'olho')
    if env < 0.01 or EYE_MODE == "nenhum": return img
    img = img.copy()
    cx, cy = (int(round(center[0])), int(round(center[1]))) if center else EYE
    y0 = cy - EYE_H // 2
    band = img[y0:y0 + EYE_H]
    wv = np.exp(-((np.arange(EYE_H) - EYE_H / 2) / (EYE_H * 0.46)) ** 4)[:, None, None]   # bordas suaves
    if EYE_MODE == "esticar":
        # intensificado: as linhas do olho também escorregam para os lados (desfigura o olho em si)
        jit = np.random.default_rng(int(t2 * 997) + 3).normal(0, 1, EYE_H)
        jit = np.convolve(jit, np.ones(3) / 3, "same") * 42 * env
        src = band.copy()
        for yy in range(EYE_H):
            d = int(jit[yy] * wv[yy, 0, 0])
            if d: band[yy, cx - 140:cx + 140] = np.roll(src[yy, cx - 140:cx + 140], d, 0)
        colpx = src[:, cx - 2:cx + 2].mean(1)                                             # coluna na íris
        lens = EYE_L * env * (0.6 + 0.4 * np.sin(eye_ph + 2 * math.pi * t2 * 2))
        xs = np.arange(W - (cx - 6))[None, :]
        on = (xs < lens[:, None]).astype(np.float32)
        fade = np.clip(1 - xs / (EYE_L * 1.1), 0, 1)
        k = (on * (0.85 + 0.15 * fade))[..., None] * wv
        seg = band[:, cx - 6:]
        band[:, cx - 6:] = seg * (1 - k) + colpx[:, None, :] * k
    elif EYE_MODE == "graos":
        r = np.random.default_rng(int(t2 * 1000))
        y = 0
        while y < EYE_H:
            h = int(r.choice([2, 3, 4, 6]))
            d = int(r.normal(0, 130) * env)
            seg = band[y:y + h, cx - 200:cx + 320]
            moved = np.roll(seg, d, 1)
            ww = wv[y:y + h]
            band[y:y + h, cx - 200:cx + 320] = seg * (1 - ww) + moved * ww
            y += h
    img[y0:y0 + EYE_H] = band
    return img

def text_mask(t):
    t, env = stretch_env(t, 'r')
    lens = Lmax * env * (0.55 + 0.45 * np.sin(rowph + 2 * math.pi * t * 2))
    st = (np.arange(Lmax)[None, :] < lens[:, None]).astype(np.float32) * col[:, None]
    st *= np.linspace(1, 0.35, Lmax)[None, :]
    # o resto do 'r' (depois do corte) aparece quando o efeito recolhe
    rest = np.zeros_like(st); rest[:, :mw - cut] = let[:, cut:]
    k = min(1.0, env * 3.0)   # some rápido no começo do esticar, volta inteiro no fim
    tail = np.maximum(rest * (1 - k), st)
    full = np.zeros((H, W), np.float32)
    full[yb - mh:yb, x0:x0 + cut] = let[:, :cut]
    full[yb - mh:yb, x0 + cut:] = tail
    return np.maximum(full * 0.94, INFO)

def frame(t):
    if PARALLAX:
        cx = CAM[0] * math.cos(2 * math.pi * t); cy = CAM[1] * math.sin(2 * math.pi * t)
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * t)
        bg = shift(lit_bg(t), -cx * DEPTH["bg"], -cy * DEPTH["bg"], 1.04 + 0.01 * breath)
        ss, sdx, sdy = 1.04 + 0.025 * breath, -cx * DEPTH["subj"], -cy * DEPTH["subj"]
        sj = shift(photo, sdx, sdy, ss)
        sa = shift(alpha, sdx, sdy, ss)[..., None]
        f = bg * (1 - sa) + sj * sa
        # o olho estica depois de montar as camadas (o rastro passa por cima do fundo),
        # na posição do olho já deslocada pela câmera
        f = eye_fx(f, t, (ss * EYE[0] + sdx + (1 - ss) * W / 2, ss * EYE[1] + sdy + (1 - ss) * H / 2))
        tm = shift(text_mask(t), -cx * DEPTH["text"], -cy * DEPTH["text"], border=cv2.BORDER_CONSTANT)[..., None]
    else:
        s = 1 + 0.025 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
        f = shift(eye_fx(photo, t), 0, 0, s)
        sa = shift(alpha, 0, 0, s)[..., None]
        tm = text_mask(t)[..., None]
    f = light_trail(f, 40 + 30 * math.sin(4 * math.pi * t))  # rastro só na foto: o texto fica limpo
    return f * (1 - tm) + OFF * tm, sa, tm

def light_trail(img, L, thresh=110, gain=0.7):
    L = int(L)
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

if "still" in sys.argv[5:]:
    # peça estática para avaliação: sem câmera, sem obturador
    # com as janelas sobrepostas, o momento mais quieto do loop é logo depois da virada (t=0,025)
    estados = [("repouso", 0.025), ("r_esticado", 0.3), ("transicao", 0.53), ("olho_esticado", 0.75)]
    if LUZES: estados += [("vermelha_falhando", 19 / N), ("azul_falhando", 54 / N)]
    a3s = cv2.GaussianBlur(alpha, (0, 0), 2)[..., None]
    for name, t in estados:
        tm = text_mask(t)[..., None]
        base = lit_bg(t) * (1 - a3s) + photo * a3s
        img = light_trail(eye_fx(base, t), 55)
        g = luz_gain(img, a3s, t) if LUZES else None
        if g is not None: img = img * g
        f = img * (1 - tm) + OFF * tm
        f = f + rng.normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{name}.png")
    print("stills ok"); sys.exit()

acc, frames = None, []
for kk in range(2 * N):
    k = kk % N; t = k / N
    f, sa, tm = frame(t)
    acc = f if acc is None else acc * 0.55 + f * 0.45
    if kk < N: continue
    o = acc
    if LUZES:                                   # falhas de luz depois do obturador: cortes secos
        g = luz_gain(acc, sa, t)
        if g is not None: o = acc * (g * (1 - tm) + tm)
    o = o * (1 - 0.12 * ((np.arange(H) + k) % 3 == 0)[:, None, None])
    o = o + rng.normal(0, 12, (H, W, 1))
    frames.append(np.clip(o, 0, 255).astype(np.uint8))

mp4, gif = OUT + ".mp4", OUT + ".gif"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", mp4],
                     stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                "scale=432:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=5", gif], check=True)
print(OUT, os.path.getsize(gif) // 1024, "KB gif")
