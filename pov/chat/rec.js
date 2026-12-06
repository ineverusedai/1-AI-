const { chromium } = require("playwright"); const { spawn } = require("child_process");
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await p.goto("file://" + process.argv[2]); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
  const total = await p.evaluate(() => (window.render(100), window.TOTAL)); console.log("길이", total.toFixed(2));
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "60", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", process.argv[3]], { stdio: ["pipe", "inherit", "inherit"] });
  const N = Math.round(total * 60);
  for (let i = 0; i < N; i++) { await p.evaluate((t) => window.render(t), i / 60); ff.stdin.write(await p.screenshot({ type: "png" })); }
  ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await b.close(); console.log("완료", N, "프레임");
})();
