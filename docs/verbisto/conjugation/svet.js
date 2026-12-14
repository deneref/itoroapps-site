/* The light of the tenses (the same circles as in the Verbisto app). One file, two roles: on the page it moves the layers,
   in a Web Worker (this same file, started from the page) it draws them once into transparent bitmaps. After that only
   transform and opacity change. No OffscreenCanvas: the page draws the layers itself, one at a time. */
(() => {
const IN_WORKER = typeof document === "undefined";
const hex = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16));
const PAL = {pres: ["#FFD9F3", "#EE93EC", "#B845C4", "#FFCFE0"], pret: ["#FFE9B0", "#FFB84C", "#EE7F35", "#FFD2AE"], impf: ["#DCCFFF", "#A183FF", "#6A43EE", "#E3C9FF"],
  perf: ["#CFF7DC", "#4FD0A0", "#0B9A72", "#C4F0E4"], past: ["#FFD6DE", "#FF86A8", "#D22C6E", "#FFCBD3"], fut: ["#D2ECFF", "#6DB2FF", "#2B6BF0", "#BFE3FF"]};
const ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const LX = -Math.abs(Math.cos(-2.25)), LY = Math.sin(-2.25), R = 48, G = 1.25, EXT = 1.95;
const pal = (id, n) => { const p = PAL[id].map(hex); if (n) p[0] = mix(p[0], p[1], .55); return p; };
const canvas = (w, h) => IN_WORKER ? new OffscreenCanvas(w, h) : Object.assign(document.createElement("canvas"), {width: w, height: h});
// the grain always starts from the same number, otherwise it flickers when a circle moves
const draw = (w, h, S, f) => {
  const W = Math.round(w * S), H = Math.round(h * S), c = canvas(W, H), g = c.getContext("2d"), im = g.createImageData(W, H), p = im.data;
  let seed = 7;
  const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let z = Math.imul(seed ^ seed >>> 15, 1 | seed); z = z + Math.imul(z ^ z >>> 7, 61 | z) ^ z; return ((z ^ z >>> 14) >>> 0) / 4294967296; };
  for (let j = 0, q = 0; j < H; j++) for (let i = 0; i < W; i++, q += 4) {
    const a = f(i / S, j / S, (rnd() + rnd() - 1) * G);
    if (a && a[1] > .002) { const z = rnd() - .5; p[q] = a[0][0] + z; p[q + 1] = a[0][1] + z; p[q + 2] = a[0][2] + z; p[q + 3] = 255 * Math.min(1, a[1]) + z; }
  }
  g.putImageData(im, 0, 0); return c;
};
const ramp = (p, q) => q < -.1 ? mix(p[2], p[1], ss(-1.05, -.1, q)) : mix(p[1], p[0], ss(-.1, .75, q));
// a circle: the centre of the canvas is the centre of the circle, r in points
const krug = (id, night, r, S, b = 0, zerk) => {
  const p = pal(id, night), e0 = EXT * r;
  return draw(2 * e0, 2 * e0, S, (x, y, n) => {
    const dx = (x - e0) / r, t = (y - e0) / r, d = Math.hypot(dx, t); if (d > EXT) return;
    const v = -(dx * (zerk ? -LX : LX) + t * LY), e = .022 + b + .34 * ss(-.1, 1.1, v), m = (1 - ss(1 - e, 1 + e * (b ? .9 : .5), d + n * .012)) * (1 - ss(.22, 1.12, v + n * .12) * .95);
    return [ramp(p, v + n * .16), m];
  });
};
const sled = (id, night, r, S, b, len) => {
  const p = pal(id, night), e0 = EXT * r, r2 = len / r;
  return draw(2 * e0 + len, 2 * e0, S, (x, y, n) => {
    const dx = (x - e0) / r, t = (y - e0) / r, cx = Math.max(0, Math.min(r2, dx)), dd = Math.hypot(dx - cx, t); if (dd > EXT) return;
    const u = (dx + 1) / (r2 + 2), w = -((dx - cx) * LX * .35 + t * LY * 1.1), e = .03 + b + .34 * ss(-.3, 1, w),
      m = (1 - ss(1 - e, 1 + e * (b ? .9 : .5), dd + n * .012)) * (1 - ss(.1, 1, w + n * .12) * .93) * (1 - .9 * ss(.1, .95, u + n * .06));
    return [ramp(p, w + n * .16 + .35 * u), m];
  });
};
// the glow around: wide and soft, moves with the head; fades by itself above and below
const vozduh = (id, night, r, S, h, y0, dxs) => {
  const p = pal(id, night)[night ? 2 : 3], k = r / R, half = 330 * k;
  return draw(2 * half, h, S, (x, y, n) => {
    let a = 0; const Y = (y - y0) / k;
    for (const [d, o] of dxs) a = Math.max(a, Math.sqrt(o) * Math.exp(-Math.pow(Math.hypot(((x - half - d) / k - LX * 8) * .62, Y + 14) / (R * 1.75), 2)));
    return [p, Math.min(1, a * (night ? .26 : .85)) * (1 - ss(66, 118, Y + 64)) * ss(0, .28, y / h) * (1 + n * .22)];
  });
};
// a whole picture on the page's own colour (the tense sections and the dark band): o.sh the circles, o.w × o.h points
const full = o => {
  const S = o.S || 2, k = o.k || 1, night = !!o.night, Y = 64, sh = o.sh.map(s => ({...s, pal: PAL[s.id].map(hex)})), card = hex(o.card);
  if (night) sh.forEach(s => s.pal[0] = mix(s.pal[0], s.pal[1], .55));
  const f0 = o.f0 ?? 56, f1 = o.f1 ?? 118, ids = [...new Set(sh.map(s => s.id))], grp = ids.map(i => sh.filter(s => s.id == i));
  const W = Math.round(o.w * S), H = Math.round(o.h * S), c = canvas(W, H), g = c.getContext("2d"), im = g.createImageData(W, H), px = im.data;
  let seed = 7; const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let z = Math.imul(seed ^ seed >>> 15, 1 | seed); z = z + Math.imul(z ^ z >>> 7, 61 | z) ^ z; return ((z ^ z >>> 14) >>> 0) / 4294967296; };
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const x = i / S / k + o.x0, y = (j / S - o.y0) / k + Y, n = (rnd() + rnd() - 1) * G; let col = card;
    for (const a of grp) {
      let halo = 0;
      for (const s of a) halo = Math.max(halo, Math.sqrt(s.o) * Math.exp(-Math.pow(Math.hypot((x - s.x + LX * -8) * .62, y - Y + 14) / (R * 1.75), 2)));
      col = mix(col, a[0].pal[night ? 2 : 3], Math.min(1, halo * (night ? .26 : .85)) * (1 - ss(f0, f1, y)) * (o.ft ? ss(0, .28, j / H) : 1) * (1 + n * .22));
    }
    for (const s of sh) {
      const dx = (x - s.x) / R, t = (y - Y) / R, bb = s.b || 0; if (s.t == "krug" && Math.abs(dx) > 1.9) continue;
      const d = Math.hypot(dx, t), v = -(dx * (s.zerk ? -LX : LX) + t * LY), q = v + n * .16;
      if (s.t == "krug") {
        const e = .022 + bb + .34 * ss(-.1, 1.1, v), m = (1 - ss(1 - e, 1 + e * (bb ? .9 : .5), d + n * .012)) * (1 - ss(.22, 1.12, v + n * .12) * .95) * s.o;
        if (m > .002) col = mix(col, ramp(s.pal, q), m);
      } else {
        const r2 = (s.x2 - s.x) / R, cx = Math.max(0, Math.min(r2, dx)), dd = Math.hypot(dx - cx, t), u = (dx + 1) / (r2 + 2), w = -((dx - cx) * LX * .35 + t * LY * 1.1), e = .03 + bb + .34 * ss(-.3, 1, w),
          m = (1 - ss(1 - e, 1 + e * (bb ? .9 : .5), dd + n * .012)) * (1 - ss(.1, 1, w + n * .12) * .93) * (1 - .9 * ss(.1, .95, u + n * .06)) * s.o;
        if (m > .002) col = mix(col, ramp(s.pal, w + n * .16 + .35 * u), m);
      }
    }
    const p = (j * W + i) * 4, z = rnd() - .5; px[p] = col[0] + z; px[p + 1] = col[1] + z; px[p + 2] = col[2] + z; px[p + 3] = 255;
  }
  g.putImageData(im, 0, 0); return c;
};
const JOB = {
  k: m => krug(m.id, m.night, m.r, m.S, m.b, m.zerk),
  s: m => sled(m.id, m.night, m.r, m.S, m.b, m.len),
  a: m => vozduh(m.id, m.night, m.r, m.S, m.h, m.y0, m.dxs),
  f: m => full(m.o)};

