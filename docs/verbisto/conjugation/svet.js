/* The light of the tenses: the circles of the Verbisto app. They are pictures (svet/*.avif, .webp for an old Safari, drawn once by risuy.mjs), the same files
   in the reference, the practice, the sections and the dark band. Here they are put in their places and moved: only transform and opacity change.
   Loaded in the head, without defer, so that the first light stands with the words. */
(() => {
const BASE = new URL("svet/", document.currentScript.src).href, H = document.documentElement;
const E = 1.4; // half of a circle's picture, in radii
// where the main circle stands in the app's frame of 370: left is earlier, 185 is now, right is later
const HEAD = {pres: 185, pret: 64, impf: 106, perf: 64, past: 18, fut: 352};
// the circles: picture, distance from the main one in radii, strength, mirrored. The first is the main one
const FORM = {pres: [["", 0, 1], ["1", -.75, .46], ["1", .75, .46, 1], ["2", -1.5, .26], ["2", 1.5, .26, 1]], pret: [["", 0, 1]],
  impf: [["", 0, .79], ["1", -25 / 48, .64], ["2", -50 / 48, .49], ["3", -75 / 48, .34]], perf: [["", 0, 1]], past: [["", 0, 1], ["1", 88 / 48, .32]], fut: [["", 0, 1]]};
const TRAIL = 121 / 48; // the present perfect: a circle with a trail
const MOVE = "cubic-bezier(.45,0,.25,1)", OUT = "cubic-bezier(.2,0,.2,1)";
const tiho = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
let stoim; const pokoy = new Promise(ok => { stoim = ok; if (!("onpagereveal" in window)) ok(); });
/* host: the frame, it stands still. o: r the radius, y0 the height of the centre, px(x) a place in the frame of 370 → points, night */
window.Svet = (host, o) => {
  const L = {}, ready = {}, r = o.r, head = document.createElement("div");
  head.style.cssText = `position:absolute;left:0;top:0;will-change:transform;transform-origin:0 ${o.y0}px`; host.append(head);
  let cur, want, x = 0, y = 0, k0 = 1, tm, alive = true;
  const add = (t, name, l, w, h, q) => {
    const c = new Image(); c.alt = ""; c.decoding = "sync"; c.src = BASE + name + ".avif";
    c.style.cssText = `position:absolute;max-width:none;width:${w}px;height:${h}px;left:${l}px;top:${o.y0 - h / 2}px;opacity:0`;
    if (q.len) c.style.cssText += `;transform-origin:${(E - 1) * r}px 50%;transform:scaleX(.6)`;
    if (q.z) c.style.transform = "scaleX(-1)";
    head.append(c); L[t].push({c, ...q}); if (c.complete && c.naturalWidth) return 0;
    return new Promise(ok => { c.onload = () => c.decode().then(ok, ok); c.onerror = () => { c.onerror = ok; c.src = BASE + name + ".webp"; }; });
  };
  const build = t => ready[t] ??= (() => {
    const n = o.night ? "-n" : "", e = E * r, len = t === "perf" ? TRAIL * r : 0, F = FORM[t]; L[t] = [];
    const jobs = [add(t, t + "-a" + n, -5.5 * r, 10 * r, 3.6 * r, {o: 1, dx: 0, air: 1})];
    for (let i = F.length; i--;) { const [p, dx, op, z] = F[i]; jobs.push(add(t, t + p + n, -e, 2 * e + len, 2 * e, {o: op, dx: dx * r, z, len, core: !i})); }
    return Promise.all(jobs);
  })();
  const go = (t, q) => {
    const k = q.k ?? 1, nx = q.ot ? q.ot.x : o.px(HEAD[t]), ny = q.ot ? q.ot.y : 0, nk = q.ot ? q.ot.k : 1, same = cur === t && !y && k0 === 1, d = (same || q.srazu ? 0 : Math.min(720, 460 + .45 * Math.hypot(nx - x, y))) * k, z = q.srazu ? 0 : 1;
    head.getBoundingClientRect(); // so the new circles come out of the main one instead of appearing in place
    head.style.transition = `transform ${d}ms ${MOVE}`; head.style.transform = `translate3d(${nx}px,${ny}px,0) scale(${nk})`;
    for (const id in L) for (const l of L[id]) {
      const on = id === t, s = l.c.style; let tr;
      if (l.air) tr = on ? `opacity ${d * .45}ms linear ${d * .3}ms` : `opacity ${d * .35}ms linear`; // the glow: the old one goes first, or the colours blend into grey
      else if (on) tr = l.core ? `opacity ${d * .3}ms linear ${d * .15}ms, transform ${420 * k * z}ms ${OUT} ${d * .35}ms` : `opacity ${260 * k * z}ms linear ${d * .5}ms, transform ${420 * k * z}ms ${OUT} ${d * .5}ms`;
      else tr = l.core ? `opacity ${d * .3}ms linear ${d * .3}ms, transform ${240 * k * z}ms ${OUT}` : `opacity ${200 * k * z}ms linear, transform ${240 * k * z}ms ${OUT}`;
      s.transition = tr; s.opacity = on ? l.o : 0;
      if (l.dx) s.transform = `translate3d(${on ? l.dx : 0}px,0,0)${l.z ? " scaleX(-1)" : ""}`;
      if (l.len) s.transform = `scaleX(${on ? 1 : .6})`;
    }
    cur = t; x = nx; y = ny; k0 = nk; return d;
  };
  const api = {build, get t() { return want; }, get shown() { return cur; }, destroy() { alive = false; clearTimeout(tm); head.remove(); },
    // where the light is now, on the screen; and: stand where the light of the page before stood, with its tense and its size
    mesto() { const a = host.getBoundingClientRect(), b = head.getBoundingClientRect(); return {t: want, x: b.left, y: a.top + o.y0 + y, r: r * k0, niz: a.bottom}; },
    ot(m) { const a = host.getBoundingClientRect(); api.set(m.t, {srazu: 1, ot: {x: m.x - a.left - head.offsetLeft, y: m.y - a.top - o.y0, k: m.r / r}}); },
    shire(on) { const a = host.getBoundingClientRect(); if (on) { host.style.setProperty("--sl", a.left + "px"); host.style.setProperty("--sw", a.width + "px"); } head.style.left = (on ? a.left : 0) + "px"; H.classList.toggle("shire", on); },
    dlina: t => Math.min(720, 460 + .45 * Math.hypot(o.px(HEAD[t]) - x, y)),
    // the other tenses, when the first light stands and the pages have changed: 25 pictures unpacked in the middle of the change stopped it for 130 ms
    warm: () => Promise.all([build(want), pokoy]).then(() => { if (alive) Object.keys(FORM).forEach(build); }),
    /* q: srazu (no move), k (slower), tiho (reduced motion: the frame fades, the light changes place, the frame comes back) */
    set(t, q = {}) {
      want = t;
      if (q.tiho && cur) { clearTimeout(tm); host.style.transition = "opacity 120ms linear"; host.style.opacity = 0;
        tm = setTimeout(() => { api.set(t, {srazu: 1}); host.style.transition = "opacity 180ms linear"; host.style.opacity = 1; }, 130); return; }
      // pictures that are still on their way: the words change at once, the light moves when it is here. The very first light comes up softly
      const t0 = performance.now(), first = !cur;
      build(t).then(() => { if (!alive || want !== t) return; go(t, first ? {srazu: 1} : q);
        if (first && performance.now() - t0 > 40) head.animate([{opacity: 0}, {opacity: 1}], {duration: 240, easing: "linear"}); });
    }};
  return api;
};

/* the light over the reference. The page calls SvetStart() right after the frame, before the first paint; verbs.js takes it over */
window.SvetRef = () => {
  const W = H.clientWidth, M = matchMedia("(max-width:1099px)").matches, LOW = H.classList.contains("nizko"), SH = Math.min(1, W / 1440), CW = M ? Math.min(W, 672) : Math.min(1200, W - 80);
  const K = M ? Math.min(CW / 370, LOW ? 1.06 : 9) : 800 / 370 * SH, r = M ? (LOW ? 26 : Math.min(48 * K, 62)) : 48 * K * .77, h = LOW ? 74 : Math.round(r * 2.41), host = document.getElementById("svet1");
  host.style.height = M ? h + "px" : "";
  const S = Svet(host, {r, y0: M ? (LOW ? 35 : h * .49) : 176, px: M ? x => W / 2 + (x - 185) * K : x => (x - 185) * .84 * K + 705 * SH, night: matchMedia("(prefers-color-scheme: dark)").matches});
  S.W = W; return window.vkS = S;
};
/* One light for two pages. The old page leaves the place, the size and the tense of its light (pageswap); the new page puts its own light exactly there,
   and from the first frame of the change the light goes to its tense, by the same S.set as a press on a tense. The words change around it: the new page
   opens from the light outwards (smena in verbs.css). Safari does not tell the new page where one came from, hence sessionStorage */
const otkuda = () => { try { const m = JSON.parse(sessionStorage.getItem("svet") || "null"); return m && FORM[m.t] && m.at > performance.timeOrigin && Date.now() - m.at < 4000 && !tiho() ? m : null; } catch (_) { return null; } };
window.SvetStart = () => {
  const S = SvetRef(), t = H.dataset.t, m = "onpagereveal" in window ? otkuda() : null;
  if (m) { S.ot(m); S.build(t); } else S.set(t, {srazu: 1});
  return S;
};
const ramka = () => document.getElementById("svet1") || document.getElementById("svet2");
// the bar and the strip of the app are the same on both pages: they stand, the opening goes under them
const imena = on => [[".bar", "shapka"], [".appbn", "polosa"]].forEach(([q, n]) => { const x = document.querySelector(q); if (x) x.style.viewTransitionName = on && x.getBoundingClientRect().bottom > 0 ? n : ""; });
addEventListener("pageswap", e => {
  const s = ramka(), S = window.vkS; let m = null;
  if (s) s.style.viewTransitionName = "";
  imena(e.viewTransition);
  if (s && !s.hidden && S && S.shown && e.viewTransition) {
    m = S.mesto(); m.at = Date.now(); if (m.niz <= 0 || m.y < -m.r) m = null;
    else if (document.querySelector(".list.est")) m.list = 1; // the light lies under the sheet of the search: the picture of the sheet stays whole
    else s.style.viewTransitionName = "svet";
  }
  try { sessionStorage.setItem("svet", m ? JSON.stringify(m) : ""); } catch (_) {}
});
const zan = document.createElement("i"); zan.className = "zanaves"; zan.setAttribute("aria-hidden", "true"); // the ring between the words of the two pages (verbs.css)
const pod = zan.cloneNode(); pod.className = "podpanel"; pod.onanimationend = () => pod.remove(); // verbs.css
addEventListener("pagereveal", e => {
  // "back": Safari puts the place in the page back only after this moment, and here one must already know whether the light is on the screen
  if (history.state && history.state.y && !scrollY) scrollTo(0, history.state.y);
  const m = e.viewTransition && otkuda(), s = ramka(), S = window.vkS, C = H.classList, t = document.getElementById("svet1") ? H.dataset.t : window.vkT;
  try { sessionStorage.removeItem("svet"); } catch (_) {}
  C.remove("zhdet", "puti", "izlista");
  // no change of pages (the browser skipped it): a page from the memory still has the names that pageswap gave it
  if (!e.viewTransition) { imena(0); if (s) s.style.viewTransitionName = ""; if (S && t) S.set(t, {srazu: 1}); stoim(); return; }
  const vt = e.viewTransition, est = m && s && S && s.getBoundingClientRect().bottom > 0, c = {...(m || (S ? S.mesto() : {x: innerWidth / 2, y: 0}))};
  // the new page opens from a light that is seen: the one of the page before, else its own. A list scrolled down has its light far above the screen:
  // a circle from there would reach the screen late and cross it in a jump
  c.y = Math.max(0, Math.min(innerHeight, c.y));
  H.style.setProperty("--sx", c.x + "px"); H.style.setProperty("--sy", c.y + "px");
  H.style.setProperty("--sr", Math.hypot(Math.max(c.x, innerWidth - c.x), Math.max(c.y, innerHeight - c.y)) + "px");
  C.add("perehod", "bylo"); document.body.prepend(zan);
  // laid under the pictures in advance: put there at the end, it came one frame late. The page may not be read to its end yet: the height is cut to it at the end
  if (innerWidth < 1100) { const y = scrollY + innerHeight; pod.style.top = y + "px"; pod.style.height = "160px"; document.body.append(pod); }
  imena(1); const konec = () => { pod.style.height = "0"; pod.style.height = Math.max(0, Math.min(160, H.scrollHeight - parseFloat(pod.style.top))) + "px"; if (C.contains("shire")) S.shire(false); C.remove("perehod", "idet", "izlista", "puti"); zan.remove(); imena(0); if (s) s.style.viewTransitionName = ""; };
  vt.finished.then(konec, konec).then(stoim); vt.ready.then(() => C.add("idet"), () => {});
  if (!est) { if (S && t) S.set(t, {srazu: 1}); return; }
  if (s.id === "svet1" && m.x - m.r < s.getBoundingClientRect().left && innerWidth > 1099) S.shire(true);
  S.ot(m); s.style.viewTransitionName = "svet"; C.add("puti", "nachalo"); C.toggle("zhdet", m.t !== t); C.toggle("izlista", !!m.list);
  H.style.setProperty("--sd", S.dlina(t) + "ms"); // the pictures of the two pages are kept until the light has arrived
  const poshel = () => { C.remove("zhdet", "nachalo"); S.set(t); };
  vt.ready.then(poshel, poshel);
});
// a pressed row of a list stays dark until the new page is there; a return clears it before the first frame (pageshow: a browser without pagereveal)
for (const n of ["pagereveal", "pageshow"]) addEventListener(n, () => document.querySelectorAll(".vl .zhmu,.try .zhmu").forEach(a => a.classList.remove("zhmu")));
})();
