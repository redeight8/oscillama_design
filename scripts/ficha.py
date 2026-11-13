"""oscillama — talhr · FICHA TÉCNICA (card 3 do carrossel), sem o rosto do Felipe
fundos:
  onda     -> recorte da foto 11 só na região das ondas de distorção
  ausencia -> fundo da foto 01 (contracapa) sem a figura: o 'esticar' segue desenhando o contorno de onde ele estava
versão aprovada: onda, com 3D
uso (da raiz do repositório):
  python3 scripts/ficha.py arte/estaticas/ficha onda                 (estática)
  python3 scripts/ficha.py arte/animacoes/03_ficha_3d onda 3d        (animação, sincronizada com capa e contracapa)
3d: sem figura para recortar, a profundidade vem da luz da imagem (ondas claras = mais perto);
    o texto fica quase parado e fora do obturador lento, para leitura estável;
    as ondas ondulam devagar; câmera 20x10 px, 10 s, 12 fps, slow shutter, como nos outros cards
"""
import sys, os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTES = os.path.join(RAIZ, "fontes")
MONO = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")
MONO_L = os.path.join(FONTES, "JetBrainsMono-Light.ttf")
MONO_M = os.path.join(FONTES, "JetBrainsMono-Medium.ttf")
OUT = sys.argv[1]
ANIM = "3d" in sys.argv[2:]
MODES = [m for m in sys.argv[2:] if m not in ("3d", "quadrado")] or ["onda", "ausencia"]
QUADRADO = "quadrado" in sys.argv   # carrossel 1:1 (1080x1080), na proporção da capa do EP
W, H = 1080, 1350
if QUADRADO: H = 1080
OFF = np.array([236, 228, 232], np.float32)

def light_trail(img, L, thresh=110, gain=0.7):
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

# ------------------------------------------------------------ fundos
def bg_onda():
    im = Image.open(os.path.join(RAIZ, "11.png")).convert("RGB")
    # região das ondas, à direita e abaixo do rosto (sem rosto)
    x0, y0, cw = 1060, 1400, 1020
    ch = cw if QUADRADO else int(cw * 5 / 4)
    if QUADRADO: y0 += 127
    y0 = min(y0, im.size[1] - ch)
    return np.asarray(im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)).astype(np.float32)

