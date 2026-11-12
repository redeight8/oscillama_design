"""oscillama — talhr · CAPA (card 1 do carrossel), foto 15
- lettering "talhr" extraído da capa do EP; o braço do 'r' estica (time-stretch) e volta inteiro
- o olho do Felipe estica com o mesmo gesto, alternando com o 'r' (r: 0-5 s, olho: 5-10 s)
- zoom 15%: olho na linha do terço superior
- 3d: parallax em 3 camadas (fundo / Felipe / texto), câmera em órbita 20x10 px, 10 s, 12 fps, slow shutter
uso (da raiz do repositório):
  python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/animacoes/01_capa_3d 3d olho=esticar
  python3 scripts/capa.py 15.png assets/mascara_15.png assets/lettering_talhr.png arte/estaticas/capa still olho=esticar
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

# ---------------- luzes do fundo: o halo vermelho e a esfera azul apagam e acendem
LUZES = "luzes" in sys.argv[5:]
LUZ_BASE = 0.10                                        # quanto sobra de luz com tudo apagado
_rb = cv2.GaussianBlur(bg_plate, (0, 0), 30)
W_RED = (_rb[..., 0] / (_rb[..., 0] + _rb[..., 2] + 1e-3))[..., None]   # peso da luz vermelha por pixel
W_BLUE = 1 - W_RED

FLICK = [0.55, 0.05, 0.85, 0.2, 1.0, 0.6]              # o tremido de uma lâmpada pegando
def luz_env(t, off0, off1, fade=0.03, flick=0.05):
    """1 = acesa. apaga com um fade curto em off0, fica apagada, e volta tremendo até off1"""
    if t < off0 or t >= off1: return 1.0
    if t < off0 + fade: return 1 - (t - off0) / fade
    if t < off1 - flick: return 0.0
    i = int((t - (off1 - flick)) / flick * len(FLICK))
    return FLICK[min(i, len(FLICK) - 1)]

def luz_vermelha(t): return luz_env(t, 0.26, 0.44)    # apaga enquanto o 'r' estica
def luz_azul(t):     return luz_env(t, 0.60, 0.80)    # apaga enquanto o olho estica

def lit_bg(t):
    if not LUZES: return bg_plate
    g = LUZ_BASE + (1 - LUZ_BASE) * (W_RED * luz_vermelha(t) + W_BLUE * luz_azul(t))
    return bg_plate * g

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
x0, yb = 70, int(H * 0.80)
Lmax = W - (x0 + cut)
rowph = np.random.default_rng(3).uniform(0, 6.28, mh)

arm = np.where(col > 0.4)[0]           # linhas do braço do 'r' (a faixa que estica)
ARM_TOP = yb - mh + int(arm.min())

def f_(path, size): return ImageFont.truetype(path, size)

def info_mask():
    # cada informação aparece UMA vez (versão para o dia do lançamento, sem data):
    # talhr · oscillama · passado/presente/futuro · disponível em todas as plataformas digitais
    # · gêneros · laboratório de criação sonora
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    M = 52
    d.text((M, 50), "oscillama", font=f_(MONO_M, 19), fill=255, anchor="la")
    lx0, lx1 = x0 + cut + 6, W - M - 40
    for i, w in enumerate(["passado", "presente", "futuro"]):
        x = lx0 + (lx1 - lx0) * i / 2
        d.text((x, ARM_TOP - 24), w, font=f_(MONO_M, 13), fill=200, anchor=["ls", "ms", "rs"][i])
        d.line([(x, ARM_TOP - 19), (x, ARM_TOP - 13)], fill=170, width=1)
    # base: disponível em todas as plataformas digitais
    d.text((x0 + 8, yb + 32), "disponível em todas as plataformas digitais", font=f_(MONO_M, 17), fill=240, anchor="la")
    # frase vertical: lida de baixo para cima, centralizada entre a esfera azul e o rastro do 'r'
    SPHERE_BOTTOM = round(zoom_y(350))      # a esfera sobe com o zoom
    frase = "ambient / idm / house / techno  ·  laboratório de criação sonora"
    fv = f_(MONO_M, 12)
    L = int(fv.getlength(frase)) + 4
    v = Image.new("L", (L, 22), 0)
    ImageDraw.Draw(v).text((L // 2, 11), frase, font=fv, fill=195, anchor="mm")
    v = v.rotate(90, expand=True)
    cyv = (SPHERE_BOTTOM + ARM_TOP - 30) / 2
    t.paste(v, (W - 46, int(cyv - L / 2)), v)
    print(f"frase vertical: {int(cyv - L/2)}..{int(cyv + L/2)} (centro {cyv:.0f}); espaço {SPHERE_BOTTOM}..{ARM_TOP}")
    return np.asarray(t).astype(np.float32) / 255
INFO = info_mask()

EYE_H = 74               # altura da faixa que estica
EYE_L = 470              # comprimento máximo do rastro
eye_ph = np.random.default_rng(9).uniform(0, 6.28, EYE_H)
EYE_MODE = "esticar"
for a in sys.argv[5:]:
    if a.startswith("olho="): EYE_MODE = a[5:]

def stretch_env(t, who="r"):
    """o 'r' estica na 1ª metade do ciclo, o olho na 2ª: os dois se alternam"""
    half = 0 if who == "r" else 1
    if int(t * 2) % 2 != half: return 0.0, 0.0
    u = (2 * t) % 1.0
    return u, 0.5 - 0.5 * math.cos(2 * math.pi * u)

def eye_fx(img, t, center=None):
    """o olho sofre o mesmo gesto do 'r': uma coluna de pixels esticada para a direita"""
    t2, env = stretch_env(t, 'olho')
    if env < 0.01 or EYE_MODE == "nenhum": return img
    img = img.copy()
    cx, cy = (int(round(center[0])), int(round(center[1]))) if center else EYE
    y0 = cy - EYE_H // 2
    band = img[y0:y0 + EYE_H]
    wv = np.exp(-((np.arange(EYE_H) - EYE_H / 2) / (EYE_H * 0.42)) ** 4)[:, None, None]   # bordas suaves
    if EYE_MODE == "esticar":
        colpx = band[:, cx - 2:cx + 2].mean(1)                                            # coluna na íris
        lens = EYE_L * env * (0.55 + 0.45 * np.sin(eye_ph + 2 * math.pi * t2 * 2))
        xs = np.arange(W - (cx - 6))[None, :]
        on = (xs < lens[:, None]).astype(np.float32)
        fade = np.clip(1 - xs / (EYE_L * 1.1), 0, 1)
        k = (on * (0.6 + 0.4 * fade))[..., None] * wv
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
        tm = text_mask(t)[..., None]
    f = light_trail(f, 40 + 30 * math.sin(4 * math.pi * t))  # rastro só na foto: o texto fica limpo
    return f * (1 - tm) + OFF * tm

def light_trail(img, L, thresh=110, gain=0.7):
    L = int(L)
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

if "still" in sys.argv[5:]:
    # peça estática para avaliação: sem câmera, sem obturador
    estados = [("repouso", 0.0), ("r_esticado", 0.25), ("olho_esticado", 0.75)]
    if LUZES: estados += [("vermelha_apagada", 0.36), ("azul_apagada", 0.70)]
    a3s = cv2.GaussianBlur(alpha, (0, 0), 2)[..., None]
    for name, t in estados:
        tm = text_mask(t)[..., None]
        base = lit_bg(t) * (1 - a3s) + photo * a3s
        f = light_trail(eye_fx(base, t), 55) * (1 - tm) + OFF * tm
        f = f + rng.normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{name}.png")
    print("stills ok"); sys.exit()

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
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", mp4],
                     stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                "scale=432:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=5", gif], check=True)
print(OUT, os.path.getsize(gif) // 1024, "KB gif")
