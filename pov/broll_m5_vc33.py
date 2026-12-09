"""미션 5 자료화면: VC33(물채우기) — AI 공식 규칙 플레이 기록을 공식 게임 엔진으로 다시 실행. 글자 없음.
  A (3초): 3단계 24수. 기둥의 색 표시 → 같은 색 형광 점선(주변은 어둡게), 부표 색 띠가 그 높이에 닿으면 굵은 형광 실선. "물높이에 색만 맞추면 되는 줄 알고"
  B (7초): 7단계 49수. 칸막이(검은 벽)가 빛나고, 색마다 가야 할 칸이 그 색으로 물듦 → 실제 플레이 → 같은 색끼리 높이 맞춤.
     "이번에는 칸막이로 나뉜 공간까지 색깔별로 맞춰야"
실행: python pov/broll_m5_vc33.py A|B <출력 mp4> [미리보기 초,...]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "web_static/m5/py"))
import arcweb
MODE, OUT = sys.argv[1], Path(sys.argv[2]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1920, 1080, 60
BG = (11, 13, 16); AMB = (255, 196, 60)
COLORS = ["#FFFFFF", "#CCCCCC", "#999999", "#666666", "#333333", "#000000", "#E53AA3", "#FF7BCC",
          "#F93C31", "#1E93FF", "#88D8F1", "#FFDC00", "#FF851B", "#921231", "#4FCC30", "#A356D6"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in COLORS], np.uint8)
BUOYC = (11, 14, 15)                                                  # 노랑·초록·보라

# ---------- 실제 기록 다시 실행 ----------
LV = 2 if MODE == "A" else 6
log = [json.loads(l) for l in (ROOT / "ai_solutions/m5_A_official/log.jsonl").read_text().splitlines() if l.strip()]
arcweb.load("vc33", "Vc33", (ROOT / "web_static/m5/games/vc33.py").read_text())
m, fr = arcweb.step("vc33", 0); m = json.loads(m); cur = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64)[-1].copy()
lv = 0; start = None; steps = []
for e in log:
    if e["kind"] != "act" or e["game"] != 2: continue
    m, fr = arcweb.step("vc33", e["action"], e.get("x", -1), e.get("y", -1)); m = json.loads(m)
    allf = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64).copy() if m["n"] else cur[None]
    if lv == LV: steps.append(allf if m["levels"] == lv else allf[:1])   # 통과한 수: 다음 단계로 넘어가기 전 모습만
    cur = allf[-1]
    if m["levels"] > lv:
        if lv == LV: break
        lv = m["levels"]; start = cur.copy()
print("단계", LV + 1, "행동", len(steps), "애니메이션 프레임", sum(len(s) for s in steps))

def find(f):
    """색별 (표시 = 2칸 폭, 부표 띠 = 3칸 폭) 위치: {색: (표시 (행, 열0, 열1), 부표 (행, 열0, 열1))}"""
    out = {}
    for col in BUOYC:
        ys, xs = np.nonzero(f == col)
        rows = {}
        for y, x in zip(ys.tolist(), xs.tolist()): rows.setdefault(y, []).append(x)
        mk = bu = None
        for y, xx in rows.items():
            xx = sorted(xx); runs = []; s = xx[0]; p = xx[0]
            for x in xx[1:] + [None]:
                if x is None or x != p + 1: runs.append((s, p)); s = x
                if x is not None: p = x
            for a, b in runs:
                if b - a + 1 == 2: mk = (y, a, b)
                elif b - a + 1 >= 3: bu = (y, a, b)
        if mk or bu: out[col] = (mk, bu)
    return out

# ---------- 시간표 ----------
if MODE == "A":
    TOTAL = 3.0; T0, T1 = 0.35, 2.35
else:
    TOTAL = 7.0; T0, T1 = 2.6, 6.1
anim = sum(len(s) - 1 for s in steps)                                  # 애니메이션 프레임은 1프레임씩
per = max(1, int(round(((T1 - T0) * FPS - anim) / len(steps))))
TL = []                                                               # 화면 프레임마다 보여 줄 게임 프레임
for s in steps:
    TL += [s[0]] * per if len(s) == 1 else [s[0]] * per + list(s[1:])
T1 = T0 + len(TL) / FPS
END = TL[-1]; FIN = find(END); ST = find(start)
print("재생", round(T1 - T0, 2), "초, 수당", per, "프레임")

CELL = 20; GS = 64 * CELL; OFF, NV = 5, 54                          # 게임 칸 5~58만 보여 줌 (54칸 × 20px = 1080)
VX = (W - NV * CELL) // 2; GX = VX - OFF * CELL; GY = -OFF * CELL
VIEW = (OFF * CELL, OFF * CELL, (OFF + NV) * CELL, (OFF + NV) * CELL)
def P(r, c): return GX + c * CELL, GY + r * CELL
def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def rgba(c, a): return tuple(int(v) for v in c) + (int(255 * max(0, min(1, a))),)
RGB = {c: tuple(int(v) for v in PAL[c]) for c in BUOYC}
WALL = (start == 5); WALL[:4] = False
WMASK = Image.fromarray((WALL * 255).astype(np.uint8)).resize((GS, GS), Image.NEAREST)
WGLOW = WMASK.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(8))

def segs(f):
    """색 표시 → (끝 장면의) 같은 색 부표 자리까지의 높이 선. [(x0, x1, y, 색, 맞음)] 과 지금 부표 띠 위치"""
    now = find(f); out = []; buoys = []
    for col, (mk, bu) in FIN.items():
        if not mk or not bu: continue
        y = GY + mk[0] * CELL + CELL / 2
        if bu[1] > mk[2]: xa, xb = GX + (mk[2] + 1) * CELL, GX + (bu[2] + 1) * CELL
        else: xa, xb = GX + bu[1] * CELL, GX + mk[1] * CELL
        cb = now.get(col, (None, None))[1]
        hit = cb is not None and cb[0] == mk[0] and abs(cb[1] - bu[1]) <= 1
        out.append((xa, xb, y, col, hit))
        if cb: buoys.append(cb)
    return out, buoys

def spotlight(c, sg, buoys, a):
    """색 표시·부표 자체만 밝게 남기는 마스크 (물 배경은 어둡게 둔다)"""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for col, (mk, bu) in FIN.items():
        if mk: d.rectangle([GX + mk[1] * CELL - 4, GY + mk[0] * CELL - 4, GX + (mk[2] + 1) * CELL + 4, GY + (mk[0] + 1) * CELL + 4], fill=255)
    for r, c0, c1 in buoys:
        x0, y0 = GX + c0 * CELL, GY + r * CELL
        d.rectangle([x0 - 4, y0 - 2 * CELL - 4, x0 + (c1 - c0 + 1) * CELL + 4, y0 + 3 * CELL + 4], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32)
    px = np.asarray(c.convert("RGB")).astype(np.int16)
    lit = (px.max(axis=2) - px.min(axis=2) > 60) | (px.max(axis=2) < 80)   # 색 띠·부표 몸통만 (회색 물/배경 제외)
    return Image.fromarray((m * lit * a).astype(np.uint8))

def neon(c, sg, a, t):
    """형광 높이 선 (빛은 더하기 합성): 안 맞으면 점선, 맞으면 굵은 실선 + 더 밝은 빛"""
    gl = Image.new("RGB", (W, H), 0); g = ImageDraw.Draw(gl)
    wide = Image.new("RGB", (W, H), 0); w2 = ImageDraw.Draw(wide)
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0)); k = ImageDraw.Draw(core)
    for xa, xb, y, col, hit in sg:
        rc = RGB[col]; lc = tuple(int(v + (255 - v) * 0.55) for v in rc)
        if hit:
            w2.line([(xa - 10, y), (xb + 10, y)], fill=rc, width=70)
            g.line([(xa, y), (xb, y)], fill=rc, width=28)
            k.line([(xa, y), (xb, y)], fill=rgba(lc, a), width=12)
        else:
            w2.line([(xa, y), (xb, y)], fill=tuple(int(v * 0.6) for v in rc), width=50)
            x = xa
            while x < xb:
                x2 = min(x + 28, xb)
                g.line([(x, y), (x2, y)], fill=rc, width=20)
                k.line([(x, y), (x2, y)], fill=rgba(lc, a), width=8)
                x += 44
    glow = (np.asarray(wide.filter(ImageFilter.GaussianBlur(26)), np.float32) * 0.9
            + np.asarray(gl.filter(ImageFilter.GaussianBlur(8)), np.float32) * 1.2)
    out = np.asarray(c.convert("RGB"), np.float32) + glow * a
    c = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    return Image.alpha_composite(c, core).convert("RGB")

def room(seed):
    """seed 칸이 속한 칸막이 공간 (벽·문·테두리·버튼으로 막힌 영역) 마스크"""
    block = np.isin(start, [1, 5, 7, 9]); block[:8] = block[56:] = block[:, :8] = block[:, 56:] = True   # 4 = 테두리 (부표 몸통도 4라 안쪽은 허용)
    for mk, bu in ST.values():                                         # 벽 속 색 표시도 벽
        if mk: block[mk[0], mk[1]:mk[2] + 1] = True
    seen = np.zeros_like(block); st = [seed]
    while st:
        r, c = st.pop()
        if not (0 <= r < 64 and 0 <= c < 64) or seen[r, c] or block[r, c]: continue
        seen[r, c] = True; st += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return seen

ROOMS = []                                                            # (색, 목표 공간 채움, 테두리 빛) — 끝 장면 부표가 있는 칸
if MODE == "B":
    for col in BUOYC:
        if col not in FIN or not FIN[col][1]: continue
        r, c0, c1 = FIN[col][1]
        rm = room((r, c0))
        full = Image.fromarray((rm * 255).astype(np.uint8)).resize((GS, GS), Image.NEAREST).crop(VIEW)
        mk = Image.fromarray((rm & ~np.isin(start, BUOYC)).astype(np.uint8) * 255).resize((GS, GS), Image.NEAREST).crop(VIEW)   # 부표 색 띠는 안 물듦
        edge = Image.composite(full, Image.new("L", full.size, 0), full.filter(ImageFilter.MinFilter(13)).point(lambda v: 255 - v))
        ROOMS.append((col, mk, edge.filter(ImageFilter.MaxFilter(3)), edge.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10))))

# 카메라 (A): 전체 → 초록 쪽으로 밀어 들어감 → 보라·노랑 쪽으로 → 다시 전체. 맞는 순간 살짝 튐
CAM = [(0.0, 1.0, 960, 540), (0.1, 1.0, 960, 540), (0.65, 1.95, 770, 790), (1.6, 2.05, 770, 790),
       (1.7, 2.05, 770, 790), (2.1, 2.0, 1215, 705), (2.42, 2.05, 1215, 705), (2.78, 1.0, 960, 540), (9, 1.0, 960, 540)]
HITS = (1.6, 2.27)
def cam(c, t):
    for (ta, za, xa, ya), (tb, zb, xb, yb) in zip(CAM, CAM[1:]):
        if ta <= t < tb: break
    u = ease((t - ta) / (tb - ta))
    z, x, y = za + (zb - za) * u, xa + (xb - xa) * u, ya + (yb - ya) * u
    for th in HITS:                                                    # 맞는 순간 살짝 당겨지는 펀치
        v = (t - th) / 0.35
        if 0 <= v < 1: z *= 1 + 0.035 * np.sin(np.pi * v) * (1 - v)
    w, h = W / z, H / z
    x = min(max(x, w / 2), W - w / 2); y = min(max(y, h / 2), H - h / 2)
    return c.transform((W, H), Image.EXTENT, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), Image.BICUBIC)

def frame(t):
    fi = int((t - T0) * FPS)
    f = start if fi < 0 else TL[min(fi, len(TL) - 1)]
    c = Image.new("RGB", (W, H), BG)
    c.paste(Image.fromarray(PAL[f]).resize((GS, GS), Image.NEAREST).crop(VIEW), (VX, 0))
    if MODE == "B":                                                    # 칸막이 빛남 (0.4~2.4초, 이후 옅게)
        kw = eout((t - 0.35) / 0.5) * (1 - ease((t - 2.0) / 0.6))
        if kw > 0:
            glow = Image.new("RGB", (NV * CELL, NV * CELL), AMB)
            c.paste(glow, (VX, 0), WGLOW.crop(VIEW).point(lambda v: int(v * 0.35 * kw)))
            c.paste(glow, (VX, 0), WMASK.crop(VIEW).point(lambda v: int(v * 0.7 * kw)))
    if MODE == "B":                                                    # 색마다 가야 할 칸이 그 색으로 물듦 (0.9~2.6초)
        for i, (col, mk, edge, eglow) in enumerate(ROOMS):
            k = eout((t - 0.9 - i * 0.35) / 0.45) * (1 - ease((t - 2.0) / 0.45))
            if k <= 0: continue
            tint = Image.new("RGB", mk.size, RGB[col]); box = c.crop((VX, 0, VX + NV * CELL, NV * CELL))
            box = Image.composite(tint, box, mk.point(lambda v: int(v * 0.32 * k)))
            box = Image.composite(tint, box, eglow.point(lambda v: int(v * 0.6 * k)))
            box = Image.composite(Image.new("RGB", mk.size, tuple(int(v + (255 - v) * 0.4) for v in RGB[col])), box, edge.point(lambda v: int(v * k)))
            c.paste(box, (VX, 0))
    ga = eout((t - (0.15 if MODE == "A" else 2.3)) / 0.35)
    if ga > 0:                                                        # 주변을 어둡게, 높이 선은 형광빛
        sg, buoys = segs(f)
        dark = Image.eval(c, lambda v: int(v * 0.28))
        c = Image.composite(c, dark, Image.eval(spotlight(c, sg, buoys, 1.0), lambda v: int(255 - (255 - v) * ga)))
        c = neon(c, sg, ga, t)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    c = Image.alpha_composite(c.convert("RGBA"), ov).convert("RGB")
    if MODE == "A": c = cam(c, t)
    a = min(ease(t / 0.2), 1 - ease((t - (TOTAL - 0.2)) / 0.2))
    if a < 1: c = Image.blend(Image.new("RGB", (W, H), BG), c, max(0, a))
    return c

if len(sys.argv) > 3:
    for ts in sys.argv[3].split(","): frame(float(ts)).save(f"{OUT.with_suffix('')}_{ts}.png")
    sys.exit()
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], stdin=subprocess.PIPE)
for fi in range(int(TOTAL * FPS)):
    p.stdin.write(frame(fi / FPS).tobytes())
p.stdin.close(); p.wait(); print("완료", OUT)
