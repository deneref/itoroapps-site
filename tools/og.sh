#!/bin/sh
# Link-preview images: docs/blog/<slug>/og.jpg (1200x630) from each article's cover.
# Needs the local server: python3 -m http.server 8766 --bind 127.0.0.1 -d docs
# and the shot tool from the app repo: ~/vosotros-site/design/instrumenty/cdp.mjs
cd "$(dirname "$0")/.." || exit 1
CDP=${CDP:-$HOME/vosotros-site/design/instrumenty/cdp.mjs}
for d in docs/blog/*/; do
  s=$(basename "$d")
  node "$CDP" js "http://127.0.0.1:8766/blog/$s/" 1200 630 "$d/og.jpg" \
    "document.documentElement.classList.add('og'); new Promise(r=>setTimeout(r,500))" 1 >/dev/null && echo "$d""og.jpg"
done
