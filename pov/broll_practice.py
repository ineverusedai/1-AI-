"""자료화면 (7초, 1920×1080 60fps): "지금까지 뚫린 건 전부 같은 방식 — 같은 종류의 문제를 수천~수십만 장씩 연습했다."
미션 1~4 칸마다 큰 숫자 아래로 같은 종류의 실제 예시 그림(results/examples, 시험과 다른 시드)이 쌓이고, 숫자는 실제 연습 문제 수
(AI_SCRIPT_BRIEF.md / REPORT.md: 1 = 30만 장, 2 = 3,000장, 3 = 2,000개, 4 = 영상 2,000 + 합성 4,000).
쌓이는 높이는 문제 수의 로그 비율(작은 카드 하나가 문제 한 장은 아님). 번쩍임 없음.
실행: python pov/broll_practice.py <출력 mp4> [미리보기 초,...]"""
import math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hud import font, ROOT

OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS, TOTAL = 1920, 1080, 60, 7.0
BG = (14, 16, 20); TXT = (238, 240, 244); SUB = (140, 146, 156); EDGE = (70, 76, 88); ACC = (255, 190, 70)
MIS = [("미션 1", "글자", 300_000, "m1"), ("미션 2", "착시", 3_000, "m2"), ("미션 3", "소리", 2_000, "m3"), ("미션 4", "움직임", 6_000, "m4")]
COLX = [300, 740, 1180, 1620]; CW, CH = 380, 238; CY0 = 92
TW, TH, TG = 86, 54, 10; NC, NR = 4, 11; GY0 = 300
F_LAB, F_NUM = font(34, 700, mono=False), font(96, 800, mono=False)

def rounded(im, r):
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0] - 1, im.size[1] - 1], r, fill=255)
    o = Image.new("RGBA", im.size, (0, 0, 0, 0)); o.paste(im.convert("RGB"), (0, 0), m); return o
SRC = [Image.open(ROOT / "results/examples" / f"{k}_rect.png").convert("RGB") for *_, k in MIS]
TILE = [rounded(s.resize((TW, TH), Image.LANCZOS), 5) for s in SRC]
LMAX = math.log10(300_000)
FILL = [(math.log10(n) - 2) / (LMAX - 2) for *_, n, _ in MIS]          # 쌓이는 비율 (로그)

def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def mix(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))

T_CARD = [0.15 + i * 0.18 for i in range(4)]
T_FILL0 = [1.0 + i * 0.15 for i in range(4)]; T_FILL1 = 4.3
T_UNI = 4.6

def frame(t):
    im = Image.new("RGBA", (W, H), BG + (255,)); d = ImageDraw.Draw(im)
    for i, (m, name, n, _) in enumerate(MIS):
        cx = COLX[i]
        ka = eout((t - T_CARD[i]) / 0.5)
        if ka <= 0: continue
        uni = ease((t - T_UNI - i * 0.15) / 0.5)
        ecol = mix(EDGE, ACC, uni); y = int(24 * (1 - ka))
        d.text((cx, 84 + y), f"{m} · {name}", font=F_LAB, fill=mix(BG, SUB, ka), anchor="mm")
        # 숫자 (0 → 실제 값), 사진 묶음 위
        p = eout((t - T_FILL0[i]) / (T_FILL1 - T_FILL0[i]))
        v = int(round(n * p)) if p < 1 else n
        d.text((cx, 190 + y), f"{v:,}", font=F_NUM, fill=mix(BG, mix(TXT, ACC, uni), ka), anchor="mm")
        # 같은 종류의 사진이 쌓임
        ntile = max(1, int(round(NC * NR * FILL[i] * p)))
        gx0 = cx - (NC * (TW + TG) - TG) // 2
        for k in range(NC * NR):
            r_, c_ = divmod(k, NC); tx, ty = gx0 + c_ * (TW + TG), GY0 + y + r_ * (TH + TG)
            if k < ntile:
                tile = TILE[i] if ka >= 1 else Image.blend(Image.new("RGBA", TILE[i].size, BG + (0,)), TILE[i], ka)
                im.alpha_composite(tile, (tx, ty))
                d.rounded_rectangle([tx - 1, ty - 1, tx + TW, ty + TH], 6, outline=mix(BG, ecol, ka), width=2)
            else:
                d.rounded_rectangle([tx, ty, tx + TW - 1, ty + TH - 1], 5, outline=mix(BG, (36, 40, 48), ka), width=1)
    im = im.convert("RGB")
    z = 1 + 0.025 * ease((t - 4.5) / 2.5)
    if z > 1.0001:
        w2, h2 = W / z, H / z; im = im.resize((W, H), Image.BICUBIC, box=((W - w2) / 2, (H - h2) / 2, (W + w2) / 2, (H + h2) / 2))
    a = min(ease(t / 0.3), 1 - ease((t - (TOTAL - 0.3)) / 0.3))
    if a < 1: im = Image.blend(Image.new("RGB", (W, H), BG), im, max(0, a))
    return im

if len(sys.argv) > 2:
    for ts in sys.argv[2].split(","): frame(float(ts)).save(f"{OUT.with_suffix('')}_{ts}.png")
    sys.exit()
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
for fi in range(int(TOTAL * FPS)):
    p.stdin.write(frame(fi / FPS).tobytes())
p.stdin.close(); p.wait(); print("완료", OUT)