if (IN_WORKER) {
  onmessage = e => { const c = JOB[e.data.k](e.data), bm = c.transferToImageBitmap(); postMessage({i: e.data.i, bm}, [bm]); };
  return;
}

/* ---- on the page ---- */
const SRC = document.currentScript && document.currentScript.src;
let worker = null, jid = 0, busy = Promise.resolve();
const wait = new Map();
try { if (SRC && typeof OffscreenCanvas !== "undefined" && typeof Worker !== "undefined") {
  worker = new Worker(SRC);
  worker.onmessage = e => { const f = wait.get(e.data.i); wait.delete(e.data.i); if (f) f(e.data.bm); };
  worker.onerror = () => { worker = null; };
} } catch (_) { worker = null; }
// a drawing job → a bitmap. Without a worker the page draws it itself, one job at a time with a pause between
const job = m => {
  if (worker) return new Promise(res => { m.i = ++jid; wait.set(m.i, res); worker.postMessage(m); });
  return busy = busy.then(() => new Promise(res => setTimeout(() => res(createImageBitmap(JOB[m.k](m))), 60)));
};
const paint = (el, bm) => { el.width = bm.width; el.height = bm.height; el.getContext("bitmaprenderer").transferFromImageBitmap(bm); };
window.SvetFull = (el, o) => job({k: "f", o}).then(bm => paint(el, bm));

