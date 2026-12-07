"""미션 3 자료화면 v2 (7초, 1920×1080 60fps, 소리 포함): 배속해도 단계가 보이도록 변화를 키운 연출.
① 기계음: 하늘색 줄 + 입자가 뇌로 → "?" (흔들림, 차가운 배경)
② 원본: 주황 소리 그림 + 뇌가 아래부터 차오름 → "!" + 빛줄기 (따뜻한 배경)
③ 다시 기계음: 뇌에서 주황 입자가 소리 그림으로 → 줄 사이 빈 곳이 채워짐 (카메라가 다가감)
위쪽 ①②③ 진행 표시, 단계 전환마다 번쩍임 + 카메라 이동, 소리 크기에 맞춘 맥박.
소리·줄·소리 그림은 실제 값(broll_m3_brain.py 와 같음). 뇌·입자 표현은 비유.
실행: python pov/broll_m3_brain_v2.py <출력 mp4>"""
import json, random, subprocess, sys
from pathlib import Path
import numpy as np, scipy.signal
import scipy.io.wavfile as wavfile
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from missions.m3_sinewave import generate as g3
from hud import font
sws = g3.sws; SR = g3.SR
OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS, TOTAL = 1920, 1080, 60, 7.0
BG = np.array([11, 13, 16], float)
CYAN = np.array([90, 220, 255], float); ORNG = np.array([255, 165, 60], float)
cfg = json.loads((ROOT / "config.json").read_text())["m3"]

# ---------- 소리 (broll_m3.py 와 같은 문장·같은 시드·같은 처리) ----------
orig = g3.load_original(g3.SENTENCES.index("오늘은 날씨가 좋아요"))
rng = random.Random("broll-m3")
dec = cfg["decimate"]; fs = SR / dec
x = sws.normalize(sws.bp_filter_and_decimate(orig, cfg["low"], cfg["high"], SR, decimate=dec))
fl, order = cfg["window"], 2 * cfg["order"] + 2; hop = int(fl * cfg["overlap"])
_, lsps, env = sws.get_lsp(x, fl, order, fs, hop)
F, BW = sws.formants_from_lsp(lsps, fs)
k = 0
while k < len(F):
    h = rng.randint(1, cfg["max_hold"]); F[k:k + h] = F[k]; BW[k:k + h] = BW[k]; k += h
out = np.zeros_like(x); win = scipy.signal.windows.hann(fl); tt = np.arange(0.0, fl); k = 0
for i in range(0, len(x), hop):
    if len(out[i:i + fl]) == fl and k < len(F):
        s = np.zeros_like(tt)
        for b in range(F.shape[1]):
            if F[k, b] > 90.0:
                s += np.sin(F[k, b] * (tt + i) / (fs / (2 * np.pi))) * np.exp(BW[k, b] / cfg["bw_amp"])
        out[i:i + fl] += win * s * env[k]
    k += 1
sine = sws.normalize(sws.upsample(out, dec))[:len(orig)]
env = np.asarray(env, float); env /= env.max()
def rms_norm(w, db=-18):
    w = w - w.mean(); return w * (10 ** (db / 20) / (np.sqrt(np.mean(w ** 2)) + 1e-9))
orig_n, sine_n = rms_norm(orig), rms_norm(sine)
pk = max(np.abs(orig_n).max(), np.abs(sine_n).max())
if pk > 0.95: orig_n, sine_n = orig_n * 0.95 / pk, sine_n * 0.95 / pk
DUR = len(orig) / SR

SEG = [("sine", 0.30), ("orig", 2.17), ("sine", 4.29)]
SEG = [(k_, a, a + DUR) for k_, a in SEG]
track = np.zeros(int(SR * TOTAL))
for kind, a, b in SEG:
    w = sine_n if kind == "sine" else orig_n; i = int(a * SR); track[i:i + len(w)] += w[:len(track) - i]
wav_path = OUT.with_suffix(".wav")
wavfile.write(wav_path, SR, (np.clip(track, -1, 1) * 32767).astype(np.int16))
print("문장", round(DUR, 2), "초, 재생", [(k_, round(a, 2), round(b, 2)) for k_, a, b in SEG])

