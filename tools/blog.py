#!/usr/bin/env python3
"""blog/*.md -> docs/blog/<slug>/index.html + docs/blog/index.html.

Run: python3 -I tools/blog.py   (stdlib only; repo root = parent of tools/)
Frontmatter (between ---): zagolovok, opisanie, data (YYYY-MM-DD); the rest is ignored.
Markdown subset: # h1 (skipped, title comes from frontmatter), ## h2, paragraphs,
'- ' lists, pipe tables, [text](url), bare https:// URLs, **bold**, *em*.
The first mention of an app name in the text links to its App Store page.
After building, add new URLs to docs/sitemap.xml and docs/llms.txt by hand.
"""
import html, json, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "blog", ROOT / "docs" / "blog"
SITE = "https://itoroapps.com"

APPS = {  # name in text -> (store id, extra query, one line for the card)
    "Verbisto": ("6836263523", "pt=129550662&amp;",
                 "Spanish verb conjugation practice for iPhone, vosotros included. You type each form; it shows which part went wrong."),
    "léxito": ("6820599112", "",
               "A Spain Spanish–English dictionary for iPhone: what a word means and how it lands — slang, rude or Latin American."),
}

def store(name, slug):
    sid, extra, _ = APPS[name]
    return f"https://apps.apple.com/app/apple-store/id{sid}?{extra}ct=blog-{slug}&amp;mt=8"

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
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<)]+[^\s<).,;])', r'<a href="\1">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s

def blocks(md):
    """Yield (kind, data) blocks."""
    lines, i = md.strip("\n").split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("# "):
            i += 1  # title comes from frontmatter
        elif ln.startswith("## "):
            yield "h2", ln[3:].strip(); i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            yield "table", [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
        elif ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:]); i += 1
            yield "ul", items
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "- ")):
                para.append(lines[i].strip()); i += 1
            yield "p", " ".join(para)

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def link_apps(h, slug, used):
    """First mention of each app outside a tag/link becomes a store link."""
    for name in APPS:
        if name in used:
            continue
        m = re.search(rf"(?<![\w/>\"-]){re.escape(name)}(?![\w<-])", h)
        if m and h.count("<a ", 0, m.start()) == h.count("</a>", 0, m.start()):
            h = h[:m.start()] + f'<a class="app" href="{store(name, slug)}">{name}</a>' + h[m.end():]
            used.append(name)
    return h

def head(title, desc, url, extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/style.css">
<meta property="og:type" content="article">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
{extra}</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="/">itoroapps</a>
  <nav><a href="/lexito/">léxito</a><a href="/verbisto/">Verbisto</a><a href="/blog/"{' aria-current="page"' if url.endswith('/blog/') else ''}>Blog</a><a href="/about/">About</a></nav>
</div></header>
<main><div class="wrap">
"""

FOOT = """</div></main>
<footer class="site"><div class="wrap">
  <p>itoroapps — independent iPhone apps for Spain Spanish. <a href="/about/">About</a> · <a href="/legal/">Legal notice</a> · <a href="https://www.instagram.com/lexito.verbisto.apps/" rel="me noopener">Instagram</a></p>
  <p>No cookies, no analytics on this site. Apple and App Store are trademarks of Apple Inc.</p>
</div></footer>
</body>
</html>
"""

def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1) + "\n</script>\n"

def nice(d):
    return date.fromisoformat(d).strftime("%-d %B %Y")

def article(path):
    meta, md = parse(path)
    slug, title, desc, day = path.stem, meta["zagolovok"], meta["opisanie"], meta["data"]
    url = f"{SITE}/blog/{slug}/"
    out, used, in_sources = [], [], False
    for kind, data in blocks(md):
        if kind == "h2":
            in_sources = data.lower() == "sources"
            if in_sources:
                out.append(card(used or list(APPS), slug))
            out.append(f'<h2 id="{slugify(data)}">{inline(data)}</h2>')
        elif kind == "p":
            out.append(f"<p>{link_apps(inline(data), slug, used) if not in_sources else inline(data)}</p>")
        elif kind == "ul":
            cls = ' class="sources"' if in_sources else ""
            out.append(f"<ul{cls}>" + "".join(f"<li>{inline(x)}</li>" for x in data) + "</ul>")
        elif kind == "table":
            hd, *rows = data
            t = "<thead><tr>" + "".join(f'<th scope="col">{inline(c)}</th>' for c in hd) + "</tr></thead><tbody>"
            t += "".join("<tr>" + f'<th scope="row">{inline(r[0])}</th>' + "".join(f"<td>{inline(c)}</td>" for c in r[1:]) + "</tr>" for r in rows)
            out.append(f'<div class="table"><table>{t}</tbody></table></div>')
    if not in_sources:
        out.append(card(used or list(APPS), slug))
    org = {"@type": "Organization", "@id": f"{SITE}/#org", "name": "itoroapps", "url": f"{SITE}/"}
    data = [
        {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
         "datePublished": day, "dateModified": meta.get("izmeneno", day), "inLanguage": "en",
         "mainEntityOfPage": url, "author": org, "publisher": org},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "itoroapps", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{SITE}/blog/"},
            {"@type": "ListItem", "position": 3, "name": title, "item": url}]},
    ]
    extra = f'<meta property="article:published_time" content="{day}">\n' + "".join(ld(x) for x in data)
    page = head(f"{title} · itoroapps", desc, url, extra)
    page += f"""<nav class="crumbs" aria-label="Breadcrumb"><a href="/">itoroapps</a> › <a href="/blog/">Blog</a></nav>
<article class="post">
<h1>{html.escape(title)}</h1>
<p class="meta">By the <a href="/about/">itoroapps team</a> · <time datetime="{day}">{nice(day)}</time></p>
{chr(10).join(out)}
</article>
""" + FOOT
    dest = OUT / slug / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")
    return day, slug, title, desc

def card(names, slug):
    items = "".join(
        f'<li><a class="name" href="{store(n, slug)}">{n}</a><span>{html.escape(APPS[n][2])}</span></li>'
        for n in names)
    return f'<aside class="appcard" aria-label="Our apps"><p>From the makers of this article</p><ul>{items}</ul></aside>'

def index(posts):
    url = f"{SITE}/blog/"
    desc = "Notes on Spanish as it's spoken in Spain: vosotros, verb forms, slang and everyday words, with sources. From the makers of léxito and Verbisto."
    lis = "".join(
        f'<li><a class="name" href="/blog/{s}/">{html.escape(t)}</a><p>{html.escape(d)}</p><time datetime="{day}">{nice(day)}</time></li>'
        for day, s, t, d in sorted(posts, reverse=True))
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "itoroapps", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": url}]}
    page = head("Spain Spanish blog · itoroapps", desc, url, ld(crumbs)).replace('content="article"', 'content="website"')
    page += f"""<h1>Blog</h1>
<p class="meta">{html.escape(desc)}</p>
<ul class="apps posts">{lis}</ul>
""" + FOOT
    (OUT / "index.html").write_text(page, encoding="utf-8")

if __name__ == "__main__":
    posts = [article(p) for p in sorted(SRC.glob("*.md"))]
    index(posts)
    for _, s, _, _ in posts:
        print(f"{SITE}/blog/{s}/")
    sys.exit(0)
