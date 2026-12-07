"""미션 3 POV 영상 v2 (배속해도 변화가 보이도록 연출을 키운 판). 데이터·소리·숫자는 m3.py 와 같음:
시험과 다른 시드로 새로 만든 문제(원본 + 사인파 4개), AI 전용 봇의 실제 특징·학습된 인코더·DTW 경로,
학습 전(무작위 초기화) 인코더와 비교, 실제 학습 기록. 1920×1200 60fps, 소리 포함.
실행: python pov/m3_v2.py <작업 폴더> <출력 mp4> [미리보기 프레임 번호,...]"""
import json, random, sys
from pathlib import Path
import numpy as np, torch
import scipy.io.wavfile as wavfile
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hud import *  # noqa

D = Path(sys.argv[1]); D.mkdir(parents=True, exist_ok=True); OUT = Path(sys.argv[2])
PREVIEW = [int(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
M3 = ROOT / "ai_solutions" / "m3_B"
sys.path.insert(0, str(M3)); sys.path.insert(0, str(ROOT))
import solver as S
from feats import read_wav, logmel
from dtw import dtw_path
from model import Metric, prep
from missions.m3_sinewave import generate as g

cfg, _ = g.load_cfg_and_seed()
cfg = dict(cfg, pool_size=30, fixed_q5_sentence=None)
originals = [g.load_original(i) for i in range(len(g.SENTENCES))]
pick = None
for q, target, opts, sd in g.iter_problems(31337, cfg):
    if g._group(target) != "basic":
        continue
    d = D / f"q{q}"
    if d.exists():
        import shutil; shutil.rmtree(d)
    ans = g.write_question(d, target, opts, sd, originals, cfg)
    ref = (d / "ref.wav").read_bytes(); ob = [(d / f"opt{n}.wav").read_bytes() for n in range(1, 5)]
    if S.solve(ref, ob) == ans:
        pick = (d, ans); break
d, ans = pick
ref = (d / "ref.wav").read_bytes(); ob = [(d / f"opt{n}.wav").read_bytes() for n in range(1, 5)]
R = logmel(read_wav(ref)); O = [logmel(read_wav(b)) for b in ob]
def costs(net):
    out = []
    with torch.no_grad():
        er = net.er(torch.from_numpy(prep(R)))
        for o in O:
            C = (1 - er @ net.eo(torch.from_numpy(prep(o))).t()).numpy().astype(np.float64)
            c, ii, jj = dtw_path(C)
            out.append((C, c, ii, jj))
    return out
TR = costs(S._NET)
torch.manual_seed(0); UN = costs(Metric().eval())
print("정답", ans, "학습 후", [round(x[1], 4) for x in TR], "학습 전", [round(x[1], 4) for x in UN])

# 소리 트랙: 원본 전체 → 소리 1~4 앞 1.3초씩
SR = 22050
def wav(b):
    sr, x = wavfile.read(d / b); return x.astype(np.float32) / 32768
CLIPS = [("ref.wav", 1.2, None)] + [(f"opt{n}.wav", None, 1.3) for n in range(1, 5)]
track = np.zeros(int(SR * 27)); sched = []; t = 1.2
for name, st, dur in CLIPS:
    x = wav(name); x = x[np.argmax(np.abs(x) > 0.02):]          # 앞 무음 건너뜀
    if dur: x = x[: int(SR * dur)]
    a = int(SR * t); track[a:a + len(x)] += x; sched.append((name, t, t + len(x) / SR)); t += len(x) / SR + 0.25
wavfile.write(D / "track.wav", SR, (np.clip(track, -1, 1) * 32767).astype(np.int16))
print("소리 일정", [(n, round(a, 2), round(b, 2)) for n, a, b in sched])

def spec_img(X, c=CY):
    X = (X - X.min()) / (X.max() - X.min() + 1e-6)
    return Image.fromarray((X.T[::-1, :, None] ** 1.4 * np.array(c)).clip(0, 255).astype(np.uint8))
def cost_img(C, ii=None, jj=None, upto=1.0):
    A = 1 - (C - C.min()) / (C.max() - C.min() + 1e-6)
    rgb = (A[..., None] ** 2.2 * np.array([30, 120, 160])).clip(0, 255).astype(np.uint8)
    if ii is not None:
        n = int(len(ii) * upto)
        for a, b in zip(ii[:n], jj[:n]):
            rgb[a, b] = AMB
    return Image.fromarray(rgb[::-1])  # 아래쪽이 시작
REF_IMG = spec_img(R, WHT); OPT_IMG = [spec_img(o) for o in O]
listen_end = sched[-1][2]
L0 = int(listen_end * FPS) + 20
T = dict(lis=(60, L0), dtw=(L0, L0 + 420), learn=(L0 + 420, L0 + 720), res=(L0 + 720, L0 + 960))
T["end"] = (T["res"][1], T["res"][1] + 60)
# ======================= v2 연출 =======================
from PIL import ImageDraw, ImageFilter
F28B, F44B, F64B, F140 = font(30, 700), font(48, 800), font(72, 800), font(150, 800)
NF = T["end"][1]
SCENES = [("01 LISTEN", 60, T["dtw"][0]), ("02 ALIGN", *T["dtw"]), ("03 TRAIN", *T["learn"]), ("04 RESULT", T["res"][0], T["end"][1])]
CLIP_IMG = [REF_IMG] + OPT_IMG
CLIP_COL = [WHT, CY, CY, CY, CY]
CLIP_LAB = ["REF  (CLEAN VOICE)"] + [f"SINE {i}" for i in range(1, 5)]
BIG = (160, 250, 1600, 430)                                         # 듣기: 큰 소리 그림
BIG_IMGS = [im_.resize(BIG[2:], Image.BILINEAR) for im_ in CLIP_IMG]
SLOT = [(160 + i * 325, 900, 300, 120) for i in range(5)]          # 듣기: 아래 칸
def lerp(a, b, k): return a + (b - a) * k
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def rgba(c, a): return tuple(int(v) for v in c) + (int(255 * max(0, min(1, a))),)

def path_pts(C, ii, jj, x, y, w, h):
    nR, nO = C.shape
    return [(x + (b + 0.5) / nO * w, y + (nR - 1 - a + 0.5) / nR * h) for a, b in zip(ii, jj)]

def draw_path(dr, gl, pts, k, col, width=5):
    n = max(2, int(len(pts) * min(1, k)))
    p = pts[:n]
    gl.line(p, fill=rgba(col, 0.9), width=width * 4)
    dr.line(p, fill=col, width=width)
    if k < 1:
        hx, hy = p[-1]; gl.ellipse([hx - 26, hy - 26, hx + 26, hy + 26], fill=rgba(col, 1)); dr.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=WHT)

def frame(f):
    sec = f / FPS
    im = base.copy(); dr = ImageDraw.Draw(im)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gl = ImageDraw.Draw(glow)
    flash = 0.0
    # ---------------- 1) 듣기 ----------------
    if f < T["dtw"][0]:
        al = ease((f - 60) / 20)
        cur = max([i for i, (_, a, _) in enumerate(sched) if sec >= a - 0.1] + [-1])
        if cur >= 0:
            nm, a, b = sched[cur]; k = min(1, max(0, (sec - a) / (b - a)))
            x, y, w, h = BIG; col = CLIP_COL[cur]
            px = int(w * k)
            if px > 0 and sec <= b: im.paste(BIG_IMGS[cur].crop((0, 0, px, h)), (x, y))
            bracket(dr, x - 10, y - 10, x + w + 10, y + h + 10, c=fade(AMB if sec <= b else col, al), L=30, w=3)
            dr.text((x, y - 62), CLIP_LAB[cur], font=F44B, fill=fade(col, al))
            dr.text((x + w - 300, y - 52), f"CLIP {cur + 1}/5", font=F28B, fill=fade(MID, al))
            if sec <= b + 0.05:
                gl.rectangle([x + px - 14, y - 30, x + px + 14, y + h + 30], fill=rgba(AMB, 0.7))
                dr.rectangle([x + px - 3, y - 30, x + px + 3, y + h + 30], fill=AMB)
            flash = max(flash, 0.35 * (1 - ease((sec - a + 0.1) / 0.2)))
        # 오실로스코프 (실제 소리)
        k0 = int(sec * SR); seg = track[max(0, k0 - 1100):k0 + 1100]
        if len(seg) > 10:
            xs = np.linspace(160, 1760, 400); ys = np.interp(np.linspace(0, len(seg) - 1, 400), np.arange(len(seg)), seg)
            ccol = CLIP_COL[cur] if cur >= 0 else MID
            pts = [(float(xx), 770 + float(v) * 260) for xx, v in zip(xs, np.clip(ys, -0.35, 0.35))]
            gl.line(pts, fill=rgba(ccol, 0.6 * al), width=10); dr.line(pts, fill=fade(ccol, al), width=3)
        dr.text((160, 690), "INPUT  22.05 KHZ", font=F16, fill=fade(MID, al))
        # 아래 칸: 끝난 소리가 날아와 쌓임
        for i, (nm, a, b) in enumerate(sched):
            sx, sy, sw, sh = SLOT[i]; kf = eout((sec - b) / 0.35)
            if sec >= b:
                rx = lerp(BIG[0], sx, kf); ry = lerp(BIG[1], sy, kf); rw = lerp(BIG[2], sw, kf); rh = lerp(BIG[3], sh, kf)
                if kf < 1:
                    im.paste(BIG_IMGS[i].resize((int(rw), int(rh))), (int(rx), int(ry)))
                else:
                    im.paste(CLIP_IMG[i].resize((sw, sh), Image.BILINEAR), (sx, sy))
                bracket(dr, sx - 6, sy - 6, sx + sw + 6, sy + sh + 6, c=fade(CLIP_COL[i], al * kf), L=14)
            else:
                on = sec >= a - 0.1
                c = AMB if on and int(sec * 6) % 2 == 0 else DIM
                bracket(dr, sx - 6, sy - 6, sx + sw + 6, sy + sh + 6, c=fade(c, al), L=14)
            dr.text((sx, sy + sh + 14), CLIP_LAB[i].split("  ")[0], font=F16, fill=fade(CLIP_COL[i] if sec >= a else DIM, al))
    # ---------------- 2) 시간 맞추기 (DTW) ----------------
    elif f < T["learn"][0]:
        lf = f - T["dtw"][0]; al = ease(lf / 15)
        flash = max(flash, 0.6 * (1 - ease(lf / 14)))
        PER = 72; S0 = 15
        i_cur = min(3, max(0, (lf - S0) // PER)); kp = ease((lf - S0 - i_cur * PER) / (PER * 0.8))
        rank = lf >= S0 + 4 * PER + 10
        show = ans - 1 if rank else i_cur
        C, c, ii, jj = TR[show]; x, y, s = 160, 250, 760
        im.paste(cost_img(C).resize((s, s), Image.NEAREST), (x, y))
        good = rank
        bracket(dr, x - 10, y - 10, x + s + 10, y + s + 10, c=GRN if good else CY, L=30, w=3)
        dr.text((x, y - 62), f"REF x SINE {show + 1}", font=F44B, fill=fade(GRN if good else WHT, al))
        dr.text((x + s - 150, y - 52), "DTW", font=F28B, fill=fade(MID, al))
        draw_path(dr, gl, path_pts(C, ii, jj, x, y, s, s), 1 if rank else kp, GRN if good else AMB, width=5)
        # 완료된 지도 썸네일
        for i in range(4):
            done = rank or i < i_cur or (i == i_cur and kp >= 1)
            tx, ty, ts = 1040 + i * 185, 830, 160
            if done:
                Ci, _, iis, jjs = TR[i]
                im.paste(cost_img(Ci, iis, jjs).resize((ts, ts), Image.NEAREST), (tx, ty))
            bracket(dr, tx - 6, ty - 6, tx + ts + 6, ty + ts + 6, c=(GRN if rank and i == ans - 1 else CY if done else DIM), L=12)
        # 비용 막대 (낮을수록 같은 문장)
        dr.text((1040, 250), "DTW COST   LOWER = SAME SENTENCE", font=F16, fill=fade(MID, al))
        mx = max(x_[1] for x_ in TR)
        for i in range(4):
            yb = 300 + i * 115
            kb = 1.0 if (rank or i < i_cur) else (kp if i == i_cur else 0.0)
            hi = rank and i == ans - 1; c = GRN if hi else (AMB if i == i_cur and not rank else CY)
            if rank and not hi: c = MID
            dr.text((1040, yb), f"SINE {i + 1}", font=F28B, fill=fade(c, al))
            bw = int(480 * TR[i][1] / mx * kb)
            if bw > 0:
                dr.rectangle([1200, yb + 6, 1200 + bw, yb + 34], fill=c)
                if i == i_cur and not rank: gl.rectangle([1200, yb, 1200 + bw, yb + 40], fill=rgba(AMB, 0.5))
            if kb >= 1: dr.text((1200 + bw + 16, yb - 4), f"{TR[i][1]:.3f}", font=F28B, fill=c)
        if rank:
            kr = (lf - S0 - 4 * PER - 10) / 30
            flash = max(flash, 0.5 * (1 - ease(kr)))
            yb = 300 + (ans - 1) * 115 + 20; r = 40 + 260 * eout(kr)
            gl.ellipse([1200 - r, yb - r, 1200 + r, yb + r], outline=rgba(GRN, 1 - eout(kr)), width=10)
            sc = ease(kr * 2)
            dr.text((1040, 760 - 20 * (1 - sc)), f"MIN COST  ->  SINE {ans}", font=F44B, fill=fade(GRN, sc))
    # ---------------- 3) 학습 전 → 후 ----------------
    elif f < T["res"][0]:
        lf = f - T["learn"][0]; al = ease(lf / 15)
        flash = max(flash, 0.6 * (1 - ease(lf / 14)))
        K_TR0, K_TR1 = 95, 175                                          # 학습 구간(스캔), 이후 결과
        ks = ease((lf - K_TR0) / (K_TR1 - K_TR0))
        x, y, s = 160, 250, 760
        Cu, cu, iu, ju = UN[ans - 1]; Ct, ct, it, jt = TR[ans - 1]
        A_ = cost_img(Cu).resize((s, s), Image.NEAREST); B_ = cost_img(Ct).resize((s, s), Image.NEAREST)
        sx = int(s * ks)
        im.paste(A_, (x, y))
        if sx > 0: im.paste(B_.crop((0, 0, sx, s)), (x, y))
        trained = lf >= K_TR1
        if not trained: draw_path(dr, gl, path_pts(Cu, iu, ju, x, y, s, s), ease(lf / 60), MID, width=4)
        else: draw_path(dr, gl, path_pts(Ct, it, jt, x, y, s, s), ease((lf - K_TR1) / 30), GRN, width=5)
        if K_TR0 <= lf < K_TR1:
            gl.rectangle([x + sx - 20, y - 30, x + sx + 20, y + s + 30], fill=rgba(AMB, 0.8))
            dr.rectangle([x + sx - 3, y - 30, x + sx + 3, y + s + 30], fill=AMB)
        bracket(dr, x - 10, y - 10, x + s + 10, y + s + 10, c=GRN if trained else (AMB if lf >= K_TR0 else MID), L=30, w=3)
        dr.text((x, y - 62), "ENCODER  TRAINED" if trained else ("TRAINING..." if lf >= K_TR0 else "ENCODER  INIT (RANDOM)"),
                font=F44B, fill=fade(GRN if trained else (AMB if lf >= K_TR0 else MID), al))
        # 오른쪽: 내부 검증 점수 (153 → 320, 실제 두 값만)
        dr.text((1040, 250), "INNER-VAL", font=F28B, fill=fade(CY, al))
        kv = (lf - K_TR1) / 25
        sc = 1 + 0.35 * np.exp(-5 * max(0, kv)) * (1 if kv >= 0 else 0)
        fv = font(int(150 * sc), 800)
        dr.text((1040, 290), "320/320" if trained else "153/320", font=fv, fill=GRN if trained else RED)
        # 학습 시계 6:30 (실제 학습 시간) + 진행 막대
        tsec = int(390 * ks)
        dr.text((1040, 490), f"TRAIN  {tsec // 60:02d}:{tsec % 60:02d}", font=F64B, fill=fade(AMB if lf >= K_TR0 else DIM, al))
        dr.rectangle([1040, 590, 1760, 604], outline=fade(DIM, al))
        if ks > 0: dr.rectangle([1040, 590, 1040 + int(720 * ks), 604], fill=AMB)
        dr.text((1040, 620), "LABELED 2,000   TRAIN 1,600 / HELD-OUT 400", font=F16, fill=fade(MID, al))
        # 네 보기 비용: 학습 전 값 → 학습 후 값 (끝 값은 실제)
        res = TR if trained else UN
        best = int(np.argmin([r[1] for r in res]))
        for i in range(4):
            yb = 700 + i * 70
            v = lerp(UN[i][1], TR[i][1], ks)
            hl = (i == best) and (lf < K_TR0 or trained)
            c = (GRN if i + 1 == ans else RED) if hl else MID
            dr.text((1040, yb), f"SINE {i + 1}", font=F28B, fill=fade(c, al))
            dr.rectangle([1200, yb + 6, 1200 + int(480 * v / 0.32), yb + 30], fill=fade(c, al))
            if lf < K_TR0 or trained:
                dr.text((1700, yb - 2), f"{v:.3f}" + ("  O" if hl and c == GRN else "  X" if hl else ""), font=F28B, fill=fade(c, al))
        if trained: flash = max(flash, 0.7 * (1 - ease((lf - K_TR1) / 16)))
    # ---------------- 4) 결과 ----------------
    else:
        lf = f - T["res"][0]; al = ease(lf / 15)
        flash = max(flash, 0.6 * (1 - ease(lf / 14)))
        # 떼어 둔 400문제: 20×20 칸이 차오름
        gx, gy, cs = 160, 330, 30
        n400 = int(400 * ease((lf - 10) / 70))
        dr.text((gx, 250), "HELD-OUT", font=F28B, fill=fade(CY, al))
        for k in range(400):
            r_, c_ = divmod(k, 20); x0, y0 = gx + c_ * cs, gy + r_ * cs
            if k < n400: dr.rectangle([x0, y0, x0 + cs - 6, y0 + cs - 6], fill=GRN)
            else: dr.rectangle([x0, y0, x0 + cs - 6, y0 + cs - 6], outline=fade(DIM, al))
        dr.text((gx, gy + 20 * cs + 20), f"{n400}/400", font=F64B, fill=WHT if n400 == 400 else fade(MID, al))
        if n400 == 400: flash = max(flash, 0.35 * (1 - ease((lf - 80) / 12)))
        # 시험 24문제: 6×4 타일이 하나씩 뒤집힘
        tx, ty, tsz = 1000, 330, 110
        dr.text((tx, 250), "TEST  (SAME AS HUMANS)", font=F28B, fill=fade(CY, ease((lf - 60) / 15)))
        n24 = 0
        for k in range(24):
            r_, c_ = divmod(k, 6); x0, y0 = tx + c_ * (tsz + 14), ty + r_ * (tsz + 14)
            kk = (lf - 70 - k * 3) / 8
            if kk >= 1:
                n24 += 1
                dr.rectangle([x0, y0, x0 + tsz, y0 + tsz], fill=GRN)
                dr.line([(x0 + 28, y0 + 58), (x0 + 48, y0 + 80), (x0 + 84, y0 + 34)], fill=BG, width=9)
            elif kk > 0:
                hw = int(tsz / 2 * abs(np.cos(np.pi * kk)))
                dr.rectangle([x0 + tsz // 2 - hw, y0, x0 + tsz // 2 + hw, y0 + tsz], fill=GRN if kk > 0.5 else DIM)
            else:
                dr.rectangle([x0, y0, x0 + tsz, y0 + tsz], outline=fade(DIM, ease((lf - 60) / 15)), width=2)
        kt = (lf - 70 - 23 * 3 - 8) / 20
        sc = 1 + 0.4 * np.exp(-5 * kt) if kt >= 0 else 1
        dr.text((tx, ty + 4 * (tsz + 14) + 10), f"{n24}/24", font=font(int(110 * sc), 800), fill=GRN if n24 == 24 else fade(MID, ease((lf - 60) / 15)))
        if kt >= 0: flash = max(flash, 0.5 * (1 - ease(kt * 1.5)))
        ks = ease((lf - 175) / 20)
        dr.text((160 + int(60 * (1 - ks)), 1075), "SOLVE  ~90 MS / QUESTION", font=F44B, fill=fade(AMB, ks))
    # 빛(번짐) 합성
    gb = glow.filter(ImageFilter.GaussianBlur(14))
    im = Image.alpha_composite(im.convert("RGBA"), gb).convert("RGB")
    # 카메라: 단계 안에서 천천히 다가감
    for name, a, b in SCENES:
        if a <= f < b:
            z = 1 + 0.045 * ease((f - a) / (b - a)); break
    else:
        z = 1.0
    if z > 1.0001:
        w2, h2 = W / z, H / z; x0 = (W - w2) / 2; y0 = min(H - h2, (H - h2) / 2 + 20)
        im = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w2, y0 + h2))
    if flash > 0:
        im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), min(0.8, flash))
    # 고정 틀 (제목·시계·테두리) + 단계 칩
    im, dr = chrome(im, f, "M3 // SINE-WAVE SPEECH", "CLEAN REF -> 4 SINE-WAVE CLIPS  22.05KHZ  4-CHOICE")
    dr.text((W - 470, 120), "ZERO-SHOT  N/A  (NO EARS)", font=F12, fill=fade(MID, ease((f - 60) / 30)))
    for i, (name, a, b) in enumerate(SCENES):
        cx = 60 + i * 230; on = a <= f < b; done = f >= b
        ka = ease((f - a) / 12) if on else 0
        if on:
            dr.rectangle([cx, 112, cx + 210, 152], fill=AMB)
            dr.text((cx + 14, 120), name, font=F20, fill=BG)
        else:
            dr.rectangle([cx, 112, cx + 210, 152], outline=CY if done else DIM, width=2)
            dr.text((cx + 14, 120), name, font=F20, fill=CY if done else DIM)
    im = fade_out(im, f, T["end"][0], T["end"][1])
    if f < 30: im = Image.blend(Image.new("RGB", (W, H), BG), im, f / 30)
    return im

base = make_base()
if PREVIEW:
    for f in PREVIEW: frame(f).save(f"{OUT.with_suffix('')}_{f}.png")
    sys.exit()
wr = Writer(OUT, audio=D / "track.wav")
for f in range(NF):
    wr.write(frame(f))
wr.close()
print("완료", OUT, NF / FPS, "초")
