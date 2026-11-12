"""oscillama — talhr · ANÚNCIO DA DATA (post de feed, semana anterior ao lançamento), foto 10
- o mesmo gesto da capa: o braço do 'r' estica... e desta vez termina na data (o tempo até o lançamento)
- 3d: parallax em 3 camadas (fundo / Felipe / texto), câmera em órbita 20x10 px, 10 s, 12 fps, slow shutter
uso (da raiz do repositório):
  python3 scripts/anuncio.py arte/estaticas/anuncio still
  python3 scripts/anuncio.py arte/animacoes/00_anuncio_3d 3d
"""
import sys, os, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTES = os.path.join(RAIZ, "fontes")
MONO_M = os.path.join(FONTES, "JetBrainsMono-Medium.ttf")
OUT = sys.argv[1]
MODE = sys.argv[2] if len(sys.argv) > 2 else "still"
W, H, FPS, N = 1080, 1350, 12, 120
CAM = (20, 10)
DEPTH = {"bg": 0.35, "subj": 1.0, "text": 1.2}
CUT = 0.86
OFF = np.array([236, 228, 232], np.float32)
rng = np.random.default_rng(4)

def crop45(im):
    w, h = im.size; nh = int(w * 5 / 4); y0 = (h - nh) // 2
    return im.crop((0, y0, w, y0 + nh)).resize((W, H), Image.LANCZOS)

photo = np.asarray(crop45(Image.open(os.path.join(RAIZ, "10.png")).convert("RGB"))).astype(np.float32)
alpha = np.asarray(crop45(Image.open(os.path.join(RAIZ, "assets", "mascara_10.png")).convert("L"))).astype(np.float32) / 255

