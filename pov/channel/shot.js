// 사용법: node shot.js out.png [영상길이]
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2732, height: 2048 } });
  const q = process.argv[3] ? "?d=" + encodeURIComponent(process.argv[3]) : "";
  await p.goto("file://" + __dirname + "/channel.html" + q); await p.waitForTimeout(800);
  await p.screenshot({ path: process.argv[2] }); await b.close();
})();
