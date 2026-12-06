"""미션 4 자료화면 (7초, 1920×1080 60fps, 글자·소리 없음): 영상 재생 → 사진 8장으로 쪼개져 펼쳐짐 → 한 장만 크게 = 흩어진 점.
재료: 시험과 같은 공식 MVCAP L1 생성기로 새로 만든 영상(시험과 다른 시드). 카드 속 그림은 그 영상의 실제 프레임.
실행: python pov/broll_m4.py <출력 mp4>"""
import random, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "third_party" / "mvcap")); sys.path.insert(0, str(ROOT / "ai_solutions" / "m4_B"))
from MVCAP_code.L1.generate_l1_dataset_rigid_drift import L1TextCaptchaGenerator, sample_text
from feat import decode_mp4
OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS, DUR = 1920, 1080, 60, 7.0
BG = (11, 13, 16)

SEED = 860214  # 시험 문제와 다른 시드
np.random.seed(SEED); text = sample_text(random.Random(SEED))
with tempfile.TemporaryDirectory() as t:
    L1TextCaptchaGenerator().generate_single(text, Path(t) / "v.mp4", Path(t) / "a.png")
    FR = np.clip(decode_mp4(str(Path(t) / "v.mp4")), 0, 255).astype(np.uint8)  # (90, 488, 488)
N = len(FR); SRC = FR.shape[1]
print("프레임", FR.shape)

BIG = 976                       # 488 × 2 (점이 고르게 커지도록 정수 배)
T_PLAY, T_SPLIT, T_PICK = 1.6, 3.0, 4.3
F0 = int(T_PLAY * 30)           # 멈추는 프레임
CARDS = [min(N - 1, F0 + 4 * i) for i in range(8)]   # 실제로 이어지는 프레임 8장
PICK = 3
CW, GAP = 196, 22
ROW_X = [(W - (8 * CW + 7 * GAP)) // 2 + i * (CW + GAP) for i in range(8)]; ROW_Y = (H - CW) // 2

def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def lerp(a, b, u): return a + (b - a) * u
cache = {}
def tile(fi, size):
    key = (fi, size)
    if key not in cache:
        if len(cache) > 400: cache.clear()
        im = Image.fromarray(FR[fi]).convert("RGB")
        cache[key] = im.resize((size, size), Image.NEAREST if size >= SRC * 1.5 else Image.BOX)
    return cache[key]
def card(canvas, fi, cx, cy, size, alpha=1.0, border=True):
    size = max(8, int(round(size))); x, y = int(round(cx - size / 2)), int(round(cy - size / 2))
    if alpha <= 0: return
    if border:  # 옅은 그림자 + 얇은 테두리 = '사진 한 장'
        sh = Image.new("L", (size + 60, size + 60), 0); ImageDraw.Draw(sh).rectangle([30, 36, size + 30, size + 36], fill=int(150 * alpha))
        canvas.paste((0, 0, 0), (x - 30, y - 30), sh.filter(ImageFilter.GaussianBlur(14)))
    im = tile(fi, size)
    if alpha < 1:
        base = canvas.crop((x, y, x + size, y + size)); im = Image.blend(base, im, alpha)
    canvas.paste(im, (x, y))
    if border:
        ImageDraw.Draw(canvas).rectangle([x - 1, y - 1, x + size, y + size], outline=tuple(int(c * alpha + b * (1 - alpha)) for c, b in zip((70, 78, 88), BG)), width=3)

def frame(t):
    c = Image.new("RGB", (W, H), BG)
    if t < T_PLAY:                                     # 1) 영상 재생: 움직임 덕분에 글자가 보임
        card(c, int(t * 30) % N, W / 2, H / 2, BIG); return c
    if t < T_SPLIT:                                    # 2) 멈춤 → 사진 8장으로 쪼개져 한 줄로 펼쳐짐
        for i in reversed(range(8)):
            u = ease((t - T_PLAY - 0.15 - i * 0.05) / 0.7)
            card(c, CARDS[i], lerp(W / 2 + i * 6, ROW_X[i] + CW / 2, u), lerp(H / 2 + i * 6, ROW_Y + CW / 2, u), lerp(BIG, CW, u))
        return c
    u = ease((t - T_SPLIT) / (T_PICK - T_SPLIT))       # 3) 한 장만 뽑혀 크게
    for i in range(8):
        if i != PICK: card(c, CARDS[i], ROW_X[i] + CW / 2, ROW_Y + CW / 2, CW, alpha=1 - u)
    z = 1 + 0.05 * max(0.0, (t - T_PICK) / (DUR - T_PICK))   # 4) 머무르며 아주 천천히 다가감
    card(c, CARDS[PICK], lerp(ROW_X[PICK] + CW / 2, W / 2, u), lerp(ROW_Y + CW / 2, H / 2, u), lerp(CW, BIG, u) * z)
    return c

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-c:v", "libx264", "-preset", "slow", "-crf", "10", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for fi in range(int(DUR * FPS)):
    p.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
p.stdin.close(); p.wait()
print("완료", OUT, DUR, "초, 카드 프레임", CARDS, "뽑은 장", CARDS[PICK])