# ---------- 소리 그림 ----------
X0, X1, CYM = 110, 1130, 540
SW = X1 - X0; SH = 420; Y0 = CYM - SH // 2; FMAX = 4000.0
f_, t_, Z = scipy.signal.spectrogram(orig, SR, nperseg=256, noverlap=224)
Z = 10 * np.log10(Z[f_ <= FMAX] + 1e-12)
Z = np.clip((Z - (Z.max() - 60)) / 60, 0, 1) ** 1.1
SPEC = np.clip(np.array(Image.fromarray((Z[::-1] * 255).astype(np.uint8)).resize((SW, SH), Image.BICUBIC), float) / 255 * 1.25, 0, 1)
col_t = (np.arange(SW) + 0.5) / SW * DUR
fk = np.clip((col_t * fs / hop).astype(int), 0, len(F) - 1)
pix_f = (SH - 1 - np.arange(SH)) / (SH - 1) * FMAX
dist = np.full((SH, SW), 1e9)
for b in range(F.shape[1]):
    fb = F[fk, b]; ok = (fb > 90) & (fb < FMAX) & (env[fk] > 0.03)
    d = np.abs(pix_f[:, None] - fb[None, :]); d[:, ~ok] = 1e9; dist = np.minimum(dist, d)
GAP = np.clip((dist - 40) / 80, 0, 1) * SPEC                      # 줄 사이 빈 곳(사인파에 없는 소리)
lines = Image.new("L", (SW, SH), 0); dl = ImageDraw.Draw(lines); n = len(F)
for i in range(n - 1):
    if env[i] < 0.03: continue
    xa, xb = SW * i / n, SW * (i + 1) / n; a = int(255 * min(1, env[i] ** 0.5 * 1.4))
    for b in range(F.shape[1]):
        f0, f1 = F[i, b], F[i + 1, b]
        if f0 <= 90 or f0 > FMAX: continue
        ya = (1 - f0 / FMAX) * (SH - 1); yb = (1 - min(f1, FMAX) / FMAX) * (SH - 1) if f1 > 90 else ya
        dl.line([(xa, ya), (xb, ya), (xb, yb)], fill=a, width=4)
LINES = np.array(lines, float) / 255

# ---------- 뇌 (옆모습, 원 여러 개를 합친 실루엣) ----------
BX, BY, BW_, BH_ = 1330, 330, 480, 400
m = Image.new("L", (BW_, BH_), 0); dm = ImageDraw.Draw(m)
for cx, cy, r in [(120, 175, 100), (215, 115, 105), (320, 125, 100), (385, 195, 80), (240, 225, 105), (130, 245, 70), (330, 245, 80)]:
    dm.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
dm.ellipse([300, 270, 400, 345], fill=255)                          # 소뇌
dm.rounded_rectangle([268, 300, 305, 385], radius=14, fill=255)     # 뇌줄기
BMASK = np.array(m.filter(ImageFilter.GaussianBlur(2)), float) / 255
EDGE = np.clip(BMASK - np.array(m.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(2)), float) / 255, 0, 1)
sul = Image.new("L", (BW_, BH_), 0); ds = ImageDraw.Draw(sul)
for box, a0, a1 in [([70, 110, 200, 250], 200, 330), ([170, 60, 300, 190], 190, 320), ([270, 80, 400, 210], 200, 340),
                    ([150, 180, 330, 300], 190, 350), ([300, 170, 430, 270], 230, 360), ([60, 190, 180, 300], 220, 340)]:
    ds.arc(box, a0, a1, fill=255, width=5)
SULC = np.array(sul.filter(ImageFilter.GaussianBlur(1)), float) / 255 * BMASK
FQ = font(190, 800, mono=False)

def ease(v): v = min(1.0, max(0.0, v)); return v * v * (3 - 2 * v)
def eout(v): v = min(1.0, max(0.0, v)); return 1 - (1 - v) ** 3
def blend(img, y0, x0, mask, col):
    h, w = mask.shape; r = img[y0:y0 + h, x0:x0 + w]; img[y0:y0 + h, x0:x0 + w] = r * (1 - mask[..., None]) + col * mask[..., None]
