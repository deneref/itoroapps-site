# itoroapps.com

Static site of itoroapps: app pages, privacy policies and support for léxito and Verbisto, and the aviso legal.
GitHub Pages from `main` / `/docs`, custom domain `itoroapps.com` (`docs/CNAME`), HTTPS by GitHub.
No scripts, cookies, analytics or external requests — so no cookie banner.

| URL | File | Used by |
|---|---|---|
| `/lexito/` | `docs/lexito/index.html` | App Store Marketing URL |
| `/lexito/privacy/` | `docs/lexito/privacy/index.html` | App Store Privacy Policy URL, app settings, paywall |
| `/lexito/support/` | `docs/lexito/support/index.html` | App Store Support URL |
| `/lexito/terms/` | `docs/lexito/terms/index.html` | paywall, store description |
| `/verbisto/` (EN), `/verbisto/ru/` | `docs/verbisto/index.html`, `docs/verbisto/ru/index.html` | Verbisto: App Store Marketing URL |
| `/verbisto/[ru/]privacy/`, `/verbisto/[ru/]support/` | `docs/verbisto/…/index.html` | Verbisto: App Store Privacy / Support URL |
| `/blog/`, `/blog/<slug>/` | built by `python3 -I tools/blog.py` from `blog/*.md` (do not edit the HTML) | blog; the build rewrites the blog lines of `docs/sitemap.xml` (lastmod = `izmeneno` or `data`, set `izmeneno` only for real edits) and `docs/blog/feed.xml`; `tools/vykladka.py` adds each new article to `docs/llms.txt` |
| `/about/` | `docs/about/index.html` | who we are, how the blog is written |
| `/legal/` | `docs/legal/index.html` | footer of every page (LSSI art. 10) |
| `/meticulo/…` | redirect pages (`meta refresh` + `canonical`) | builds 1.0–1.0.3 open these forever — never delete |

Rules
- Policy text changes first here, then the app release; bump «Last updated» in the same change.
- Contact mailbox on every page: `lexito@itoroapps.com` (owner 21.11.2026; the app sends feedback there too, FIX-139).
- iPhone mock-ups in `docs/lexito/img/*.webp` are screenshots flattened into Apple's iPhone 17 Pro bezel
  (Apple Design Resources licence: mock-up depictions only — never commit the bare bezel PNG).
  Re-made with `bin/landing_bezel.swift` in the app repo.
- Requisites `{{OWNER_*}}` are filled once by `bin/legal_site.py` in the app repo.
- Spec, decisions and history: app repo `docs/legal/README.md`, TASK-20, TASK-22.

Search engines (owner 24.11.2026: one setup for both apps)
- `docs/robots.txt` lists two sitemaps: `docs/sitemap.xml` (home, léxito, legal — hand-written; add new léxito pages here) and `/verbisto/sitemap.xml` (generated).
- Home page: JSON-LD Organization `#org` + both apps — to add once the new home page lands.
- IndexNow key `docs/93833476d0c3446e3902c664fc65b705.txt` sits at the root, so one request may list pages of both apps.
- Never index `/meticulo/` (redirect stubs) — keep them out of sitemaps.

Local preview: `python3 -m http.server 8766 --bind 127.0.0.1 --directory docs`.

Verbisto
- `docs/verbisto/` is generated, BUT since 30.11.2026 the live pages are ahead of the source (texts 535ea9c, site menu, lowercase header,
  no RU/EN switch, ?ct= pass-through were edited here by hand): do not run `sobrat.py` until `cerstys/verb` design/ catches up, or it will undo them.
  Usually generated — Source and build: repo `cerstys/verb`, `python3 -I design/instrumenty/sobrat.py`
  (writes this folder from the accepted design; images → WebP, font subset, SEO, sitemap, llms.txt, IndexNow key).
- Old `verbisto.itoroapps.com/*.html` pages are redirect stubs in `cerstys/verb` — keep them (App Store metadata links).

Blog: how an article gets to the site (owner 30.11.2026)
- The repo is public, so drafts never enter git: they live in `blog/chernoviki/<slug>.md` on this Mac only
  (excluded in `.git/info/exclude` and `.gitignore`). Published articles are `blog/<slug>.md` in git.
- Fields. Texts: `zagolovok`, `opisanie`, body, `## Sources`, `status`, `data`, `izmeneno`. Landing (texts may fill them too): `tema`,
  `prilozhenie`, `oblozhka`, `oblozhka_podpis`, `oblozhka_karta`. Fact-check fields (`istochniki`, `flagi`, `zhanr`, `ploshchadka`) stay in
  the file and are never shown. Full list and markup: the docstring of `tools/blog.py`.
- Status: `на одобрение` (draft) → `одобрено` + `data: YYYY-MM-DD` (owner approved, release day set) → `опубликовано` (set by the script
  on the day; never set it by hand in a draft). A published article may link only to published ones; the build stops otherwise.

Publishing (tools/vykladka.py — read its docstring)
1. Texts put `blog/chernoviki/<slug>.md` (`на одобрение`) and tell landing.
2. Landing: `python3 -I tools/vykladka.py proverka <slug>` → frames in `blog/chernoviki/kadry/<slug>/` + fingerprint `<slug>.proveno`;
   look at the frames (desktop/phone, light/dark), fix layout if needed, show the owner.
   After pushing a change to `blog.css` or `blog.py`: `proverka` with no slugs re-checks every checked draft whose text did not change.
3. Owner approves; texts set `status: одобрено`, `data: YYYY-MM-DD`, and the day in the schedule.
4. Every day at 9:00 and 14:00 launchd runs `vykladka.py segodnya`: approved drafts whose day has come and whose page still matches the fingerprint
   are built in a throwaway worktree of origin/main, pushed, marked «запушено» → «вышла» in the schedule (with the Threads link), sent to
   IndexNow; the drafts are deleted. Anything wrong → a macOS notification + `~/Library/Logs/itoroapps-vykladka.log`; nothing half-done goes out.
   Changing text, `blog.py` or `blog.css` after a check means a new `proverka`, otherwise that article waits.
   Forward links (an article that should link to one coming out later): the link stays out of the draft; it goes in
   `blog/chernoviki/doveski.json` and the script adds it to the published article on the day the target comes out (docstring).
5. A Threads post with the link goes out only after «вышла». GSC «Запросить индексирование» is optional (sitemap and RSS are submitted).
- launchd: `~/Library/LaunchAgents/com.itoroapps.vykladka.plist` runs a copy at `~/Library/Application Support/itoroapps/vykladka.py`
  (so the working copy may sit on any branch). After editing the script: commit, push, copy it there again.
- The script pushes to main on its own, so this working copy falls behind: `git pull` before editing `blog/`; a conflict in `docs/`
  is resolved by re-running `tools/blog.py`, never by hand.
- Shots and link-preview images: `tools/og.sh` and `tools/cdp.mjs` (headless Chrome; a copy of the one in the app repo).
Shared files (folder `~/Library/Application Support/Claude/side-session-notes/local_f6b2232e-ca44-4d05-a946-56e6db9c95c3/`):
`blog-grafik.md` — release schedule (texts keep it, the script marks «запушено»/«вышла»); `fakty-prilozheniy.md` — what is true about
léxito and Verbisto (both read it; changed only on the owner's word).
