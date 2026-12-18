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
/* host: the frame, it stands still. o: r the radius, y0 the height of the centre, px(x) a place in the frame of 370 → points, night */
window.Svet = (host, o) => {
  const L = {}, ready = {}, r = o.r, head = document.createElement("div");
  head.style.cssText = "position:absolute;left:0;top:0;will-change:transform"; host.append(head);
  let cur, want, x = 0, tm, alive = true;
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
    const k = q.k ?? 1, nx = o.px(HEAD[t]), same = cur === t, d = (same || q.srazu ? 0 : Math.min(720, 460 + .45 * Math.abs(nx - x))) * k, z = q.srazu ? 0 : 1;
    head.getBoundingClientRect(); // so the new circles come out of the main one instead of appearing in place
    head.style.transition = `transform ${d}ms ${MOVE}`; head.style.transform = `translate3d(${nx}px,0,0)`;
    for (const id in L) for (const l of L[id]) {
      const on = id === t, s = l.c.style; let tr;
      if (l.air) tr = on ? `opacity ${d * .45}ms linear ${d * .3}ms` : `opacity ${d * .35}ms linear`; // the glow: the old one goes first, or the colours blend into grey
      else if (on) tr = l.core ? `opacity ${d * .3}ms linear ${d * .15}ms, transform ${420 * k * z}ms ${OUT} ${d * .35}ms` : `opacity ${260 * k * z}ms linear ${d * .5}ms, transform ${420 * k * z}ms ${OUT} ${d * .5}ms`;
      else tr = l.core ? `opacity ${d * .3}ms linear ${d * .3}ms, transform ${240 * k * z}ms ${OUT}` : `opacity ${200 * k * z}ms linear, transform ${240 * k * z}ms ${OUT}`;
      s.transition = tr; s.opacity = on ? l.o : 0;
      if (l.dx) s.transform = `translate3d(${on ? l.dx : 0}px,0,0)${l.z ? " scaleX(-1)" : ""}`;
      if (l.len) s.transform = `scaleX(${on ? 1 : .6})`;
    }
    cur = t; x = nx;
  };
  const api = {build, get t() { return want; }, get shown() { return cur; }, destroy() { alive = false; clearTimeout(tm); head.remove(); },
    // the other tenses, when the first light stands
    warm: () => build(want).then(() => { if (alive) Object.keys(FORM).forEach(build); }),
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
window.SvetStart = () => {
  const S = SvetRef(), t = H.dataset.t, nav = (performance.getEntriesByType("navigation")[0] || {}).type; let vk, was;
  try { vk = JSON.parse(sessionStorage.getItem("vk")); } catch (_) {}
  // coming from another verb's page (not from the list, which has a light of its own): the light starts where it stood there and travels to this tense
  if (vk && FORM[vk.t] && vk.t !== t && vk.v !== decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "") && vk.go && Date.now() - vk.go < 20000 && !/back_forward|reload/.test(nav) && /\/verbisto\/conjugation\/[^/?#]+\//.test(document.referrer) && !tiho()) was = vk.t;
  S.set(was || t, {srazu: 1});
  if (was) S.build(t).then(() => setTimeout(() => { if (S.t === was) S.set(t); }, 160));
  return S;
};

/* list ↔ verb: the light crosses to the next page (::view-transition-*(svet) in verbs.css). It gets the name only for that one change of pages and only if
   it is on screen on both, with the same picture and not under the sheet of the search; otherwise it goes and comes with the words, as everywhere else.
   The old page leaves its tense in sessionStorage: Safari has the transition, but does not tell the new page where one came from */
const LST = /^\/verbisto\/(conjugation|quiz)\/$/, GL = /^\/verbisto\/conjugation\/[^/]+\/$/;
const imya = (e, ok) => {
  const s = document.getElementById("svet1"), S = window.vkS; if (!s) return;
  s.style.viewTransitionName = "";
  const t = e.viewTransition && S && S.shown === S.t && s.getBoundingClientRect().bottom > 0 && !document.querySelector(".list.est") && ok(S.t) ? S.t : "";
  if (t) s.style.viewTransitionName = "svet";
  return t;
};
addEventListener("pageswap", e => {
  const a = e.activation && e.activation.entry, to = a && a.url && new URL(a.url).pathname, lst = LST.test(location.pathname);
  const t = imya(e, () => !to || LST.test(to) || lst && GL.test(to));
  try { sessionStorage.setItem("svet", t ? JSON.stringify({t, lst}) : ""); } catch (_) {}
});
addEventListener("pagereveal", e => {
  let o; try { o = JSON.parse(sessionStorage.getItem("svet") || "null"); sessionStorage.removeItem("svet"); } catch (_) {}
  // the name goes when the light has arrived: the changes inside the page (to a rule and back) must not carry it
  if (imya(e, t => o && o.t === t && (o.lst || LST.test(location.pathname)))) { const s = document.getElementById("svet1"), net = () => { s.style.viewTransitionName = ""; }; e.viewTransition.finished.then(net, net); }
});
// a pressed row of a list stays dark until the new page is there; a return clears it before the first frame (pageshow: a browser without pagereveal)
for (const n of ["pagereveal", "pageshow"]) addEventListener(n, () => document.querySelectorAll(".vl .zhmu,.try .zhmu").forEach(a => a.classList.remove("zhmu")));
})();
