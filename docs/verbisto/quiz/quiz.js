// Verb quiz in Verbisto's look: type the form, see which part is off. Data: #quiz-data (tools/kvizy.py).
(function () {
  var box = document.getElementById("quiz");
  var raw = document.getElementById("quiz-data");
  if (!box || !raw) return;
  var D = JSON.parse(raw.textContent);
  var ROUND = 12;
  var on = {}, vos = true, queue = [], i = 0, wrong = [], res = [], streak = 0, best = 0, answered = false;
  D.tenses.forEach(function (t) { on[t.id] = true; });

  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var norm = function (s) { return s.trim().toLowerCase().replace(/\s+/g, " "); };
  var bare = function (s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, ""); };
  var WAVE = '<svg viewBox="0 0 120 8" preserveAspectRatio="none" aria-hidden="true"><path d="M0 4 Q 5 0 10 4 T 20 4 T 30 4 T 40 4 T 50 4 T 60 4 T 70 4 T 80 4 T 90 4 T 100 4 T 110 4 T 120 4"/></svg>';
  var wrap = box.parentNode, still = matchMedia("(prefers-reduced-motion: reduce)");
  var EASE = "cubic-bezier(0.23,1,0.32,1)";
  // change what the box shows without a jump: keep the old height, draw, then glide to the new one
  function swap(draw) {
    var h0 = box.offsetHeight;
    draw();
    var h1 = box.offsetHeight;
    if (still.matches || !box.animate || Math.abs(h1 - h0) < 2) return;
    box.style.overflow = "hidden";
    box.animate([{ height: h0 + "px" }, { height: h1 + "px" }], { duration: 460, easing: "cubic-bezier(0.32,0.72,0,1)" }).onfinish = function () { box.style.overflow = ""; };
  }
  function tint(id) { wrap.className = "qwrap" + (id ? " tc-" + id : ""); } // the light behind the card takes the tense's colour
  var MARK = { a: "á", e: "é", i: "í", o: "ó", u: "ú", n: "ñ", "ú": "ü" };
  var NEXT = { a: "á", e: "é", i: "í", o: "ó", u: "ú", n: "ñ", "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "ü", "ü": "u", "ñ": "n" }; // the key cycles
  function shuffle(a) { for (var k = a.length - 1; k > 0; k--) { var j = Math.floor(Math.random() * (k + 1)), t = a[k]; a[k] = a[j]; a[j] = t; } return a; }
  function span(a, b) { // shared start and end of two strings
    var p = 0, s = 0;
    while (p < a.length && p < b.length && a[p] === b[p]) p++;
    while (s < a.length - p && s < b.length - p && a[a.length - 1 - s] === b[b.length - 1 - s]) s++;
    return [p, s];
  }
  function cut(x, p, s, cls) {
    var mid = x.slice(p, x.length - s);
    return esc(x.slice(0, p)) + (mid ? '<span class="' + cls + '">' + esc(mid) + (cls === "miss" ? WAVE : "") + "</span>" : '<span class="' + cls + ' gap">' + WAVE + "</span>") + esc(x.slice(x.length - s));
  }
  // which part is off, the way the app says it
  function verdict(got, right, end) {
    if (bare(got) === bare(right)) return "Only the accent mark is off.";
    if (right.indexOf(" ") > 0) {
      if (got.indexOf(" ") < 0) return "This tense takes two words: haber and the participle.";
      var r = right.split(" "), g = got.split(" ");
      var partOk = g[g.length - 1] === r[r.length - 1], helpOk = g.slice(0, -1).join(" ") === r.slice(0, -1).join(" ");
      if (partOk && !helpOk) return "The helper verb is off.";
      if (helpOk && !partOk) return "The participle is off.";
      return "The helper verb and the participle are off.";
    }
    var ps = span(got, right), b = right.length - end;
    if (!end) return "The marked part is off.";
    if (ps[0] >= b) return "The ending is off.";
    if (right.length - ps[1] <= b) return "The stem is off.";
    return "The stem and the ending are off.";
  }
  function withEnd(f, n) { return n ? esc(f.slice(0, f.length - n)) + "<b>" + esc(f.slice(f.length - n)) + "</b>" : esc(f); }

  function setup() {
    tint(); swap(function () {
    box.className = "quiz";
    box.innerHTML =
      '<p class="q-k">Quiz · ' + ROUND + " questions · free</p>" +
      '<h2 class="q-h">How well do you know <em lang="es">' + esc(D.verb) + "</em>?</h2>" +
      '<p class="q-ghost" aria-hidden="true" lang="es">' + esc(D.tenses[0].forms[4]) + '<i class="caret"></i></p>' +
      '<div class="q-pills" role="group" aria-label="Tenses">' + D.tenses.map(function (t) {
        return '<button type="button" class="pill tc-' + t.id + '" data-t="' + t.id + '" aria-pressed="' + !!on[t.id] + '">' + t.sign + esc(t.es) + "</button>";
      }).join("") + "</div>" +
      '<div class="q-pills"><button type="button" class="pill vos" id="q-vos" aria-pressed="' + vos + '">vosotros</button><span class="q-hint">the Spain form, “you all”</span></div>' +
      '<button type="button" class="q-go" id="q-start">Start</button>' +
      '<ol class="q-how"><li><span><b>Pick the tenses.</b> All are on; tap one to leave it out.</span></li>' +
      "<li><span><b>Type the form</b> for the person on the card. For an accent, tap ´ or type ' after the letter.</span></li>" +
      "<li><span><b>Miss one?</b> You see which part is off, the rule and verbs built the same way. The tables below the quiz have every form.</span></li></ol>";
    box.querySelectorAll("[data-t]").forEach(function (b) {
      b.onclick = function () { on[b.dataset.t] = !on[b.dataset.t]; b.setAttribute("aria-pressed", on[b.dataset.t]); };
    });
    box.querySelector("#q-vos").onclick = function () { vos = !vos; this.setAttribute("aria-pressed", vos); };
    box.querySelector("#q-start").onclick = function () { start(null, true); };
    });
  }

  function start(only, scroll) {
    var pool = only || [];
    if (!only) D.tenses.forEach(function (t) {
      if (on[t.id]) t.forms.forEach(function (f, p) { if (vos || p !== 4) pool.push({ t: t, p: p }); });
    });
    if (!pool.length) return;
    queue = shuffle(pool.slice()).slice(0, ROUND); i = 0; wrong = []; res = []; streak = 0; best = 0;
    ask();
    if (scroll) box.scrollIntoView({ block: "start", behavior: "smooth" });
  }

  function bar() {
    var s = "";
    for (var k = 0; k < queue.length; k++) s += '<i class="' + (res[k] === true ? "ok" : res[k] === false ? "no" : k === i ? "now" : "") + '"></i>';
    return '<div class="q-top"><button type="button" class="q-x" id="q-x" aria-label="Stop the quiz">×</button><div class="q-bar">' + s +
      '</div><span class="q-n">' + (i + 1) + "/" + queue.length + "</span>" +
      (streak > 1 ? '<span class="q-streak">' + streak + " in a row</span>" : "") + "</div>";
  }

  function paint() { // update the kept bar in place
    var top = box.querySelector(".q-top");
    if (!top) return;
    top.querySelectorAll(".q-bar i").forEach(function (c, k) { c.className = res[k] === true ? "ok" : res[k] === false ? "no" : k === i ? "now" : ""; });
    top.querySelector(".q-n").textContent = (i + 1) + "/" + queue.length;
    var st = top.querySelector(".q-streak");
    if (streak > 1 && !st) top.insertAdjacentHTML("beforeend", '<span class="q-streak">' + streak + " in a row</span>");
    else if (streak > 1) st.textContent = streak + " in a row";
    else if (st) st.remove();
  }

  function ask() {
    var old = box.querySelector(".q-stage");
    if (old && answered && !still.matches && old.animate) { // fold the explanation away before the next card comes in
      answered = false;
      var fade = old.animate([{ opacity: 1 }, { opacity: 0, transform: "translateY(-4px)" }], { duration: 140, easing: "ease-in", fill: "forwards" });
      fade.onfinish = function () { ask(); fade.cancel(); }; // the stage is reused: drop the fade once the new card is in
      return;
    }
    var q = queue[i]; answered = false;
    tint(q.t.id);
    swap(function () {
    box.className = "quiz asking";
    if (!box.querySelector(".q-top")) { box.innerHTML = bar() + '<div class="q-stage"></div>'; box.querySelector("#q-x").onclick = setup; }
    else paint();
    box.querySelector(".q-stage").innerHTML =
      '<div class="q-card"><div class="q-chips"><span class="chip">' + esc(D.persons[q.p]) + '</span><span class="chip t tc-' + q.t.id + '">' + q.t.sign + esc(q.t.es) + "</span></div>" +
      '<p class="q-verb" lang="es">' + esc(D.verb) + '</p><p class="q-en">' + esc(D.en) + "</p>" +
      '<form id="q-f" autocomplete="off"><label class="q-lab" for="q-in">Your answer</label>' +
      '<div class="q-field"><input id="q-in" lang="es" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done"><div class="q-shown" id="q-shown"></div></div>' +
      '<div class="keys" id="q-keys"><button type="button" tabindex="-1" id="q-acc"><b>´</b>Accent the last letter</button><span>or type <kbd>\'</kbd> after it: <span lang="es">hacei\'s → hacéis</span>, <span lang="es">n\' → ñ</span></span></div>' +
      '<div id="q-out" aria-live="polite"></div>' +
      '<p class="q-tip">Enter checks the answer.</p>' +
      '<div class="q-acts"><button class="q-go" id="q-btn">Check</button></div></form></div>';
    });
    var inp = box.querySelector("#q-in");
    var acc = box.querySelector("#q-acc");
    acc.onmousedown = function (ev) { ev.preventDefault(); };
    acc.onclick = function () {
      var c = inp.selectionStart || inp.value.length, ch = inp.value[c - 1], to = ch && NEXT[ch];
      if (!to) { acc.classList.remove("nope"); void acc.offsetWidth; acc.classList.add("nope"); return inp.focus(); }
      inp.value = inp.value.slice(0, c - 1) + to + inp.value.slice(c);
      inp.setSelectionRange(c, c); inp.focus();
    };
    inp.oninput = function () { // a', e', n'… become á, é, ñ as you type
      var c = inp.selectionStart, ch = inp.value[c - 2];
      if (inp.value[c - 1] === "'" && ch && MARK[ch]) { inp.value = inp.value.slice(0, c - 2) + MARK[ch] + inp.value.slice(c); inp.setSelectionRange(c - 1, c - 1); }
    };
    box.querySelector("#q-f").onsubmit = function (ev) {
      ev.preventDefault();
      if (answered) return next();
      if (!norm(inp.value)) return inp.focus();
      check(inp.value);
    };
    if (i > 0 || document.activeElement === document.body) inp.focus({ preventScroll: true });
  }

  function check(val) {
    var q = queue[i], right = q.t.forms[q.p], got = norm(val), out = box.querySelector("#q-out"), card = box.querySelector(".q-card");
    var shown = box.querySelector("#q-shown"), ok = got === right;
    answered = true;
    swap(function () {
    res[i] = ok;
    box.querySelector("#q-keys").hidden = true;
    box.querySelector(".q-tip").hidden = true;
    box.classList.add(ok ? "right" : "wrong");
    var last = i + 1 >= queue.length;
    if (ok) {
      streak++; best = Math.max(best, streak);
      shown.innerHTML = '<span class="good">' + esc(right) + '</span><span class="tick" aria-hidden="true">✓</span>';
      out.innerHTML = '<p class="verdict ok">' + (streak > 2 ? streak + " in a row." : "Right.") + "</p>";
      box.querySelector(".q-acts").innerHTML = '<button class="q-go" id="q-btn">' + (last ? "See the result" : "Next") + "</button>";
    } else {
      streak = 0;
      wrong.push(q);
      var ps = span(got, right);
      shown.innerHTML = cut(got, ps[0], ps[1], "miss");
      var same = q.t.same.filter(function (m) { return m[1][q.p]; });
      out.innerHTML =
        '<p class="verdict">' + verdict(got, right, q.t.ends[q.p]) + "</p>" +
        '<div class="q-right"><span>Right form</span><b lang="es">' + cut(right, ps[0], ps[1], "fix") + "</b></div>" +
        '<div class="q-rule"><p class="q-lab"><svg viewBox="0 0 20 16" aria-hidden="true"><path d="M10 3C8 1.6 5 1.2 1.5 1.6v12C5 13.2 8 13.6 10 15m0-12c2-1.4 5-1.8 8.5-1.4v12c-3.5-.4-6.5 0-8.5 1.4m0-12v12"/></svg>Rule</p><p>' + esc(q.t.rule) + "</p></div>" +
        (same.length ? '<div class="q-same"><p class="q-lab">Built the same way · ' + esc(D.persons[q.p].split(" ")[0]) + "</p><div>" + same.map(function (m) {
          return '<p><small lang="es">' + esc(m[0]) + '</small><span lang="es">' + withEnd(m[1][q.p], q.t.ends[q.p]) + "</span></p>";
        }).join("") + "</div></div>" : "");
      box.querySelector(".q-acts").innerHTML =
        '<button class="q-go" id="q-btn">' + (last ? "See the result" : "Next") + '</button><button type="button" class="q-alt" id="q-again">Type it again</button>';
      box.querySelector("#q-again").onclick = function () { wrong.pop(); res[i] = undefined; ask(); };
      card.classList.remove("shake"); void card.offsetWidth; card.classList.add("shake");
    }
    paint();
    });
    box.querySelector("#q-btn").focus({ preventScroll: true });
    setTimeout(function () { // the explanation grew: bring the Next button into view, gently
      var r = box.querySelector("#q-btn").getBoundingClientRect();
      if (r.bottom > innerHeight) scrollBy({ top: r.bottom - innerHeight + 24, behavior: still.matches ? "auto" : "smooth" });
    }, 300);
  }

  function next() {
    if (++i < queue.length) return ask();
    var n = queue.length, ok = n - wrong.length, pct = Math.round(ok / n * 100);
    var by = {};
    queue.forEach(function (q, k) { var b = by[q.t.es] = by[q.t.es] || [0, 0]; b[1]++; if (res[k]) b[0]++; });
    tint();
    swap(function () {
    var say = pct === 100 ? "Every form right." : pct >= 75 ? "Nearly there." : pct >= 50 ? "Half of it is in." : "A good place to start.";
    box.className = "quiz done";
    box.innerHTML =
      '<p class="q-k">Result · ' + esc(D.verb) + "</p>" +
      '<div class="q-score"><div class="ring" style="--p:' + pct + '"><b>' + ok + "</b><span>of " + n + "</span></div><div><h2 class=\"q-h\">" + say + "</h2>" +
      (best > 2 ? '<p class="q-note">Best run: ' + best + " in a row.</p>" : "") + "</div></div>" +
      '<div class="q-tenses">' + Object.keys(by).map(function (k) {
        var id = D.tenses.filter(function (t) { return t.es === k; })[0].id;
        return '<p class="tc-' + id + '"><a href="#' + id + '">' + esc(k) + '</a><i style="--w:' + Math.round(by[k][0] / by[k][1] * 100) + '%"></i><b>' + by[k][0] + "/" + by[k][1] + "</b></p>";
      }).join("") + "</div>" +
      (wrong.length ? '<ul class="q-miss">' + wrong.map(function (q) {
        return '<li><a href="#' + q.t.id + '"><span>' + esc(D.persons[q.p].split(" ")[0]) + " · " + esc(q.t.es) + '</span><b lang="es">' + esc(q.t.forms[q.p]) + "</b></a></li>";
      }).join("") + "</ul>" : "") +
      '<div class="q-acts">' + (wrong.length ? '<button type="button" class="q-go" id="q-again">Retry the ' + wrong.length + " mistake" + (wrong.length > 1 ? "s" : "") + "</button>" : "") +
      '<button type="button" class="q-alt" id="q-new">New round</button></div>' +
      '<a class="q-app" href="#app"><img src="/verbisto/img/ikonka-120.png" alt="" width="44" height="44"><span><b>Keep it in Verbisto</b>The app brings back the forms you miss until they stick.</span><i aria-hidden="true">↓</i></a>';
    });
    var ring = box.querySelector(".ring");
    ring.style.setProperty("--p", 0);
    requestAnimationFrame(function () { requestAnimationFrame(function () { ring.style.setProperty("--p", pct); }); });
    var a = box.querySelector("#q-again");
    if (a) a.onclick = function () { start(wrong.slice()); };
    box.querySelector("#q-new").onclick = setup;
  }

  // "Practise the preterite" under a tense block: a round of that tense only
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a.t-try[data-t]");
    if (!a) return;
    ev.preventDefault();
    D.tenses.forEach(function (t) { on[t.id] = t.id === a.dataset.t; });
    setup();
    start(null, true);
  });

  setup();
})();
