#!/bin/sh
# Link-preview images: docs/blog/<slug>/og.jpg (1200x630) from each article's cover.
# Usage: tools/og.sh [slug ...]   (no slugs = every article)
# Needs a local server on docs/: python3 -m http.server 8766 --bind 127.0.0.1 -d docs   (BASE overrides the address)
# and the shot tool from the app repo: ~/vosotros-site/design/instrumenty/cdp.mjs
cd "$(dirname "$0")/.." || exit 1
CDP=${CDP:-$HOME/vosotros-site/design/instrumenty/cdp.mjs}
BASE=${BASE:-http://127.0.0.1:8766}
[ $# -gt 0 ] || set -- $(cd docs/blog && ls -d */ | tr -d /)
st=0
for s in "$@"; do
  d=docs/blog/$s
  node "$CDP" js "$BASE/blog/$s/" 1200 630 "$d/og.jpg" \
    "document.documentElement.classList.add('og'); new Promise(r=>setTimeout(r,500))" 1 >/dev/null && [ -s "$d/og.jpg" ] && echo "$d/og.jpg" || { echo "og failed: $s" >&2; st=1; }
done
exit $st
