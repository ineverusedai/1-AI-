"""미션 5 자료화면 (7초, 1920×1080 60fps, 소리 없음): 설명 없는 ARC-AGI-3 게임을 AI가 처음 보고, 이것저것 눌러 보며 규칙을 알아내 첫 단계를 깨는 장면.
실제 데이터: AI의 공식 규칙 플레이 기록(ai_solutions/m5_A_official/log.jsonl)의 첫 게임 LS20 1단계 15수를 공식 게임 엔진으로 그대로 다시 실행.
(실제 걸린 시간 약 35초를 약 4초로 압축)
실행: python pov/broll_m5.py <출력 mp4>"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(ROOT / "web_static" / "m5" / "py"))
from hud import font
import arcweb
OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS, DUR = 1920, 1080, 60, 7.0
BG = (11, 13, 16); KEY = (30, 34, 42); KEYB = (70, 78, 88); LIT = (255, 183, 3); GRN = (60, 220, 140)
COLORS = ["#FFFFFF", "#CCCCCC", "#999999", "#666666", "#333333", "#000000", "#E53AA3", "#FF7BCC",
          "#F93C31", "#1E93FF", "#88D8F1", "#FFDC00", "#FF851B", "#921231", "#4FCC30", "#A356D6"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in COLORS], np.uint8)
GAME = Path(ROOT / "web_static/m5/games/ls20.py").read_text()

# ---------- 실제 기록 다시 실행: LS20 1단계를 깰 때까지 ----------
log = [json.loads(l) for l in (ROOT / "ai_solutions/m5_A_official/log.jsonl").read_text().splitlines() if l.strip()]
arcweb.load("ls20", "Ls20", GAME)
m, fr = arcweb.step("ls20", 0); m = json.loads(m)
start = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64)[-1].copy()
steps = []; cur = start
for e in log:
    if e["kind"] != "act" or e["game"] != 0: continue
    m, fr = arcweb.step("ls20", e["action"], e.get("x", -1), e.get("y", -1)); m = json.loads(m)
    allf = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64).copy() if m["n"] else cur[None]
    nxt = allf[-1]
    steps.append(dict(a=e["action"], prev=cur, frame=nxt, first=allf[0], nf=len(allf), clear=m["levels"] >= 1)); cur = nxt
    if m["levels"] >= 1: break
print("1단계까지 행동", len(steps), [s["a"] for s in steps], "마지막 수 프레임 수", steps[-1]["nf"])
NLV = 7

# ---------- 배치 ----------
GS = 960; CELL = GS // 64; GX = 300; GY = (H - GS) // 2
KX, KY, KS = 1490, 420, 112          # 방향키 묶음 (가운데 위 칸 기준)
KEYPOS = {1: (KX, KY), 3: (KX - KS - 14, KY + KS + 14), 2: (KX, KY + KS + 14), 4: (KX + KS + 14, KY + KS + 14)}
T_IN, T_ACT0, STEP = 0.6, 1.0, 0.27
T_CLEAR = T_ACT0 + STEP * len(steps)
FQ = font(300, 800, mono=False)

def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def game_img(f): return Image.fromarray(PAL[f]).resize((GS, GS), Image.NEAREST)
def arrow(d, cx, cy, a, col, s=26):
    pts = {1: [(0, -1), (-0.9, 0.5), (0.9, 0.5)], 2: [(0, 1), (-0.9, -0.5), (0.9, -0.5)],
           3: [(-1, 0), (0.5, -0.9), (0.5, 0.9)], 4: [(1, 0), (-0.5, -0.9), (-0.5, 0.9)]}[a]
    d.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=col)

def frame(t):
    c = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(c)
    k = int((t - T_ACT0) // STEP) if t >= T_ACT0 else -1
    k = min(k, len(steps) - 1); u = (t - T_ACT0 - k * STEP) / STEP if k >= 0 else 0
    f = steps[k]["frame"] if k >= 0 else start
    last = steps[-1]
    if k == len(steps) - 1 and t < T_CLEAR + 0.55:      # 통과한 수: 먼저 1단계의 마지막 모습, 번쩍인 뒤 2단계 화면
        f = last["first"]
    a_in = ease(t / T_IN)
    g = game_img(f)
    if a_in < 1: g = Image.blend(Image.new("RGB", g.size, BG), g, a_in)
    sh = Image.new("L", (GS + 80, GS + 80), 0); ImageDraw.Draw(sh).rectangle([40, 48, GS + 40, GS + 48], fill=int(160 * a_in))
    c.paste((0, 0, 0), (GX - 40, GY - 40), sh.filter(ImageFilter.GaussianBlur(18)))
    c.paste(g, (GX, GY)); d = ImageDraw.Draw(c)
    # 바뀐 칸 표시 (방금 누른 결과)
    if k >= 0 and u < 0.6 and t < T_CLEAR:
        ch = np.argwhere(steps[k]["prev"] != (steps[k]["first"] if k == len(steps) - 1 else steps[k]["frame"]))
        al = 1 - u / 0.6
        col = tuple(int(LIT[i] * al + 20 * (1 - al)) for i in range(3))
        for yy, xx in ch[:600]:
            d.rectangle([GX + xx * CELL, GY + yy * CELL, GX + xx * CELL + CELL - 1, GY + yy * CELL + CELL - 1], outline=col, width=2)
    # 시작: 설명이 없음 → 커다란 물음표가 떴다가 첫 행동과 함께 사라짐
    if t < T_ACT0 + 0.3:
        aq = ease((t - 0.25) / 0.35) * (1 - ease((t - T_ACT0) / 0.3))
        if aq > 0:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            od.text((GX + GS / 2, GY + GS / 2), "?", font=FQ, fill=(255, 255, 255, int(235 * aq)), anchor="mm",
                    stroke_width=10, stroke_fill=(0, 0, 0, int(200 * aq)))
            c.paste(ov, (0, 0), ov); d = ImageDraw.Draw(c)
    # 방향키: 누른 키가 켜짐
    pressed = steps[k]["a"] if (k >= 0 and u < 0.7 and t < T_CLEAR) else None
    for a, (x, y) in KEYPOS.items():
        on = a == pressed
        d.rounded_rectangle([x, y, x + KS, y + KS], radius=18, fill=LIT if on else tuple(int(v * a_in + b * (1 - a_in)) for v, b in zip(KEY, BG)),
                            outline=LIT if on else tuple(int(v * a_in + b * (1 - a_in)) for v, b in zip(KEYB, BG)), width=3)
        arrow(d, x + KS / 2, y + KS / 2, a, (20, 20, 20) if on else tuple(int(v * a_in) for v in (200, 208, 216)))
    # 단계 칸 7개 (첫 칸이 깨면 초록)
    for L in range(NLV):
        x0 = KX - KS - 14 + L * 54; y0 = KY + 2 * KS + 110
        done = L == 0 and t >= T_CLEAR
        cur_l = L == 0 and t < T_CLEAR
        fill = GRN if done else ((60, 66, 74) if cur_l else (30, 34, 42))
        d.rounded_rectangle([x0, y0, x0 + 42, y0 + 20], radius=5, fill=tuple(int(v * a_in + b * (1 - a_in)) for v, b in zip(fill, BG)))
    # 단계 통과: 초록 테두리 번쩍
    if t >= T_CLEAR:
        fl = 1 - ease((t - T_CLEAR - 0.35) / 0.8)
        if fl > 0:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            od.rectangle([GX - 6, GY - 6, GX + GS + 6, GY + GS + 6], outline=GRN + (int(255 * fl),), width=12)
            od.rectangle([GX, GY, GX + GS, GY + GS], fill=GRN + (int(70 * fl),))
            c.paste(ov, (0, 0), ov)
    return c

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for fi in range(int(DUR * FPS)):
    p.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
p.stdin.close(); p.wait()
print("완료", OUT, DUR, "초, 단계 통과", round(T_CLEAR, 2), "초")
