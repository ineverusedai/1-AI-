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