small = cv2.resize(photo.astype(np.uint8), (W // 3, H // 3), interpolation=cv2.INTER_AREA)
hole = cv2.dilate(cv2.resize((alpha > 0.15).astype(np.uint8) * 255, (W // 3, H // 3)), np.ones((9, 9), np.uint8))
fill = cv2.GaussianBlur(cv2.resize(cv2.inpaint(small, hole, 12, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 6)
a3 = cv2.GaussianBlur(alpha, (0, 0), 3)[..., None]
bg_plate = photo * (1 - a3) + fill.astype(np.float32) * a3

def shift(img, dx, dy, scale=1.0, border=cv2.BORDER_REFLECT):
    M = np.float32([[scale, 0, dx + (1 - scale) * W / 2], [0, scale, dy + (1 - scale) * H / 2]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)

def light_trail(img, L, thresh=110, gain=0.7):
    L = int(L)
    hi = np.clip(img - thresh, 0, None) * (255 / (255 - thresh))
    c = np.cumsum(hi, axis=0); sh = np.roll(c, L, axis=0); sh[:L] = 0
    return np.maximum(img, (c - sh) / L * gain)

# ---------------------------------------------------------------- texto
m = Image.open(os.path.join(RAIZ, "assets", "lettering_talhr.png"))
sc = 440 / m.size[0]
m = m.resize((int(m.size[0] * sc), int(m.size[1] * sc)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
let = np.asarray(m).astype(np.float32) / 255
mh, mw = let.shape
cut = int(mw * CUT)
col = let[:, cut - 1:cut + 2].mean(1)
arm = np.where(col > 0.4)[0]
x0, yb = 92, int(H * 0.84)
ARM_TOP, ARM_BOT = yb - mh + int(arm.min()), yb - mh + int(arm.max())
rowph = np.random.default_rng(3).uniform(0, 6.28, mh)

# a data, alinhada à direita e centrada na altura do braço do 'r'
f_date = ImageFont.truetype(MONO_M, 96)
DATE = "26.11"
bb = f_date.getbbox(DATE, anchor="la")
date_w, date_h = bb[2] - bb[0], bb[3] - bb[1]
DATE_X = W - 92 - date_w
DATE_Y = (ARM_TOP + ARM_BOT) / 2 - date_h / 2
GAP = 26
Lmax = int(DATE_X - GAP - (x0 + cut))           # o esticado termina rente à data

def static_text():
    t = Image.new("L", (W, H), 0); d = ImageDraw.Draw(t)
    M = 92
    d.text((M, 86), "oscillama", font=ImageFont.truetype(MONO_M, 19), fill=255, anchor="la")
    d.text((W - M, 86), "novo ep", font=ImageFont.truetype(MONO_M, 19), fill=255, anchor="ra")
    d.text((DATE_X - bb[0], DATE_Y - bb[1]), DATE, font=f_date, fill=255, anchor="la")
    d.text((x0 + 6, yb + 30), "em todas as plataformas digitais", font=ImageFont.truetype(MONO_M, 18), fill=240, anchor="la")
    return np.asarray(t).astype(np.float32) / 255
STATIC = static_text()

def env_at(t):
    """o 'r' estica até a data na 1ª metade do ciclo, segura um instante e recolhe"""
    u = t
    return 0.5 - 0.5 * math.cos(2 * math.pi * u)

def text_mask(t):
    env = env_at(t)
    lens = Lmax * min(1.0, env * 1.15) * (0.82 + 0.18 * np.sin(rowph + 2 * math.pi * t * 2))
    st = (np.arange(Lmax)[None, :] < lens[:, None]).astype(np.float32) * col[:, None]
    st *= np.linspace(1, 0.55, Lmax)[None, :]
    rest = np.zeros_like(st); rest[:, :mw - cut] = let[:, cut:]
    k = min(1.0, env * 3.0)
    tail = np.maximum(rest * (1 - k), st)
    full = np.zeros((H, W), np.float32)
    full[yb - mh:yb, x0:x0 + cut] = let[:, :cut]
    full[yb - mh:yb, x0 + cut:x0 + cut + Lmax] = tail
    return np.maximum(full * 0.95, STATIC)

# véu escuro na base, para o texto sobre a camiseta
VEIL = np.zeros((H, W), np.float32); VEIL[ARM_TOP - 220:, :] = 1
VEIL = cv2.GaussianBlur(VEIL, (0, 0), 80)[..., None]

def frame(t, still=False):
    cx = 0 if still else CAM[0] * math.cos(2 * math.pi * t)
    cy = 0 if still else CAM[1] * math.sin(2 * math.pi * t)
    breath = 0 if still else 0.5 - 0.5 * math.cos(2 * math.pi * t)
    bg = shift(bg_plate, -cx * DEPTH["bg"], -cy * DEPTH["bg"], 1.04 + 0.01 * breath)
    ss = 1.04 + 0.025 * breath
    sj = shift(photo, -cx * DEPTH["subj"], -cy * DEPTH["subj"], ss)
    sa = shift(alpha, -cx * DEPTH["subj"], -cy * DEPTH["subj"], ss)[..., None]
    f = bg * (1 - sa) + sj * sa
    f = light_trail(f, 55 if still else 40 + 30 * math.sin(4 * math.pi * t))
    f = f * (1 - 0.5 * VEIL)
    tm = shift(text_mask(t), -cx * DEPTH["text"], -cy * DEPTH["text"], border=cv2.BORDER_CONSTANT)[..., None]
    return f, tm

if MODE == "still":
    for name, t in [("repouso", 0.0), ("esticado", 0.5)]:
        f, tm = frame(t, still=True)
        f = f * (1 - tm) + OFF * tm + rng.normal(0, 12, (H, W, 1))
        Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(f"{OUT}_{name}.png")
    print("stills ok; Lmax", Lmax); sys.exit()

acc, frames = None, []
for kk in range(2 * N):
    k = kk % N; t = k / N
    f, tm = frame(t)
    f = f * (1 - tm) + OFF * tm
    acc = f if acc is None else acc * 0.55 + f * 0.45
    if kk < N: continue
    o = acc * (1 - 0.12 * ((np.arange(H) + k) % 3 == 0)[:, None, None])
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
