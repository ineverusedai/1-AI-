// 사용법: node shot.js out.png   (2732×1537 로 그린 뒤 1920×1080 으로 저장)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 2732, height: 1537 } });
  await p.goto("file://" + __dirname + "/channel.html"); await p.waitForTimeout(800);
  const big = await p.screenshot();
  // 브라우저에서 고품질로 줄이기
  const q = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await q.setContent(`<body style="margin:0"><img id=i src="data:image/png;base64,${big.toString("base64")}" style="width:1920px;height:1080px;display:block"></body>`);
  await q.waitForTimeout(300);
  await q.screenshot({ path: process.argv[2] }); await b.close();
})();
