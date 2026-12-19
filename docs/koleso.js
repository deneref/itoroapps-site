/* A notched mouse wheel on a Mac: Chrome and Safari jump by whole steps there, so the page glides to the place instead.
   Nothing else is touched: a trackpad and a Magic Mouse scroll by themselves, Windows, Linux and Firefox have their own smoothing. */
(() => {
if (!/^Mac/.test(navigator.platform) || navigator.maxTouchPoints > 1 || /Firefox/.test(navigator.userAgent)) return;
const tiho = matchMedia("(prefers-reduced-motion: reduce)"), H = document.documentElement, W = 16; // W: how firm the glide is, 1/s
// macOS counts the notches of a wheel in steps of 4.000244140625 px (0.1 of a line, 40 px); a trackpad sends whole pixels
const mysh = e => { const k = Math.abs(e.deltaY) / 4.000244140625; return e.deltaMode === 0 && k > .5 && e.deltaY % 1 !== 0 && Math.abs(k - Math.round(k)) < 1e-4; };
// a list inside the page that can still scroll that way takes the wheel itself
const vnutri = (n, d) => { for (; n && n !== document.body && n !== H; n = n.parentElement) if (n.scrollHeight > n.clientHeight && /auto|scroll/.test(getComputedStyle(n).overflowY)
  && (getComputedStyle(n).overscrollBehaviorY !== "auto" || (d < 0 ? n.scrollTop > 0 : n.scrollTop + n.clientHeight < n.scrollHeight - 1))) return true; return false; };
let id = 0, x, v, cel, t0, stoit;
const stop = () => { cancelAnimationFrame(id); id = 0; };
const shag = t => {
  if (Math.abs(scrollY - stoit) > 2) return stop(); // somebody else moved the page: the keyboard, a link, the scroll bar
  const dt = Math.min(.05, Math.max(0, t - t0) / 1000), a = x - cel, b = (v + W * a) * dt, e = Math.exp(-W * dt);
  t0 = t; v = (v - W * b) * e; x = cel + (a + b) * e;
  const konec = Math.abs(x - cel) < .4 && Math.abs(v) < 8;
  scrollTo({top: konec ? cel : x, behavior: "instant"}); stoit = scrollY;
  id = konec ? 0 : requestAnimationFrame(shag);
};
addEventListener("wheel", e => {
  if (e.defaultPrevented || e.ctrlKey || e.shiftKey || e.metaKey || e.altKey || tiho.matches || !mysh(e)) return stop();
  if (vnutri(e.target, e.deltaY)) return;
  e.preventDefault();
  if (!id) { x = cel = stoit = scrollY; v = 0; t0 = performance.now(); id = requestAnimationFrame(shag); }
  cel = Math.max(0, Math.min(H.scrollHeight - innerHeight, cel + e.deltaY));
}, {passive: false});
for (const n of ["keydown", "pointerdown", "pagehide"]) addEventListener(n, stop);
})();