def prog(t, s): return min(1.0, max(0.0, (t - s[1]) / DUR))
def reveal(p, soft=30):
    xs = np.arange(SW); return np.clip((p * SW - xs) / soft + 1, 0, 1)[None, :]

s1, s2, s3 = SEG
BCX, BCY = BX + 240, BY + 190                                     # 뇌 중심
WHITE = np.array([255, 255, 255.0])
# 소리 크기(프레임별 RMS, 0~1)
_hop = SR // FPS
AMP = np.array([np.sqrt(np.mean(track[i * _hop:(i + 1) * _hop] ** 2)) for i in range(int(TOTAL * FPS) + 2)])
AMP = np.nan_to_num(AMP); AMP = np.clip(AMP / (np.percentile(AMP[AMP > 0], 95) + 1e-9), 0, 1)
def amp(t): return float(AMP[min(len(AMP) - 1, int(t * FPS))])
# 배경 빛(뇌 뒤, 소리 그림 뒤)
yy, xx = np.mgrid[0:H, 0:W]
GLOW_B = np.exp(-(((xx - BCX) / 520.0) ** 2 + ((yy - BCY) / 420.0) ** 2))
GLOW_S = np.exp(-(((xx - (X0 + SW / 2)) / 760.0) ** 2 + ((yy - CYM) / 380.0) ** 2))
COOL = np.array([20, 70, 110.0]); WARM = np.array([120, 60, 10.0])
FQ = font(200, 800, mono=False); FN = font(34, 800, mono=False)
rows = np.arange(BH_)[:, None]; cols = np.arange(BW_)[None, :]

# 카메라 키프레임 (t, 확대, 중심x, 중심y)
CAM = [(0.0, 1.00, 960, 540), (s1[1], 1.00, 960, 540), (s2[1] - 0.05, 1.08, 960, 560), (s2[1] + 0.25, 1.00, 960, 540),
       (s3[1] - 0.05, 1.08, 1000, 560), (s3[1] + 0.25, 1.00, 960, 540), (s3[2], 1.08, 940, 560), (TOTAL - 0.2, 1.02, 960, 545), (TOTAL, 1.02, 960, 545)]
def cam(t):
    for (ta, za, xa, ya), (tb, zb, xb, yb) in zip(CAM, CAM[1:]):
        if ta <= t <= tb:
            k = ease((t - ta) / max(1e-6, tb - ta)); return za + (zb - za) * k, xa + (xb - xa) * k, ya + (yb - ya) * k
    return CAM[-1][1:]

def stage(t):
    return 0 if t < s1[1] else 1 if t < s2[1] else 2 if t < s3[1] else 3

def particles(d, t, a, b, src, dst, col, n=14, size=7, spread=60, speed=1.5):
    if not (a <= t <= b + 0.35): return
    al = min(1.0, (t - a) / 0.2, (b + 0.35 - t) / 0.35)
    for j in range(n):
        ph = (t * speed + j / n) % 1.0
        off = np.sin(j * 12.9898) * spread
        x = src[0] + (dst[0] - src[0]) * ph; y = src[1] + (dst[1] - src[1]) * ph + off * np.sin(np.pi * ph)
        r = size * (0.6 + 0.4 * np.sin(np.pi * ph))
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(c) for c in col) + (int(255 * al * np.sin(np.pi * ph) ** 0.5),))

def rays(d, t, t0, cx, cy, col, n=14, r0=230, r1=420):
    k = (t - t0) / 0.6
    if not (0 <= k <= 1): return
    a = int(255 * (1 - k)); ra = r0 + (r1 - r0) * eout(k) * 0.4; rb = r0 + (r1 - r0) * eout(k)
    for i in range(n):
        th = 2 * np.pi * i / n + 0.2
        d.line([(cx + ra * np.cos(th), cy + ra * np.sin(th)), (cx + rb * np.cos(th), cy + rb * np.sin(th))],
               fill=tuple(int(c) for c in col) + (a,), width=8)

