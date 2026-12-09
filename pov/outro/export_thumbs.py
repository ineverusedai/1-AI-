"""ARC-AGI-3 세 게임 썸네일: AI 공식 기록을 공식 엔진으로 다시 실행해 정해진 단계 시작 화면을 PNG로 (64칸 → 512px)"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "web_static/m5/py"))
import arcweb
COLORS = ["#FFFFFF", "#CCCCCC", "#999999", "#666666", "#333333", "#000000", "#E53AA3", "#FF7BCC",
          "#F93C31", "#1E93FF", "#88D8F1", "#FFDC00", "#FF851B", "#921231", "#4FCC30", "#A356D6"]
PAL = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in COLORS], np.uint8)
log = [json.loads(l) for l in (ROOT / "ai_solutions/m5_A_official/log.jsonl").read_text().splitlines() if l.strip()]
for gi, (name, cls, want) in enumerate([("ls20", "Ls20", 2), ("ft09", "Ft09", 3), ("vc33", "Vc33", 2)]):
    arcweb.load(name, cls, (ROOT / f"web_static/m5/games/{name}.py").read_text())
    m, fr = arcweb.step(name, 0); m = json.loads(m); cur = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64)[-1]
    lv = 0
    for e in log:
        if lv == want: break
        if e["kind"] != "act" or e["game"] != gi: continue
        m, fr = arcweb.step(name, e["action"], e.get("x", -1), e.get("y", -1)); m = json.loads(m)
        if m["n"]: cur = np.frombuffer(fr, np.uint8).reshape(m["n"], 64, 64)[-1]
        lv = m["levels"]
    Image.fromarray(PAL[cur]).resize((512, 512), Image.NEAREST).save(Path(__file__).parent / f"assets/{name}.png")
    print(name, "단계", lv + 1)
