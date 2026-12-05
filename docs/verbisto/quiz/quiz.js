// Verb quiz: type the form, see which part went wrong. Data: #quiz-data (tools/kvizy.py).
(function () {
  var box = document.getElementById("quiz");
  var raw = document.getElementById("quiz-data");
  if (!box || !raw) return;
  var D = JSON.parse(raw.textContent);
  var ROUND = 12;
  var on = {}, vos = true, queue = [], i = 0, wrong = [], answered = false;
  D.tenses.forEach(function (t) { on[t.id] = true; });

  var esc = function (s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var norm = function (s) { return s.trim().toLowerCase().replace(/\s+/g, " "); };
  var bare = function (s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, ""); };
  // mark what differs between two strings: shared start and shared end stay plain
  function marks(a, b) {
    var p = 0, s = 0;
    while (p < a.length && p < b.length && a[p] === b[p]) p++;
    while (s < a.length - p && s < b.length - p && a[a.length - 1 - s] === b[b.length - 1 - s]) s++;
    var m = function (x) { return esc(x.slice(0, p)) + "<mark>" + esc(x.slice(p, x.length - s) || " ") + "</mark>" + esc(x.slice(x.length - s)); };
    return [m(a), m(b)];
  }
  function shuffle(a) { for (var k = a.length - 1; k > 0; k--) { var j = Math.floor(Math.random() * (k + 1)), t = a[k]; a[k] = a[j]; a[j] = t; } return a; }

  function setup() {
    var chips = D.tenses.map(function (t) {
      return '<label class="chip"><input type="checkbox" data-t="' + t.id + '"' + (on[t.id] ? " checked" : "") + "> " + esc(t.name) + "</label>";
    }).join("");
    box.innerHTML =
      '<p class="q-k">Quiz · ' + ROUND + " questions</p>" +
      '<div class="chips" role="group" aria-label="Tenses">' + chips + "</div>" +
      '<label class="chip vos"><input type="checkbox" id="q-vos"' + (vos ? " checked" : "") + "> Include vosotros</label>" +
      '<button type="button" class="q-go" id="q-start">Start</button>';
    box.querySelectorAll("[data-t]").forEach(function (c) { c.onchange = function () { on[c.dataset.t] = c.checked; }; });
    box.querySelector("#q-vos").onchange = function () { vos = this.checked; };
    box.querySelector("#q-start").onclick = function () { start(null); };
  }

  function start(only) {
    var pool = [];
    if (only) pool = only;
    else D.tenses.forEach(function (t) {
      if (on[t.id]) t.forms.forEach(function (f, p) { if (vos || p !== 4) pool.push({ t: t, p: p }); });
    });
    if (!pool.length) return;
    queue = shuffle(pool.slice()).slice(0, ROUND); i = 0; wrong = [];
    ask();
  }

  function ask() {
    var q = queue[i]; answered = false;
    box.innerHTML =
      '<p class="q-k">' + (i + 1) + " / " + queue.length + " · " + esc(q.t.name) + "</p>" +
      '<p class="q-task"><span class="q-p" lang="es">' + esc(D.persons[q.p]) + '</span> <span class="q-v" lang="es">' + esc(D.verb) + "</span></p>" +
      '<form id="q-f" autocomplete="off"><input id="q-in" lang="es" autocapitalize="off" autocorrect="off" spellcheck="false" aria-label="Your answer">' +
      '<div class="keys">' + "áéíóúñü".split("").map(function (c) { return '<button type="button" tabindex="-1">' + c + "</button>"; }).join("") + "</div>" +
      '<button class="q-go" id="q-btn">Check</button></form><div id="q-out" aria-live="polite"></div>';
    var inp = box.querySelector("#q-in");
    box.querySelectorAll(".keys button").forEach(function (b) {
      b.onmousedown = function (ev) { ev.preventDefault(); };
      b.onclick = function () {
        var s = inp.selectionStart, e = inp.selectionEnd;
        inp.value = inp.value.slice(0, s) + b.textContent + inp.value.slice(e);
        inp.setSelectionRange(s + 1, s + 1); inp.focus();
      };
    });
    box.querySelector("#q-f").onsubmit = function (ev) {
      ev.preventDefault();
      if (answered) return next();
      if (!norm(inp.value)) return inp.focus();
      check(inp.value);
    };
    inp.focus({ preventScroll: i === 0 });
  }

  function check(val) {
    var q = queue[i], right = q.t.forms[q.p], got = norm(val), out = box.querySelector("#q-out");
    answered = true;
    box.querySelector("#q-in").readOnly = true;
    box.querySelector("#q-btn").textContent = i + 1 < queue.length ? "Next" : "Results";
    if (got === right) { out.innerHTML = '<p class="ok">Right: <b lang="es">' + esc(right) + "</b></p>"; return; }
    wrong.push(q);
    var m = marks(got, right);
    var what = bare(got) === bare(right) ? "Only the accent mark is off." : "The marked part is off.";
    out.innerHTML =
      '<p class="no">' + what + "</p>" +
      '<p class="cmp"><span>You typed</span><b lang="es" class="yours">' + m[0] + "</b></p>" +
      '<p class="cmp"><span>Right</span><b lang="es">' + m[1] + "</b></p>" +
      '<p class="why">' + esc(q.t.rule) + "</p>";
  }

  function next() {
    if (++i < queue.length) return ask();
    var n = queue.length, ok = n - wrong.length;
    box.innerHTML =
      '<p class="q-k">Result</p><p class="q-score">' + ok + " / " + n + "</p>" +
      (wrong.length ? '<ul class="q-miss">' + wrong.map(function (q) {
        return '<li><span>' + esc(q.t.name) + " · " + esc(D.persons[q.p]) + '</span> <b lang="es">' + esc(q.t.forms[q.p]) + "</b></li>";
      }).join("") + "</ul>" : '<p class="ok">No mistakes.</p>') +
      '<div class="q-end">' + (wrong.length ? '<button type="button" class="q-go" id="q-again">Retry the mistakes</button>' : "") +
      '<button type="button" class="q-alt" id="q-new">New round</button></div>' +
      '<p class="q-app">The app does this every day: it brings back the forms you get wrong until they stick. <a href="#app">Verbisto ↓</a></p>';
    var a = box.querySelector("#q-again");
    if (a) a.onclick = function () { start(wrong.slice()); };
    box.querySelector("#q-new").onclick = setup;
  }

  setup();
})();
