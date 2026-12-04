// "Get the app" strip on iPhone and iPad, in every browser: Safari, the in-app browsers of
// Instagram, Threads, Facebook, Telegram, Chrome and the rest. One banner everywhere instead of
// Apple's Smart App Banner, which only real Safari shows (not in-app browsers, not Safari View Controller).
// Usage: <script src="/app-banner.js" data-app="<App Store id>" defer></script>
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
  var ct = "site-banner" + location.pathname.replace(/\/+$/, "").replace(/[^a-z0-9]+/gi, "-");
  var href = "https://apps.apple.com/app/apple-store/id" + id + "?pt=129550662&ct=" + ct.slice(0, 40) + "&mt=8";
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
  var cs = getComputedStyle(document.body);  // the page's own paper and ink, in its current theme
  var bg = cs.backgroundColor;
  if (/rgba\(.*,\s*0\)|transparent/.test(bg)) bg = getComputedStyle(document.documentElement).backgroundColor;
  if (/rgba\(.*,\s*0\)|transparent/.test(bg)) bg = matchMedia("(prefers-color-scheme: dark)").matches ? "#1c1c1e" : "#fff";
  bn.style.setProperty("--appbn-bg", bg);
  bn.style.setProperty("--appbn-fg", cs.color);
  document.head.appendChild(st);
  document.body.insertBefore(bn, document.body.firstChild);
})();
