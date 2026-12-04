// "Get the app" strip for iPhone browsers where Apple's Smart App Banner never shows
// (Instagram, Facebook, Threads, Chrome, Firefox and other in-app or non-Safari browsers).
// Reads the page's <meta name="apple-itunes-app">; real Safari is left to Apple's own banner.
(function () {
  var ua = navigator.userAgent;
  var ios = /iPhone|iPod/.test(ua) || (/iPad|Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var safari = /Safari\//.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS|OPT\/|GSA\/|YaBrowser|DuckDuckGo|Instagram|FBAN|FBAV|Barcelona|Line\//.test(ua);
  var meta = document.querySelector('meta[name="apple-itunes-app"]');
  if (!ios || safari || !meta) return;
  var id = (meta.content.match(/app-id=(\d+)/) || [])[1];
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
    ".appbn{display:flex;align-items:center;gap:12px;padding:10px 12px 10px 8px;background:#f2f1ee;color:#1b1a18;" +
    "font:14px/1.25 -apple-system,system-ui,sans-serif;border-bottom:1px solid rgba(0,0,0,.08);position:relative;z-index:50}" +
    ".appbn img{width:44px;height:44px;border-radius:10px;flex:none}.appbn div{flex:1;min-width:0}" +
    ".appbn b{display:block;font-weight:600}.appbn small{display:block;color:#6d6a64;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
    ".appbn a{flex:none;background:#0a84ff;color:#fff;text-decoration:none;font-weight:600;padding:7px 16px;border-radius:999px}" +
    ".appbn button{flex:none;border:0;background:none;color:#8a867f;font-size:20px;line-height:1;padding:4px 6px;margin:0}" +
    "@media (prefers-color-scheme:dark){.appbn{background:#1f1e1c;color:#f2f1ee;border-color:rgba(255,255,255,.08)}.appbn small{color:#a19d96}}";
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
  document.head.appendChild(st);
  document.body.insertBefore(bn, document.body.firstChild);
})();
