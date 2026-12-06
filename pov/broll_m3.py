"""미션 3 자료화면: 사인파 → 원본 → 사인파 (1920×1080 60fps, 소리 포함, 글자 없음).
- 재생 중: 가운데 막대 파형. 재생된 부분만 색이 차오름 (사인파 = 하늘색, 원본 = 주황).
- 사인파 → 원본: 핵심 주파수 줄(하늘색)만 있다가, 줄 주변부터 지워졌던 소리(원본 스펙트로그램, 주황)가 채워짐.
- 원본 → 사인파: 원본 스펙트로그램에서 줄에서 먼 소리부터 지워지고 핵심 주파수 줄만 남음.
줄 = 이 사인파를 실제로 합성할 때 쓴 주파수 값(미션 3 생성 코드와 같은 처리, 무작위 붙잡기 포함).
실행: python pov/broll_m3.py <출력 mp4>"""
import json, random, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, scipy.signal
import scipy.io.wavfile as wavfile
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from missions.m3_sinewave import generate as g3
sws = g3.sws; SR = g3.SR
OUT = Path(sys.argv[1]); OUT.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1920, 1080, 60
BG = np.array([11, 13, 16], float); GRAY = np.array([58, 64, 72], float)
CYAN = np.array([90, 220, 255], float); ORNG = np.array([255, 165, 60], float)
cfg = json.loads((ROOT / "config.json").read_text())["m3"]

# ---------- 소리: 원본 + 사인파 (생성 코드의 sinewave 와 같은 처리, 주파수 값도 함께 보관) ----------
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
out = np.zeros_like(x); win = scipy.signal.windows.hann(fl); t = np.arange(0.0, fl); k = 0
for i in range(0, len(x), hop):
    if len(out[i:i + fl]) == fl and k < len(F):
        s = np.zeros_like(t)
        for b in range(F.shape[1]):
            if F[k, b] > 90.0:
                s += np.sin(F[k, b] * (t + i) / (fs / (2 * np.pi))) * np.exp(BW[k, b] / cfg["bw_amp"])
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
print("문장 길이", round(DUR, 2), "초, 주파수 줄", F.shape)

# ---------- 시간표 (초) ----------
LEAD, TR, TAIL = 0.6, 2.4, 0.9
seg = []; t0 = LEAD
for kind in ("sine", "orig", "sine"):
    seg.append((kind, t0, t0 + DUR)); t0 += DUR + TR
TOTAL = seg[-1][2] + TAIL
track = np.zeros(int(SR * TOTAL) + SR)
for kind, a, b in seg:
    w = sine_n if kind == "sine" else orig_n; i = int(a * SR); track[i:i + len(w)] += w
wav_path = OUT.with_suffix(".wav")
wavfile.write(wav_path, SR, (np.clip(track[:int(SR * TOTAL)], -1, 1) * 32767).astype(np.int16))

# ---------- 그림 재료 ----------
X0, X1, CYM = 260, 1660, 540                # 가운데 띠
SW = X1 - X0; SH = 440; Y0 = CYM - SH // 2   # 소리 그림(스펙트로그램) 영역
FMAX = 4000.0
# 원본 스펙트로그램 (넓은 대역, 포먼트가 띠로 보임)
f_, t_, Z = scipy.signal.spectrogram(orig, SR, nperseg=256, noverlap=224)
Z = 10 * np.log10(Z[f_ <= FMAX] + 1e-12); f_ = f_[f_ <= FMAX]
Z = np.clip((Z - (Z.max() - 60)) / 60, 0, 1) ** 1.1
spec = np.array(Image.fromarray((Z[::-1] * 255).astype(np.uint8)).resize((SW, SH), Image.BICUBIC), float) / 255
# 각 화소에서 가장 가까운 핵심 주파수 줄까지의 거리(Hz)
col_t = (np.arange(SW) + 0.5) / SW * DUR
fk = np.clip((col_t * fs / hop).astype(int), 0, len(F) - 1)
pix_f = (SH - 1 - np.arange(SH)) / (SH - 1) * FMAX
dist = np.full((SH, SW), 1e9)
for b in range(F.shape[1]):
    fb = F[fk, b]; ok = (fb > 90) & (fb < FMAX) & (env[fk] > 0.03)
    d = np.abs(pix_f[:, None] - fb[None, :]); d[:, ~ok] = 1e9
    dist = np.minimum(dist, d)
