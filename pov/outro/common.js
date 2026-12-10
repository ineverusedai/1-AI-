// 대본 끝부분 자료화면 공통: 시간 함수·카메라·숫자. 각 페이지는 window.TOTAL 과 window.render(t) 를 정의.
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (v) => { v = clamp(v); return v * v * (3 - 2 * v); };
const eout = (v) => { v = clamp(v); return 1 - Math.pow(1 - v, 3); };
const einout = (v) => { v = clamp(v); return v < 0.5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2; };
const seg = (t, a, d) => clamp((t - a) / d);
const lerp = (a, b, u) => a + (b - a) * u;
const fmt = (n) => Math.round(n).toLocaleString("en-US");
const $ = (s) => document.querySelector(s);
// 카메라: keys = [[t, zoom, cx, cy], ...]  (cx, cy = 화면 중앙에 올 무대 좌표)
function camera(el, t, keys) {
  let i = 0; while (i < keys.length - 2 && t >= keys[i + 1][0]) i++;
  const [ta, za, xa, ya] = keys[i], [tb, zb, xb, yb] = keys[i + 1];
  const u = einout((t - ta) / Math.max(1e-6, tb - ta));
  const z = lerp(za, zb, u), x = lerp(xa, xb, u), y = lerp(ya, yb, u);
  el.style.transform = `translate(${960 - x * z}px, ${540 - y * z}px) scale(${z})`;
}
// 등장: 아래에서 살짝 올라오며 나타남
function rise(el, t, a, d = 0.45, dy = 18) {
  const u = eout(seg(t, a, d)); el.style.opacity = u; el.style.transform = `translateY(${(1 - u) * dy}px)`;
}
// 손으로 그린 듯한 동그라미 (마커펜). el 위에 SVG 를 깔고, k(0~1)만큼 그려짐
function ring(el, w, h, col = "#e5484d", sw = 6) {
  const N = 64, pts = [];
  for (let i = 0; i <= N * 1.12; i++) {
    const a = -2.2 + (i / N) * Math.PI * 2, r = 1 + 0.035 * Math.sin(i * 0.9) + 0.05 * (i / N);
    pts.push([w / 2 + Math.cos(a) * (w / 2 - sw) * r * 0.97, h / 2 + Math.sin(a) * (h / 2 - sw) * r * 0.94]);
  }
  const d = "M" + pts.map((p) => p.map((v) => v.toFixed(1)).join(" ")).join(" L");
  el.innerHTML = `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="overflow:visible;position:absolute;left:0;top:0">
    <path d="${d}" pathLength="1" fill="none" stroke="${col}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1" stroke-dashoffset="1" opacity=".9"/></svg>`;
  const p = el.querySelector("path"); return (k) => { p.style.strokeDashoffset = 1 - k; };
}
// .fill 요소: k만큼 색 배경이 차오르고, 글자색은 원래 색 → 흰색
function fillTo(el, k, col) {
  el.style.setProperty("--k", k);
  el.style.color = k > 0 ? `color-mix(in srgb, #ffffff ${Math.round(k * 100)}%, ${col})` : col;
}
// 꼬리표: 살짝 커지며 나타남
function pop(el, t, a, d = 0.35) { const u = eout(seg(t, a, d)); el.style.opacity = u; el.style.transform = `scale(${0.8 + 0.2 * u})`; }
