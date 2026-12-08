"""미션 5 자료화면 (5초, 1920×1080 60fps): "첫 번째 게임은 모양과 색을 맞춰서 정해진 횟수 안에 문까지 가는 게임."
실제 데이터: AI의 공식 규칙 플레이 기록(ai_solutions/m5_A_official/log.jsonl) 중 LS20 3단계 43수를 공식 게임 엔진으로 다시 실행.
3단계는 색 바꾸는 칸(20번째 수)과 모양 돌리는 칸(38·40번째 수)을 모두 지나야 하는 단계. 글자는 열쇠·문·횟수·색·모양만.
실행: python pov/broll_m5_ls20.py <출력 mp4> [미리보기 초,...]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(ROOT / "web_static/m5/py"))
from hud import font
import arcweb
OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS, TOTAL = 1920, 1080, 60, 5.0
BG = (11, 13, 16); AMB = (255, 196, 60); GRN = (70, 225, 140); WHT = (240, 242, 246)
COLORS = ["#FFFFFF", "#CCCCCC", "#999999", "#666666", "#333333", "#000000", "#E53AA3", "#FF7BCC",
          "#F93C31", "#1E93FF", "#88D8F1", "#FFDC00", "#FF851B", "#921231", "#4FCC30", "#A356D6"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in COLORS], np.uint8)

# ---------- 실제 기록 다시 실행: LS20 3단계 ----------
log = [json.loads(l) for l in (ROOT / "ai_solutions/m5_A_official/log.jsonl").read_text().splitlines() if l.strip()]
arcweb.load("ls20", "Ls20", (ROOT / "web_static/m5/games/ls20.py").read_text())
m, fr = arcweb.step("ls20", 0); m = json.loads(m); cur = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64)[-1].copy()
LV = 2; lv = 0; steps = []; start = None
for e in log:
    if e["kind"] != "act" or e["game"] != 0: continue
    m, fr = arcweb.step("ls20", e["action"], e.get("x", -1), e.get("y", -1)); m = json.loads(m)
    allf = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64).copy() if m["n"] else cur[None]
    if lv == LV: steps.append(dict(prev=cur, last=allf[-1], first=allf[0]))
    cur = allf[-1]
    if m["levels"] > lv:
        if lv == LV: break
        lv = m["levels"]; start = cur.copy()
KEYR = (slice(53, 61), slice(1, 11))                                # 왼쪽 아래 열쇠 칸
ev = []
for i, s in enumerate(steps[:-1]):
    a, b = s["prev"][KEYR], s["last"][KEYR]
    if not np.array_equal(a, b):
        ev.append((i, "색" if set(a.ravel()) != set(b.ravel()) else "모양"))
print("행동", len(steps), "사건", ev)

# ---------- 배치 ----------
GS = 1024; CELL = GS // 64; GX = (W - GS) // 2; GY = (H - GS) // 2
def box(r0, r1, c0, c1, pad=6): return (GX + c0 * CELL - pad, GY + r0 * CELL - pad, GX + (c1 + 1) * CELL + pad, GY + (r1 + 1) * CELL + pad)
B_KEY = box(53, 60, 1, 10); B_DOOR = box(48, 57, 51, 61); B_BAR = box(60, 61, 13, 54, 4)
T0, STEP = 1.0, 0.072; T_END = T0 + STEP * len(steps)
F_LAB = font(44, 800, mono=False); F_POP = font(52, 800, mono=False); F_CHK = font(120, 800, mono=False)
def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def rgba(c, a): return tuple(c) + (int(255 * max(0, min(1, a))),)

def label(d, xy, text, col, a, anchor):
    if a <= 0: return
    x, y = xy; tw = d.textlength(text, font=F_LAB); pw, ph = tw + 44, 70
    x0 = x if anchor == "l" else x - pw
    d.rounded_rectangle([x0, y - ph / 2, x0 + pw, y + ph / 2], 35, fill=rgba((20, 23, 29), 0.92 * a), outline=rgba(col, a), width=3)
    d.text((x0 + pw / 2, y), text, font=F_LAB, fill=rgba(col, a), anchor="mm")

def frame(t):
    k = min(len(steps) - 1, int((t - T0) // STEP)) if t >= T0 else -1
    f = start if k < 0 else (steps[k]["first"] if k == len(steps) - 1 else steps[k]["last"])
    c = Image.new("RGB", (W, H), BG)
    g = Image.fromarray(PAL[f]).resize((GS, GS), Image.NEAREST)
    a_in = ease(t / 0.5)
    if a_in < 1: g = Image.blend(Image.new("RGB", g.size, BG), g, a_in)
    c.paste(g, (GX, GY))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    done = t >= T_END
    kd = eout((t - T_END) / 0.4)
    # 처음: 열쇠·문·횟수 표시 (게임 중에는 옅게 유지)
    for i, (bx, name, side) in enumerate(((B_KEY, "열쇠", "l"), (B_DOOR, "문", "r"), (B_BAR, "횟수", "r"))):
        ka = eout((t - 0.45 - i * 0.18) / 0.35)
        keep = 1.0 if t < T0 + 0.2 else 0.55
        col = GRN if done and i < 2 else AMB
        al = ka * (1.0 if done and i < 2 else keep)
        if al <= 0: continue
        d.rounded_rectangle(bx, 10, outline=rgba(col, al), width=5)
        if i == 0: label(d, (GX - 24, (bx[1] + bx[3]) / 2), name, col, al, "r")
        elif i == 1: label(d, (GX + GS + 24, (bx[1] + bx[3]) / 2), name, col, al, "l")
        else: label(d, (GX + GS + 24, (bx[1] + bx[3]) / 2 + 8), name, col, al * (0 if done else 1), "l")
    # 열쇠가 바뀌는 순간: 색 / 모양
    for i, name in ev:
        te = T0 + (i + 1) * STEP; u = (t - te) / 0.75
        if 0 <= u <= 1:
            a = min(1, u * 5) * (1 - ease((u - 0.6) / 0.4)); s = 1 + 0.25 * np.exp(-8 * u)
            d.rounded_rectangle(B_KEY, 10, outline=rgba(WHT, a), width=7)
            fp = font(int(52 * s), 800, mono=False)
            x, y = GX - 24, B_KEY[1] - 70
            tw = d.textlength(name, font=fp); pw, ph = tw + 52, 82 * s
            d.rounded_rectangle([x - pw, y - ph / 2, x, y + ph / 2], 41, fill=rgba(WHT, a))
            d.text((x - pw / 2, y), name, font=fp, fill=rgba(BG, a), anchor="mm")
    # 도착: 열쇠 = 문 → ✓
    if done:
        cx, cy = (B_DOOR[0] + B_DOOR[2]) / 2, B_DOOR[1] - 90
        s = 1 + 0.3 * np.exp(-7 * max(0, t - T_END))
        r = 58 * s * kd
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgba(GRN, kd))
        w = 9 * kd
        d.line([(cx - 26 * s, cy + 2 * s), (cx - 6 * s, cy + 22 * s), (cx + 28 * s, cy - 20 * s)], fill=rgba(BG, kd), width=max(1, int(w)))
    c = Image.alpha_composite(c.convert("RGBA"), ov).convert("RGB")
    a = 1 - ease((t - (TOTAL - 0.25)) / 0.25)
    if a < 1: c = Image.blend(Image.new("RGB", (W, H), BG), c, a)
    return c

if len(sys.argv) > 2:
    for ts in sys.argv[2].split(","): frame(float(ts)).save(f"{OUT.with_suffix('')}_{ts}.png")
    sys.exit()
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
for fi in range(int(TOTAL * FPS)):
    p.stdin.write(frame(fi / FPS).tobytes())
p.stdin.close(); p.wait(); print("완료", OUT)
