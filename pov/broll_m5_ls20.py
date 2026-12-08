"""미션 5 자료화면 (5초, 1920×1080 60fps): "첫 번째 게임은 모양과 색을 맞춰서 정해진 횟수 안에 문까지 가는 게임."
실제 데이터: AI의 공식 규칙 플레이 기록(ai_solutions/m5_A_official/log.jsonl) 중 LS20 3단계 43수를 공식 게임 엔진으로 다시 실행.
3단계는 색 바꾸는 칸(20번째 수)과 모양 돌리는 칸(38·40번째 수)을 모두 지나야 하는 단계. 글자 없이 아이콘만(열쇠·문·모래시계·색·회전).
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
def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def rgba(c, a): return tuple(c) + (int(255 * max(0, min(1, a))),)

def icon(d, kind, cx, cy, a, col=AMB, r=46, fill=(20, 23, 29)):
    """원형 배지 + 단순 아이콘. kind: key / door / time / color / rotate"""
    if a <= 0: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgba(fill, 0.95 * a), outline=rgba(col, a), width=4)
    c = rgba(col, a); s = r / 46
    if kind == "key":
        d.ellipse([cx - 26 * s, cy - 12 * s, cx - 2 * s, cy + 12 * s], outline=c, width=int(6 * s))
        d.line([(cx - 2 * s, cy), (cx + 26 * s, cy)], fill=c, width=int(7 * s))
        d.line([(cx + 16 * s, cy), (cx + 16 * s, cy + 11 * s)], fill=c, width=int(6 * s))
        d.line([(cx + 25 * s, cy), (cx + 25 * s, cy + 14 * s)], fill=c, width=int(6 * s))
    elif kind == "door":
        d.rounded_rectangle([cx - 17 * s, cy - 26 * s, cx + 17 * s, cy + 26 * s], int(4 * s), outline=c, width=int(6 * s))
        d.ellipse([cx + 4 * s, cy - 3 * s, cx + 11 * s, cy + 4 * s], fill=c)
    elif kind == "time":
        d.polygon([(cx - 17 * s, cy - 25 * s), (cx + 17 * s, cy - 25 * s), (cx, cy)], outline=c, width=int(5 * s))
        d.polygon([(cx - 17 * s, cy + 25 * s), (cx + 17 * s, cy + 25 * s), (cx, cy)], fill=c)
    elif kind == "color":
        bb = [cx - 26 * s, cy - 26 * s, cx + 26 * s, cy + 26 * s]
        for i, q in enumerate([(249, 60, 49), (79, 204, 48), (30, 147, 255), (255, 133, 27)]):
            d.pieslice(bb, i * 90 - 90, i * 90, fill=rgba(q, a))
    elif kind == "rotate":
        bb = [cx - 24 * s, cy - 24 * s, cx + 24 * s, cy + 24 * s]
        d.arc(bb, 40, 320, fill=c, width=int(7 * s))
        ex, ey = cx + 24 * s * np.cos(np.radians(40)), cy + 24 * s * np.sin(np.radians(40))
        d.polygon([(ex + 13 * s, ey - 4 * s), (ex - 9 * s, ey - 6 * s), (ex + 4 * s, ey + 13 * s)], fill=c)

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
    # 처음: 열쇠·문·횟수에 아이콘 (테두리는 잠깐 보였다가 사라지고, 아이콘은 옅게 남음)
    for i, (bx, kind, side) in enumerate(((B_KEY, "key", "l"), (B_DOOR, "door", "r"), (B_BAR, "time", "r"))):
        ka = eout((t - 0.4 - i * 0.18) / 0.35)
        if ka <= 0: continue
        col = GRN if done and i < 2 else AMB
        box_a = ka * (1 - ease((t - T0 - 0.1) / 0.4)) if not (done and i < 2) else kd
        ico_a = ka * (0.7 if (T0 + 0.3 < t and not done) else 1.0)
        if i == 2 and done: ico_a *= 1 - kd
        if box_a > 0: d.rounded_rectangle(bx, 10, outline=rgba(col, box_a), width=5)
        cy = (bx[1] + bx[3]) / 2
        icon(d, kind, GX - 70 if i == 0 else GX + GS + 70, cy if i < 2 else cy + 6, ico_a, col)
    # 열쇠가 바뀌는 순간: 색 / 모양 아이콘
    for i, name in ev:
        te = T0 + (i + 1) * STEP; u = (t - te) / 0.75
        if 0 <= u <= 1:
            a = min(1, u * 5) * (1 - ease((u - 0.6) / 0.4)); sc = 1 + 0.3 * np.exp(-8 * u)
            d.rounded_rectangle(B_KEY, 10, outline=rgba(WHT, a), width=7)
            icon(d, "color" if name == "색" else "rotate", GX - 70, B_KEY[1] - 80, a, WHT, r=int(46 * sc))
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
