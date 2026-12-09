"""미션 5 자료화면 v3 (5초, 1920×1080 60fps): "첫 번째 게임은 모양과 색을 맞춰서 정해진 횟수 안에 문까지 가는 게임."
맵 하나(LS20 3단계 시작 화면)를 크게 두고 카메라가 모양 칸 → 색 칸 → 문 순서로 줌인, 마지막에 전체 + 남은 횟수 막대.
실제 데이터: AI의 공식 규칙 플레이 기록(ai_solutions/m5_A_official/log.jsonl) 중 LS20 3단계 43수를 공식 게임 엔진으로 다시 실행.
3단계는 색 바꾸는 칸(20번째 수)과 모양 돌리는 칸(38·40번째 수)을 모두 지나야 하는 단계. 글자 없이 아이콘만(열쇠·문·모래시계·색·회전).
실행: python pov/broll_m5_ls20_zoom.py <출력 mp4> [미리보기 초,...]"""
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

def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def rgba(c, a): return tuple(c) + (int(255 * max(0, min(1, a))),)
# ---------- 카메라 줌 ----------
SRCS = 64                                                            # 칸 하나 = 64픽셀 원본
SRC = Image.fromarray(PAL[start]).resize((64 * SRCS, 64 * SRCS), Image.NEAREST)
F_W = font(46, 800, mono=False)
FULL = (32.0, 32.0, H / 64)                                          # (가로 칸, 세로 칸, 칸당 픽셀)
# 대상: (이름, 아이콘, 칸 범위 r0, r1, c0, c1, 줌 칸당 픽셀)
TG = [("모양", "rotate", 11, 13, 50, 52, 62), ("색", "color", 46, 48, 30, 32, 62), ("문", "door", 48, 56, 52, 60, 44)]
BAR = ("횟수", "time", 60, 61, 13, 54)
SEG = 1.05; T_S = 0.45                                               # 대상마다 1.05초 (이동 0.45 + 머무름)
T_OUT = T_S + SEG * len(TG)
def cam(t):
    keys = [(0.0, FULL), (T_S, FULL)]
    for i, (_, _, r0, r1, c0, c1, z) in enumerate(TG):
        c = ((c0 + c1 + 1) / 2, (r0 + r1 + 1) / 2, z)
        keys += [(T_S + SEG * i + 0.45, c), (T_S + SEG * (i + 1), c)]
    keys += [(T_OUT + 0.5, FULL), (TOTAL, FULL)]
    for (ta, a), (tb, b) in zip(keys, keys[1:]):
        if ta <= t <= tb:
            k = ease((t - ta) / max(1e-6, tb - ta))
            za, zb = np.log(a[2]), np.log(b[2]); z = np.exp(za + (zb - za) * k)
            return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, z
    return FULL
def to_scr(cx, cy, z, gx, gy): return W / 2 + (gx - cx) * z, H / 2 + (gy - cy) * z

def tag(d, x, y, kind, word, a, col=AMB):
    """아이콘 + 짧은 말 한 단어 (가운데 x, 위쪽 y)"""
    if a <= 0: return
    tw = d.textlength(word, font=F_W); pw = 96 + tw + 34; x0 = x - pw / 2
    d.rounded_rectangle([x0, y, x0 + pw, y + 92], 46, fill=rgba((20, 23, 29), 0.95 * a), outline=rgba(col, a), width=4)
    icon(d, kind, x0 + 50, y + 46, a, col, r=34, fill=(20, 23, 29))
    d.text((x0 + 96 + tw / 2, y + 47), word, font=F_W, fill=rgba(col, a), anchor="mm")

def frame(t):
    cx, cy, z = cam(t)
    sc = z / SRCS                                                    # 원본 픽셀 → 화면 픽셀
    # 화면 (X,Y) → 원본 ((X - W/2)/sc + cx*SRCS, ...)
    inv = (1 / sc, 0, cx * SRCS - W / 2 / sc, 0, 1 / sc, cy * SRCS - H / 2 / sc)
    c = SRC.transform((W, H), Image.AFFINE, inv, resample=Image.BILINEAR, fillcolor=BG)
    a_in = ease(t / 0.35)
    if a_in < 1: c = Image.blend(Image.new("RGB", (W, H), BG), c, a_in)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    def ring_tag(r0, r1, c0, c1, kind, word, a, pad=0.6):
        x0, y0 = to_scr(cx, cy, z, c0 - pad, r0 - pad); x1, y1 = to_scr(cx, cy, z, c1 + 1 + pad, r1 + 1 + pad)
        d.rounded_rectangle([x0, y0, x1, y1], int(max(8, 0.5 * z)), outline=rgba(AMB, a), width=6)
        ty = y1 + 24 if y1 + 140 < H else y0 - 116
        tag(d, (x0 + x1) / 2, ty, kind, word, a)
    for i, (word, kind, r0, r1, c0, c1, _) in enumerate(TG):
        ts = T_S + SEG * i + 0.45
        a = eout((t - ts) / 0.25) * (1 - ease((t - (T_S + SEG * (i + 1)) + 0.05) / 0.2))
        if t >= T_OUT + 0.45: a = eout((t - T_OUT - 0.45 - i * 0.1) / 0.3)   # 마지막 전체 화면: 셋 다 다시
        if a > 0: ring_tag(r0, r1, c0, c1, kind, word, a)
    word, kind, r0, r1, c0, c1 = BAR
    a = eout((t - T_OUT - 0.75) / 0.3)
    if a > 0:
        x0, y0 = to_scr(cx, cy, z, c0 - 0.4, r0 - 0.4); x1, y1 = to_scr(cx, cy, z, c1 + 1.4, r1 + 1.4)
        d.rounded_rectangle([x0, y0, x1, y1], 8, outline=rgba(AMB, a), width=5)
        tag(d, x1 + 190, (y0 + y1) / 2 - 46, kind, word, a)
    c = Image.alpha_composite(c.convert("RGBA"), ov).convert("RGB")
    ao = 1 - ease((t - (TOTAL - 0.25)) / 0.25)
    if ao < 1: c = Image.blend(Image.new("RGB", (W, H), BG), c, ao)
    return c

if len(sys.argv) > 2:
    for ts in sys.argv[2].split(","): frame(float(ts)).save(f"{OUT.with_suffix('')}_{ts}.png")
    sys.exit()
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
for fi in range(int(TOTAL * FPS)):
    p.stdin.write(frame(fi / FPS).tobytes())
p.stdin.close(); p.wait(); print("완료", OUT)
