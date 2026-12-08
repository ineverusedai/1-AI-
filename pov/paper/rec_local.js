// 로컬 HTML의 window.render(t)를 한 프레임씩 찍어 mp4로 (1920×1080 60fps). 미리보기: node rec_local.js page.html out.mp4 0.5,2.0
const { chromium } = require("playwright"); const { spawn } = require("child_process"); const path = require("path");
(async () => {
  const [page_, out, pv] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto("file://" + path.resolve(page_)); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  if (pv) { for (const t of pv.split(",")) { await p.evaluate((t) => window.render(+t), t); await p.screenshot({ path: `${out}_${t}.png` }); } await b.close(); return; }
  const N = Math.round((await p.evaluate(() => window.TOTAL)) * 60);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "60", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < N; i++) { await p.evaluate((t) => window.render(t), i / 60); ff.stdin.write(await p.screenshot({ type: "png" })); }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await b.close(); console.log("완료", N);
})();
