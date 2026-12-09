// 실제 웹 페이지 캡처 (2배 해상도) + 찾을 문구들의 위치(CSS px) 저장. node cap.js URL 출력이름 '["문구1","문구2"]' [가로폭]
const { chromium } = require("playwright"); const fs = require("fs");
(async () => {
  const [url, out, ph, vw] = process.argv.slice(2);
  const px = process.env.HTTPS_PROXY || process.env.https_proxy;
  const b = await chromium.launch({ proxy: px ? { server: px } : undefined });
  const p = await (await b.newContext({ viewport: { width: +(vw || 1280), height: 900 }, deviceScaleFactor: 2, colorScheme: "light" })).newPage();
  await p.goto(url, { waitUntil: "networkidle", timeout: 60000 }); await p.waitForTimeout(1500);
  await p.addStyleTag({ content: "a[href*='#main'],[class*='skip'],[id*='cookie'],[class*='cookie'],[class*='banner']{display:none!important}" });
  const rects = await p.evaluate((phrases) => {
    const out = {};
    for (const s of phrases) {
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
      while ((n = w.nextNode())) {
        const i = n.textContent.indexOf(s);
        if (i >= 0) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + s.length);
          out[s] = [...r.getClientRects()].map((q) => [q.left + scrollX, q.top + scrollY, q.width, q.height]); break; }
      }
    }
    return out;
  }, JSON.parse(ph || "[]"));
  const H = await p.evaluate(() => document.documentElement.scrollHeight);
  await p.screenshot({ path: `cap/${out}.png`, fullPage: true });
  fs.writeFileSync(`cap/${out}.json`, JSON.stringify({ url, width: +(vw || 1280), height: H, rects }, null, 1));
  console.log(out, H, Object.keys(rects).length, "/", JSON.parse(ph || "[]").length); await b.close();
})();
