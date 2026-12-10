#!/usr/bin/env python3
"""blog/*.md -> docs/blog/<slug>/index.html + docs/blog/index.html (style: docs/blog/blog.css).

Run: python3 -I tools/blog.py      then  tools/og.sh  (cover images for link previews)
Only files with "status: опубликовано…" are built; drafts ("на одобрение") stay in blog/ untouched.
The build stops if a published article links to /blog/<slug>/ that is not published.
It rewrites the blog lines of docs/sitemap.xml and docs/blog/feed.xml; add new URLs to docs/llms.txt by hand.
Other frontmatter keys (istochniki, flagi, zhanr, ploshchadka…) are ignored: the texts session's fact-check trail.

Frontmatter (between ---), Russian keys as in teksty/:
  zagolovok   title (H1)                 opisanie  meta description and the line under the H1
  data        YYYY-MM-DD, or "при выкладке" = the build day (owner 30.11: the date is the day it goes live)
  izmeneno    optional, date of the last real change (sitemap lastmod, "Updated" line); never bump without a text change
  status      "на одобрение" (draft, not built) → "опубликовано" (built); text after the word is a free note
  tema        kicker, e.g. "Grammar · Spain"
  prilozhenie Verbisto | léxito          (the app block inside the text)
  oblozhka    cover word; the part after | is coloured: "vosotr|os"
  oblozhka_podpis   small line under the cover word
  oblozhka_karta    optional lines on the cover, separated by " ; "; ~~x~~ = struck out
Markdown subset:
  ## h2 · paragraphs · '- ' lists · pipe tables · [text](url) · bare URLs · **b** · *em*
  [[x]]            highlight (an ending in a table or example)
  ~ phrase | gloss example line in the dictionary style (consecutive lines form one block)
  [^1]             footnote; points to item 1 of the list under "## Sources"
  [app]            where the app block goes (default: before the last H2)
The first paragraph becomes the "Short answer" box.
"""
import html, json, os, re
from datetime import date
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
# BLOG_DOCS: build into another docs folder (tools/vykladka.py uses a temporary worktree)
DOCS = Path(os.environ.get("BLOG_DOCS", ROOT / "docs"))
SRC, OUT = ROOT / "blog", DOCS / "blog"
SITE = "https://itoroapps.com"

APPS = {
    "Verbisto": dict(id="6836263523", pt="pt=129550662&amp;", icon="/verbisto/img/ikonka-120.png", key="verbisto",
                     shot="/verbisto/img/razbor-en-light.webp", shot_dark="/verbisto/img/razbor-en-dark.webp", raw=True,
                     alt="Verbisto marking the wrong part of a verb form",
                     head="Type the form yourself. See which part went wrong.",
                     line="Verbisto, our iPhone app for Spain Spanish, drills every person, vosotros included, and marks the stem, the ending or the accent you missed."),
    "léxito": dict(id="6820599112", pt="pt=129550662&amp;", icon="/lexito/img/icon.webp", key="lexito",
                   shot="/lexito/img/carro.webp", shot_dark=None, raw=False,
                   alt="léxito showing that carro is Latin American and coche is used in Spain",
                   head="See how a word lands in Spain.",
                   line="léxito, our Spain Spanish–English dictionary for iPhone, marks slang, rude and Latin American meanings, often with the word used in Spain."),
}

def store(name, slug):
    a = APPS[name]
    return f"https://apps.apple.com/app/apple-store/id{a['id']}?{a['pt']}ct=blog-{slug}&amp;mt=8"

