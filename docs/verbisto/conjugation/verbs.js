/* Verbisto verb pages: the reference (a table from 1100, one tense at a time below), the search, the lists. No libraries.
   The page is complete without this file: the script only chooses a tense, moves the light and finds a verb. */
(() => {
"use strict";
const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
const H = document.documentElement, B = document.body;
const KEYS = ["pres", "pret", "impf", "perf", "past", "fut"];
const ID = {pres: "presente", pret: "indefinido", impf: "imperfecto", perf: "perfecto", past: "pluscuamperfecto", fut: "futuro"};
const KOF = Object.fromEntries(Object.entries(ID).map(([k, v]) => [v, k]));
const NAME = {pres: "Present", pret: "Preterite", impf: "Imperfect", perf: "Present perfect", past: "Past perfect", fut: "Future"};
const REF = B.classList.contains("ref");
const TIHO = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const DARK = () => matchMedia("(prefers-color-scheme: dark)").matches;
const store = (k, v) => { try { v === undefined ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, JSON.stringify(v)); } catch (_) {} };
const stored = k => { try { return JSON.parse(sessionStorage.getItem(k)); } catch (_) { return null; } };
const zs = s => s.replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"})[c]);
let W, M, LOW, BOK, SH, CW;
const razmer = () => { window.vkR(); W = H.clientWidth; M = matchMedia("(max-width:1099px)").matches; BOK = M && W >= 600 && innerHeight < 500; LOW = M && (BOK || W < 600 && innerHeight < 620); SH = Math.min(1, W / 1440); CW = M ? Math.min(W, 672) : Math.min(1200, W - 80); };
razmer();
// a short fade where the browser cannot do a view transition, or the person asks for less motion
const vt = f => {
  if (document.startViewTransition && !TIHO() && !document.hidden) { const v = document.startViewTransition(f); v.finished.catch(() => {}); v.ready.catch(() => {}); return v; }
  f(); B.animate([{opacity: 0}, {opacity: 1}], {duration: 160});
};
history.scrollRestoration = "manual";
const nav = (performance.getEntriesByType("navigation")[0] || {}).type;
const VERB = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");

/* ---------- the search engine: a verb by its infinitive, any of its forms or an English word; no server ---------- */
const Poisk = (() => {
const PR=['yo','tú','él, ella','nosotros','vosotros','ellos'],HAB={perf:['he','has','ha','hemos','habéis','han'],past:['había','habías','había','habíamos','habíais','habían']};
const low=s=>s.toLowerCase().normalize('NFC').replace(/[¿?¡!.,;:"«»“”()/-]/g,' ').replace(/\s+/g,' ').trim();
const fold=s=>low(s).normalize('NFD').replace(/[̀-ͯ]/g,''); // accents, ü and ñ do not matter
const chisto=s=>s.replace(/[[\]]/g,'');
// one slip: an extra, a missing or another letter
const ryadom=(a,b)=>{if(Math.abs(a.length-b.length)>1)return false;let i=0;while(i<a.length&&a[i]===b[i])i++;const x=a.slice(i),y=b.slice(i);return x.slice(1)===y.slice(1)||x===y.slice(1)||x.slice(1)===y};
const Poisk=D=>{
 const V=D.map(([v,en,t])=>{const F=[];for(const k in t){const p=HAB[k],f=p?p.map(h=>h+' '+t[k]):t[k].split(' ');f.forEach((x,i)=>{const same=F.find(o=>o.t===k&&o.f===x);same?same.who.push(PR[i]):F.push({t:k,f:x,who:[PR[i]],l:low(chisto(x)),q:fold(chisto(x))})});if(p)F.push({t:k,f:t[k],who:['participle'],l:low(chisto(t[k])),q:fold(chisto(t[k])),part:1})}
  const sense=en.replace(/\([^)]*\)/g,'').split(/[;,]/).map(s=>fold(s).replace(/^to /,'')).filter(Boolean);
  return{v,en,q:fold(v),F,sense,words:[...new Set(fold(en).split(' '))].filter(w=>!['to','a','the','be'].includes(w))}});
 const row=(o,x)=>({v:o.v,en:o.en,...(x?{t:x.t,f:x.f,who:x.who.join(', ')}:{})});
 // --- what people write around a verb
 const VR=[['pres',/\b(present|presente)\b/],['pret',/\b(preterite?|indefinido|simple past)\b/],['impf',/\b(imperfecto?)\b/],['perf',/\b(present perfect|(preterito )?perfecto)\b/],['past',/\b(past perfect|pluscuamperfecto|pluperfect)\b/],['fut',/\b(futuro?)\b/]];
 // English forms of irregular verbs, only for the meanings that are in the index
 const AN='went gone:go,had has:have,was were am is are been:be,said:say,did done does:do,made:make,gave given:give,saw seen:see,came:come,knew known:know,thought:think,left:leave,took taken:take,brought:bring,found:find,felt:feel,wrote written:write,ate eaten:eat,drank drunk:drink,slept:sleep,lost:lose,told:tell,spoke spoken:speak,bought:buy,paid:pay,began begun:begin,heard:hear,fell fallen:fall,broke broken:break,sold:sell,kept:keep,held:hold,drove driven:drive,built:build,wore worn:wear,tore torn:tear,forgot forgotten:forget,undid undone:undo,could can:be able to,died dying:die'.split(',').reduce((m,x)=>{const[a,b]=x.split(':');for(const w of a.split(' '))m[w]=b;return m},{});
 const est=w=>V.some(o=>o.sense.includes(w)),angl=w=>{if(AN[w]&&est(AN[w]))return AN[w];for(const x of[w.replace(/s$/,''),w.replace(/es$/,''),w.replace(/ies$/,'y'),w.replace(/ied$/,'y'),w.replace(/ed$/,''),w.replace(/d$/,''),w.replace(/(.)\1ed$/,'$1'),w.replace(/ing$/,''),w.replace(/ing$/,'e')])if(x!==w&&est(x))return x;return ''};
 // what the pages lack: found by the regular pattern; the form is not shown, only the gap is named
 const OK={pret:{a:'e aste o amos asteis aron',e:'i iste io imos isteis ieron'},impf:{a:'aba abas aba abamos abais aban',e:'ia ias ia iamos iais ian'},fut:{a:'e as a emos eis an',e:'e as a emos eis an'}};
 const probel=q=>{const w=q.split(' '),x=w.at(-1),hp=w.length===2&&Object.keys(HAB).filter(k=>HAB[k].some(h=>fold(h)===w[0]));if(w.length>2||w.length===2&&!hp.length)return;
  for(const o of V){const net=k=>!o.F.some(f=>f.t===k),s=o.q.slice(0,-2),a=o.q.endsWith('ar')?'a':'e';if(o.q.length>2||hp||x==='ido'){if(x===s+(a==='a'?'ado':'ido')){const n=(hp||['perf','past']).filter(net);if(n.length)return{v:o,t:n}}}
   if(!hp&&o.q.length>2)for(const k in OK)if(net(k)&&OK[k][a].split(' ').some(e=>(k==='fut'?o.q:s)+e===x))return{v:o,t:[k]}}};
 const gde=(v,t)=>({v:v.v,en:v.en,t});
 return s0=>{const q0=fold(s0);
  const p=osn(s0);if(p.rows.length&&!p.close)return p;
  // a single word of haber
  for(const k of['past','perf']){const i=HAB[k].findIndex(h=>fold(h)===q0);if(i>=0&&q0!=='has'){const o=V.filter(o=>o.F.some(f=>f.t===k)&&['tener','hablar','comer'].includes(o.v));return{rows:o.map(o=>row(o,o.F.find(f=>f.t===k&&f.f.startsWith(HAB[k][i]+' ')))),close:false,haber:{f:HAB[k][i],t:k}}}}
  const n=probel(q0.replace(/^(yo|tu|el|ella|ellos|ellas|usted|ustedes|nosotr[oa]s|vosotr[oa]s) /,''));if(n)return{rows:[gde(n.v)],close:false,net:{v:n.v.v,t:n.t}};
  // without the extra words: hablar conjugation, i have, tener preterite
  let vr,q=q0;for(const[k,re]of[...VR].reverse())if(!vr&&re.test(q)){vr=k;q=q.replace(re,' ')}
  q=q.replace(/\b(conjugations?|conjugated?|conjugate|conjugar|conjugacion|verbs?|verbo|forms?|tenses?|spanish|english|espanol|meaning|in|of|the|how|all|table|chart|de|en)\b/g,' ').replace(/\s+/g,' ').trim();
  const bezL=q.replace(/^(i|you|he|she|it|we|they) (?:will |would |did |do |does |have |has |had )?(?=.)/,'');
  for(const x of[...new Set([q,bezL,angl(bezL)])]){if(!x||x===q0)continue;const z=osn(x);if(z.rows.length&&!z.close){if(!vr)return z;const o=V.find(o=>o.v===z.rows[0].v);return o.F.some(f=>f.t===vr)?{rows:[gde(o,vr)],close:false}:{rows:[gde(o)],close:false,net:{v:o.v,t:[vr]}}}}
  if(p.rows.length)return p;
  return{rows:[],close:false}};
 function osn(s){
  let l=low(s).replace(/^to (?=.)/,'').replace(/^(yo|t[uú]|[eé]l|ella|ellos|ellas|usted|ustedes|nosotr[oa]s|vosotr[oa]s) (?=.)/,'');
  const q=fold(l).replace(/^(.*[aei]r)se$/,'$1');
  if(!q)return{rows:V.map(o=>row(o)),close:false};
  const R=[];
  for(const min of [2,1]){if(R.length||q.length<min)continue;for(const o of V){
   const put=(n,x)=>R.push([n,row(o,x)]);
   if(o.q===q){put(0);continue}
   // compound tenses: a match on the participle is shown once, not in both tenses
   let E=o.F.filter(x=>x.q===q);if(E.length>1&&E[0].part)E=E.slice(0,1);
   if(E.length){for(const x of E)put(x.l===l?1:2,x)}
   if(o.sense.includes(q)){put(3);continue}
   if(E.length)continue;
   if(o.q.startsWith(q)){put(4);continue}
   if(q.length<min)continue;
   const P=o.F.find(x=>x.q.startsWith(q)&&(!x.q.includes(' ')||q.includes(' ')));
   if(P){put(5,P);continue}
   if(o.words.some(w=>w.startsWith(q)))put(6);
  }}
  R.sort((a,b)=>a[0]-b[0]); // inside a rank: the order of the index, which is alphabetical
  if(R.length||q.length<5||q.includes(' '))return{rows:R.map(r=>r[1]),close:false};
  const C=[];for(const o of V){if(q[0]!==o.q[0]&&!o.F.some(x=>x.q[0]===q[0]))continue;if(ryadom(q,o.q)){C.push(row(o));continue}const x=o.F.find(x=>!x.part&&x.q[0]===q[0]&&ryadom(q,x.q));if(x)C.push(row(o,x))}
  return{rows:C.slice(0,6),close:true}}};
return Poisk;
})();

/* ---------- the search: the field in the bar (from 1100) and the sheet (below) ---------- */
const LUPA = '<svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="8.6" cy="8.6" r="5.9"/><path d="M13 13l4.6 4.6"/></svg>';
const CLOSE = '<svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M4.5 4.5l11 11M15.5 4.5l-11 11"/></svg>';
const BAR = $(".bar form.poisk"), BASE = BAR ? BAR.dataset.base : "/verbisto/conjugation/";
const holder = () => W < 341 ? "Verb or form" : "Verb or form: ir, tuve, to go";
let NAITI = null, loading = null; const waiting = [];
// the index is fetched on the first touch of the field, not before
const cargar = () => loading || (loading = fetch(BAR.dataset.s).then(r => r.json()).then(j => { NAITI = Poisk(j); waiting.splice(0).forEach(f => f()); }).catch(() => { loading = null; }));
const hrefOf = r => BASE + encodeURIComponent(r.v) + "/" + (r.t ? "?t=" + ID[r.t] : "");
const POLE = l => `<form class="poisk" role="search" action="${BASE}" method="get" autocomplete="off"><div class="str">${LUPA}<input type="search" name="q" aria-label="Find a verb or any of its forms" placeholder="${holder()}" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="go">${l ? `<button type="button" class="zakr" aria-label="Close search">${CLOSE}</button>` : ""}</div><div class="pan"><p class="zag"></p><ul></ul><p class="sr" role="status"></p></div></form>`;
function poisk(k) {
  const i = $("input", k), dlg = k.classList.contains("list");
  if (!dlg) k.append(...$$(".pan", (() => { const t = document.createElement("div"); t.innerHTML = POLE(0); return t; })()));
  const pan = $(".pan", k), ul = $("ul", k), zag = $(".zag", k), st = $("[role=status]", k);
  let tm, res; const kesh = {}; // the rows live between letters: the same row is never made twice
  const stroka = r => `<li><a href="${hrefOf(r)}"><span class="gl"><b lang="es">${r.v}</b> <span>${r.en}</span></span>${r.t && !r.f ? ` <span class="po" data-t="${r.t}"><small>${NAME[r.t]}</small></span>` : r.t ? ` <span class="po" data-t="${r.t}"><span lang="es">${r.f.replace(/\[/g, "<b>").replace(/\]/g, "</b>")}</span> <small>${r.who} · ${NAME[r.t]}</small></span>` : ""}</a></li>`;
  const ryad = () => {
    if (!NAITI) return;
    const q = i.value.trim(); res = NAITI(q);
    const n = res.rows.length, gl = new Set(res.rows.map(r => r.v)).size, obsh = !res.close && gl > 1 && res.rows.every(r => r.t) && new Set(res.rows.map(r => r.f.replace(/[[\]]/g, ""))).size === 1;
    zag.innerHTML = !q ? "All 108 verbs" : res.haber ? `<b lang="es">${zs(res.haber.f)}</b> is used to build the ${NAME[res.haber.t].toLowerCase()}:` : res.net ? `<b lang="es">${res.net.v}</b> has no ${res.net.t.map(t => NAME[t].toLowerCase()).join(" or ")} here yet.`
      : !n ? `<b>“${zs(q)}” is not here.</b> These pages cover 108 common verbs. <button type="button" class="lnk">Show all 108</button>` : res.close ? "No exact match. Close to it:"
      : obsh ? `<b lang="es">${res.rows[0].f.replace(/[[\]]/g, "")}</b> is a form of ${gl} verbs` : dlg ? (n === 1 ? "1 match" : n + " matches") : "";
    zag.hidden = !zag.innerHTML;
    const x = $("button", zag); if (x) x.onclick = () => { i.value = ""; ryad(); i.focus(); };
    ul.replaceChildren(...res.rows.map(r => { const n = r.v + (r.t || "") + (r.f || "") + (r.who || ""); if (!kesh[n]) { const x = document.createElement("ul"); x.innerHTML = stroka(r); kesh[n] = x.firstChild; } return kesh[n]; }));
    ul.classList.toggle("perv", !!q && !res.close); pan.scrollTop = 0;
    clearTimeout(tm); tm = setTimeout(() => st.textContent = !n || res.close ? zag.textContent : !q ? "" : (n === 1 ? "1 result" : n + " results"), 600);
  };
  const otkr = () => { if (!dlg && !pan.classList.contains("est")) { ryad(); pan.classList.add("est"); } }, zakr = () => { if (dlg) LIST.zakr(); else pan.classList.remove("est"); };
  const load = () => { cargar(); waiting.push(ryad); };
  if (dlg) { k.sbros = () => { if (i.value) { i.value = ""; ryad(); } else pan.scrollTop = 0; }; }
  else {
    i.addEventListener("pointerenter", load, {once: true}); i.addEventListener("focus", load, {once: true});
    i.addEventListener("click", otkr);
    document.addEventListener("pointerdown", e => { if (!k.contains(e.target)) zakr(); });
    k.addEventListener("focusout", e => { if (e.relatedTarget && !k.contains(e.relatedTarget)) zakr(); });
  }
  i.addEventListener("input", () => { otkr(); ryad(); });
  k.addEventListener("submit", e => {
    if (!NAITI) { if (!i.value.trim()) e.preventDefault(); return; } // the index has not come: the form takes the person to the list
    e.preventDefault(); otkr(); if (i.value.trim() && !res.close && res.rows[0]) $("a", ul).click();
  });
  k.addEventListener("keydown", e => {
    const A = $$("a", ul), n = A.indexOf(document.activeElement);
    if (e.key === "Escape") { e.preventDefault(); zakr(); if (!dlg) i.focus(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); otkr(); (A[n + 1] || A[n] || A[0]) && (A[n + 1] || A[n] || A[0]).focus(); }
    else if (e.key === "ArrowUp" && n >= 0) { e.preventDefault(); (A[n - 1] || i).focus(); }
    else if (n >= 0 && e.key.length === 1 && !e.metaKey && !e.ctrlKey) i.focus(); // typing works from a row too
  });
  ul.addEventListener("click", e => {
    const a = e.target.closest("a"); if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    if (dlg) { e.preventDefault(); LIST.vybor(a); return; }
    const u = new URL(a.href);
    if (REF && u.pathname === location.pathname) { e.preventDefault(); const t = KOF[u.searchParams.get("t")]; if (t) Ref.menyat(t); }
    i.value = ""; zakr();
  });
  return {ryad, i};
}
/* The sheet below 1100: one layer that comes up and goes out whole, nothing travels inside it. The circle of the magnifier and the circle
   of the cross lie one on the other. In the tap itself only the class and the focus change; what makes Safari think (inert, the history)
   waits for the end of the fade. */
let LIST = null;
function list() {
  const d = document.createElement("div"); d.className = "poisk list"; d.setAttribute("role", "dialog"); d.setAttribute("aria-modal", "true"); d.setAttribute("aria-label", "Find a verb or form");
  d.innerHTML = '<div class="fon"></div>' + POLE(1); document.body.append(d);
  const o = poisk(d), i = o.i, pan = $(".pan", d); let on = false, zhdu = false, ph = false, tm, kb = 0, lupa = null, after = null;
  // "back" and the edge swipe close the search instead of leaving the page: while it is open the history has an entry of its own
  const istoriya = () => { if (zhdu) return; const est = !!(history.state && history.state.find); if (on && !est) { history.replaceState({...history.state, y: scrollY}, ""); history.pushState({find: 1}, ""); } else if (!on && est) { zhdu = true; history.back(); } };
  // the room under the keyboard only grows: the list does not shrink and does not jump when the keyboard goes
  const vv = visualViewport, mera = () => { if (!on) return; const n = Math.max(0, innerHeight - vv.height - vv.offsetTop); if (n > kb) d.style.setProperty("--kb", (kb = n) + "px"); };
  vv.addEventListener("resize", mera);
  const inert = x => [...B.children].forEach(c => { if (c !== d && c.tagName !== "SCRIPT") c.inert = x; });
  const api = {get on() { return on; },
    otkr(b) {
      if (on) return; lupa = b; clearTimeout(tm); cargar(); if (!NAITI) waiting.push(o.ryad);
      d.style.setProperty("--y", Math.max(6, b.getBoundingClientRect().top) + "px"); d.classList.remove("uhod", "srazu"); if (!d.classList.contains("zh")) d.sbros();
      on = true; d.classList.add("est"); i.focus({preventScroll: true}); // the focus goes in the tap itself: otherwise iOS shows no keyboard
      tm = setTimeout(() => { inert(true); istoriya(); mera(); }, 220);
    },
    zakr(srazu) {
      if (!on) return; on = false; d.classList.toggle("srazu", !!srazu); d.classList.add("zh"); d.classList.remove("est"); i.blur();
      const konec = () => { inert(false); lupa && lupa.focus({preventScroll: true}); istoriya(); d.classList.remove("zh", "srazu"); kb = 0; d.style.removeProperty("--kb"); d.sbros(); const z = $(".zhmu", d); z && z.classList.remove("zhmu"); };
      clearTimeout(tm); if (srazu) konec(); else tm = setTimeout(konec, 200);
    },
    // a row is chosen: the words of the search fade, another page stands under the empty field, then it shows and the light moves
    vybor(a) {
      if (!on) return; on = false; a.classList.add("zhmu"); clearTimeout(tm); i.blur();
      const u = new URL(a.href), same = REF && u.pathname === location.pathname;
      // the page itself fades into the other one (view transition): fading the search before it gave a blink, Safari keeps the picture of the moment of the tap
      if (!same) { // another page: this entry of the history (the search) is replaced, so "back" leads to the verb we left, not into the open search
        store("vk", {...stored("vk"), go: Date.now()});
        if (history.state && history.state.find && !zhdu) location.replace(a.href); else location.assign(a.href); return;
      }
      d.classList.add("uhod"); const t = KOF[u.searchParams.get("t")] || Ref.sel(); ph = true;
      Ref.vyb(t, {luz: 0, skaz: 1});
      tm = setTimeout(() => { ph = false; inert(false); d.classList.remove("est"); after = () => history.replaceState(history.state, "", location.pathname + "?t=" + ID[t]); if (!(history.state && history.state.find)) { after(); after = null; } else { zhdu = false; istoriya(); }
        Ref.svetTo(t, 160); tm = setTimeout(() => { d.classList.remove("uhod"); a.classList.remove("zhmu"); kb = 0; d.style.removeProperty("--kb"); d.sbros(); }, 260); }, 140);
    },
    pop(e) {
      if (ph) { ph = false; clearTimeout(tm); inert(false); d.classList.add("srazu"); d.classList.remove("est", "uhod"); const z = $(".zhmu", d); z && z.classList.remove("zhmu"); tm = setTimeout(() => { d.classList.remove("srazu"); d.sbros(); }, 30); return false; }
      if (zhdu) { zhdu = false; if (after) { const f = after; after = null; f(); } else istoriya(); return true; }
      if (on) { api.zakr(e.hasUAVisualTransition); return true; }
      if (history.state && history.state.find) { istoriya(); return true; }
      return false;
    }};
  $(".zakr", d).onclick = () => api.zakr();
  document.addEventListener("pointerdown", e => { if (on && !e.target.closest(".list")) api.zakr(); });
  // nothing moves under the search; pulling the list takes the keyboard away so more rows show
  for (const n of ["touchmove", "wheel"]) d.addEventListener(n, e => { if (!pan.contains(e.target)) e.preventDefault(); }, {passive: false});
  pan.addEventListener("touchmove", () => { if (document.activeElement === i) i.blur(); }, {passive: true});
  addEventListener("pageshow", e => { if (e.persisted && d.classList.contains("est")) { on = true; api.zakr(true); } });
  if (NAITI) o.ryad(); else waiting.push(o.ryad);
  return api;
}
// the sheet is made and filled when the finger comes down, so that the tap has nothing left to lay out
$$(".lupa").forEach(a => a.addEventListener("pointerdown", () => { if (!LIST) { LIST = list(); cargar(); } }));
$$(".lupa").forEach(a => a.addEventListener("click", e => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); (LIST ??= list()).otkr(a); }));
if (BAR) { poisk(BAR); }

