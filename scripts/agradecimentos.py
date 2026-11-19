"""oscillama — talhr · AGRADECIMENTOS (card 4 do carrossel), sem rosto
fundos (recortes abstratos da foto 09, longe do rosto):
  luz      -> cortina vermelha com o feixe de luz, girada 180° (a luz vem de cima)
  magenta  -> gradiente vermelho/magenta com a luz entrando pela direita
uso (da raiz do repositório):
  python3 scripts/agradecimentos.py arte/estaticas/agradecimentos [luz] [magenta]
  python3 scripts/agradecimentos.py arte/animacoes/04_agradecimentos_3d luz 3d
3d: como a ficha — profundidade pela luz da imagem, texto quase parado e fora do obturador lento
"""
import sys, os, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTES = os.path.join(RAIZ, "fontes")
MONO = os.path.join(FONTES, "JetBrainsMono-Regular.ttf")
MONO_M = os.path.join(FONTES, "JetBrainsMono-Medium.ttf")
OUT = sys.argv[1]
ANIM = "3d" in sys.argv[2:]
MODES = [m for m in sys.argv[2:] if m not in ("3d", "quadrado")] or ["magenta"]   # aprovado: magenta ("luz" estourava o topo)
QUADRADO = "quadrado" in sys.argv   # carrossel 1:1 (1080x1080), na proporção da capa do EP
W, H = 1080, 1350
if QUADRADO: H = 1080
OFF = np.array([236, 228, 232], np.float32)

def light_trail(img, L, thresh=110, gain=0.7):
    L = int(L)
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

def background(mode):
    im = Image.open(os.path.join(RAIZ, "09.png")).convert("RGB")
    if mode == "luz":
        crop = im.crop((0, 300, 760, 1250)).rotate(180)   # feixe no meio da tela, longe do lettering
    else:
        crop = im.crop((1260, 100, 2080, 920)) if QUADRADO else im.crop((1260, 0, 2080, 1025))
    bg = np.asarray(crop.resize((W, H), Image.LANCZOS)).astype(np.float32)
    # o recorte é ampliado ~1,3x: um leve desfoque evita que o granulado original vire "pixel"
    return cv2.GaussianBlur(bg, (0, 0), 1.2)

# ------------------------------------------------------------ texto
INTRO = ("este ep também é resultado de encontros, escutas e trocas. agradeço a todas as pessoas "
         "que dedicaram um tempo para ouvir as músicas antes do lançamento e compartilhar suas "
         "impressões, percepções e carinho. cada escuta foi importante para que este trabalho "
         "encontrasse seu caminho.")
FECHO = "com carinho e gratidão:"
NOMES = ["ayla lemos", "boro lacerda", "briar aguarrás", "clau aniz", "diego silvestre",
         "georges boris", "glhrmee", "joão vitor fidanza", "marcelo rossas", "marianne bonfim",
         "roberto borges", "samuel carvalho", "taís monteiro", "théo fonseca", "tiago campos",
         "uirá dos reis", "yuri costa"]

def wrap_px(text, font, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if font.getlength(t) <= width: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def text_layers():
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    M, MT, MB = 92, 86, 100
    lt = Image.open(os.path.join(RAIZ, "assets", "lettering_talhr.png"))
    lt = lt.resize((150, int(lt.size[1] * 150 / lt.size[0])), Image.LANCZOS)
    t.paste(255, (M, MT), lt)
    d.text((W - M, MT + 6), "agradecimentos", font=ImageFont.truetype(MONO_M, 17), fill=230, anchor="ra")

    f_txt = ImageFont.truetype(MONO, 23)      # corpo 23, o mesmo da contracapa
    f_nome = ImageFont.truetype(MONO_M, 23)
    intro = wrap_px(INTRO, f_txt, W - 2 * M)
    COLS = 3
    ROWS = -(-len(NOMES) // COLS)               # 17 nomes → colunas de 6, 6 e 5
    LEAD_T, LEAD_N = 34, 36
    total = len(intro) * LEAD_T + 34 + LEAD_T + 22 + ROWS * LEAD_N
    y = H - MB - total
    top = y
    for ln in intro:
        d.text((M, y), ln, font=f_txt, fill=235, anchor="la"); y += LEAD_T
    y += 34
    d.text((M, y), FECHO, font=f_txt, fill=235, anchor="la"); y += LEAD_T + 22
    colw = (W - 2 * M) / COLS
    for i, nome in enumerate(NOMES):           # em ordem alfabética, por coluna
        c, r = divmod(i, ROWS)
        d.text((M + c * colw, y + r * LEAD_N), nome, font=f_nome, fill=250, anchor="la")
    a = np.asarray(t).astype(np.float32) / 255
    veil = np.zeros((H, W), np.float32); veil[top - 60:, :] = 1
    veil = cv2.GaussianBlur(veil, (0, 0), 70)
    return a, veil, top

TM, VEIL, TOP = text_layers()

if not ANIM:
    for mode in MODES:
        f = light_trail(background(mode), 55)
        f = f * (1 - 0.6 * VEIL[..., None])
        f = f * (1 - TM[..., None]) + OFF * TM[..., None]
        f = f + np.random.default_rng(21).normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{mode}.png")
        print(mode, "ok; texto começa em", TOP)
    sys.exit()

# ------------------------------------------------------------ animação 3D (mesmo sistema da ficha)
FPS, N = 12, 120
CAM = (20, 10)
DEPTH_BG = (0.3, 1.2)
DEPTH_TEXT = 0.15
bg = background(MODES[0])
lum = cv2.GaussianBlur(bg.mean(2) / 255, (0, 0), 25)
depth = DEPTH_BG[0] + (DEPTH_BG[1] - DEPTH_BG[0]) * (lum - lum.min()) / (lum.max() - lum.min() + 1e-6)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(4)

def shift(img, dx, dy, border=cv2.BORDER_CONSTANT):
    return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

def frame(t):
    cx = CAM[0] * math.cos(2 * math.pi * t); cy = CAM[1] * math.sin(2 * math.pi * t)
    s = 1.05 + 0.02 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    mx = (XX - W / 2) / s + W / 2 + cx * depth
    my = (YY - H / 2) / s + H / 2 + cy * depth
    f = cv2.remap(bg, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    f = light_trail(f, 40 + 30 * math.sin(4 * math.pi * t))
    veil = shift(VEIL, -cx * DEPTH_TEXT, -cy * DEPTH_TEXT, cv2.BORDER_REPLICATE)[..., None]
    f = f * (1 - 0.6 * veil)
    return f, shift(TM, -cx * DEPTH_TEXT, -cy * DEPTH_TEXT)[..., None]

acc, frames = None, []
for kk in range(2 * N):
    k = kk % N; t = k / N
    f, tm = frame(t)
    acc = f if acc is None else acc * 0.55 + f * 0.45
    if kk < N: continue
    o = acc * (1 - tm) + OFF * tm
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
