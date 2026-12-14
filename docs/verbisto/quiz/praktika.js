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
const MOVE = "cubic-bezier(.45,0,.25,1)";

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
// a mistake: [from, to, first line, second line, the second time: first line, second line]. Only the difference is coloured:
// what matches on the left and on the right of the wrong part is cut off
const kus = (g, a, b, r) => { let i = a, j = 0; while (i < b && g[i] === r[i - a]) i++; while (b - j > i && r.length - j > i - a && g[b - 1 - j] === r.at(-1 - j)) j++; return [i, b - j]; };
const es = s => `<i lang="es">${s}</i>`, RAZ = '<span class="nw">Try once more.</span>';
function razbor(g, r, t, i, V) {
  if (gol(g) === gol(r)) {
    let a = 0; while (a < g.length && g[a] === r[a]) a++;
    const w = r.slice(0, a).split(" ").length - 1, u = r.split(" ")[w].match(/[áéíóú]/);
    return [a, a + 1, "Only the accent mark is off.", "The letters are right.", /[ñü]/.test(r[a]) ? `The letter is ${es(r[a])}.` : u ? `The accent goes on the ${es(u[0])}.` : "There is no accent mark.", "The letters are right. " + RAZ];
  }
  if (r.includes(" ")) {
    const R = r.split(" "), h2 = `The helper verb is ${es(R[0])}.`;
    if (!g.includes(" ")) return [0, g.length, "This tense takes two words.", "<i>Haber</i> and the participle.", h2, "The participle goes after it. " + RAZ];
    const G = g.split(" "), n = G[0].length;
    if (G[0] !== R[0] && G[1] === R[1]) return [...kus(g, 0, n, R[0]), "The helper verb is off.", "The participle is right.", h2, "The participle is right. " + RAZ];
    // the participle is coloured to its end: -rido against -ierto is one piece
    if (G[0] === R[0]) return [kus(g, n + 1, g.length, R[1])[0], g.length, "The participle is off.", "The helper verb is right.", `The participle is ${es(R[1])}.`, "The helper verb is right. " + RAZ];
    return [kus(g, 0, g.length, r)[0], g.length, "The helper verb and the participle are off.", "", h2, "The participle is off too. " + RAZ];
  }
  const o = t.reg[i]; let e = 0; while (e < o.length && o.at(-1 - e) === r.at(-1 - e)) e++; e ||= 1;
  const k = r.length - e, s = r.slice(0, k), s2 = k > 1 ? `The stem is ${es(s + "-")}.` : ""; // a stem of one letter says nothing: the form is shown at once
  if (g.startsWith(s)) return [...kus(g, k, g.length, r.slice(k)), "The ending is off.", "The stem is right.", `The ending is ${es("-" + r.slice(k))}.`, "The stem is right. " + RAZ];
  if (g.endsWith(r.slice(k))) return [...kus(g, 0, g.length - e, s), "The stem is off.",
    V === "tener" && t.id === "indefinido" && g.startsWith("ten") ? "The ending is right. <i>Ten-</i> is for <i>tenéis</i> and <i>teníais</i>." : "The ending is right.", s2, "The ending is right. " + RAZ];
  return [...kus(g, 0, g.length, r), "The stem and the ending are off.", "", s2, "The ending is off too. " + RAZ];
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
  + '<button class="go" id="go"><span>Check</span></button></div><p class="sh" id="sh"><button type="button" id="show">Show the form</button></p></div></div>';
const O = $("#out"), go = $("#go"), zad = $("#zad");

/* ---------- the changes: the old one goes out in its place, the new one comes up in the same place ---------- */
const T = () => TIHO() ? {out: 120, in: 180, d: 120} : {out: 160, in: 240, d: 120};
const ten = (el, delay = 0) => { // a copy that goes out. It lies OVER the page (position:absolute): in the flow it pushed the buttons down
  $$(":scope > .prizrak", el.parentNode).forEach(x => x.dataset.k === (el.id || el.className) && x.remove());
  const g = el.cloneNode(true); g.dataset.k = el.id || el.className; g.className += " prizrak"; ["id", "role"].forEach(x => g.removeAttribute(x)); $$("[id]", g).forEach(x => x.removeAttribute("id")); g.setAttribute("aria-hidden", "true"); g.inert = true;
  g.style.cssText += `;position:absolute;margin:0;left:${el.offsetLeft}px;top:${el.offsetTop}px;width:${Math.ceil(el.getBoundingClientRect().width)}px`;
  el.after(g); ugas(g, delay); return g;
};
const ugas = (g, delay = 0) => g.animate([{opacity: 1}, {opacity: 0}], {duration: T().out, delay, easing: "linear", fill: "both"}).finished.then(() => g.remove(), () => {});
const proya = (el, delay = 0) => el.animate([{opacity: 0}, {opacity: 1}], {duration: T().in, delay, easing: "linear", fill: "backwards"});
const swap = (el, html, delay = 0) => { if (el._h === html) return; if (el.innerHTML) ten(el, delay); el.innerHTML = el._h = html; if (el === O) O.classList.toggle("tes", prk.classList.contains("tel") && O.scrollHeight > O.clientHeight + 1); if (html) proya(el, delay + T().d); };
const podpis = (s, delay = 0) => { const a = go.firstElementChild; if (a.textContent !== s) { ten(a, delay); a.textContent = s; proya(a, delay + 80); } }; // the button stands, only its word changes

/* ---------- the word in the field: what matches stands, the wrong piece goes out, the right one comes up in its place ---------- */
let slovo = ""; // what is drawn now
const uzly = e => { const w = document.createTreeWalker(e, 4, x => x.parentElement.closest(".prizrak") ? 2 : 1), o = []; while (w.nextNode()) o.push(w.currentNode); return o; };
const xAt = (e, k) => { const r = document.createRange(); let last; for (const t of uzly(e)) { if (k < t.length) { r.setStart(t, k); r.setEnd(t, k + 1); return r.getBoundingClientRect().left; } k -= t.length; last = t; } if (!last) return e.getBoundingClientRect().left; r.selectNodeContents(last); return r.getBoundingClientRect().right; };
const kuski = (s, c, a, b) => { let h = ""; for (let i = a; i < b;) { let j = i; while (j < b && c[j] === c[i]) j++; const x = esc(s.slice(i, j)); h += c[i] ? `<b>${x}</b>` : x; i = j; } return h; };
// s: the new word; c: for each letter, is it the irregular part; off: [from, to] in the old word if it is marked; delay: when it starts
const smena = (s, c, off, delay, tih) => {
  const Z = $("#zerk"), L = $(".fld", prk), old = slovo, fs = getComputedStyle(Z).fontSize; let a = 0, z = 0;
  while (a < Math.min(old.length, s.length) && old[a] === s[a]) a++;
  while (z < Math.min(old.length, s.length) - a && old.at(-1 - z) === s.at(-1 - z)) z++;
  if (off && old !== s) { a = Math.min(a, off[0]); z = Math.min(z, old.length - off[1]); }
  const b = s.length - z, B = old.length - z, x0 = xAt(Z, B), was = (h, l) => `<span class="off${h ? "" : " gap"}">${esc(h)}</span>`;
  const gh = document.createElement("span"); gh.className = "prizrak" + (tih ? " tih" : ""); gh.style.fontSize = fs;
  Z.innerHTML = `<span class="es ok" style="--c:var(--${ZAD[n].t.k})">${kuski(s, c, 0, a)}<span class="nov">${kuski(s, c, a, b)}</span><span class="hv">${kuski(s, c, b, s.length)}</span></span>`;
  slovo = s; fit(); if (old === s) return;
  const hv = $(".hv", Z), dx = x0 - xAt(Z, b), em = parseFloat(fs), vse = TIHO() || !old || getComputedStyle(Z).fontSize !== fs || z && Math.abs(dx) > em;
  // the whole old word or only its wrong piece
  gh.innerHTML = vse ? (off ? esc(old.slice(0, off[0])) + was(old.slice(...off)) + esc(old.slice(off[1])) : esc(old)) : `<span class="stoit">${esc(old.slice(0, a))}</span>` + (off ? was(old.slice(a, B)) : esc(old.slice(a, B)));
  Z.append(gh); ugas(gh, delay);
  if (vse) { proya(Z.firstElementChild, delay + (old ? T().d : 0)); return; }
  if (z && Math.abs(dx) > .5) hv.animate([{transform: `translateX(${dx}px)`}, {transform: "none"}], {duration: 320, delay: delay + 60, easing: MOVE, fill: "backwards"});
  proya($(".nov", Z), delay + 140);
};
let endW = 0, S = null, SP = 0, sh0, st = "ask", n = 0, when = 0, bylo = 0, raz = 0, met = null, oshib = [];
const z = () => ZAD[n];
/* the room is counted from the visible height: when it is tight, the light, the line with the phrase and the gaps go one by one */
const okno = () => { const v = visualViewport, k = Math.max(0, innerHeight - v.height - v.offsetTop); return innerHeight - Math.max(k, BOK ? 200 : 0); };
/* an upright phone has ONE layout, with the keyboard and without it: it is counted for the room that stays above the keyboard, so nothing moves
   when the keyboard comes. KB: the keyboard of the iPhone with its upper bar, measured in Safari (714 → 411: 303); ZAP: air under the buttons. */
const KB = 303, ZAP = 6;
let kb = stored("vkb") || (screen.height < 700 ? 260 : KB), H0 = 0; // a phone with a Home button: 260
const telefon = w => {
  const v = visualViewport, k = Math.round(innerHeight - v.height), vr = $("#verh"); let sp;
  if (!H0 || sh0 === null) H0 = innerHeight; // the bars of Safari come and go: the height is taken once for a width
  if (k > kb + 8) store("vkb", kb = k); // a taller keyboard than expected: counted again, once
  prk.className = "prk tel"; w.style.minHeight = 0; vr.style.height = 0;
  // somewhere in the round there is a phrase: its place stands in every question, the line does not move
  const mesto = () => { zad.style.minHeight = ""; if (ZAD.some(q => q.ph)) zad.style.minHeight = zad.offsetHeight + ($(".phr", zad) ? 0 : 28) + "px"; };
  mesto();
  const R = H0 - kb - ZAP; let c = w.offsetHeight;
  if (R - c < 24) { prk.className += " ts"; mesto(); c = w.offsetHeight; }
  sp = Math.max(0, Math.min(150, R - c)); if (sp < 24) prk.className += " bs";
  w.style.minHeight = c + sp + "px"; return sp;
};
const mera = () => {
  if (st === "end" && W === endW) return; // the result stands where the question stood, the light stays
  const h = okno(), w = $("main", prk), vr = $("#verh"); let sp;
  if (M && W < 600) sp = telefon(w);
  else if (M) {
    w.style.minHeight = 0; vr.style.height = 0;
    for (const [k, min] of [["", 34], ["bs", 0], ["bs bf", 0], ["bs bf ts", -999]]) { prk.className = "prk " + k; sp = h - w.offsetHeight; if (sp >= min) break; }
    if (/bs/.test(prk.className)) sp = Math.max(0, Math.min(sp, 12)); else sp = Math.min(sp, 150);
    w.style.minHeight = Math.min(h, Math.max(542, w.offsetHeight)) + "px";
  } else { prk.className = "prk"; w.style.minHeight = ""; sp = Math.max(60, Math.min(420, h - 480)); }
  vr.style.height = sp + "px"; prk.style.setProperty("--s", SH < 1 ? CW / 1200 : 1); fit();
  const kl = [W, sp, prk.className].join(); if (kl === sh0) return; sh0 = kl; SP = sp;
  const s2 = $("#svet2"), TB = W < 600 ? 44 : 54, hh = M ? TB + SP + 46 : 64 + SP + 106, k = M ? Math.min(CW / 370, 1.25) * 1.3 * (.45 + .55 * SP / 150) : 4.1 * SH * (.45 + .55 * SP / 420), t = S && S.t, fo = st === "right" || st === "shown" ? 1 : 0;
  if (S) S.destroy(); s2.replaceChildren(); s2.hidden = /bs/.test(prk.className); s2.style.height = hh + "px";
  S = Svet(s2, {r: 48 * k, y0: M ? SP * .5 + TB + 1 : SP * .5 + 62, h: hh, px: x => M ? W / 2 + (x - 185) * CW / 370 : x * W / 370, S: M ? Math.min(2, devicePixelRatio) : 1, night: DARK(), rezk: 1});
  if (t) S.set(t, {focus: fo, srazu: 1});
};
const fit = () => { const o = $("#zerk"); if (!o) return; const L = $(".fld", prk); L.style.setProperty("--fz", "1em"); const w = o.scrollWidth, m = L.clientWidth; if (w > m) L.style.setProperty("--fz", Math.floor(100 * m / w) / 100 + "em"); };
const svet = (fo, q) => S.set(z().t.k, {focus: fo, tiho: TIHO(), ...q});

const kto = q => `<b lang="es">${PERSONS[q.i]}</b> &nbsp;·&nbsp; <b>${q.t.name.toLowerCase()}</b>`;
const pole = () => {
  const q = z(), ph = q.ph, name = q.t.name.toLowerCase();
  return `<p class="ask"><span class="stoit"><b lang="es">${V}</b> <em>${D.en}</em> &nbsp;·&nbsp; </span><span id="kto">${kto(q)}</span></p>`
    + (ph ? `<p class="phr" lang="es">${ph.pre} <u></u> ${ph.post}</p>` : "")
    + `<div class="line" lang="es">${ph ? `<span class="pre">${ph.pre}</span>` : ""}<span class="fld${ph ? "" : " lev"}"><span class="zerk" id="zerk" aria-hidden="true"></span><input id="in" lang="es" aria-label="${PERSONS[q.i]}, ${name} of ${V}" aria-describedby="out" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done"></span>${ph ? `<span class="pre">${ph.post}</span>` : ""}</div>`;
};
const perevod = () => z().ph ? `<p class="tr">${z().ph.en}</p>` : "";
const sluh = () => {
  const i = $("#in");
  // Safari puts a tapped field in the middle of what is left above the keyboard and drags the page: we give the focus ourselves, without the scroll
  i.addEventListener("touchend", e => { if (document.activeElement !== i && e.cancelable) { e.preventDefault(); i.focus({preventScroll: true}); } });
  i.addEventListener("beforeinput", e => { if ((st === "right" || st === "shown") && e.inputType !== "insertLineBreak") e.preventDefault(); });
  i.addEventListener("input", e => {
    const c = i.selectionStart; // an apostrophe after a letter makes the accent
    if (e.data === "'" && c > 1 && AC[i.value[c - 2]]) { i.setRangeText(AC[i.value[c - 2]], c - 2, c, "end"); }
    const o = st === "wrong" && $("#zerk .off"), Z = $("#zerk"); let p;
    if (o) { // the letters are other already; the stain goes out
      const q = o.getBoundingClientRect(), y = Z.getBoundingClientRect(); p = document.createElement("span"); p.className = "prizrak off tih" + (o.classList.contains("gap") ? " gap" : ""); p.style.cssText = `left:${q.left - y.left}px;width:${q.width}px;height:${q.height}px`;
    }
    if (st === "wrong") { st = "fix"; met = null; i.removeAttribute("aria-invalid"); }
    Z.textContent = slovo = i.value; if (p) { if (!slovo) Z.textContent = "​"; Z.append(p); ugas(p); }
    if (st === "pusto") { st = "ask"; swap(O, perevod()); }
    fit();
  });
};
const sprosi = (first1, zanovo) => {
  const ph0 = !first1 && $(".phr", zad);
  st = "ask"; bylo = raz = when = 0; met = null;
  if (first1) { $("#n").textContent = `${n + 1} of ${ZAD.length}`; zad.innerHTML = pole(); O.innerHTML = O._h = perevod(); sluh(); }
  else {
    swap($("#n"), `${n + 1} of ${ZAD.length}`);
    if (zanovo) { zad.innerHTML = pole(); O.innerHTML = O._h = perevod(); go.firstElementChild.textContent = "Check"; sluh(); }
    else if (ph0 || z().ph) { swap(zad, pole()); sluh(); swap(O, perevod()); }
    else { // the field stays the same element: the line stands, the keyboard does not blink
      const i = $("#in"), Z = $("#zerk"), k = $("#kto"), q = z(), g = document.createElement("span"); ten($(".ask", zad)); k.innerHTML = kto(q); proya(k, T().d);
      g.className = "prizrak tih"; g.style.fontSize = getComputedStyle(Z).fontSize; g.innerHTML = Z.innerHTML; $$(".prizrak", g).forEach(x => x.remove());
      Z.textContent = "​"; Z.append(g); ugas(g); i.value = ""; i.removeAttribute("aria-invalid"); i.setAttribute("aria-label", `${PERSONS[q.i]}, ${q.t.name.toLowerCase()} of ${V}`); swap(O, perevod());
    }
    podpis("Check");
  }
  slovo = ""; prk.dataset.st = "ask"; $(".fld", prk).classList.remove("gotov"); $("#sh").classList.remove("net"); fit();
  // a touch screen: the page must not take the focus itself, Safari gives no keyboard for it and then the first tap is lost
  if (!first1 && !zanovo || !matchMedia("(pointer:coarse)").matches) $("#in").focus({preventScroll: true});
  if (first1) { // the light comes from where it stood in the reference
    const t = TIHO() || !otk || !D.tenses.some(x => x.k === otk) ? z().t.k : otk; S.set(t, {focus: 0, srazu: 1});
    // the page shows when the first circle is drawn (or after 0.9 s): the words and the light come together
    Promise.race([S.build(t, true), new Promise(r => setTimeout(r, 900))]).then(() => requestAnimationFrame(() => H.classList.add("rdy")));
    if (t !== z().t.k) { S.build(z().t.k); setTimeout(() => S.t === t && svet(0), 160); }
  } else svet(0);
  const sl = ZAD[n + 1]; if (sl) setTimeout(() => S.build(sl.t.k), 700);
};
// the form stands in the field: delay — how long the mistake is still seen before it
const verno = (delay = 0, tih = true) => {
  const i = $("#in"), c = []; let b = false; z().html.split(/(<\/?b>)/).forEach(x => x === "<b>" ? b = true : x === "</b>" ? b = false : [...x].forEach(() => c.push(b)));
  smena(z().f, c, met, delay, tih); i.value = z().f; i.removeAttribute("aria-invalid"); $(".fld", prk).classList.add("gotov"); met = null;
  $("#sh").classList.add("net"); if (document.activeElement === $("#show")) i.focus({preventScroll: true});
  podpis(n + 1 < ZAD.length ? "Next" : "Finish", delay); when = performance.now() + delay + 400;
};
const pokaz = (delay, tih) => { // the form is shown: asked for, or after the third mistake
  if (!bylo) { oshib.push(z()); bylo = 1; } st = "shown"; verno(delay, tih);
  swap(O, `<p class="say da"><span class="sr" lang="es">${z().f}</span><b>Here is the form.</b>${z().ph ? `<span class="en">${z().ph.en}</span><span class="ge">It will be on the list at the end.</span>` : "It will be on the list at the end."}</p>`, delay);
};
const check = () => {
  const i = $("#in"), g = norm(i.value).replace(ZERO, ""), r = z().f; if (performance.now() < when) return;
  if (!g) { st = "pusto"; swap(O, '<p class="tr">Type the form first, or press <span class="nw">Show the form.</span></p>'); i.focus({preventScroll: true}); return; }
  if (g === r) { st = "right"; verno(); swap(O, `<p class="say da"><b>Right.</b>${z().ph ? `<span class="en">${z().ph.en}</span>` : ""}</p>`); svet(1); return; }
  if (!bylo) { oshib.push(z()); bylo = 1; } raz++; when = performance.now() + 400;
  const [a, b, h, p, h2, p2] = razbor(g, r, z().t, z().i, V), bylo1 = st === "wrong" && slovo === g;
  if (raz > 2 || raz > 1 && !h2) { // the third time the form comes by itself: the mistake is marked, half a second later the form takes its place
    if (slovo !== g) { slovo = g; $("#zerk").textContent = g; } met = [a, b]; pokaz(bylo1 ? 0 : 500, bylo1); return;
  }
  st = "wrong"; met = [a, b]; i.value = g;
  if (!bylo1) {
    const Z = $("#zerk"), old = slovo, fs = getComputedStyle(Z).fontSize; Z.innerHTML = "<span>" + esc(g.slice(0, a)) + `<span class="off${a < b ? "" : " gap"}">${esc(g.slice(a, b))}</span>` + esc(g.slice(b)) + "</span>"; slovo = g; fit();
    if (old !== g) { const gh = document.createElement("span"); gh.className = "prizrak"; gh.style.fontSize = fs; gh.textContent = old; Z.append(gh); ugas(gh); proya(Z.firstElementChild, T().d); } // «vosotros» in front is taken away
  }
  i.setAttribute("aria-invalid", "true"); i.focus({preventScroll: true}); i.setSelectionRange(h.startsWith("Only") ? a : b, b); // a wrong accent: the letter is selected, the new one replaces it
  swap(O, raz > 1 ? `<p class="say dva"><b>${h2}</b>${p2}</p>` : `<p class="say"><b>${h}</b>${p}</p>`);
};
// the whole practice goes out, its contents change unseen, the new comes up
const list = f2 => { const k = [zad, $(".niz", prk)], a = k.map(x => x.animate([{opacity: 1}, {opacity: 0}], {duration: T().out, easing: "linear", fill: "forwards"})); a[0].finished.then(() => { f2(); a.forEach(x => x.cancel()); k.forEach(x => proya(x)); }); };
const dalshe = () => {
  if (++n < ZAD.length) return sprosi();
  st = "end"; endW = W; n = ZAD.length - 1; const ok = ZAD.length - oshib.length; swap($("#n"), "");
  const h = `<div class="konec"><h1 tabindex="-1">${ok} of ${ZAD.length}</h1><p>${oshib.length ? "right the first time. To look at again:" : "right the first time. Nothing to look at again."}</p>`
    + oshib.map(q => `<p class="es" lang="es" style="--c:var(--${q.t.k})">${q.html}<small lang="en">${PERSONS[q.i]}, ${q.t.name.toLowerCase()}</small></p>`).join("")
    + `<div class="kn"><button class="pill" type="button" id="esch">${oshib.length ? `Practise ${oshib.length > 1 ? "these " + oshib.length : "this one"} again` : "New round"}</button><a class="lnk" id="vse" href="${refUrl}"><span>All forms of <span lang="es">${V}</span></span></a><a class="lnk" href="${$(".app a").href}">Get the Verbisto app</a></div></div>`;
  list(() => {
    $(".niz", prk).style.display = "none"; zad.innerHTML = h; $(".konec h1").focus({preventScroll: true}); $("#vse").onclick = back;
    $("#esch").onclick = e => {
      e.currentTarget.onclick = null;
      if (oshib.length) ZAD = oshib.slice(); else ZAD = raund(D.tenses, only ? only.id : "").map(q => { const t = D.tenses[q.t]; return {t, i: q.i, f: t.forms[q.i], html: t.h[q.i], ph: D.phrase[t.id + ":" + q.i]}; });
      oshib = []; n = 0; list(() => { $(".niz", prk).style.display = ""; scrollTo(0, 0); sprosi(0, 1); mera(); });
    };
  });
};
// back: where we came from, so that the reference stands where it stood; otherwise the link
function back(e) {
  if (e && (e.metaKey || e.ctrlKey || e.shiftKey || e.button)) return;
  if (history.length > 1 && /\/verbisto\/conjugation\//.test(document.referrer) && new URL(document.referrer).pathname === new URL(refUrl, location).pathname) { e.preventDefault(); history.back(); }
  else store("vk", {v: V, t: z().t.k});
}
f.onsubmit = e => { e.preventDefault(); if (st === "end") return; if (st === "right" || st === "shown") { if (performance.now() > when) dalshe(); return; } check(); };
f.onkeydown = e => { if (e.key === "Enter" && e.repeat) e.preventDefault(); };
$("#show").onclick = () => { if (st === "right" || st === "shown" || st === "end") return; pokaz(0, true); };
$$(".keys button, #show", prk).forEach(b => b.onpointerdown = b.onmousedown = e => e.preventDefault()); // the field keeps the focus, the keyboard of the phone stays as it was; Safari listens to mousedown only
$$("[data-a]", prk).forEach(b => b.onclick = () => { const i = $("#in"); if (!i || st === "right" || st === "shown") return; const a = i.selectionStart, e = i.selectionEnd; i.setRangeText(b.dataset.a, a, e, "end"); i.dispatchEvent(new Event("input")); i.focus({preventScroll: true}); });
$("#back").addEventListener("click", back);

mera(); visualViewport.addEventListener("resize", mera); addEventListener("scroll", () => { if (M && visualViewport.offsetTop) mera(); }, {passive: true});
let rt, w0 = H.clientWidth;
addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (H.clientWidth === w0) return; w0 = H.clientWidth; razmer(); sh0 = null; mera(); }, 120); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { sh0 = null; mera(); });
addEventListener("pageshow", e => { if (e.persisted) mera(); });
sprosi(1); mera();
store("vk", {v: V, t: ZAD[0].t.k});
window.vkQuiz = {state: () => st, ZAD: () => ZAD};
})();