def bg_ausencia():
    im = Image.open(os.path.join(RAIZ, "01.png")).convert("RGB")
    mk = Image.open(os.path.join(RAIZ, "assets", "mascara_01.png")).convert("L")
    w, h = im.size; nh = int(w * 5 / 4); y0 = int((h - nh) * 0.35)
    crop = lambda x: x.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)
    photo = np.asarray(crop(im)).astype(np.float32)
    alpha = np.asarray(crop(mk)).astype(np.float32) / 255
    r, g, b = photo[..., 0], photo[..., 1], photo[..., 2]
    eyes = ((r > 110) & (r > g * 1.8) & (r > b * 1.3)).astype(np.uint8) * 255
    eyes = cv2.dilate(eyes, np.ones((17, 17), np.uint8)).astype(np.float32) / 255
    keep = np.maximum(alpha, eyes)
    small = cv2.resize(photo.astype(np.uint8), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hole = cv2.dilate(cv2.resize((keep > 0.05).astype(np.uint8) * 255, (W // 4, H // 4)), np.ones((11, 11), np.uint8))
    fill = cv2.inpaint(small, hole, 25, cv2.INPAINT_TELEA)
    fill = cv2.GaussianBlur(cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 14).astype(np.float32)
    k3 = cv2.GaussianBlur(keep, (0, 0), 6)[..., None]
    bg = photo * (1 - k3) + fill * k3
    # o 'esticar' da contracapa, ancorado no contorno que ficou vazio (intensidade 0.85)
    rr = np.random.default_rng(5); out = bg.copy(); INT = 0.85
    on = np.convolve(rr.normal(0, 1, H + 40), np.ones(9) / 9, "same")[20:20 + H] > -0.05
    for y in range(H):
        xs = np.where(alpha[y] > 0.5)[0]
        if len(xs): xl, xr = int(xs.min()), int(xs.max())
        else: xl = xr = int(W * 0.47 + rr.normal(0, 40))
        Ll, Lr = int(INT * rr.uniform(120, 700)), int(INT * rr.uniform(120, 700))
        if not on[y]: continue
        a0 = max(0, xl - Ll)
        if xl > a0:
            k = INT * np.linspace(0.25, 1, xl - a0)[:, None]
            out[y, a0:xl] = bg[y, a0:xl] * (1 - k) + bg[y, max(0, xl - 4)] * k
        b1 = min(W, xr + Lr)
        if b1 > xr:
            k = INT * np.linspace(1, 0.25, b1 - xr)[:, None]
            out[y, xr:b1] = bg[y, xr:b1] * (1 - k) + bg[y, min(W - 1, xr + 4)] * k
    return out

# ------------------------------------------------------------ texto
SECOES = [
    ("composição e produção musical", [
        ("", ["todas as faixas compostas, arranjadas, gravadas, produzidas,",
              "mixadas e masterizadas por felipe couto."]),
    ]),
    ("samples e colaborações", [
        ("daryã", ["sample vocal de ceci mesquita (jangada pirata),",
                   "processado por meio de sampler granular."]),
        ("talhr", ["sample de flauta de clarisse aires,",
                   "processado por meio de sampler granular."]),
    ]),
    ("direção de arte e audiovisual", [
        ("capa do ep, fotografia, vídeo, design e direção de imagem", "taís monteiro"),
        ("desenho de luz e iluminação", "samuel carvalho"),
        ("assistência de iluminação", "marianne bonfim"),
        ("arte de lançamento", "théo fonseca"),
    ]),
]

def wrap_px(text, font, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if font.getlength(t) <= width: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def text_layers():
    """retorna (máscara do texto, máscara da área escurecida atrás do texto)"""
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    M = 92                     # margem lateral (antes 52)
    MT, MB = 86, 100           # margens de cima e de baixo (antes 46 e 60)
    lt = Image.open(os.path.join(RAIZ, "assets", "lettering_talhr.png"))
    lt = lt.resize((150, int(lt.size[1] * 150 / lt.size[0])), Image.LANCZOS)
    t.paste(255, (M, MT), lt)
    d.text((W - M, MT + 6), "ficha técnica", font=ImageFont.truetype(MONO_M, 17), fill=230, anchor="ra")

    # legibilidade: corpo 23, o mesmo da contracapa
    f_sec = ImageFont.truetype(MONO_M, 15)
    f_role = ImageFont.truetype(MONO, 23)
    f_name = ImageFont.truetype(MONO_M, 23)
    COL1, RIGHT = M, W - M
    COL2_S = M + 150           # samples: nome da faixa curto, descrição larga
    COL2_D = M + 560           # direção: função larga, nome à direita
    LEAD = 34
    # mede a altura total para ancorar o bloco embaixo
    def layout(draw):
        y = 0
        for i, (sec, items) in enumerate(SECOES):
            if draw: d.text((COL1, Y0 + y), f"{i + 1:02d}  {sec}", font=f_sec, fill=170, anchor="la")
            y += 40
            for role, txt in items:
                if role == "":
                    for ln in (txt if isinstance(txt, list) else wrap_px(txt, f_role, RIGHT - COL1)):
                        if draw: d.text((COL1, Y0 + y), ln, font=f_role, fill=235, anchor="la")
                        y += LEAD
                elif sec.startswith("samples"):
                    if draw: d.text((COL1, Y0 + y), role, font=f_name, fill=245, anchor="la")
                    for ln in (txt if isinstance(txt, list) else wrap_px(txt, f_role, RIGHT - COL2_S)):
                        if draw: d.text((COL2_S, Y0 + y), ln, font=f_role, fill=225, anchor="la")
                        y += LEAD
                else:
                    rl = wrap_px(role, f_role, COL2_D - COL1 - 24)
                    for j, ln in enumerate(rl):
                        if draw: d.text((COL1, Y0 + y + j * LEAD), ln, font=f_role, fill=200, anchor="la")
                    if draw: d.text((COL2_D, Y0 + y), txt, font=f_name, fill=245, anchor="la")
                    y += LEAD * len(rl)
                y += 8
            y += 34
        return y
    global Y0
    Y0 = 0
    total = layout(False)
    Y0 = H - MB - total + 34
    print('ficha: bloco de', total, 'px')
    layout(True)
    a = np.asarray(t).astype(np.float32) / 255
    # véu escuro suave atrás do bloco de créditos, para leitura sobre fundos movimentados
    veil = np.zeros((H, W), np.float32)
    veil[Y0 - 60:, :] = 1
    veil = cv2.GaussianBlur(veil, (0, 0), 70)
    return a, veil, Y0

TM, VEIL, Y0 = text_layers()

if not ANIM:
    for mode in MODES:
        bg = bg_onda() if mode == "onda" else bg_ausencia()
        f = light_trail(bg, 55)
        f = f * (1 - 0.55 * VEIL[..., None])
        tm = TM[..., None]
        f = f * (1 - tm) + OFF * tm
        f = f + np.random.default_rng(21).normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{mode}.png")
        print(mode, "ok; créditos começam em", Y0)
    sys.exit()

# ------------------------------------------------------------ animação 3D
import subprocess
FPS, N = 12, 120
CAM = (20, 10)
DEPTH_BG = (0.3, 1.2)       # profundidade do fundo: escuro -> claro
DEPTH_TEXT = 0.15          # texto quase parado (~3 px): textos longos precisam de leitura estável
bg = bg_onda() if MODES[0] == "onda" else bg_ausencia()
lum = cv2.GaussianBlur(bg.mean(2) / 255, (0, 0), 25)
depth = DEPTH_BG[0] + (DEPTH_BG[1] - DEPTH_BG[0]) * (lum - lum.min()) / (lum.max() - lum.min() + 1e-6)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
CXs, CYs = XX - W / 2, YY - H / 2
rng = np.random.default_rng(4)

def shift(img, dx, dy, border=cv2.BORDER_CONSTANT):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

def frame(t):
    cx = CAM[0] * math.cos(2 * math.pi * t); cy = CAM[1] * math.sin(2 * math.pi * t)
    s = 1.05 + 0.02 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    # ondulação lenta + parallax pela profundidade (amostragem inversa)
    wave = 9 * np.sin(2 * np.pi * YY / 340 + 2 * math.pi * t) + 4 * np.sin(2 * np.pi * YY / 97 - 4 * math.pi * t)
    mx = (CXs / s + W / 2) + cx * depth + wave
    my = (CYs / s + H / 2) + cy * depth
    f = cv2.remap(bg, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    f = light_trail(f, int(40 + 30 * math.sin(4 * math.pi * t)))
    veil = shift(VEIL, -cx * DEPTH_TEXT, -cy * DEPTH_TEXT, cv2.BORDER_REPLICATE)[..., None]
    f = f * (1 - 0.55 * veil)
    tm = shift(TM, -cx * DEPTH_TEXT, -cy * DEPTH_TEXT)[..., None]
    return f, tm

acc, frames = None, []
for kk in range(2 * N):
    k = kk % N; t = k / N
    f, tm = frame(t)
    acc = f if acc is None else acc * 0.55 + f * 0.45      # obturador lento só no fundo
    if kk < N: continue
    o = acc * (1 - tm) + OFF * tm                           # texto entra depois: sempre nítido
    o = o * (1 - 0.12 * ((np.arange(H) + k) % 3 == 0)[:, None, None])
    o = o + rng.normal(0, 12, (H, W, 1))
    frames.append(np.clip(o, 0, 255).astype(np.uint8))

mp4, gif = OUT + ".mp4", OUT + ".gif"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                      "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
for fr in frames: p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                "scale=432:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=5", gif], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-c:v", "libx264", "-preset", "slow", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + "_instagram.mp4"], check=True)
print(OUT, os.path.getsize(mp4) // 1024, "KB mp4")