def parse(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    return meta, body

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[\^(\d+)\]", r'<sup><a href="#n\1">\1</a></sup>', s)
    s = s.replace("</a></sup><sup><a", "</a>,</sup><sup><a")   # [^1][^2] reads 1,2 and not 12
    s = re.sub(r"\[\[(.+?)\]\]", r"<mark>\1</mark>", s)
    s = re.sub(r"~~(.+?)~~", r"<s>\1</s>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<)]+[^\s<).,;])',
               lambda m: f'<a href="{m[1]}">{html.escape(unquote(re.sub(r"^https?://(www[.])?", "", m[1])), quote=False)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s

def blocks(md):
    lines, i = md.strip("\n").split("\n"), 0
    starts = ("#", "|", "- ", "~ ", "[app]")
    while i < len(lines):
        ln = lines[i]
        if not ln.strip() or ln.startswith("# "):
            i += 1
        elif ln.startswith("## "):
            yield "h2", ln[3:].strip(); i += 1
        elif ln.strip() == "[app]":
            yield "app", None; i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            yield "table", [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
        elif ln.startswith(("- ", "~ ")):
            mark, items = ln[:2], []
            while i < len(lines) and lines[i].startswith(mark):
                items.append(lines[i][2:]); i += 1
            yield ("ul" if mark == "- " else "spec"), items
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(starts):
                para.append(lines[i].strip()); i += 1
            if not para:  # строка вида "### x" или "[app] x" — не зацикливаться
                para.append(lines[i].strip()); i += 1
            yield "p", " ".join(para)

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def link_apps(h, slug, used):
    """First mention of each app in running text links to its page; the page passes ct on to the App Store."""
    for name in APPS:
        if name in used:
            continue
        m = re.search(rf"(?<![\w/>\"-]){re.escape(name)}(?![\w<-])", h)
        if m and h.count("<a ", 0, m.start()) == h.count("</a>", 0, m.start()):
            h = h[:m.start()] + f'<a href="/{APPS[name]["key"]}/?ct=blog-{slug}">{name}</a>' + h[m.end():]
            used.add(name)
    return h

def nice(d):
    return date.fromisoformat(d).strftime("%-d %b %Y")

def cover(meta, tag="figure", cls=""):
    word = html.escape(meta.get("oblozhka", meta["zagolovok"]))
    word = re.sub(r"^(.*?)\|(.*)$", r"\1<span>\2</span>", word)
    lines = [inline(x.strip()) for x in meta.get("oblozhka_karta", "").split(";") if x.strip()]
    karta = "<br>".join(re.sub(r"^(\S+)", r"<b>\1</b>", x) for x in lines)
    return (f'<{tag} class="{cls}">' + (f'<div class="map" aria-hidden="true">{karta}</div>' if karta else "")
            + f'<div class="w">{word}</div><div class="gl">{html.escape(meta.get("oblozhka_podpis", ""))}</div>'
            + f'</{tag}>')

def app_block(name, slug):
    a = APPS[name]
    img = f'<img src="{a["shot"]}" alt="{html.escape(a["alt"])}" loading="lazy">'
    if a["shot_dark"]:
        img = f'<picture><source srcset="{a["shot_dark"]}" media="(prefers-color-scheme: dark)">{img}</picture>'
    return (f'<aside class="inapp" aria-label="{name}"><div class="phone{" raw" if a["raw"] else ""}">{img}</div><div>'
            f'<p class="k">Practise it</p><h3>{a["head"]}</h3><p>{a["line"]}</p>'
            f'<a class="get" href="{store(name, slug)}"><img src="{a["icon"]}" alt="" width="28" height="28">Get {name} on the App Store →</a>'
            f'</div></aside>')

def page(title, desc, url, kind, body, extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="max-image-preview:large">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/blog/blog.css">
<link rel="alternate" type="application/rss+xml" title="itoroapps blog" href="/blog/feed.xml">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
{extra}</head>
<body>
<header class="bar">
  <a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>
  <nav><a class="app" href="/lexito/"><img src="/img/lexito-icon.webp" alt="" width="18" height="18"><span>léxito</span></a><a class="app" href="/verbisto/"><img src="/img/verbisto-icon.webp" alt="" width="18" height="18"><span>verbisto</span></a><details class="more"><summary>More</summary><div class="menu"><a href="/verbisto/conjugation/">Verb conjugation<small>All forms of common Spanish verbs</small></a><a href="/verbisto/quiz/">Verb quizzes<small>Type the forms, see what went wrong</small></a><a href="/blog/" aria-current="page">Blog<small>Spain Spanish, every claim sourced</small></a><a href="/about/">About<small>Who makes léxito and verbisto</small></a></div></details></nav><script>addEventListener('click',e=>{{for(const d of document.querySelectorAll('details.more[open]'))if(!d.contains(e.target))d.open=false}});addEventListener('keydown',e=>{{if(e.key==='Escape')for(const d of document.querySelectorAll('details.more[open]')){{d.open=false;d.querySelector('summary').focus()}}}})</script>
</header>
{body}
<footer><span>itoro·apps — independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a> · <a href="https://www.instagram.com/lexito.verbisto.apps/" rel="me noopener">Instagram</a></span><span>No cookies, no analytics on this site.</span></footer>
</body>
</html>
"""

def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1) + "\n</script>\n"

def card(p, big=False):
    m = p["meta"]
    cls = "c lx" if m.get("prilozhenie") == "léxito" else "c"
    kick = m.get("tema", "").split("·")[0].strip()
    return (f'<a class="card{" big" if big else ""}" href="/blog/{p["slug"]}/">' + cover(m, "div", cls)
            + f'<h3>{html.escape(m["zagolovok"])}</h3><p>{html.escape(kick)} · {p["mins"]} min read</p></a>')

def article(p, posts):
    meta, md, slug = p["meta"], p["md"], p["slug"]
    title, desc, day = meta["zagolovok"], meta["opisanie"], meta["data"]
    changed = meta.get("izmeneno", day)
    url, app = f"{SITE}/blog/{slug}/", meta.get("prilozhenie")
    bl = list(blocks(md))
    if app and not any(k == "app" for k, _ in bl):
        last = max((i for i, (k, d) in enumerate(bl) if k == "h2" and d.lower() != "sources"), default=len(bl))
        bl.insert(last, ("app", None))
    out, toc, used, in_src, first = [], [], set(), False, True
    for kind, data in bl:
        if kind == "h2":
            in_src = data.lower() == "sources"
            if in_src:
                out.append('<section class="notes"><h2>Sources</h2>')
                continue
            hid = slugify(data)
            toc.append((hid, data))
            out.append(f'<h2 id="{hid}">{inline(data)}</h2>')
        elif kind == "p" and first:
            out.append(f'<div class="answer" id="short"><p>Short answer</p><p>{inline(data)}</p></div>'); first = False
        elif kind == "p":
            out.append(f"<p>{inline(data) if in_src else link_apps(inline(data), slug, used)}</p>")
        elif kind == "ul" and in_src:
            out.append("<ol>" + "".join(f'<li id="n{i}">{inline(x)}</li>' for i, x in enumerate(data, 1)) + "</ol>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{link_apps(inline(x), slug, used)}</li>" for x in data) + "</ul>")
        elif kind == "spec":
            rows = []
            for x in data:
                ph, _, gl = x.partition("|")
                rows.append(f'<div><span class="p" lang="es">{inline(ph.strip())}</span><span class="t">{inline(gl.strip())}</span></div>')
            out.append('<div class="spec">' + "".join(rows) + "</div>")
        elif kind == "table":
            hd, *rows = data
            t = "<thead><tr>" + "".join(f'<th scope="col">{inline(c)}</th>' for c in hd) + "</tr></thead><tbody>"
            for r in rows:
                name, _, sub = r[0].partition("(")
                th = inline(name.strip()) + (f" <small>{inline(sub.rstrip(')'))}</small>" if sub else "")
                t += f'<tr><th scope="row">{th}</th>' + "".join(f'<td lang="es">{inline(c)}</td>' for c in r[1:]) + "</tr>"
            out.append(f'<div class="grid"><table>{t}</tbody></table></div>')
        elif kind == "app" and app:
            out.append(app_block(app, slug))
    if in_src:
        out.append('<p class="checked">Written and checked by the <a href="/about/">itoroapps team</a> · '
                   'Found a mistake? <a href="mailto:hello@itoroapps.com">hello@itoroapps.com</a></p></section>')
    toc_html = ('<nav class="toc" aria-label="In this article"><p>In this article</p><ol><li><a href="#short">Short answer</a></li>'
                + "".join(f'<li><a href="#{i}">{html.escape(t)}</a></li>' for i, t in toc) + "</ol></nav>")
    others = [q for q in posts if q["slug"] != slug][:3]
    more = ('<section class="next"><p>Keep reading</p><div class="cards">' + "".join(card(q) for q in others)
            + "</div></section>") if others else ""
    upd = f"Updated {nice(changed)}" if changed != day else nice(day)
    body = f"""<header class="head">
  <nav class="kicker" aria-label="Breadcrumb"><a href="/blog/">blog</a><span>{html.escape(meta.get("tema", ""))}</span><span>{p["mins"]} min read</span><time datetime="{changed}">{upd}</time></nav>
  <h1>{html.escape(title)}</h1>
  <p class="dek">{html.escape(desc)}</p>
  <div class="by"><span class="dot" aria-hidden="true">it</span><span><a href="/about/"><b>itoroapps team</b></a> · every claim sourced below</span></div>
</header>
<div class="cover">{cover(meta, cls="lx" if meta.get("prilozhenie") == "léxito" else "")}</div>
<main class="body">
{toc_html}
{chr(10).join(out)}
</main>
{more}"""
    org = {"@type": "Organization", "@id": f"{SITE}/#org", "name": "itoroapps", "url": f"{SITE}/"}
    data = [
        {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
         "image": f"{SITE}/blog/{slug}/og.jpg", "datePublished": day, "dateModified": changed, "inLanguage": "en",
         "mainEntityOfPage": url, "author": org, "publisher": org},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "itoroapps", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]},
    ]
    extra = (f'<meta property="og:image" content="{SITE}/blog/{slug}/og.jpg">\n<meta property="og:image:width" content="1200">\n'
             f'<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">\n'
             f'<meta property="article:published_time" content="{day}">\n'
             + (f'<script src="/app-banner.js?v=2" data-app="{APPS[app]["id"]}" defer></script>\n' if app else "") + "".join(ld(x) for x in data))
    dest = OUT / slug / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page(f"{title} · itoroapps", desc, url, "article", body, extra)
                    .replace('aria-current="page"', 'aria-current="true"', 1), encoding="utf-8")

def index(posts):
    url = f"{SITE}/blog/"
    desc = ("Spanish as it's spoken in Spain: vosotros, verb forms, slang and everyday words, every claim sourced. "
            "From the makers of léxito and verbisto.")
    cards = "".join(card(p, i == 0) for i, p in enumerate(posts))
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "itoroapps", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": url}]}
    body = f"""<header class="head">
  <p class="kicker"><span>itoroapps blog</span></p>
  <h1>Spanish as Spain speaks it.</h1>
  <p class="dek">{html.escape(desc)}</p>
</header>
<section class="next list"><h2 class="vh">Articles</h2><div class="cards">{cards}</div></section>"""
    blog = {"@context": "https://schema.org", "@type": "Blog", "@id": f"{url}#blog", "name": "itoroapps blog", "url": url,
            "description": desc, "inLanguage": "en", "publisher": {"@id": f"{SITE}/#org"},
            "blogPost": [{"@type": "BlogPosting", "headline": p["meta"]["zagolovok"], "url": f"{url}{p['slug']}/",
                          "datePublished": p["meta"]["data"]} for p in posts]}
    feed(posts, desc)
    crumbs = [crumbs, blog]
    (OUT / "index.html").write_text(page("Spain Spanish blog · itoroapps", desc, url, "website", body,
        f'<meta property="og:image" content="{SITE}/blog/{posts[0]["slug"]}/og.jpg">\n'
        '<meta name="twitter:card" content="summary_large_image">\n' + "".join(ld(x) for x in crumbs)), encoding="utf-8")

def feed(posts, desc):
    from email.utils import format_datetime
    from datetime import datetime, timezone
    def d(x): return format_datetime(datetime.fromisoformat(x).replace(hour=9, tzinfo=timezone.utc))
    items = "".join(
        f"<item><title>{html.escape(p['meta']['zagolovok'])}</title><link>{SITE}/blog/{p['slug']}/</link>"
        f"<guid>{SITE}/blog/{p['slug']}/</guid><pubDate>{d(p['meta']['data'])}</pubDate>"
        f"<description>{html.escape(p['meta']['opisanie'])}</description></item>\n" for p in posts)
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
        f"<title>itoroapps blog</title><link>{SITE}/blog/</link><description>{html.escape(desc)}</description><language>en</language>\n"
        f'<atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml"/>\n' + items + "</channel></rss>\n",
        encoding="utf-8")

def sitemap(posts):
    """Blog lines in docs/sitemap.xml are rebuilt: every post, lastmod = izmeneno or data (only real edits)."""
    sm = DOCS / "sitemap.xml"
    keep = [l for l in sm.read_text(encoding="utf-8").splitlines() if "/blog/" not in l and l.strip() != "</urlset>"]
    mod = lambda m: m.get("izmeneno", m["data"])
    new = [f"  <url><loc>{SITE}/blog/</loc><lastmod>{max(mod(p['meta']) for p in posts)}</lastmod></url>"]
    new += [f"  <url><loc>{SITE}/blog/{p['slug']}/</loc><lastmod>{mod(p['meta'])}</lastmod></url>" for p in posts]
    sm.write_text("\n".join(keep + new + ["</urlset>"]) + "\n", encoding="utf-8")

if __name__ == "__main__":
    posts = []
    for path in SRC.glob("*.md"):
        meta, md = parse(path)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta.get("data", "")):
            meta["data"] = date.today().isoformat()
        words = len(re.findall(r"\w+", md.split("## Sources")[0]))
        if not meta.get("status", "").startswith("опубликовано"):
            print(f"draft, skipped: {path.name}")
            continue
        posts.append(dict(slug=path.stem, meta=meta, md=md, mins=max(1, round(words / 220))))
    live = {p["slug"] for p in posts}
    bad = [(p["slug"], s) for p in posts for s in re.findall(r"(?:itoroapps\.com)?/blog/([a-z0-9-]+)/", p["md"]) if s not in live]
    if bad:
        raise SystemExit("links to articles that are not published: " + ", ".join(f"{a} → {b}" for a, b in bad))
    posts.sort(key=lambda p: p["meta"]["data"], reverse=True)
    for p in posts:
        article(p, posts)
        print(f"{SITE}/blog/{p['slug']}/")
    index(posts)
    sitemap(posts)
