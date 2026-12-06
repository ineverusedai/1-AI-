"""미션 3 자료화면 (7초, 1920×1080 60fps, 소리 포함): "처음엔 기계음 같아도, 원래 문장을 한 번 들으면 뇌가 비워진 부분을 채워 말로 들린다."
왼쪽 = 소리 그림, 오른쪽 = 뇌.
 1) 사인파(기계음): 하늘색 핵심 주파수 줄만 들어감 → 뇌에 '?'
 2) 원본: 주황색 꽉 찬 소리 그림이 들어감 → 뇌가 주황으로 채워짐(문장을 알게 됨)
 3) 사인파 다시: 들어오는 건 여전히 줄뿐인데, 뇌에서 주황이 흘러나와 줄 사이 빈 곳을 반투명하게 채움(뇌가 채운 부분)
소리와 줄·소리 그림은 실제 값(broll_m3.py 와 같은 문장·같은 처리). 뇌·흐름 표현은 비유.
실행: python pov/broll_m3_brain.py <출력 mp4>"""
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
def blend(img, y0, x0, mask, col):
    h, w = mask.shape; r = img[y0:y0 + h, x0:x0 + w]; img[y0:y0 + h, x0:x0 + w] = r * (1 - mask[..., None]) + col * mask[..., None]
def prog(t, s): return min(1.0, max(0.0, (t - s[1]) / DUR))
def reveal(p, soft=30):
    xs = np.arange(SW); return np.clip((p * SW - xs) / soft + 1, 0, 1)[None, :]

def frame(t):
    img = np.tile(BG, (H, W, 1))
    s1, s2, s3 = SEG
    # 소리 그림
    a_lines = 0.0; m_lines = None
    if t >= s1[1]:
        if t < s2[1]:
            m_lines = LINES * reveal(prog(t, s1))
        elif t < s3[1]:
            m_lines = LINES * (0.45 if t < s2[2] else 0.45 + 0.0 * t)
        else:
            m_lines = LINES * np.maximum(0.45, reveal(prog(t, s3)))
    if s2[1] <= t:                                            # 원본: 꽉 찬 소리 그림, 끝나면 옅어지며 사라짐
        fade = 1 - ease((t - s2[2] - 0.05) / 0.45)
        if fade > 0: blend(img, Y0, X0, SPEC * reveal(prog(t, s2)) * fade, ORNG)
    if t >= s3[1]:                                            # 사인파 다시: 뇌가 빈 곳을 채움 (반투명, 일렁임)
        lag = max(0.0, prog(t, s3) - 0.06)
        shimmer = 0.85 + 0.15 * np.sin(np.arange(SW)[None, :] / 23.0 + t * 9)
        a_fill = 0.55 * (1 - 0.25 * ease((t - s3[2] - 0.3) / 0.6))
        blend(img, Y0, X0, GAP * reveal(lag, 60) * shimmer * a_fill, ORNG)
    if m_lines is not None: blend(img, Y0, X0, m_lines, CYAN)
    # 재생 위치 막대
    for kind, a, b in SEG:
        if a <= t <= b:
            px = X0 + int(SW * (t - a) / DUR); col = CYAN if kind == "sine" else ORNG
            img[Y0 - 10:Y0 + SH + 10, px - 2:px + 2] = col
    # 소리 그림 ↔ 뇌 사이 흐름 (점이 움직임)
    for kind, a, b in SEG:
        if a <= t <= b + 0.2:
            col = CYAN if kind == "sine" else ORNG
            for j in range(7):
                ph = ((t * 1.6 + j / 7) % 1.0); xx = int(1160 + ph * 190); al = min(1, (b + 0.2 - t) / 0.2)
                img[CYM - 5:CYM + 5, xx - 5:xx + 5] = img[CYM - 5:CYM + 5, xx - 5:xx + 5] * (1 - al) + col * al
    if t >= s3[1] + 0.15 and t <= s3[2] + 0.4:                # 뇌 → 소리 그림 (채워 보냄)
        al = min(1, (s3[2] + 0.4 - t) / 0.3)
        for j in range(6):
            ph = ((t * 1.3 + j / 6) % 1.0); xx = int(1350 - ph * 190); yy = CYM + 60
            img[yy - 4:yy + 4, xx - 4:xx + 4] = img[yy - 4:yy + 4, xx - 4:xx + 4] * (1 - al * 0.8) + ORNG * al * 0.8
    # 뇌: 외곽선 + 상태별 채움
    fill = 0.0; fcol = ORNG
    if s2[1] <= t:
        fill = 0.42 * ease((t - s2[1]) / DUR) if t < s2[2] else 0.42
        if t >= s3[1]: fill = 0.42 + 0.12 * np.sin((t - s3[1]) * 7) ** 2
    if fill > 0: blend(img, BY, BX, BMASK * fill, fcol)
    recv = any(a <= t <= b for _, a, b in SEG)
    ecol = CYAN if (s1[1] <= t < s2[1] or s3[1] <= t) and not (s2[1] <= t < s3[1]) else (ORNG if s2[1] <= t < s3[1] else np.array([110, 120, 130.0]))
    if t < s1[1]: ecol = np.array([110, 120, 130.0])
    blend(img, BY, BX, EDGE * (1.0 if recv else 0.8), ecol)
    blend(img, BY, BX, SULC * 0.55, ecol * 0.8)
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    # 처음 사인파: 뇌에 '?' (알아듣지 못함) → 원본이 시작되면 사라짐
    aq = ease((t - 0.9) / 0.3) * (1 - ease((t - s2[1]) / 0.3))
    if aq > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).text((BX + 235, BY + 185), "?", font=FQ, fill=(255, 255, 255, int(240 * aq)), anchor="mm")
        pil.paste(ov, (0, 0), ov)
    a_in = ease(t / 0.25); a_out = 1 - ease((t - (TOTAL - 0.25)) / 0.25)
    if a_in < 1 or a_out < 1:
        pil = Image.blend(Image.new("RGB", (W, H), tuple(int(v) for v in BG)), pil, min(a_in, a_out) if t > 0.25 else a_in)
    return pil

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", str(wav_path), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT)]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for fi in range(int(TOTAL * FPS)):
    p.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
p.stdin.close(); p.wait()
print("완료", OUT)
