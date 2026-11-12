"""oscillama — talhr · loop 04 órbita
o texto contorna o halo da foto 15 e gira em volta da cabeça, acelerando e desacelerando.
uso: python3 -I orbita.py <pasta_fotos> <pasta_saida>
"""
import sys, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PHOTOS, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1350, 12
N = 96  # 8 s
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
OFF = (236, 228, 232)
rng = np.random.default_rng(2)

src = Image.open(f"{PHOTOS}/15.png").convert("RGB")
cw, ch = src.size; nh = int(cw * 5 / 4); y0 = 2
base = src.crop((0, y0, cw, y0 + nh)).resize((W, H), Image.LANCZOS)
S = W / cw
C = (646 * S, (702 - y0) * S)
R = 405 * S * 1.03

SIZE = 16
font = ImageFont.truetype(MONO, SIZE)
phrase = "oscillama · talhr · 26.11 · "
raw = sum(font.getlength(c) for c in phrase) * 1.35
reps = int(2 * math.pi * R // raw)
spacing = 1.35 * (2 * math.pi * R) / (reps * raw)  # preenche o círculo exato -> loop sem emenda
text = phrase * reps
STEP = 2 * math.pi / reps  # girar 1 frase = mesma imagem

glyphs = {}
def glyph(c):
    if c not in glyphs:
        g = Image.new("L", (SIZE * 2, SIZE * 2), 0)
        ImageDraw.Draw(g).text((SIZE, SIZE), c, font=font, fill=255, anchor="mm")
        glyphs[c] = g
    return glyphs[c]

def ring(angle0):
    m = Image.new("L", (W, H), 0)
    a = angle0
    for c in text:
        da = font.getlength(c) * spacing / R
        am = a + da / 2
        g = glyph(c).rotate(-math.degrees(am) - 90, resample=Image.BICUBIC)
        m.paste(g, (int(C[0] + R * math.cos(am) - SIZE), int(C[1] + R * math.sin(am) - SIZE)), g)
        a += da
    return np.asarray(m).astype(np.float32) / 255

b = np.asarray(base).astype(np.float32)
col = np.array(OFF, np.float32)
acc = None
frames = []
for kk in range(2 * N):
    k = kk % N; t = k / N
    # gira 1 frase por loop, com velocidade oscilando (acelera / quase para)
    ang = -math.pi / 2 + STEP * (t + 0.9 * math.sin(2 * math.pi * t) / (2 * math.pi))
    m = ring(ang)[..., None]
    f = b * (1 - m) + col * m
    acc = f if acc is None else acc * 0.55 + f * 0.45  # obturador lento -> rastro
    if kk < N: continue
    o = acc + rng.normal(0, 12, (H, W, 1))
    frames.append(np.clip(o, 0, 255).astype(np.uint8))

os.makedirs(OUT, exist_ok=True)
mp4, gif = f"{OUT}/04_orbita.mp4", f"{OUT}/04_orbita.gif"
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", mp4],
                     stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                "scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=bayer:bayer_scale=4", gif], check=True)
print(reps, "frases no anel;", os.path.getsize(gif) // 1024, "KB gif")
