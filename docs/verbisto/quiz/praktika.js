/* Verbisto verb practice: a round of 12 questions, you type each form. No libraries.
   The page already holds the data (#quiz-data) and the shell; this file asks, checks and explains. */
(() => {
"use strict";
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const H = document.documentElement;
const PERSONS = ["yo", "tú", "él, ella", "nosotros", "vosotros", "ellos"];
const ID = {pres: "presente", pret: "indefinido", impf: "imperfecto", perf: "perfecto", past: "pluscuamperfecto", fut: "futuro"};
const TIHO = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const DARK = () => matchMedia("(prefers-color-scheme: dark)").matches;
const OUT = "cubic-bezier(.2,0,.2,1)";

/* ---------- the round: pure, takes the random generator so that it can be tested ---------- */
const shuffle = (a, rnd) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
// tenses: ids in the page's order; only: one tense id or ""; returns [{t: index in tenses, i: person}]
function raund(tenses, only, rnd = Math.random) {
  const ids = tenses.map(t => t.id), k = ids.length, one = only ? ids.indexOf(only) : -1;
  if (one >= 0) { const p = shuffle([0, 1, 2, 3, 5], rnd); return [4, ...p].map(i => ({t: one, i})); }
  const pret = ids.indexOf("indefinido");
  if (k === 6 && pret >= 0) {
    const p = shuffle([0, 1, 2, 3, 4, 5], rnd), a = p.indexOf(4); // vosotros stands where the preterite is
    [p[pret], p[a]] = [p[a], p[pret]];
    const first = ids.map((_, t) => ({t, i: p[t]})), x = first.splice(pret, 1)[0], one1 = [x, ...shuffle(first, rnd)];
    let two = shuffle(ids.map((_, t) => ({t, i: p[(t + 3) % 6]})), rnd);
    if (two[0].t === one1[5].t) { const j = two.findIndex(q => q.t !== one1[5].t); [two[0], two[j]] = [two[j], two[0]]; }
    return [...one1, ...two];
  }
  // fewer tenses: round the circle, a person is not asked twice in the same tense
  const p = shuffle([0, 1, 2, 3, 4, 5], rnd), n = Math.min(12, 6 * k), out = [];
  for (let j = 0; j < n; j++) { const t = j % k, c = Math.floor(j / k); out.push({t, i: p[(t + 3 * c + (c >> 1)) % 6]}); }
  return out;
}
window.vkRound = raund;

/* ---------- the words ---------- */
const norm = s => s.trim().toLowerCase().replace(/\s+/g, " ").normalize("NFC");
const gol = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "");
const ZERO = /^(yo|t[uú]|[eé]l|ella|usted|nosotr[oa]s|vosotr[oa]s|ell[oa]s|ustedes) (?=.)/;
// a mistake: [from, to, first line, second line]; only the difference is coloured
const first = (g, r, a, b) => { let i = a, j = 0; while (i < b && g[i] === r[i - a]) i++; return i; };
function razbor(g, r, t, i, V) {
  if (gol(g) === gol(r)) { let a = 0; while (a < g.length && g[a] === r[a]) a++; return [a, a + 1, "Only the accent mark is off.", "The letters are right."]; }
  if (r.includes(" ")) {
    if (!g.includes(" ")) return [0, g.length, "This tense takes two words.", "<i>Haber</i> and the participle."];
    const G = g.split(" "), R = r.split(" "), n = G[0].length;
    if (G[0] !== R[0] && G[1] === R[1]) return [first(g, R[0], 0, n), n, "The helper verb is off.", "The participle is right."];
    if (G[0] === R[0]) return [first(g, R[1], n + 1, g.length), g.length, "The participle is off.", "The helper verb is right."];
    return [first(g, r, 0, g.length), g.length, "The helper verb and the participle are off.", ""];
  }
  const o = t.reg[i]; let e = 0; while (e < o.length && o.at(-1 - e) === r.at(-1 - e)) e++; e ||= 1;
  const k = r.length - e, s = r.slice(0, k);
  if (g.startsWith(s)) return [first(g, r.slice(k), k, g.length), g.length, "The ending is off.", "The stem is right."];
  if (g.endsWith(r.slice(k))) return [first(g, s, 0, g.length - e), g.length - e, "The stem is off.",
    V === "tener" && t.id === "indefinido" && g.startsWith("ten") ? "The ending is right. <i>Ten-</i> is the stem of <i>tenéis</i> and <i>teníais</i>; the preterite has its own." : "The ending is right."];
  return [first(g, r, 0, g.length), g.length, "The stem and the ending are off.", ""];
}
window.vkRazbor = razbor;
const esc = s => s.replace(/[&<>]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"})[c]);
// a' e' i' o' u' n' type the accent; no hint on screen
const AC = {a: "á", e: "é", i: "í", o: "ó", u: "ú", n: "ñ", A: "Á", E: "É", I: "Í", O: "Ó", U: "Ú", N: "Ñ"};

const D = JSON.parse($("#quiz-data").textContent), V = D.verb;
const store = (k, v) => { try { v === undefined ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, JSON.stringify(v)); } catch (_) {} };
const stored = k => { try { return JSON.parse(sessionStorage.getItem(k)); } catch (_) { return null; } };
const prk = $("#prk"), f = $("#f");
let W, M, LOW, BOK, SH, CW;
const razmer = () => { window.vkR(); W = H.clientWidth; M = matchMedia("(max-width:1099px)").matches; BOK = M && W >= 600 && innerHeight < 500; LOW = M && (BOK || W < 600 && innerHeight < 620); SH = Math.min(1, W / 1440); CW = M ? Math.min(W, 672) : Math.min(1200, W - 80); };
razmer();
const only = D.tenses.find(t => t.id === new URLSearchParams(location.search).get("t"));
let ZAD = raund(D.tenses, only ? only.id : "").map(q => { const t = D.tenses[q.t]; return {t, i: q.i, f: t.forms[q.i], html: t.h[q.i], ph: D.phrase[t.id + ":" + q.i]}; });
const ALL = ZAD.slice();
const vk = stored("vk"), otk = vk && vk.v === V && vk.t ? vk.t : null; // the tense that stood in the reference
const refUrl = $("#back").getAttribute("href");

/* the page is made again: the shell is put in place, the first question stands */
f.innerHTML = '<div id="zad"></div><div class="niz"><div id="out" role="status"></div><div class="kz"><div class="keys">' + [..."áéíóú"].map(x => `<button type="button" data-a="${x}" lang="es" aria-label="Insert ${x}">${x}</button>`).join("")
  + '<button class="go" id="go">Check</button></div><p class="sh"><button type="button" class="lnk" id="show">Show the form</button></p></div></div>';
const O = $("#out"), go = $("#go"), zad = $("#zad");

const swap = (el, html, delay) => {
  $$(".prizrak", el.parentNode).forEach(x => x.remove());
  if (TIHO()) { el.innerHTML = html; return; }
  const g = el.cloneNode(true); g.className += " prizrak"; g.removeAttribute("id"); g.removeAttribute("role"); g.setAttribute("aria-hidden", "true"); g.inert = true;
  el.innerHTML = html; el.after(g);
  g.animate([{opacity: 1}, {opacity: 0}], {duration: 160, easing: "linear", fill: "forwards"}).finished.then(() => g.remove(), () => {});
  el.animate([{opacity: 0}, {opacity: 1}], {duration: 240, delay, easing: "linear", fill: "backwards"});
};

let bnh = 0, S = null, SP = 0, sh0, st = "ask", n = 0, when = 0, bylo = 0, oshib = [];
const z = () => ZAD[n];
/* the room is counted from the visible height: when it is tight, the light, the line with the phrase and the gaps go one by one */
const okno = () => { const v = visualViewport, k = Math.max(0, innerHeight - v.height - v.offsetTop); return innerHeight - bnh - Math.max(k, M && W < 600 ? 302 : BOK ? 200 : 0); };
const mera = () => {
  const h = okno(), w = $("main", prk), vr = $("#verh"); let sp;
  if (M) {
    w.style.minHeight = 0; vr.style.height = 0;
    for (const [k, min] of [["", 34], ["bs", 0], ["bs bf", 0], ["bs bf ts", -999]]) { prk.className = "prk " + k; sp = h - w.offsetHeight; if (sp >= min) break; }
    if (prk.className.trim() !== "prk") sp = Math.max(0, Math.min(sp, 12)); else sp = Math.min(sp, 150);
    w.style.minHeight = Math.min(h, Math.max(542, w.offsetHeight)) + "px";
  } else { prk.className = "prk"; w.style.minHeight = ""; sp = Math.max(60, Math.min(420, h - 480)); }
  vr.style.height = sp + "px"; prk.style.setProperty("--s", SH < 1 ? CW / 1200 : 1); fit();
  const kl = [W, sp, prk.className].join(); if (kl === sh0) return; sh0 = kl; SP = sp;
  const s2 = $("#svet2"), hh = M ? 54 + SP + 46 : 64 + SP + 106, k = M ? Math.min(CW / 370, 1.25) * 1.3 * (.45 + .55 * SP / 150) : 4.1 * SH * (.45 + .55 * SP / 420), t = S && S.t, fo = st === "right" || st === "shown" ? 1 : 0;
  if (S) S.destroy(); s2.replaceChildren(); s2.hidden = prk.className.trim() !== "prk"; s2.style.height = hh + "px";
  S = Svet(s2, {r: 48 * k, y0: M ? SP * .5 + 55 : SP * .5 + 62, h: hh, px: x => M ? W / 2 + (x - 185) * CW / 370 : x * W / 370, S: M ? Math.min(2, devicePixelRatio) : 1, night: DARK(), rezk: 1});
  if (t) S.set(t, {focus: fo, srazu: 1});
};
const fit = () => { const o = $("#zerk"); if (!o) return; const L = $(".fld", prk); L.style.setProperty("--fz", "1em"); const w = o.scrollWidth, m = L.clientWidth; if (w > m) L.style.setProperty("--fz", Math.floor(100 * m / w) / 100 + "em"); };
const svet = (fo, q) => S.set(z().t.k, {focus: fo, tiho: TIHO(), ...q});

const pole = () => {
  const q = z(), ph = q.ph, name = q.t.name.toLowerCase();
  return `<p class="ask"><b lang="es">${V}</b> <em>${D.en}</em> &nbsp;·&nbsp; <b lang="es">${PERSONS[q.i]}</b> &nbsp;·&nbsp; <b>${name}</b></p>`
    + (ph ? `<p class="phr" lang="es">${ph.pre} <u></u> ${ph.post}</p>` : "")
    + `<div class="line" lang="es">${ph ? `<span class="pre">${ph.pre}</span>` : ""}<span class="fld${ph ? "" : " lev"}"><span class="zerk" id="zerk" aria-hidden="true"></span><input id="in" lang="es" aria-label="${PERSONS[q.i]}, ${name} of ${V}" aria-describedby="out" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done"></span>${ph ? `<span class="pre">${ph.post}</span>` : ""}</div>`;
};
const perevod = () => z().ph ? `<p class="tr">${z().ph.en}</p>` : "";
const sluh = () => {
  const i = $("#in");
  i.addEventListener("beforeinput", e => { if ((st === "right" || st === "shown") && e.inputType !== "insertLineBreak") e.preventDefault(); });
  i.addEventListener("input", e => {
    const c = i.selectionStart; // an apostrophe after a letter makes the accent
    if (e.data === "'" && c > 1 && AC[i.value[c - 2]]) { i.setRangeText(AC[i.value[c - 2]], c - 2, c, "end"); }
    if (st === "wrong") { st = "fix"; $("#zerk .off") && $("#zerk .off").classList.add("net"); i.removeAttribute("aria-invalid"); }
    $("#zerk").textContent = i.value;
    if (st === "pusto") { st = "ask"; O.innerHTML = perevod(); }
    fit();
  });
};
const sprosi = first1 => {
  st = "ask"; bylo = 0; $("#n").textContent = `${n + 1} of ${ZAD.length}`;
  if (first1) { zad.innerHTML = pole(); O.innerHTML = perevod(); } else { swap(zad, pole(), 140); swap(O, perevod(), 140); }
  go.textContent = "Check"; $("#show").style.visibility = ""; sluh(); fit(); $("#in").focus({preventScroll: true});
  if (first1) { // the light comes from where it stood in the reference
    const t = TIHO() || !otk || !D.tenses.some(x => x.k === otk) ? z().t.k : otk; S.set(t, {focus: 0, srazu: 1});
    // the page shows when the first circle is drawn (or after 0.9 s): the words and the light come together
    Promise.race([S.build(t, true), new Promise(r => setTimeout(r, 900))]).then(() => requestAnimationFrame(() => H.classList.add("rdy")));
    if (t !== z().t.k) { S.build(z().t.k); setTimeout(() => S.t === t && svet(0), 160); }
  } else svet(0);
  const sl = ZAD[n + 1]; if (sl) setTimeout(() => S.build(sl.t.k), 700);
};
const verno = () => {
  const i = $("#in"); $("#zerk").innerHTML = `<span class="es ok" style="--c:var(--${z().t.k})">${z().html}</span>`; i.value = z().f; fit();
  $("#show").style.visibility = "hidden"; go.textContent = n + 1 < ZAD.length ? "Next" : "Finish"; when = performance.now();
};
const check = () => {
  const i = $("#in"), g = norm(i.value).replace(ZERO, ""), r = z().f;
  if (!g) { st = "pusto"; swap(O, '<p class="tr">Type the form first.</p>', 120); i.focus(); return; }
  if (g === r) { st = "right"; verno(); swap(O, `<p class="say da"><b>Right.</b>${z().ph ? z().ph.en : ""}</p>`, 120); svet(1); return; }
  st = "wrong"; if (!bylo) { oshib.push(z()); bylo = 1; }
  const [a, b, h, p] = razbor(g, r, z().t, z().i, V); i.value = g;
  $("#zerk").innerHTML = esc(g.slice(0, a)) + `<span class="off${a < b ? "" : " gap"}">${esc(g.slice(a, b))}</span>` + esc(g.slice(b)); fit();
  i.setAttribute("aria-invalid", "true"); i.focus({preventScroll: true}); i.setSelectionRange(h.startsWith("Only") ? a : b, b); // a wrong accent: the letter is selected, the new one replaces it
  swap(O, `<p class="say"><b>${h}</b>${p}</p>`, 120);
};
const dalshe = () => {
  if (++n < ZAD.length) return sprosi();
  st = "end"; n = ZAD.length - 1; const ok = ZAD.length - oshib.length; $("#n").textContent = "";
  const h = `<div class="konec"><h1 tabindex="-1">${ok} of ${ZAD.length}</h1><p>${oshib.length ? "right the first time. To look at again:" : "right the first time. Nothing to look at again."}</p>`
    + oshib.map(q => `<p class="es" lang="es" style="--c:var(--${q.t.k})">${q.html}<small lang="en">${PERSONS[q.i]}, ${q.t.name.toLowerCase()}</small></p>`).join("")
    + `<div class="kn"><button class="pill" type="button" id="esch">${oshib.length ? `Practise ${oshib.length > 1 ? "these " + oshib.length : "this one"} again` : "New round"}</button><a class="lnk" id="vse" href="${refUrl}"><span>All forms of <span lang="es">${V}</span></span></a><a class="lnk" href="${$(".app a").href}">Get the Verbisto app</a></div></div>`;
  $(".niz", prk).style.display = "none"; swap(zad, h, 140); $(".konec h1").focus({preventScroll: true}); mera();
  $("#esch").onclick = () => {
    if (oshib.length) ZAD = oshib.slice(); else ZAD = raund(D.tenses, only ? only.id : "").map(q => { const t = D.tenses[q.t]; return {t, i: q.i, f: t.forms[q.i], html: t.h[q.i], ph: D.phrase[t.id + ":" + q.i]}; });
    oshib = []; n = 0; $(".niz", prk).style.display = ""; sprosi();
  };
  $("#vse").onclick = back;
};
// back: where we came from, so that the reference stands where it stood; otherwise the link
function back(e) {
  if (e && (e.metaKey || e.ctrlKey || e.shiftKey || e.button)) return;
  if (history.length > 1 && /\/verbisto\/conjugation\//.test(document.referrer) && new URL(document.referrer).pathname === new URL(refUrl, location).pathname) { e.preventDefault(); history.back(); }
  else store("vk", {v: V, t: z().t.k});
}
f.onsubmit = e => { e.preventDefault(); if (st === "end") return; if (st === "right" || st === "shown") { if (performance.now() - when > 300) dalshe(); return; } check(); };
f.onkeydown = e => { if (e.key === "Enter" && e.repeat) e.preventDefault(); };
$("#show").onclick = () => { if (!bylo) { oshib.push(z()); bylo = 1; } st = "shown"; verno(); swap(O, perevod(), 120); $("#in").focus({preventScroll: true}); };
$$(".keys button", prk).forEach(b => b.onpointerdown = e => e.preventDefault());
$$("[data-a]", prk).forEach(b => b.onclick = () => { const i = $("#in"); if (!i || st === "right" || st === "shown") return; const a = i.selectionStart, e = i.selectionEnd; i.setRangeText(b.dataset.a, a, e, "end"); i.dispatchEvent(new Event("input")); i.focus({preventScroll: true}); });
$("#back").addEventListener("click", back);

// the banner of the iOS app sits on top of the page: the first screen is counted without it
const bn = () => { const x = $(".appbn"), h = x ? x.offsetHeight : 0; prk.style.setProperty("--bn", h + "px"); if (h !== bnh) { bnh = h; sh0 = null; mera(); } };
addEventListener("load", () => setTimeout(bn, 50)); setTimeout(bn, 600);
mera(); visualViewport.addEventListener("resize", mera); addEventListener("scroll", () => { if (M && visualViewport.offsetTop) mera(); }, {passive: true});
let rt, w0 = H.clientWidth;
addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (H.clientWidth === w0) return; w0 = H.clientWidth; razmer(); bn(); sh0 = null; mera(); }, 120); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { sh0 = null; mera(); });
addEventListener("pageshow", e => { if (e.persisted) { bn(); mera(); } });
sprosi(1); mera();
store("vk", {v: V, t: ZAD[0].t.k});
window.vkQuiz = {state: () => st, ZAD: () => ZAD};
})();
