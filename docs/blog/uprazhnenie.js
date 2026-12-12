// "Type it yourself" inside an article (blog/uprazhneniya/<slug>.html): a gap is checked part by part, as in the Verbisto quiz.
// ponytail: span, cut, verdict, typeAccents are copied from /verbisto/quiz/quiz.js; move them to one shared file if a third page needs them.
(function () {
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var norm = function (s) { return s.trim().toLowerCase().replace(/\s+/g, " ").replace(/[.?!]$/, ""); };
  var bare = function (s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, ""); };
  var MARK = { a: "á", e: "é", i: "í", o: "ó", u: "ú", n: "ñ" };
  var WAVE = '<svg viewBox="0 0 120 8" preserveAspectRatio="none" aria-hidden="true"><path d="M0 4 Q 5 0 10 4 T 20 4 T 30 4 T 40 4 T 50 4 T 60 4 T 70 4 T 80 4 T 90 4 T 100 4 T 110 4 T 120 4"/></svg>';
  function span(a, b) {
    var p = 0, s = 0;
    while (p < a.length && p < b.length && a[p] === b[p]) p++;
    while (s < a.length - p && s < b.length - p && a[a.length - 1 - s] === b[b.length - 1 - s]) s++;
    return [p, s];
  }
  function cut(x, p, s) {
    var mid = x.slice(p, x.length - s);
    return esc(x.slice(0, p)) + '<span class="miss' + (mid ? "" : " gap") + '">' + esc(mid) + WAVE + "</span>" + esc(x.slice(x.length - s));
  }
  // which part is off: parts = [[text, name, hint?], …] that join into the right answer
  function verdict(got, right, parts) {
    if (bare(got) === bare(right)) return "Only the accent mark is off.";
    var ps = span(got, right), a = ps[0], b = Math.max(a + 1, right.length - ps[1]), at = 0, hit = [];
    parts.forEach(function (pt) { var e = at + pt[0].length; if (a < e && b > at) hit.push(pt); at = e; });
    for (var k = 0; k < hit.length; k++) if (hit[k][2]) return hit[k][2];
    var n = hit.map(function (pt) { return pt[1]; });
    return "The " + n.join(" and the ") + (n.length > 1 ? " are" : " is") + " off.";
  }
  function typeAccents(inp) {
    inp.addEventListener("input", function () { // a' → á, as in the quiz
      var c = inp.selectionStart, ch = inp.value[c - 2];
      if (inp.value[c - 1] === "'" && ch && MARK[ch]) { inp.value = inp.value.slice(0, c - 2) + MARK[ch] + inp.value.slice(c); inp.setSelectionRange(c - 1, c - 1); }
    });
  }

  document.querySelectorAll(".vp").forEach(function (vp) {
    var items = [].slice.call(vp.querySelectorAll("[data-a]")), end = vp.querySelector(".end");
    function nextFrom(it) {
      var k = items.indexOf(it);
      for (var j = 1; j <= items.length; j++) { var n = items[(k + j) % items.length]; if (!n.dataset.done) return n; }
    }
    function input(it) {
      var slot = it.querySelector(".slot");
      slot.innerHTML = '<input lang="es" autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="done" aria-label="' + esc(it.dataset.ask) + '">';
      var inp = slot.firstChild; typeAccents(inp);
      if (it.dataset.tail) slot.insertAdjacentHTML("beforeend", '<span class="tail">' + esc(it.dataset.tail) + "</span>"); // the ending is given, the reader types what goes before it
      inp.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); if (norm(inp.value)) check(it, inp.value); } });
      return inp;
    }
    function say(it, html) {
      var own = it.querySelector(".say");
      if (own) return (own.innerHTML = html);
      it.dataset.msg = html; // in a table: one line per mistake
      end.innerHTML = items.filter(function (x) { return x.dataset.msg; }).map(function (x) { return '<span class="m">' + x.dataset.msg + "</span>"; }).join("");
    }
    function check(it, val, shown, quiet) {
      var got = norm(val), tl = it.dataset.tail;
      if (tl && got.length > tl.length && got.slice(-tl.length) === tl) got = got.slice(0, -tl.length);
      var right = it.dataset.a, parts = JSON.parse(it.dataset.p), slot = it.querySelector(".slot");
      var alt = it.dataset.alt && got === it.dataset.alt;
      if (shown || got === right || alt) {
        it.dataset.done = 1; delete it.dataset.err;
        slot.innerHTML = '<span class="shown r">' + (alt ? esc(it.dataset.alt) : it.dataset.show) + "</span>";
        say(it, (alt ? esc(it.dataset.altsay) : it.dataset.lab) || "");
      } else {
        var ps = span(got, right);
        it.dataset.err = 1;
        slot.innerHTML = '<span class="shown" title="Type it again">' + cut(got, ps[0], ps[1]) + (tl ? '<span class="tail">' + esc(tl) + "</span>" : "") + "</span>";
        say(it, (it.querySelector(".say") ? "" : '<i>' + esc(it.dataset.ask) + "</i>") + '<span><span class="bad">' + esc(verdict(got, right, parts)) + '</span> <span class="rt">Right: <b>' + it.dataset.show + "</b></span></span>" + (it.querySelector(".say") ? ' <button type="button">Type it again</button>' : ""));
        var again = function () { delete it.dataset.err; input(it).focus(); say(it, ""); };
        if (it.querySelector(".say button")) it.querySelector(".say button").onclick = again;
        slot.firstChild.onclick = again;
      }
      var left = items.filter(function (x) { return !x.dataset.done; });
      if (!left.length && vp.dataset.done) (end || vp.querySelector(".fin")).innerHTML = vp.dataset.done;
      var n = (got === right || shown) && !quiet ? nextFrom(it) : null;
      if (n) { var f = n.querySelector("input"); if (f) f.focus({ preventScroll: true }); }
    }
    items.forEach(function (it) {
      input(it);
      if (it.dataset.given) check(it, "", true, true); // a sample: this form is already on the cover
      var s = it.querySelector(".show");
      if (s) s.onclick = function () { check(it, "", true); };
    });
    var all = vp.querySelector(".showall");
    if (all) all.onclick = function () { items.forEach(function (it) { if (!it.dataset.done) check(it, "", true); }); };
  });

  // while the exercise is on screen the contents list must not give the answer away
  var toc = document.querySelector(".toc"), vps = document.querySelectorAll(".vp");
  if (toc && vps.length && "IntersectionObserver" in window) {
    var seen = new Set();
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { e.isIntersecting ? seen.add(e.target) : seen.delete(e.target); }); toc.classList.toggle("hush", seen.size > 0); });
    vps.forEach(function (v) { io.observe(v); });
  }
})();
