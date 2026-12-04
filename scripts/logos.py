"""oscillama — talhr · LOGOS ANIMADAS (assets avulsos, fundo transparente)
  talhr     — o braço do 'r' estica (time-stretch) e volta inteiro            · 5 s
  oscillama — o mesmo gesto: a perna do último 'a' estica e volta inteira     · 5 s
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
VIVO = "suave" not in sys.argv[2:]   # padrão: versão viva (ritmo de sample + faixa ondulando + grãos); "suave" = gesto simples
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

# ------------------------------------------------------------------ o gesto: esticar (o mesmo nas duas logos)
# um corte vertical perto do fim da palavra; a coluna de pixels do corte estica para a direita,
# cada linha oscilando no seu tempo; quando o efeito recolhe, a letra volta inteira.
def esticar_frames(name, width, cut_frac, x_off, seed=3):
    N = 5 * FPS
    lg = load_logo(name, width)
    mh, mw = lg.shape
    x0, y0 = (W - mw) // 2 + x_off, (H - mh) // 2
    cut = int(mw * cut_frac)
    col = lg[:, cut - 2:cut + 2].mean(1)
    Lmax = W - 60 - (x0 + cut)
    rowph = np.random.default_rng(seed).uniform(0, 6.28, mh)
    xs = np.arange(Lmax)[None, :]
    fade = np.linspace(1, 0.0, Lmax)[None, :] ** 0.7
    frames = []
    for k in range(N):
        t = k / N
        env = 0.5 - 0.5 * math.cos(2 * math.pi * t)
        lens = Lmax * env * (0.55 + 0.45 * np.sin(rowph + 2 * math.pi * t * 2))
        st = (xs < lens[:, None]).astype(np.float32) * col[:, None] * fade
        rest = np.zeros_like(st); rest[:, :mw - cut] = lg[:, cut:]
        kk = min(1.0, env * 3.0)                         # o resto da letra volta quando o esticado recolhe
        tail = np.maximum(rest * (1 - kk), st)
        a = np.zeros((H, W), np.float32)
        a[y0:y0 + mh, x0:x0 + cut] = lg[:, :cut]
        a[y0:y0 + mh, x0 + cut:x0 + cut + Lmax] = tail
        frames.append(a)
    return frames, place(lg, x0, y0)

# ---------------------------------------------------------------- versão "viva"
# envelope de sample: dispara rápido, gagueja (scrub), volta num tranco; 2 estiramentos + 1 piscada por loop
def env_sample(k, N, seed):
    t = k / N
    r = np.random.default_rng(seed * 1000 + k // 2)          # o scrub muda a cada 2 quadros
    def golpe(t0, ataque, segura, solta, alto, gag):
        if t < t0 or t > t0 + ataque + segura + solta: return 0.0
        u = t - t0
        if u < ataque: return alto * (1 - (1 - u / ataque) ** 3)
        if u < ataque + segura: return float(np.clip(alto * (1 + r.uniform(-gag, gag)), 0, 1))
        v = (u - ataque - segura) / solta
        return alto * max(0.0, 1 - v * v)
    return max(golpe(0.04, 0.06, 0.26, 0.05, 1.0, 0.22),
               golpe(0.52, 0.04, 0.14, 0.04, 0.55, 0.30),
               golpe(0.84, 0.02, 0.03, 0.02, 0.28, 0.0))

def esticar_vivo(name, width, cut_frac, x_off, seed=3):
    N = 5 * FPS
    lg = load_logo(name, width)
    mh, mw = lg.shape
    x0, y0 = (W - mw) // 2 + x_off, (H - mh) // 2
    cut = int(mw * cut_frac)
    col = lg[:, cut - 2:cut + 2].mean(1)
    Lmax = W - 60 - (x0 + cut)
    rowph = np.random.default_rng(seed).uniform(0, 6.28, mh)
    xs = np.arange(Lmax)[None, :].astype(np.float32)
    fade = np.linspace(1, 0.0, Lmax)[None, :] ** 0.7
    PAD = 60                                                  # folga vertical para a onda
    sy, sx = np.mgrid[0:mh + 2 * PAD, 0:Lmax].astype(np.float32)
    frames = []
    for k in range(N):
        t = k / N
        env = env_sample(k, N, seed)
        rr = np.random.default_rng(seed * 7919 + k)
        lens = Lmax * env * (0.55 + 0.45 * np.sin(rowph + 2 * math.pi * t * 3))
        st = (xs < lens[:, None]).astype(np.float32) * col[:, None] * fade
        # grãos: falhas ao longo da faixa e linhas que piscam
        gaps = (np.convolve(rr.random(Lmax + 20), np.ones(9) / 9, "same")[10:10 + Lmax] > 0.62).astype(np.float32)
        st *= (1 - 0.9 * gaps)[None, :]
        st *= np.where(rr.random(mh) < 0.18, 0.15, 1.0)[:, None]
        # pedaços que se descolam e ficam para trás, além da ponta
        if env > 0.05:
            for y in rr.choice(mh, size=max(1, mh // 14), replace=False):
                if col[y] < 0.3: continue
                L = int(lens[y]); g = int(rr.uniform(10, 60)); w = int(rr.uniform(8, 40))
                a0, a1 = min(Lmax, L + g), min(Lmax, L + g + w)
                if a1 > a0: st[y, a0:a1] = np.maximum(st[y, a0:a1], col[y] * 0.7 * fade[0, a0:a1])
        # onda: o rastro ondula na vertical, mais forte na ponta
        strip = np.zeros((mh + 2 * PAD, Lmax), np.float32); strip[PAD:PAD + mh] = st
        amp = 46 * env * (sx / Lmax) ** 1.1
        dy = amp * np.sin(2 * np.pi * sx / 230 - 2 * math.pi * t * 4) + 0.35 * amp * np.sin(2 * np.pi * sx / 67 + 2 * math.pi * t * 7)
        strip = cv2.remap(strip, sx, sy + dy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        rest = np.zeros((mh, Lmax), np.float32); rest[:, :mw - cut] = lg[:, cut:]
        kk = min(1.0, env * 3.0)
        a = np.zeros((H, W), np.float32)
        a[y0:y0 + mh, x0:x0 + cut] = lg[:, :cut]
        a[y0 - PAD:y0 + mh + PAD, x0 + cut:x0 + cut + Lmax] = np.maximum(strip, np.pad(rest * (1 - kk), ((PAD, PAD), (0, 0))))
        frames.append(a)
    return frames, place(lg, x0, y0)

def talhr_frames():
    if VIVO: return esticar_vivo("talhr", 1000, 0.86, -120)
    return esticar_frames("talhr", 1000, 0.86, -120)        # corta no braço do 'r'

def oscillama_frames():
    if VIVO: return esticar_vivo("oscillama", 1250, 0.95, -255, seed=5)
    return esticar_frames("oscillama", 1250, 0.95, -255)    # corta na perna direita do último 'a'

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