/* ---------- the reference page ---------- */
const Ref = {sel: () => H.dataset.t, vyb() {}, menyat() {}, svetTo() {}};
if (REF) (() => {
  let SEL = H.dataset.t, S = null, anchor = null;
  const NIGHT = () => DARK();
  const mkSvet = () => {
    if (S) S.destroy(); const host = $("#svet1"), dpr = devicePixelRatio || 1;
    const K = M ? Math.min(CW / 370, LOW ? 1.06 : 9) : 800 / 370 * SH, R0 = LOW ? 26 : Math.min(48 * K, 62), HS = LOW ? 74 : Math.round(R0 * 2.41);
    host.style.height = M ? HS + "px" : "";
    S = Svet(host, M ? {r: R0, y0: LOW ? 35 : HS * .49, h: HS, px: x => W / 2 + (x - 185) * K, S: Math.min(2, dpr), night: NIGHT(), rezk: 0}
      : {r: 48 * K * .77, y0: 176, h: 400, px: x => (x - 185) * .84 * K + 705 * SH, S: Math.min(2, devicePixelRatio || 1.5), night: NIGHT(), rezk: 1});
  };
  // the other tenses are drawn one by one when the page is free
  const warm = () => {
    const R = S, q = KEYS.filter(t => t !== SEL), idle = window.requestIdleCallback || (f => setTimeout(f, 60));
    const next = () => { const t = q.shift(); if (!t || S !== R) return; idle(() => R.build(t).then(next)); };
    R.build(SEL).then(next);
  };
  const caption = t => { const p = $(`.imena [data-t=${t}]`); return p ? $("b", p).textContent + ". " + p.lastChild.textContent : ""; };
  const vyb = (t, q = {}) => {
    SEL = t; H.dataset.t = t;
    if (q.luz !== 0) S.set(t, q);
    $$(".t1 thead th[data-t] button").forEach(b => b.setAttribute("aria-pressed", b.closest("th").dataset.t === t));
    $$(".names a").forEach(a => a.dataset.t === t ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
    if (M && q.skaz) $("#skaz").textContent = caption(t);
    store("vk", {v: VERB, t});
  };
  const menyat = t => { if (t === SEL) return; vyb(t, {tiho: TIHO(), skaz: 1}); history.replaceState(history.state, "", location.pathname + "?t=" + ID[t]); };
  Object.assign(Ref, {sel: () => SEL, vyb, menyat, svetTo: (t, wait) => setTimeout(() => { if (S.t !== t) S.set(t); }, wait)});
  // sections: the height follows the words, the pictures are drawn when they are within two screens
  const bandH = () => $$(".band").forEach(b => { b.style.height = ""; if (M) return; const x = $(".tx", b); b.style.height = Math.max(b.offsetHeight, x.offsetTop + x.offsetHeight + 44) + "px"; });
  const BAND = {pret: [470, 3.6, 225], pres: [760, 3.89, 205], fut: [450, 3.6, 215], past: [380, 2.5, 170], impf: [400, 2.5, 170], perf: [530, 2.5, 200]};
  const cvDraw = sec => {
    const ph = $("i.cv", sec); if (!ph) return; const night = DARK(); let o;
    if (sec.classList.contains("next")) {
      const kt = sec.dataset.t, n = M ? Math.min(W / 370, 1.25) : 3.89 * SH, K = M ? CW / 370 : W / 370, h = M ? 430 : 520;
      o = {w: W, h, k: n, x0: 0, y0: M ? 84 : 215, S: M ? 2 : 1.5, night: true, card: "#0D1A24", f0: 70, f1: 126, sh: [{id: kt, t: "krug", x: ((M ? (W - CW) / 2 : 0) + (M && kt === "pres" ? 185 : 64) * K) / n, o: 1, b: .3}]};
    } else {
      const t = sec.dataset.t, [bh, k0, y0] = BAND[t], K = W / 370, k = k0 * SH;
      o = {w: W, h: Math.min(bh, 450), k, x0: 0, y0, S: 1.5, night, card: night ? "#0D1A24" : "#FCFDFE", f0: 70, f1: 126, ft: 1, sh: SVET_SH[t].map(s => ({...s, id: t, x: s.x * K / k, ...(s.x2 ? {x2: s.x2 * K / k} : {})}))};
    }
    const c = document.createElement("canvas"); c.className = "cv"; c.setAttribute("aria-hidden", "true"); c.style.height = o.h + "px"; ph.replaceWith(c); SvetFull(c, o);
  };
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); cvDraw(e.target); } }), {rootMargin: "200% 0px"});
  const cvReset = () => $$(".band,.next").forEach(sec => {
    const c = $("canvas.cv", sec); if (c) { const i = document.createElement("i"); i.className = "cv"; i.setAttribute("aria-hidden", "true"); c.replaceWith(i); }
    io.unobserve(sec); if (!(M && sec.classList.contains("band"))) io.observe(sec);
  });
  // a click on a column: copying is more important than choosing, so a double click, a drag, a click with a key or over a selection change nothing
  const stolbec = tab => {
    let dn, tm; const tolko = t => $$("[data-t],tbody th", tab).forEach(c => c.classList.toggle("nevyd", !!t && c.dataset.t !== t));
    document.addEventListener("pointerdown", e => { clearTimeout(tm); const c = tab.contains(e.target) && e.target.closest("tbody [data-t]"); if (e.button) return; dn = c && {x: e.clientX, y: e.clientY, t: c.dataset.t, bylo: !getSelection().isCollapsed}; tolko(dn && dn.t); }, true);
    document.addEventListener("keydown", e => { if (e.key === "a" && (e.metaKey || e.ctrlKey)) tolko(); });
    tab.addEventListener("click", e => {
      if (!dn || dn.bylo || e.detail > 1 || e.shiftKey || e.metaKey || e.ctrlKey || e.altKey || Math.hypot(e.clientX - dn.x, e.clientY - dn.y) > 4 || !getSelection().isCollapsed || !e.target.closest("tbody [data-t]")) return;
      const t = dn.t; tm = setTimeout(() => menyat(t), 250);
    });
  };
  const toRule = t => {
    history.replaceState({...history.state, y: scrollY}, ""); history.pushState({}, "", "#" + ID[t]);
    vt(() => { vyb(t, {srazu: 1}); const b = $(`.band[data-t=${t}]`); scrollTo(0, b.getBoundingClientRect().top + scrollY - 24); const h = $("h2", b); h.tabIndex = -1; h.focus({preventScroll: true}); });
  };
  const toTop = t => {
    history.replaceState({...history.state, y: scrollY}, ""); history.pushState({}, "", "?t=" + ID[t]);
    vt(() => { vyb(t, {srazu: 1}); scrollTo(0, 0); const h = $("h1"); h.tabIndex = -1; h.focus({preventScroll: true}); });
  };
  const markAnchor = () => {
    if (scrollY <= 40) { anchor = null; return; } let z, dy;
    for (const s of [".h1", ...KEYS.map(t => `.band[data-t=${t}]`), ".nizh", ".next", ".app", ".more", "footer"]) { const e = $(s); if (!e) continue; const r = e.getBoundingClientRect(); if (!r.width && !r.height) continue; if (r.top <= 120) { z = s; dy = r.top; } }
    anchor = z && {z, dy};
  };

  // ---- start ----
  const hist = nav === "back_forward" || nav === "reload", fromQuiz = /\/verbisto\/quiz\//.test(document.referrer), vk = stored("vk");
  const hash = KOF[location.hash.slice(1)];
  mkSvet();
  const open = !TIHO() && !M && !hist && !fromQuiz;
  // coming from another verb's page: the light starts where it stood there and travels to this tense
  const was = !hist && !fromQuiz && vk && vk.t && vk.v !== VERB && vk.go && Date.now() - vk.go < 20000 && /\/verbisto\/conjugation\//.test(document.referrer) ? vk.t : null;
  if (was && was !== SEL && !TIHO()) { S.set(was, {srazu: 1}); S.build(SEL).then(() => setTimeout(() => { if (S.t === was) S.set(SEL); }, 160)); vyb(SEL, {srazu: 1, luz: 0}); }
  else { vyb(SEL, {srazu: 1, focus: open ? 0 : 1}); if (open) S.build(SEL, true).then(() => setTimeout(() => { if (S.t === SEL) S.set(SEL, {}); }, 120)); }
  warm();
  const tab = $(".t1"); if (tab) { stolbec(tab); $$("th[data-t] button", tab).forEach(b => b.addEventListener("click", () => menyat(b.closest("th").dataset.t))); }
  $$(".names a").forEach(a => a.addEventListener("click", e => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); menyat(KOF[a.hash.slice(1)]); }));
  $$(".t1 tfoot a").forEach(a => a.addEventListener("click", e => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button || M) return; e.preventDefault(); toRule(KOF[a.hash.slice(1)]); }));
  $$(".pr .up").forEach(a => a.addEventListener("click", e => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); toTop(KOF[new URL(a.href).searchParams.get("t")]); }));
  bandH(); cvReset();
  if (hist && history.state && history.state.y) scrollTo(0, history.state.y);
  else if (hash && location.hash && !M) { const b = $(`.band[data-t=${hash}]`); scrollTo(0, b.getBoundingClientRect().top + scrollY - 24); const h = $("h2", b); h.tabIndex = -1; h.focus({preventScroll: true}); }
  document.fonts && document.fonts.ready.then(() => { bandH(); });
  addEventListener("popstate", e => {
    if (LIST && LIST.pop(e)) return;
    const t = KOF[location.hash.slice(1)] || KOF[new URLSearchParams(location.search).get("t")] || "pres", y = e.state && e.state.y;
    vt(() => { vyb(t, {srazu: 1}); scrollTo(0, y || 0); });
  });
  addEventListener("pagehide", () => history.replaceState({...history.state, y: scrollY}, ""));
  let ticking = false; addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; markAnchor(); }); } }, {passive: true});
  // the window changed its width (not its height: on a phone the address bar moves the height by itself): everything is placed again, the words and the place stay
  let rt, w0 = H.clientWidth;
  addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => {
    if (H.clientWidth === w0) return; w0 = H.clientWidth;
    const a = anchor; razmer(); if (!M && LIST && LIST.on) LIST.zakr(true);
    if (BAR) $("input", BAR).placeholder = holder();
    if (a) { const m = /band\[data-t=(\w+)\]/.exec(a.z); if (m) SEL = m[1]; }
    mkSvet(); vyb(SEL, {srazu: 1, luz: 1}); window.vkF(); bandH(); cvReset(); warm();
    if (a) { let z = a.z; if (/^\.band/.test(z) && M) z = ".nizh"; else if (z === ".nizh" && !M) z = `.band[data-t=${SEL}]`; const e = $(z); if (e) scrollTo(0, scrollY + e.getBoundingClientRect().top - a.dy); } else scrollTo(0, 0);
    markAnchor();
  }, 120); });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { mkSvet(); vyb(SEL, {srazu: 1}); warm(); cvReset(); });
})();
})();
