"""미션 5 자료화면 v4 (5초, 1920×1080 60fps): "첫 번째 게임은 모양과 색을 맞춰서 정해진 횟수 안에 문까지 가는 게임."
카메라 줌 없이: 모양 칸·색 칸·문을 크게 세 개 나란히 보여 준 뒤, 맵이 나타나며 셋이 실제 자리로 날아가 놓임. 마지막에 남은 횟수 막대.
실제 데이터: AI의 공식 규칙 플레이 기록(ai_solutions/m5_A_official/log.jsonl) 중 LS20 3단계 43수를 공식 게임 엔진으로 다시 실행.
3단계는 색 바꾸는 칸(20번째 수)과 모양 돌리는 칸(38·40번째 수)을 모두 지나야 하는 단계. 글자 없이 아이콘만(열쇠·문·모래시계·색·회전).
실행: python pov/broll_m5_ls20_assemble.py <출력 mp4> [미리보기 초,...]"""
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
SRCS = 64                                                            # 칸 하나 = 64픽셀 원본
SRC = Image.fromarray(PAL[start]).resize((64 * SRCS, 64 * SRCS), Image.NEAREST)
F_W = font(46, 800, mono=False)
MZ = H / 64; MX = (W - H) / 2                                        # 전체 맵: 칸당 16.875px, 가운데
MAP = Image.fromarray(PAL[start]).resize((H, H), Image.NEAREST)
# (말, 아이콘, 보여 줄 칸 범위 r0, r1, c0, c1) — 범위는 맵 데이터에서 잰 값 + 둘레 한 칸
EL = [("모양", "rotate", 10, 14, 49, 53), ("색", "color", 45, 49, 29, 33), ("문", "door", 48, 56, 52, 60)]
BAR = ("횟수", "time", 60, 61, 13, 54)
CARD = 380; CXS = [960 - 500, 960, 960 + 500]; CYC = 500
T_C = [0.25, 0.45, 0.65]; T_F0, T_F1 = 2.3, 3.4                     # 카드 등장 / 날아가기
def lerp(a, b, k): return a + (b - a) * k
def map_rect(r0, r1, c0, c1): return (MX + c0 * MZ, r0 * MZ, (c1 - c0 + 1) * MZ, (r1 - r0 + 1) * MZ)

def tag(d, x, y, kind, word, a, sc=1.0, col=AMB):
    if a <= 0: return
    f = font(int(46 * sc), 800, mono=False); tw = d.textlength(word, font=f)
    ih = 92 * sc; pw = ih + tw + 34 * sc; x0 = x - pw / 2
    d.rounded_rectangle([x0, y, x0 + pw, y + ih], ih / 2, fill=rgba((20, 23, 29), 0.95 * a), outline=rgba(col, a), width=max(2, int(4 * sc)))
    icon(d, kind, x0 + ih / 2 + 4 * sc, y + ih / 2, a, col, r=int(34 * sc), fill=(20, 23, 29))
    d.text((x0 + ih + 4 * sc + tw / 2, y + ih / 2 + 1), word, font=f, fill=rgba(col, a), anchor="mm")

def frame(t):
    c = Image.new("RGB", (W, H), BG)
    kf = ease((t - T_F0) / (T_F1 - T_F0))
    if kf > 0:                                                       # 맵이 나타남
        c.paste(Image.blend(Image.new("RGB", MAP.size, BG), MAP, kf), (int(MX), 0))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for i, (word, kind, r0, r1, c0, c1) in enumerate(EL):
        ka = eout((t - T_C[i]) / 0.4)
        if ka <= 0: continue
        # 카드: 크게 나란히 (가로세로 비율은 칸 범위 그대로) → 맵 위 실제 자리
        mx, my, mw, mh = map_rect(r0, r1, c0, c1)
        cw = CARD; ch = CARD * mh / mw
        bx, by = CXS[i] - cw / 2, CYC - ch / 2 + 30 * (1 - ka)
        k = ease((t - T_F0 - i * 0.08) / (T_F1 - T_F0))
        x = lerp(bx, mx, k); y = lerp(by, my, k); w = lerp(cw, mw, k); h = lerp(ch, mh, k)
        crop = SRC.crop((c0 * SRCS, r0 * SRCS, (c1 + 1) * SRCS, (r1 + 1) * SRCS)).resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
        if ka < 1: crop = Image.blend(Image.new("RGB", crop.size, BG), crop, ka)
        sh = 0.5 * (1 - k)
        if sh > 0.01:
            ImageDraw.Draw(c, "RGBA").rounded_rectangle([x - 6, y + 10, x + w + 6, y + h + 22], 18, fill=(0, 0, 0, int(160 * sh * ka)))  # 카드 뒤 그림자
        c.paste(crop, (int(x), int(y)))
        rad = lerp(18, 6, k)
        d.rounded_rectangle([x - 4, y - 4, x + w + 4, y + h + 4], int(rad), outline=rgba(AMB, ka), width=int(lerp(6, 4, k)))
        # 이름표: 카드 아래 → 맵 위 칸 옆(아래쪽이 좁으면 위)
        ty0 = by + ch + 28
        ty1 = my + mh + 12 if my + mh + 90 < 940 else my - 80
        tag(d, x + w / 2, lerp(ty0, ty1, k), kind, word, ka, sc=lerp(1.0, 0.72, k))
    word, kind, r0, r1, c0, c1 = BAR
    a = eout((t - T_F1 - 0.25) / 0.35)
    if a > 0:
        mx, my, mw, mh = map_rect(r0, r1, c0, c1)
        d.rounded_rectangle([mx - 5, my - 5, mx + mw + 5, my + mh + 5], 8, outline=rgba(AMB, a), width=4)
        tag(d, MX + H + 130, my + mh / 2 - 33, kind, word, a, sc=0.72)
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
