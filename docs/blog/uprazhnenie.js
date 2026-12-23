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
        say(it, (it.querySelector(".say") ? "" : '<i>' + esc(it.dataset.ask) + "</i>") + '<span><span class="bad">' + esc(it.dataset.acc && bare(got) === bare(right) ? it.dataset.acc : verdict(got, right, parts)) + '</span> <span class="rt">Right: <b>' + it.dataset.show + "</b></span></span>" + (it.querySelector(".say") ? ' <button type="button">Type it again</button>' : ""));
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

  // ".steps": tasks one by one, read from the rows of the table the reader sees without JS (and at the end).
  // data-j of a row: q = what to say, h = buttons, ok = [numbers of the right ones], f = what each button gives ([text it makes, comment] or comment),
  // many = several to tap, then Check: yes / miss (not all found); f then holds the comments for wrong taps
  document.querySelectorAll(".steps").forEach(function (box) {
    var rows = [].slice.call(box.querySelectorAll("tr[data-j]")), fin = box.querySelector(".fin"), hint = box.querySelector(".vp-h"), again = box.querySelector(".again"), at = 0;
    var ui = document.createElement("div");
    ui.innerHTML = '<p class="ask" tabindex="-1"></p><div class="opts" role="group"></div><p class="out" role="status"></p><button type="button" class="go chk">Check</button><button type="button" class="go nxt"></button>';
    fin.before(ui);
    var ask = ui.children[0], opts = ui.children[1], out = ui.children[2], chk = ui.children[3], next = ui.children[4];
    function show(focus) {
      var j = JSON.parse(rows[at].dataset.j), bs, last = at === rows.length - 1;
      ui.hidden = hint.hidden = false; fin.hidden = true; next.hidden = true; chk.hidden = !j.many;
      out.textContent = ""; opts.className = "opts"; opts.innerHTML = j.h;
      ask.innerHTML = "<small>" + (rows.length > 1 ? at + 1 + " of " + rows.length + (box.dataset.ask ? " · " : "") : "") + (box.dataset.ask || "") + "</small>" + j.q;
      opts.setAttribute("aria-label", ask.textContent);
      bs = [].slice.call(opts.querySelectorAll("button"));
      next.textContent = last ? box.dataset.end : "Next";
      function say(i, right) {
        var f = j.f[i], made = Array.isArray(f);
        out.innerHTML = (made ? '<span class="wr">' + f[0] + "</span>" : "") + (right ? "<b>Yes.</b> " : "") + (made ? f[1] : f);
      }
      function result(right) { opts.classList.toggle("no", !right && !j.many); next.hidden = !right; chk.hidden = right || !j.many; }
      bs.forEach(function (b, i) {
        b.type = "button"; b.setAttribute("aria-pressed", false);
        b.onclick = function () {
          if (j.many) {
            if (!next.hidden) return; // solved: the answer stays as it is
            b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") !== "true"); b.classList.remove("bad"); out.textContent = ""; return;
          }
          bs.forEach(function (x) { x.setAttribute("aria-pressed", x === b); });
          result(j.ok.indexOf(i) >= 0); say(i, j.ok.indexOf(i) >= 0);
        };
      });
      chk.onclick = function () {
        var on = bs.map(function (b, i) { return b.getAttribute("aria-pressed") === "true" ? i : -1; }).filter(function (i) { return i >= 0; });
        var wrong = on.filter(function (i) { return j.ok.indexOf(i) < 0; });
        bs.forEach(function (b, i) { b.classList.toggle("bad", wrong.indexOf(i) >= 0); });
        if (!on.length) return (out.textContent = "Tap at least one first.");
        if (wrong.length) { result(false); return say(wrong[0]); }
        var all = on.length === j.ok.length;
        result(all); out.innerHTML = all ? "<b>Yes.</b> " + j.yes : j.miss;
        if (all) next.focus({ preventScroll: true });
      };
      if (focus) ask.focus({ preventScroll: true });
    }
    next.onclick = function () {
      if (++at < rows.length) return show(true);
      ui.hidden = hint.hidden = true; fin.hidden = false; fin.focus({ preventScroll: true });
    };
    again.hidden = false;
    again.onclick = function () { at = 0; show(true); };
    show();
  });
})();

// A game with its own script (.play): the line about the app goes above "Start again" and shows only while the last task is solved
document.querySelectorAll(".posle").forEach(function (p) {
  var play = document.querySelector(".vp .play"), next = play && play.querySelector(".nxt"), row = next;
  if (!next) return;
  while (row.parentNode !== play) row = row.parentNode;
  play.insertBefore(p, row);
  new MutationObserver(function () {
    var end = next.textContent === "Start again" && !next.classList.contains("wait");
    if (p.hidden !== end) return;
    p.hidden = !end;
    if (end) next.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }).observe(next, { childList: true, attributes: true, attributeFilter: ["class"] });
});