def frame(t):
    st = stage(t); A = amp(t)
    img = np.tile(BG, (H, W, 1))
    # 배경 빛: 단계별 색 (① 차가움 ② 따뜻함 ③ 섞임) + 소리 크기 맥박
    if st == 1: img += GLOW_B[..., None] * COOL * (0.5 + 0.6 * A) * ease((t - s1[1]) / 0.3)
    if st == 2: img += GLOW_B[..., None] * WARM * (0.6 + 0.6 * A) + GLOW_S[..., None] * WARM * 0.25 * ease((t - s2[1]) / 0.4)
    if st == 3:
        img += GLOW_B[..., None] * WARM * (0.5 + 0.5 * A)
        img += GLOW_S[..., None] * (COOL * 0.4 + WARM * 0.5 * prog(t, s3)) * (0.6 + 0.4 * A)
    # 소리 그림
    m_lines = None
    if st == 1: m_lines = LINES * reveal(prog(t, s1))
    elif st == 2: m_lines = LINES * 0.35
    elif st == 3: m_lines = LINES * np.maximum(0.35, reveal(prog(t, s3)))
    if st == 2 or (st == 3 and t < s3[1] + 0.4):
        fade = 1.0 if st == 2 else 1 - ease((t - s3[1]) / 0.4)
        blend(img, Y0, X0, SPEC * reveal(prog(t, s2)) * fade, ORNG)
    if st == 3:                                                    # 뇌가 채운 빈 곳 (진하게)
        lag = max(0.0, prog(t, s3) - 0.05)
        shimmer = 0.85 + 0.15 * np.sin(np.arange(SW)[None, :] / 23.0 + t * 9)
        blend(img, Y0, X0, GAP * reveal(lag, 50) * shimmer * 0.8, ORNG)
    if m_lines is not None: blend(img, Y0, X0, m_lines, CYAN)
    # 재생 막대 (소리 크기만큼 굵고 길게)
    for kind, a, b in SEG:
        if a <= t <= b:
            px = X0 + int(SW * (t - a) / DUR); col = CYAN if kind == "sine" else ORNG
            ext = int(10 + 50 * A); wd = 2 + int(3 * A)
            img[Y0 - ext:Y0 + SH + ext, px - wd:px + wd] = col
    # 뇌: 아래부터 액체처럼 차오름
    lvl = 0.0
    if st == 2: lvl = eout((t - s2[1]) / (DUR + 0.1))
    if st == 3: lvl = 1.0
    if lvl > 0:
        surf = BH_ * (1 - lvl * 1.05) + 10 * np.sin(cols / 30.0 + t * 8) * (1 - lvl ** 4)
        liq = BMASK * np.clip(rows - surf + 1, 0, 1)
        blend(img, BY, BX, liq * (0.7 + 0.15 * A), ORNG)
    ecol = np.array([110, 120, 130.0]) if st == 0 else CYAN if st in (1, 3) else ORNG
    blend(img, BY, BX, EDGE * (0.8 + 0.2 * A), ecol)
    blend(img, BY, BX, SULC * 0.6, ecol * 0.85 if st != 2 else WHITE * 0.75)
    # 번쩍임 (단계 전환)
    fl = max([1 - ease((t - tt) / 0.22) for tt in (s2[1], s3[1]) if t >= tt] + [0])
    if fl > 0: img = img + (255 - img) * fl * 0.55
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # 입자: ①② 소리 그림 → 뇌, ③ 뇌 → 소리 그림
    particles(d, t, s1[1], s1[2], (X1 + 20, CYM), (BX + 40, BCY), CYAN, n=12)
    particles(d, t, s2[1], s2[2], (X1 + 20, CYM), (BX + 40, BCY), ORNG, n=22, size=9, spread=90, speed=1.9)
    if t >= s3[1]:
        for j in range(26):                                        # 뇌에서 소리 그림 곳곳으로 흩어짐
            ph = (t * 1.2 + j / 26) % 1.0; al = min(1.0, (t - s3[1]) / 0.2, max(0.0, (s3[2] + 0.4 - t) / 0.4))
            if al <= 0: break
            tx = X0 + ((j * 0.618) % 1.0) * SW; ty = Y0 + 40 + ((j * 0.371) % 1.0) * (SH - 80)
            x = BCX - 160 + (tx - BCX + 160) * eout(ph); y = BCY + (ty - BCY) * eout(ph) - 120 * np.sin(np.pi * ph)
            r = 11 * (1 - ph * 0.5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 165, 60, int(230 * al * (1 - ph ** 3))))
    # "?" (①, 튀어나오며 흔들림) / "!" (② 끝)
    kq = (t - 0.95) / 0.35; aq = 1 - ease((t - s2[1]) / 0.2)
    if kq > 0 and aq > 0:
        sc = 1 + 0.5 * np.exp(-6 * kq) * np.cos(14 * kq); wob = 8 * np.sin(t * 11) * (1 if kq < 3 else 0.4)
        fq = font(int(200 * sc), 800, mono=False)
        d.text((BCX + wob, BCY - 5), "?", font=fq, fill=(255, 255, 255, int(245 * aq)), anchor="mm")
    T_BANG = s2[2] - 0.15
    kb = (t - T_BANG) / 0.3; ab = 1 - ease((t - s3[1] + 0.1) / 0.2)
    if kb > 0 and ab > 0:
        sc = 1 + 0.6 * np.exp(-6 * kb) * np.cos(14 * kb)
        d.text((BCX, BCY - 5), "!", font=font(int(210 * sc), 800, mono=False), fill=(255, 255, 255, int(250 * ab)), anchor="mm")
    rays(d, t, T_BANG, BCX, BCY, (255, 200, 120))
    rays(d, t, s3[2] - 0.05, BCX, BCY, (255, 200, 120), n=18)
    rays(d, t, s3[2] - 0.05, X0 + SW / 2, CYM, (120, 230, 255), n=20, r0=540, r1=760)
    pil.paste(ov, (0, 0), ov)
    # 카메라 (진행 표시는 고정하려고 확대 뒤 다시 그림 — 여기서는 전체 확대, 흔들림은 ? 등장 때만)
    z, cx, cy = cam(t)
    if t > 0.95 and t < 1.35: cx += 10 * np.sin(t * 70) * (1.35 - t) / 0.4
    if z != 1.0 or cx != 960 or cy != 540:
        w2, h2 = W / z, H / z; x0 = min(max(cx - w2 / 2, 0), W - w2); y0 = min(max(cy - h2 / 2, 0), H - h2)
        pil = pil.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w2, y0 + h2))
    # 위쪽 진행 표시 ①②③ (카메라와 상관없이 고정)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    cx0, gap, yI = 960 - 150, 150, 120
    for i in range(3):
        x = cx0 + i * gap
        if i < 2:
            done = 1.0 if st > i + 1 else 0.0
            d.line([(x + 30, yI), (x + gap - 30, yI)], fill=(255, 255, 255, int(60 + 120 * done)), width=4)
    for i in range(3):
        x = cx0 + i * gap; col = (90, 220, 255) if i != 1 else (255, 165, 60)
        if st == i + 1:
            k = ease((t - SEG[i][1]) / 0.25); r = 24 + 12 * k + 4 * A
            d.ellipse([x - r, yI - r, x + r, yI + r], fill=col + (255,))
            d.text((x, yI + 1), str(i + 1), font=FN, fill=(11, 13, 16, 255), anchor="mm")
        elif st > i + 1:
            d.ellipse([x - 24, yI - 24, x + 24, yI + 24], fill=col + (130,))
            d.text((x, yI + 1), str(i + 1), font=FN, fill=(11, 13, 16, 220), anchor="mm")
        else:
            d.ellipse([x - 24, yI - 24, x + 24, yI + 24], outline=(255, 255, 255, 110), width=3)
            d.text((x, yI + 1), str(i + 1), font=FN, fill=(255, 255, 255, 130), anchor="mm")
    pil.paste(ov, (0, 0), ov)
    a_in = ease(t / 0.25); a_out = 1 - ease((t - (TOTAL - 0.25)) / 0.25)
    if min(a_in, a_out) < 1:
        pil = Image.blend(Image.new("RGB", (W, H), tuple(int(v) for v in BG)), pil, min(a_in, a_out))
    return pil

if __name__ == "__main__":
    if len(sys.argv) > 2:                                          # 미리보기: 지정한 시각의 프레임만 저장
        for ts in sys.argv[2].split(","): frame(float(ts)).save(f"{OUT.with_suffix('')}_{ts}.png")
        sys.exit()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav_path), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        p.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
    p.stdin.close(); p.wait()
    print("완료", OUT)