// the places in the app's frame of 370 units: left is earlier, 185 is now, right is later. The first is the head.
const FORM = {pres: [[185, 1, 0], [149, .46, .02], [221, .46, .02, 1], [113, .26, .05], [257, .26, .05, 1]], pret: [[64, 1, 0]], impf: [[106, .79, 0], [81, .64, .03], [56, .49, .06], [31, .34, .09]],
  perf: [[64, 1, 0, 0, 185]], past: [[18, 1, 0], [106, .32, .14]], fut: [[352, 1, 0]]};
// the circles of a tense as the full picture draws them (id, place, strength)
window.SVET_SH = {pret: [{t: "krug", x: 64, o: 1}], pres: [{t: "krug", x: 113, o: .26, b: .05}, {t: "krug", x: 257, o: .26, b: .05, zerk: 1}, {t: "krug", x: 149, o: .46, b: .02}, {t: "krug", x: 221, o: .46, b: .02, zerk: 1}, {t: "krug", x: 185, o: 1}],
  impf: [0, 1, 2, 3].map(i => ({t: "krug", x: 31 + i * 25, o: .34 + .15 * i, b: (3 - i) * .03})), perf: [{t: "sled", x: 64, x2: 185, o: 1}],
  past: [{t: "krug", x: 106, o: .32, b: .14}, {t: "krug", x: 18, o: 1}], fut: [{t: "krug", x: 352, o: 1}]};
const MOVE = "cubic-bezier(.45,0,.25,1)", OUT = "cubic-bezier(.2,0,.2,1)";
/* host: the frame, it stands still. o: r radius, y0 height of the centre, h height of the frame, px(x) a place in the frame of 370 → points,
   S pixel density, night, rezk: a sharp and a soft set (the practice), otherwise sharp only */
