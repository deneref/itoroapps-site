#!/usr/bin/env python3
"""Blog publishing on a schedule (agreed with the owner 30.11.2026).

Drafts live in blog/chernoviki/<slug>.md, excluded from git via .git/info/exclude (the repo is public: drafts must not
be online early). launchd runs a copy of this file from ~/Library/Application Support/itoroapps/ with VYKLADKA_REPO set,
so the shared working copy may sit on any branch; all building happens in a throwaway worktree of origin/main.

  python3 -I tools/vykladka.py proverka <slug> [...]
      Builds the draft as if published (other drafts are added as published too, so links between them pass), shoots
      desktop/phone light/dark frames into blog/chernoviki/kadry/<slug>/, writes blog/chernoviki/<slug>.proveno —
      the fingerprint of the checked page: header, cover, pictures and body + blog.css, without the date and without the
      "Keep reading" cards. Look at the frames before the owner approves.
      The .proveno also keeps a hash of the text: if an approved draft's text changed since its last check, proverka
      says so (the owner has not seen that version).

  python3 -I tools/vykladka.py proverka
      No slugs: re-checks every draft that has a .proveno and whose text did not change (after a push of blog.css or
      blog.py every fingerprint is stale). Drafts whose text changed are only listed.

  python3 -I tools/vykladka.py segodnya [--proba]
      launchd: 9:00 and 14:00 (a second chance if the Mac slept or had no network; re-running is harmless). Publishes drafts with "status: одобрено…" and data <= today (Europe/Madrid) whose fingerprint still matches.
      A bad article (no check, changed after the check, links to an unpublished one) is left out and reported; the rest
      go out. Schedule: «запушено» right after push, «вышла» once the URL opens (re-checked on later runs); IndexNow after.
      Every problem is a macOS notification and a line in ~/Library/Logs/itoroapps-vykladka.log.
      --proba: everything except the real push (git push --dry-run), IndexNow, the schedule and deleting drafts.

  Pictures and exercise of a draft: blog/chernoviki/kartinki/<slug>/lamina-640.webp, lamina-1200.webp, uprazhnenie.html
      (copied to docs/blog/<slug>/ and blog/uprazhneniya/<slug>.html when the draft is built).

  Forward links: blog/chernoviki/doveski.json, a list of
      {"cel": slug, "statya": slug, "abzac": "start of a paragraph", "dobavit": " text appended to that paragraph"}
      {"cel": slug, "statya": slug, "pered": "## Sources", "dobavit": "a new paragraph before that block"}
      A dovesok is added to the published article "statya" (and its izmeneno set to today) by the first run that
      publishes something while both "cel" and "statya" are on the site; it goes out in that run's commit. An anchor that
      is no longer there: notification, the dovesok is dropped, the target still goes out.
"""
import fcntl, hashlib, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, time, urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(os.environ.get("VYKLADKA_REPO") or Path(__file__).resolve().parent.parent)
DRAFTS = REPO / "blog" / "chernoviki"
SITE = "https://itoroapps.com"
GRAFIK = Path.home() / "Library/Application Support/Claude/side-session-notes/local_f6b2232e-ca44-4d05-a946-56e6db9c95c3/blog-grafik.md"
LOG = Path.home() / "Library/Logs/itoroapps-vykladka.log"
INDEXNOW_KEY = "93833476d0c3446e3902c664fc65b705"
DOVESKI = DRAFTS / "doveski.json"
ENV = {k: v for k, v in os.environ.items() if k != "BLOG_DOCS"}
ENV["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:" + os.environ.get("PATH", "")
MADRID = ZoneInfo("Europe/Madrid")


class Stop(Exception):
    pass


def log(msg):
    line = f"{datetime.now(MADRID):%Y-%m-%d %H:%M} {msg}"
    print(line)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def notify(msg):
    log("NOTIFY " + msg)
    # text goes in as an argument, never into the script: no quoting problems, no injection
    subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "itoroapps · блог"',
                    "-e", "end run", msg if len(msg) <= 250 else msg[:70] + " … " + msg[-170:]], env=ENV, capture_output=True)


