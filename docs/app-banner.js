// "Get the app" strip on iPhone and iPad, in every browser: Safari, the in-app browsers of
// Instagram, Threads, Facebook, Telegram, Chrome and the rest. One banner everywhere instead of
// Apple's Smart App Banner, which only real Safari shows (not in-app browsers, not Safari View Controller).
// Usage: <script src="/app-banner.js?v=2" data-app="<App Store id>" defer></script>
(function () {
  var ua = navigator.userAgent;
  var ios = /iPhone|iPod|iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var me = document.currentScript;
  var id = me && me.getAttribute("data-app");
  if (!ios || !id) return;
  var apps = {
    "6836263523": ["Verbisto", "Spanish verbs, as Spain speaks", "/verbisto/img/ikonka-120.png"],
    "6820599112": ["léxito", "Spain Spanish dictionary", "/lexito/img/icon.webp"]
  };
  var a = apps[id];
  if (!a) return;
  var key = "appbanner-" + id;
  try { if (localStorage.getItem(key)) return; } catch (e) {}
  // Apple takes 30 characters at most: the common part of long addresses is shortened, the rest is cut at a word
  var ct = "site-banner" + location.pathname.replace(/\/+$/, "").replace(/^\/verbisto\/conjugation(?=\/|$)/, "/conj").replace(/^\/blog\/(?=.)/, "/").replace(/[^a-z0-9]+/gi, "-");
  if (ct.length > 30) ct = ct.slice(0, 31).replace(/-[^-]*$/, "");
  var href = "https://apps.apple.com/app/apple-store/id" + id + "?pt=129550662&ct=" + ct + "&mt=8";
  var st = document.createElement("style");
  st.textContent =
    ".appbn{display:flex;align-items:center;gap:12px;padding:10px 12px 10px 8px;background:var(--appbn-bg);color:var(--appbn-fg);" +
    "font:14px/1.25 -apple-system,system-ui,sans-serif;border-bottom:1px solid color-mix(in srgb,var(--appbn-fg) 12%,transparent);position:relative;z-index:50}" +
    ".appbn img{width:44px;height:44px;border-radius:10px;flex:none}.appbn div{flex:1;min-width:0}" +
    ".appbn b{display:block;font-weight:600}.appbn small{display:block;opacity:.62;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
    ".appbn a{flex:none;background:#0a84ff;color:#fff;text-decoration:none;font-weight:600;padding:7px 16px;border-radius:999px}" +
    ".appbn button{flex:none;border:0;background:none;color:inherit;opacity:.5;font-size:20px;line-height:1;padding:4px 6px;margin:0}";
  var bn = document.createElement("div");
  bn.className = "appbn";
  bn.innerHTML = '<button type="button" aria-label="Close">×</button><img alt=""><div><b></b><small></small></div><a>Get</a>';
  bn.querySelector("img").src = a[2];
  bn.querySelector("b").textContent = a[0];
  bn.querySelector("small").textContent = a[1];
  bn.querySelector("a").href = href;
  bn.querySelector("button").onclick = function () {
    bn.remove();
    try { localStorage.setItem(key, "1"); } catch (e) {}
  };
  // colours of whatever the page shows at its very top (léxito: the red hero band; blog: the paper)
  var clear = function (c) { return /rgba\(.*,\s*0\)|transparent/.test(c); };
  var el = document.elementFromPoint(innerWidth / 2, 1);
  while (el && el !== document.documentElement && clear(getComputedStyle(el).backgroundColor)) el = el.parentElement;
  var cs = getComputedStyle(el || document.documentElement), bg = cs.backgroundColor;
  if (clear(bg)) bg = matchMedia("(prefers-color-scheme: dark)").matches ? "#1c1c1e" : "#fff";
  bn.style.setProperty("--appbn-bg", bg);
  bn.style.setProperty("--appbn-fg", cs.color);
  document.head.appendChild(st);
  document.body.insertBefore(bn, document.body.firstChild);
})();

// Which network the visitor came from: a link with utm_source=threads (instagram, pinterest, x and so on) gives every App Store
// link on the page, the strip above included, ct=threads, so App Store Connect shows each network as one campaign, for each app.
// Kept in sessionStorage until the tab closes, so the next pages know it too; nothing is sent anywhere. Any other source: links stay
// as they are. Outside the strip's function: that one returns early off iPhone, once closed, and on pages without data-app.
(function () {
  var m = /[?&]utm_source=([^&#]+)/.exec(location.search), s = m ? m[1].toLowerCase().replace(/^www\./, "").replace(/\.(com|net|app)$/, "") : "";
  s = { twitter: "x", bsky: "bluesky" }[s] || (/^ig(_|$)/.test(s) ? "instagram" : s);  // Instagram's own mark is ig, ig_...
  // the Pinterest profile strips the mark from our link, but a click there still says where it came from (22.12.2026, on the web)
  if (!m && /^https?:\/\/([a-z-]+\.)*(pinterest\.[a-z.]+|pin\.it)(\/|$)/.test(document.referrer)) s = "pinterest";
  try { if (s) sessionStorage.setItem("utm-source", s); else s = sessionStorage.getItem("utm-source"); } catch (e) {}
  if (!/^(pinterest|threads|instagram|x|bluesky|tiktok|youtube|reddit|facebook|telegram|linkedin|chatgpt)$/.test(s)) return;
  document.querySelectorAll('a[href*="apps.apple.com"]').forEach(function (a) {
    var u = new URL(a.href); u.searchParams.set("ct", s); a.href = u.href;
  });
})();