window.Svet = (host, o) => {
  const L = {}, ready = {}, head = document.createElement("div");
  head.style.cssText = "position:absolute;left:0;top:0;will-change:transform"; host.append(head);
  let cur, want, x = 0, tm, alive = true;
  const add = (c, l, tp, q) => { c.style.cssText = `position:absolute;max-width:none;width:${q.w}px;height:${q.h}px;left:${l}px;top:${tp}px;opacity:0`; if (q.len) c.style.cssText += `;transform-origin:${(EXT - 1) * o.r}px 50%;transform:scaleX(.6)`; return {c, ...q}; };
  const place = (t, f, hx, s, i, before) => {  // one circle of the tense, sharp (s=0) or soft
    const [X, op, b, z, x2] = f, dx = o.px(X) - hx, e = EXT * o.r, len = x2 ? o.px(x2) - hx : 0, S = s ? o.S * .6 : o.S;
    const c = document.createElement("canvas"), l = add(c, -e, o.y0 - e, {o: op, dx, core: i === 0, soft: !!s, len, w: 2 * e + len, h: 2 * e, i});
    L[t].push(l); head.insertBefore(c, before || null);
    return job(x2 ? {k: "s", id: t, night: o.night, r: o.r, S, b: b + s, len} : {k: "k", id: t, night: o.night, r: o.r, S, b: b + s, zerk: z}).then(bm => { if (alive) paint(c, bm); });
  };
  const build = (t, soft) => {
    const F = FORM[t], hx = o.px(F[0][0]);
    if (!L[t]) {
      L[t] = []; const jobs = [], c = document.createElement("canvas"), half = 330 * o.r / R;
      L[t].push(add(c, -half, 0, {o: 1, dx: 0, core: 1, air: 1, w: 2 * half, h: o.h})); head.append(c);
      jobs.push(job({k: "a", id: t, night: o.night, r: o.r, S: .6, h: o.h, y0: o.y0, dxs: F.map(f => [o.px(f[0]) - hx, f[1]])}).then(bm => { if (alive) paint(c, bm); }));
      [...F].map((f, i) => [f, i]).reverse().forEach(([f, i]) => jobs.push(place(t, f, hx, 0, i)));
      ready[t] = {soft: false, p: Promise.all(jobs)};
    }
    const r = ready[t];
    if (soft && o.rezk && !r.soft) {  // the soft twin sits right under its sharp circle
      r.soft = true;
      const jobs = F.map((f, i) => place(t, f, hx, .3, i, L[t].find(l => !l.air && !l.soft && l.i === i).c));
      r.p = Promise.all([r.p, ...jobs]);
    }
    return r.p;
  };
  const go = (t, q) => {
    const k = q.k ?? 1, f = q.focus ?? 1, nx = o.px(FORM[t][0][0]), same = cur === t, d = (same || q.srazu ? 0 : Math.min(720, 460 + .45 * Math.abs(nx - x))) * k, z = q.srazu ? 0 : 1, soft = o.rezk && ready[t].soft;
    head.getBoundingClientRect(); // so the new layers come out of the head instead of appearing in place
    head.style.transition = `transform ${d}ms ${MOVE}`; head.style.transform = `translate3d(${nx}px,0,0)`;
    for (const id in L) for (const l of L[id]) {
      const on = id === t, op = on ? (soft && !l.air ? (l.soft ? l.o * (1 - f) : l.o * f) : (l.soft ? 0 : l.o)) : 0, s = l.c.style; let tr;
      if (same && on) tr = l.soft ? `opacity ${420 * k * z}ms linear ${(f ? 180 : 0) * k * z}ms` : `opacity ${420 * k * z}ms linear ${(f ? 0 : 180) * k * z}ms`; // coming into focus
      else if (l.air) tr = on ? `opacity ${d * .45}ms linear ${d * .3}ms` : `opacity ${d * .35}ms linear`; // the glow: the old one goes first, or the colours blend into grey
      else if (on) tr = l.core ? `opacity ${d * .3}ms linear ${d * .15}ms, transform ${420 * k * z}ms ${OUT} ${d * .35}ms` : `opacity ${260 * k * z}ms linear ${d * .5}ms, transform ${420 * k * z}ms ${OUT} ${d * .5}ms`;
      else tr = l.core ? `opacity ${d * .3}ms linear ${d * .3}ms, transform ${240 * k * z}ms ${OUT}` : `opacity ${200 * k * z}ms linear, transform ${240 * k * z}ms ${OUT}`;
      s.transition = tr; s.opacity = op;
      if (l.dx) s.transform = `translate3d(${on ? l.dx : 0}px,0,0)`;
      if (l.len) s.transform = `scaleX(${on ? 1 : .6})`;
    }
    cur = t; x = nx;
  };
  const api = {build, get t() { return want; }, get shown() { return cur; }, destroy() { alive = false; clearTimeout(tm); head.remove(); },
    /* q: srazu (no move), k (slower), focus (0 soft, 1 sharp), tiho (reduced motion: the frame fades, the light changes place, the frame comes back) */
    set(t, q = {}) {
      want = t;
      if (q.tiho) { clearTimeout(tm); host.style.transition = "opacity 120ms linear"; host.style.opacity = 0;
        tm = setTimeout(() => { api.set(t, {focus: q.focus ?? 1, srazu: 1}); host.style.transition = "opacity 180ms linear"; host.style.opacity = 1; }, 130); return; }
      // a tense that is not drawn yet: the words change at once, the light moves when its layers are ready
      build(t, (q.focus ?? 1) === 0).then(() => { if (alive && want === t) go(t, q); });
    }};
  return api;
};
})();