def run(cmd, cwd, timeout=600, **kw):
    try:
        r = subprocess.run(cmd, cwd=cwd, env={**ENV, **kw.pop("env", {})}, capture_output=True, text=True, timeout=timeout, **kw)
    except subprocess.TimeoutExpired:
        raise Stop(f"{' '.join(map(str, cmd))[:80]} — не уложилось в {timeout} с")
    if r.returncode:
        raise Stop(f"{' '.join(map(str, cmd))[:80]} → {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout


def fetch():
    for i in range(5):                      # right after wake-up the network may not be there yet
        try:
            return run(["git", "fetch", "-q", "origin"], REPO, timeout=120)
        except Stop:
            if i == 4:
                raise
            time.sleep(30)


def meta_of(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    pairs = (l.split(":", 1) for l in (m.group(1).splitlines() if m else []) if ":" in l)
    return {k.strip(): v.strip() for k, v in pairs}


def as_published(text):
    return re.sub(r"(?m)^status:.*$", "status: опубликовано", text, count=1)


def text_hash(text):
    """The draft without its status and data lines: what the owner reads."""
    return hashlib.sha256(re.sub(r"(?m)^(status|data):.*\n", "", text).encode()).hexdigest()


def bad_meta(m):
    """What would make blog.py fail on this draft (and so stop everyone's build), or None."""
    for k in ("zagolovok", "opisanie"):
        if not m.get(k):
            return f"нет поля {k}"
    for k in ("data", "izmeneno"):
        if k in m:
            try:
                ok = re.fullmatch(r"\d{4}-\d{2}-\d{2}", m[k]) and date.fromisoformat(m[k])
            except ValueError:
                ok = False
            if not ok:
                return f"неверная дата {k}: {m[k]}"
    return None


def fingerprint(docs, slug):
    page = (docs / "blog" / slug / "index.html").read_text(encoding="utf-8")
    core = page[page.index('<header class="head">'):page.index("</main>")]
    core = re.sub(r"<time[^>]*>.*?</time>", "", core)          # the date is set at approval, not checked
    pics = b"".join(f.read_bytes() for f in sorted((docs / "blog" / slug).glob("lamina-*.webp")))
    return hashlib.sha256(core.encode() + (docs / "blog" / "blog.css").read_bytes() + pics).hexdigest()


class Worktree:
    """A throwaway checkout of origin/main: the shared working copy (where the sessions work) is never touched."""
    def __enter__(self):
        subprocess.run(["git", "worktree", "prune"], cwd=REPO, env=ENV, capture_output=True)
        self.path = Path(tempfile.mkdtemp(prefix="vykladka-"))
        run(["git", "worktree", "add", "--detach", str(self.path), "origin/main"], REPO)
        return self.path

    def __exit__(self, *a):
        subprocess.run(["git", "worktree", "remove", "--force", str(self.path)], cwd=REPO, env=ENV, capture_output=True)
        shutil.rmtree(self.path, ignore_errors=True)


class Server:
    def __init__(self, docs):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]; s.close()
        self.p = subprocess.Popen([sys.executable, "-I", "-m", "http.server", str(self.port), "--bind", "127.0.0.1", "-d", str(docs)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.base = f"http://127.0.0.1:{self.port}"
        for _ in range(50):
            try:
                urllib.request.urlopen(self.base + "/", timeout=1); break
            except OSError:
                time.sleep(0.1)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.p.terminate()


def extras(wt, slug, drop=False):
    """The draft's files from blog/chernoviki/kartinki/<slug>/: lamina-640.webp, lamina-1200.webp (cover), uprazhnenie.html."""
    for f in (DRAFTS / "kartinki" / slug).glob("*"):
        to = wt / "blog/uprazhneniya" / f"{slug}.html" if f.name == "uprazhnenie.html" else wt / "docs/blog" / slug / f.name
        if f.suffix not in (".webp", ".html"):
            continue
        if drop:
            to.unlink(missing_ok=True)
        else:
            to.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, to)
    if drop:                                    # a dropped article must not leave its page or pictures in the commit
        shutil.rmtree(wt / "docs/blog" / slug, ignore_errors=True)


def blog_build(wt):
    return run([sys.executable, "-I", "tools/blog.py"], wt)


def og(wt, slugs):
    start = time.time()
    with Server(wt / "docs") as srv:
        run(["sh", "tools/og.sh", *slugs], wt, env={"BASE": srv.base})
    stale = [s for s in slugs if not (wt / f"docs/blog/{s}/og.jpg").exists() or (wt / f"docs/blog/{s}/og.jpg").stat().st_mtime < start]
    if stale:
        raise Stop("картинка превью не снялась: " + ", ".join(stale))


def proverka(slugs):
    if not slugs:                               # blog.css / blog.py changed: re-check what was checked, same text only
        for pv in sorted(DRAFTS.glob("*.proveno")):
            d = pv.with_suffix(".md")
            old = pv.read_text(encoding="utf-8").split("\n")
            if d.exists() and len(old) > 2 and old[2] == text_hash(d.read_text(encoding="utf-8")):
                slugs.append(d.stem)
            elif d.exists():
                log(f"proverka: {d.stem} — текст изменился после проверки (или проверка без хеша текста): "
                    f"нужна proverka {d.stem} и кадры владельцу")
        if not slugs:
            return log("proverka: перепроверять нечего")
    fetch()
    for slug in slugs:
        draft = DRAFTS / f"{slug}.md"
        if not draft.exists():
            raise Stop(f"нет черновика {draft}")
        text = draft.read_text(encoding="utf-8")
        meta = meta_of(text)
        if bad := bad_meta(meta):
            raise Stop(f"{slug}: {bad}")
        pv = draft.with_suffix(".proveno")
        old = pv.read_text(encoding="utf-8").split("\n") if pv.exists() else []
        if meta.get("status", "").startswith("одобрено") and len(old) > 2 and old[2] and old[2] != text_hash(text):
            log(f"proverka {slug}: одобренный текст изменился с прошлой проверки — владелец этой версии не видел")
        with Worktree() as wt:
            for d in DRAFTS.glob("*.md"):       # every draft as published: links between drafts pass; the real day checks again
                t = text if d == draft else d.read_text(encoding="utf-8")
                if d == draft or not bad_meta(meta_of(t)):      # an unfinished draft must not break this check
                    (wt / "blog" / d.name).write_text(as_published(t), encoding="utf-8")
                    extras(wt, d.stem)
            blog_build(wt)
            og(wt, [slug])
            fp = fingerprint(wt / "docs", slug)
            out = DRAFTS / "kadry" / slug
            shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
            shutil.copy(wt / "docs/blog" / slug / "og.jpg", out / "og.jpg")
            with Server(wt / "docs") as srv:
                url = f"{srv.base}/blog/{slug}/"
                for w, h in ((1440, 900), (390, 844)):
                    for pos in ("0", "p0.25", "p0.5", "p0.75", "p1"):
                        for dark in ("", "1"):
                            run(["node", "tools/cdp.mjs", "shot", url, str(w), str(h), str(out / f"{w}{'d' if dark else ''}-{pos}.jpg"), pos, "1", "1200"],
                                wt, timeout=120, env={"DARK": dark} if dark else {})
        pv.write_text(f"{fp}\n{datetime.now(MADRID):%Y-%m-%d %H:%M}\n{text_hash(text)}\n", encoding="utf-8")
        log(f"proverka {slug}: отпечаток {fp[:12]}, кадры {out}")


def llms_add(wt, slug, meta):
    p = wt / "docs/llms.txt"
    lines = p.read_text(encoding="utf-8").split("\n")
    url = f"{SITE}/blog/{slug}/"
    if any(url in l for l in lines):
        return
    one = lambda s: " ".join(s.split())
    start = lines.index("## Blog")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    last = max((i for i in range(start, end) if lines[i].startswith("- [")), default=start + 2)
    lines.insert(last + 1, f"- [{one(meta['zagolovok'])}]({url}): {one(meta['opisanie'])}")
    p.write_text("\n".join(lines), encoding="utf-8")


def grafik(slug, day, status):
    if not GRAFIK.exists():
        return notify(f"нет графика: отметьте «{status}» для {slug} вручную")
    lines = GRAFIK.read_text(encoding="utf-8").split("\n")
    link = f"{SITE}/blog/{slug}/?utm_source=threads" if status == "вышла" else ""
    hit = [i for i, l in enumerate(lines) if re.match(rf"\|[^|]*\|\s*{re.escape(slug)}\s*\|", l)]
    if hit:
        num = lines[hit[0]].split("|")[1].strip()
        lines[hit[0]] = f"| {num} | {slug} | {day} | {status} | {link} |"
    else:
        last = max((i for i, l in enumerate(lines) if l.startswith("|")), default=len(lines) - 1)
        lines.insert(last + 1, f"| ? | {slug} | {day} | {status} | {link} |")
    GRAFIK.write_text("\n".join(lines), encoding="utf-8")


def pushed_waiting():
    """Rows marked «запушено» by an earlier run: (slug, day)."""
    if not GRAFIK.exists():
        return []
    return [(c[2].strip(), c[3].strip()) for c in (l.split("|") for l in GRAFIK.read_text(encoding="utf-8").split("\n"))
            if len(c) > 5 and c[4].strip() == "запушено"]


def is_live(url, minutes):
    for _ in range(max(1, minutes * 6)):
        try:
            if urllib.request.urlopen(url + f"?v={int(time.time())}", timeout=10).status == 200:
                return True
        except OSError:
            pass
        time.sleep(10)
    return False


def indexnow(urls):
    try:
        req = urllib.request.Request("https://api.indexnow.org/indexnow", method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"},
                                     data=json.dumps({"host": "itoroapps.com", "key": INDEXNOW_KEY,
                                                      "keyLocation": f"{SITE}/{INDEXNOW_KEY}.txt", "urlList": urls}).encode())
        urllib.request.urlopen(req, timeout=30)
    except OSError as e:
        notify(f"IndexNow не принял: {e}")


def finish_live(items, minutes):
    """items: (slug, day). Marks «вышла» and pings IndexNow for the ones that open; returns the rest."""
    up = [(s, d) for s, d in items if is_live(f"{SITE}/blog/{s}/", minutes)]
    for s, d in up:
        grafik(s, d, "вышла")
    if up:
        indexnow([f"{SITE}/blog/"] + [f"{SITE}/blog/{s}/" for s, _ in up])
        notify("вышла: " + ", ".join(s for s, _ in up))
    return [x for x in items if x not in up]


def dovesok(text, d, today):
    """The published article with the dovesok added and izmeneno = today; None if the anchor is gone."""
    key = d.get("abzac") or d.get("pered") or ""
    blocks = text.split("\n\n")
    i = next((i for i, b in enumerate(blocks) if i and key and b.lstrip("\n").startswith(key)), None)
    if i is None:
        return None
    if "abzac" in d:
        blocks[i] = blocks[i].rstrip("\n") + d["dobavit"]
    else:
        blocks.insert(i, d["dobavit"])
    text = "\n\n".join(blocks)
    if re.search(r"(?m)^izmeneno:", text):
        return re.sub(r"(?m)^izmeneno:.*$", f"izmeneno: {today}", text, count=1)
    return re.sub(r"(?m)^(data:.*)$", lambda m: m.group(1) + f"\nizmeneno: {today}", text, count=1)


def segodnya(proba):
    today = datetime.now(MADRID).date().isoformat()
    if not proba:                               # an earlier run pushed but the page was not open yet
        late = finish_live(pushed_waiting(), 1)
        for s, d in late:
            notify(f"{s} запушена {d}, но до сих пор не открывается")
    ready, problems = [], []
    for d in sorted(DRAFTS.glob("*.md")):
        text = d.read_text(encoding="utf-8")
        meta = meta_of(text)
        st = meta.get("status", "")
        if st.startswith("опубликовано"):
            problems.append(f"{d.stem}: в черновиках со статусом «опубликовано» — для выхода нужен «одобрено»")
        elif not st.startswith("одобрено"):
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta.get("data", "")) and meta["data"] <= today:
                problems.append(f"{d.stem}: день выхода наступил, а статус «{st[:30]}» (нужен «одобрено»)")
            continue
        if not st.startswith("одобрено"):
            continue
        if "data" not in meta:
            problems.append(f"{d.stem}: одобрена без даты"); continue
        if bad := bad_meta(meta):              # blog.py would fail on it and take the whole day down
            problems.append(f"{d.stem}: {bad}"); continue
        if meta["data"] > today:
            continue
        pv = d.with_suffix(".proveno")
        if not pv.exists():
            problems.append(f"{d.stem}: не проверена (нет .proveno)"); continue
        ready.append(dict(path=d, slug=d.stem, raw=text, text=as_published(text), meta=meta, fp=pv.read_text().split()[0]))
    if not ready:
        for p in problems:
            notify("не выходит " + p)
        return log(f"segodnya {today}: выходить нечему")
    doveski = json.loads(DOVESKI.read_text(encoding="utf-8")) if DOVESKI.exists() else []
    for attempt in range(3):                    # a manual push may land meanwhile: start again from the new origin/main
        fetch()
        if attempt == 0 and run(["git", "show", "origin/main:tools/vykladka.py"], REPO) != Path(__file__).read_text(encoding="utf-8"):
            notify("копия скрипта для launchd не совпадает с tools/vykladka.py в main — обнови копию")
        with Worktree() as wt:
            out = []
            for a in ready:                     # already on the site (an earlier run pushed, then failed): just finish it
                live_file = wt / "blog" / f"{a['slug']}.md"
                if live_file.exists():
                    if live_file.read_text(encoding="utf-8") == a["text"]:
                        a["done"] = True
                    else:
                        problems.append(f"{a['slug']}: на сайте уже другая версия этой статьи")
                        out.append(a)
            ready = [a for a in ready if a not in out]
            todo = [a for a in ready if not a.get("done")]
            while todo:                         # drop articles that break the build or changed after the check
                for a in todo:
                    (wt / "blog" / f"{a['slug']}.md").write_text(a["text"], encoding="utf-8")
                    extras(wt, a["slug"])
                try:
                    blog_build(wt)
                except Stop as e:
                    culprits = [a for a in todo if re.search(rf"(?:^|[ ,:]){re.escape(a['slug'])} →", str(e))]
                    if not culprits:
                        raise
                    for a in culprits:
                        problems.append(f"{a['slug']}: ссылается на невышедшую статью")
                        (wt / "blog" / f"{a['slug']}.md").unlink(); extras(wt, a["slug"], drop=True)
                    todo = [a for a in todo if a not in culprits]
                    continue
                bad = [a for a in todo if fingerprint(wt / "docs", a["slug"]) != a["fp"]]
                if not bad:
                    break
                for a in bad:
                    problems.append(f"{a['slug']}: страница изменилась после проверки, нужна новая proverka")
                    (wt / "blog" / f"{a['slug']}.md").unlink(); extras(wt, a["slug"], drop=True)
                todo = [a for a in todo if a not in bad]
            ready = [a for a in ready if a.get("done") or a in todo]
            slugs = [a["slug"] for a in todo]
            used, added = [], []                # forward links whose target and article are both on the site now
            for d in doveski:
                art = wt / "blog" / f"{d['statya']}.md"
                if not (art.exists() and (wt / "blog" / f"{d['cel']}.md").exists()):
                    continue
                used.append(d)
                new = dovesok(art.read_text(encoding="utf-8"), d, today)
                if new is None:
                    problems.append(f"довесок в {d['statya']} (ссылка на {d['cel']}): якоря «{d.get('abzac') or d.get('pered')}» нет, "
                                    f"вставить вручную: {d['dobavit'].strip()}")
                else:
                    art.write_text(new, encoding="utf-8"); added.append(d["statya"])
            if added:
                try:
                    blog_build(wt)
                except Stop as e:
                    run(["git", "checkout", "--", *(f"blog/{s}.md" for s in added)], wt)
                    blog_build(wt)
                    problems.append(f"довески в {', '.join(added)} не собрались, вставить вручную ({str(e)[-120:]})")
                    added = []
            if slugs or added:
                if slugs:
                    og(wt, slugs)
                for a in todo:
                    llms_add(wt, a["slug"], a["meta"])
                run(["git", "add", "-A", "blog", "docs"], wt)
                msg = ("Блог: вышла " + ", ".join(slugs) if slugs else "Блог:") + \
                      (f"; ссылки на новые статьи в {', '.join(added)}" if added else "") + " (автовыкладка по графику)"
                run(["git", "-c", "user.name=itoroapps vykladka", "-c", "user.email=hello@itoroapps.com",
                     "commit", "-q", "-m", msg], wt)
                try:
                    run(["git", "push", *(["--dry-run"] if proba else []), "origin", "HEAD:main"], wt, timeout=180)
                except Stop:
                    if attempt == 2:
                        raise
                    time.sleep(30)
                    continue
            break
    for p in problems:
        notify("не выходит " + p)
    if proba:
        return log(f"proba {today}: собрано, проверено, push --dry-run прошёл: {', '.join(a['slug'] for a in ready) or '—'}")
    if not ready:
        return
    try:                                         # pushed: the articles are in git now; the drafts can go
        if used:
            DOVESKI.write_text(json.dumps([d for d in doveski if d not in used], ensure_ascii=False, indent=1), encoding="utf-8")
        for a in ready:
            grafik(a["slug"], today, "запушено")
            if a["path"].exists() and a["path"].read_text(encoding="utf-8") != a["raw"]:
                notify(f"{a['slug']}: черновик правили во время выкладки — он оставлен, на сайте версия до правки")
                continue
            a["path"].unlink(missing_ok=True); a["path"].with_suffix(".proveno").unlink(missing_ok=True)
            shutil.rmtree(DRAFTS / "kadry" / a["slug"], ignore_errors=True)
            shutil.rmtree(DRAFTS / "kartinki" / a["slug"], ignore_errors=True)
        for s, d in finish_live([(a["slug"], today) for a in ready], 10):
            notify(f"{s} запушена, но через 10 минут не открывается; проверю при следующем запуске")
    except Exception as e:
        notify(f"статьи запушены ({', '.join(a['slug'] for a in ready)}), но после пуша сбой: {e}")


def main():
    args = sys.argv[1:]
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(1))   # killed: still stop the local server and remove the worktree
    lock = open(REPO / ".git" / "vykladka.lock", "w")
    waited = 0
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB); break
        except OSError:
            if args[:1] != ["segodnya"] or waited >= 3600:     # a long proverka batch runs ~1 min per article
                notify("выкладка не запустилась: другой запуск держит блокировку " + ("час" if waited else ""))
                sys.exit(1)
            time.sleep(30); waited += 30
    try:
        if args[:1] == ["proverka"]:
            proverka(args[1:])
        elif args[:1] == ["segodnya"]:
            segodnya("--proba" in args)
        else:
            sys.exit(__doc__)
    except Stop as e:
        notify(f"ничего не выложено: {e}")
        sys.exit(1)
    except Exception as e:
        notify(f"сбой скрипта, ничего не выложено: {type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    main()
