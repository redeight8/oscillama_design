"""oscillama — talhr · LOGOS ANIMADAS (assets avulsos, fundo transparente)
  talhr     — o braço do 'r' estica (time-stretch) e volta inteiro            · 5 s
  oscillama — uma onda de oscilador atravessa as letras, cresce e se acalma   · 4 s
cada uma em duas cores: off-white (o das peças) e a cor original da capa.
saídas por logo/cor:
  .mov  ProRes 4444 com transparência (Premiere, After Effects, DaVinci, Final Cut)
  .webm VP9 com transparência (web)
  .gif  transparente (prévia / uso rápido)
  _fundo-preto.mp4  sobre preto, para apps sem transparência (usar em modo "tela"/screen)
  .png  estático, transparente
uso (da raiz do repositório):
  python3 scripts/logos.py arte/logos [talhr] [oscillama]
"""
import sys, os, math, subprocess
import numpy as np, cv2
from PIL import Image

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = sys.argv[1]
QUAIS = [a for a in sys.argv[2:] if a in ("talhr", "oscillama")] or ["talhr", "oscillama"]
W, H, FPS = 1920, 1080, 12
CORES = {"offwhite": (236, 228, 232), "original": None}
COR_ORIGINAL = {"talhr": (223, 5, 14), "oscillama": (33, 81, 237)}
os.makedirs(OUT, exist_ok=True)

def load_logo(name, width):
    m = Image.open(os.path.join(RAIZ, "assets", f"logo_{name}_alpha.png"))
    h = int(m.size[1] * width / m.size[0])
    return np.asarray(m.resize((width, h), Image.LANCZOS)).astype(np.float32) / 255

def place(piece, x, y):
    a = np.zeros((H, W), np.float32)
    h, w = piece.shape
    a[y:y + h, x:x + w] = piece
    return a

# ------------------------------------------------------------------ talhr
def talhr_frames():
    N = 5 * FPS
    lg = load_logo("talhr", 1000)
    mh, mw = lg.shape
    x0, y0 = (W - mw) // 2 - 120, (H - mh) // 2      # um pouco à esquerda: o esticado tem para onde ir
    cut = int(mw * 0.86)
    col = lg[:, cut - 2:cut + 2].mean(1)
    Lmax = W - 60 - (x0 + cut)
    rowph = np.random.default_rng(3).uniform(0, 6.28, mh)
    xs = np.arange(Lmax)[None, :]
    fade = np.linspace(1, 0.0, Lmax)[None, :] ** 0.7
    frames = []
    for k in range(N):
        t = k / N
        env = 0.5 - 0.5 * math.cos(2 * math.pi * t)
        lens = Lmax * env * (0.55 + 0.45 * np.sin(rowph + 2 * math.pi * t * 2))
        st = (xs < lens[:, None]).astype(np.float32) * col[:, None] * fade
        rest = np.zeros_like(st); rest[:, :mw - cut] = lg[:, cut:]
        kk = min(1.0, env * 3.0)                         # o resto do 'r' volta quando o esticado recolhe
        tail = np.maximum(rest * (1 - kk), st)
        a = np.zeros((H, W), np.float32)
        a[y0:y0 + mh, x0:x0 + cut] = lg[:, :cut]
        a[y0:y0 + mh, x0 + cut:x0 + cut + Lmax] = tail
        frames.append(a)
    return frames, place(lg, x0, y0)

# ------------------------------------------------------------------ oscillama
def oscillama_frames():
    N = 4 * FPS
    lg = load_logo("oscillama", 1500)
    mh, mw = lg.shape
    x0, y0 = (W - mw) // 2, (H - mh) // 2
    base = place(lg, x0, y0)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    frames = []
    for k in range(N):
        t = k / N
        env = math.sin(math.pi * t) ** 2                # cresce e se acalma dentro do loop
        ph = 2 * math.pi * t
        dy = 46 * env * (np.sin(2 * np.pi * xx / 520 - ph * 2) + 0.3 * np.sin(2 * np.pi * xx / 170 + ph * 3))
        dx = 10 * env * np.sin(2 * np.pi * yy / 140 + ph * 2)
        frames.append(cv2.remap(base, xx + dx, yy - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT))
    return frames, base

# ------------------------------------------------------------------ obturador lento + export
def shutter(frames, keep=0.5):
    acc, out = None, []
    for rep in range(2):                               # 1ª volta aquece: o loop emenda
        for a in frames:
            acc = a if acc is None else np.maximum(a, acc * keep + a * (1 - keep))
            if rep: out.append(acc.copy())
    return out

def export(name, cor_nome, rgb, alphas, still):
    stem = f"{OUT}/{name}_{cor_nome}"
    col = np.array(rgb, np.uint8)
    def rgba(a):
        f = np.empty((H, W, 4), np.uint8); f[..., :3] = col; f[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        return f
    Image.fromarray(rgba(still)).save(stem + ".png")
    raw = ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    jobs = {
        ".mov": ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "16"],
        ".webm": ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "28", "-auto-alt-ref", "0"],
    }
    for ext, args in jobs.items():
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", *raw, *args, stem + ext], stdin=subprocess.PIPE)
        for a in alphas: p.stdin.write(rgba(a).tobytes())
        p.stdin.close(); p.wait()
    # sobre preto (modo tela)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", stem + "_fundo-preto.mp4"], stdin=subprocess.PIPE)
    for a in alphas: p.stdin.write((a[..., None] * col).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    # gif transparente, em resolução menor
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", stem + ".mov", "-vf",
                    "scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=reserve_transparent=1:max_colors=32[p];"
                    "[b][p]paletteuse=alpha_threshold=110", stem + ".gif"], check=True)
    print(stem, "ok")

for name in QUAIS:
    frames, still = talhr_frames() if name == "talhr" else oscillama_frames()
    frames = shutter(frames)
    for cor_nome, rgb in CORES.items():
        export(name, cor_nome, rgb or COR_ORIGINAL[name], frames, still)
