// arXiv ARC-AGI-3 논문 초록: 전체 → 문장 줌인 → 형광펜 (4초, 1920×1080 60fps)
const { chromium } = require("playwright"); const { spawn } = require("child_process");
const OUT = process.argv[2]; const PREVIEW = process.argv[3];
(async () => {
  const proxy = process.env.HTTPS_PROXY || process.env.https_proxy;
  const b = await chromium.launch(proxy ? { proxy: { server: proxy } } : {});
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await p.goto("https://arxiv.org/abs/2603.24621", { waitUntil: "load", timeout: 90000 });
  await p.evaluate(() => document.fonts.ready);
  const info = await p.evaluate(() => {
    window.scrollTo(0, 0);
    const PH = "frontier AI systems which, as of March 2026, score below 1%";
    const bq = document.querySelector("blockquote.abstract");
    const w = document.createTreeWalker(bq, NodeFilter.SHOW_TEXT); let n, r = null;
    while ((n = w.nextNode())) { const i = n.textContent.indexOf(PH); if (i >= 0) { r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + PH.length); break; } }
    if (!r) return null;
    const rects = [...r.getClientRects()].filter((q) => q.width > 2).map((q) => ({ x: q.x, y: q.y, w: q.width, h: q.height }));
    const R = document.documentElement; R.style.transformOrigin = "0 0"; document.body.style.position = "relative";
    const layer = document.createElement("div"); layer.style.cssText = "position:absolute;left:0;top:0;pointer-events:none;mix-blend-mode:multiply";
    document.body.appendChild(layer);
    const br = document.body.getBoundingClientRect();
    const hls = rects.map((q) => { const d = document.createElement("div");
      d.style.cssText = `position:absolute;left:${q.x - br.x - 3}px;top:${q.y - br.y + q.h * 0.08}px;width:0px;height:${q.h * 0.86}px;background:#ffe94a;border-radius:2px`;
      layer.appendChild(d); return { d, w: q.w + 6 }; });
    const total = hls.reduce((s, h) => s + h.w, 0);
    const xs = rects.map((q) => q.x), ys = rects.map((q) => q.y);
    const cx = (Math.min(...xs) + Math.max(...rects.map((q) => q.x + q.w))) / 2, cy = (Math.min(...ys) + Math.max(...rects.map((q) => q.y + q.h))) / 2;
    const span = Math.max(...rects.map((q) => q.x + q.w)) - Math.min(...xs);
    const S = Math.min(3.6, 1400 / span);
    const tb = document.querySelector("h1.title").getBoundingClientRect(), qb = bq.getBoundingClientRect();
    const S0 = 1, c0x = 960, c0y = 540;
    const st = document.createElement("style"); st.textContent = "a[href*='#content'],a[href*='#main'],.is-sr-only,.skip{display:none!important}"; document.head.appendChild(st);
    const ease = (v) => { v = Math.min(1, Math.max(0, v)); return v * v * (3 - 2 * v); };
    window.TOTAL = 4.0;
    window.render = (t) => {
      const k = ease((t - 0.45) / 1.25); const s = S0 * Math.pow(S / S0, k);
      const fx = c0x + (cx - c0x) * k, fy = c0y + (cy - c0y) * k;
      R.style.transform = `translate(${960 - fx * s}px, ${540 - fy * s}px) scale(${s})`;
      let left = total * ease((t - 1.9) / 0.9);
      for (const h of hls) { const a = Math.max(0, Math.min(h.w, left)); h.d.style.width = a + "px"; left -= h.w; }
    };
    window.render(0);
    return { rects, S, cx, cy };
  });
  console.log(JSON.stringify(info));
  if (!info) process.exit(1);
  if (PREVIEW) { for (const t of PREVIEW.split(",")) { await p.evaluate((t) => window.render(+t), t); await p.waitForTimeout(150); await p.screenshot({ path: `${OUT}_${t}.png` }); } await b.close(); return; }
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "60", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < 240; i++) { await p.evaluate((t) => window.render(t), i / 60); ff.stdin.write(await p.screenshot({ type: "png" })); }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await b.close(); console.log("완료");
})();