# 핵심 주파수 줄 (하늘색) 그림: 알파 지도
lines = Image.new("L", (SW, SH), 0); dl = ImageDraw.Draw(lines)
n = len(F)
for i in range(n - 1):
    if env[i] < 0.03: continue
    xa, xb = SW * i / n, SW * (i + 1) / n; a = int(255 * min(1, env[i] ** 0.5 * 1.4))
    for b in range(F.shape[1]):
        f0, f1 = F[i, b], F[i + 1, b]
        if f0 <= 90 or f0 > FMAX: continue
        ya = (1 - f0 / FMAX) * (SH - 1); yb = (1 - min(f1, FMAX) / FMAX) * (SH - 1) if f1 > 90 else ya
        dl.line([(xa, ya), (xb, ya), (xb, yb)], fill=a, width=4)
LINES = np.array(lines, float) / 255
# 막대 파형
NB = 120; BWD = SW / NB
def bars(w):
    seg_ = np.array_split(w, NB); r = np.array([np.sqrt(np.mean(s ** 2)) for s in seg_]); return r / r.max()
BARS = {"sine": bars(sine_n), "orig": bars(orig_n)}
COL = {"sine": CYAN, "orig": ORNG}
BASE = np.tile(BG, (H, W, 1))

def ease(v): v = min(1, max(0, v)); return v * v * (3 - 2 * v)
def draw_wave(img, kind, prog, alpha):
    if alpha <= 0: return
    hb = BARS[kind]; c = COL[kind]
    for j in range(NB):
        xa = int(X0 + j * BWD + BWD * 0.2); xb = int(X0 + (j + 1) * BWD - BWD * 0.2)
        hh = int(6 + 150 * hb[j])
        col = c if (j + 0.5) / NB <= prog else GRAY
        img[CYM - hh:CYM + hh, xa:xb] = img[CYM - hh:CYM + hh, xa:xb] * (1 - alpha) + col * alpha
def draw_spec(img, keep_hz, a_spec, a_lines):
    if a_spec > 0:
        m = np.clip((keep_hz - dist) / 80 + 0.5, 0, 1) * np.clip(spec * 1.25, 0, 1) * a_spec   # 줄에서 keep_hz 안쪽만 남김 (부드러운 경계)
        reg = img[Y0:Y0 + SH, X0:X1]; img[Y0:Y0 + SH, X0:X1] = reg * (1 - m[..., None]) + ORNG * m[..., None]
    if a_lines > 0:
        m = LINES * a_lines; reg = img[Y0:Y0 + SH, X0:X1]
        img[Y0:Y0 + SH, X0:X1] = reg * (1 - m[..., None]) + CYAN * m[..., None]

def frame(tt):
    img = BASE.copy()
    for idx, (kind, a, b) in enumerate(seg):
        if a <= tt <= b:                                   # 재생 중
            draw_wave(img, kind, (tt - a) / DUR, 1.0); return img
    if tt < seg[0][1]:                                     # 시작 전
        draw_wave(img, "sine", 0, ease(tt / 0.4)); return img
    if tt > seg[-1][2]:                                    # 끝
        draw_wave(img, "sine", 1, 1 - ease((tt - seg[-1][2]) / TAIL)); return img
    for idx in range(2):                                   # 바뀌는 구간
        prev, nxt = seg[idx], seg[idx + 1]
        if prev[2] < tt < nxt[1]:
            u = (tt - prev[2]) / TR
            p_out = ease(u / 0.18); p_in = ease((u - 0.82) / 0.18)   # 파형 → 소리 그림 → 파형
            mid = ease((u - 0.25) / 0.5)                              # 채우기/지우기 진행
            show = (1 - p_out) if u < 0.5 else p_in
            if prev[0] == "sine":    # 사인파 → 원본: 줄에서 바깥으로 채워짐
                keep = 20 + 900 * mid; a_lines = p_out * (1 - 0.6 * ease((u - 0.7) / 0.2)) * (1 - p_in)
            else:                    # 원본 → 사인파: 바깥부터 지워지고 줄만 남음
                keep = 920 - 900 * mid; a_lines = ease((u - 0.45) / 0.3) * (1 - p_in)
            a_spec = p_out * (1 - p_in) * min(1, keep / 300)
            draw_spec(img, keep, a_spec, a_lines)
            draw_wave(img, prev[0] if u < 0.5 else nxt[0], 1.0 if u < 0.5 else 0.0, show)
            return img
    return img

with tempfile.TemporaryDirectory():
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav_path), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(OUT)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    NF = int(TOTAL * FPS)
    for fi in range(NF):
        p.stdin.write(np.clip(frame(fi / FPS), 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
print("완료", OUT, round(TOTAL, 2), "초", [(k, round(a, 2), round(b, 2)) for k, a, b in seg])
