#!/usr/bin/env python3
"""blog/*.md -> docs/blog/<slug>/index.html + docs/blog/index.html (style: docs/blog/blog.css, shared with the verb pages,
+ docs/blog/lamina.css, the blog's own "Lámina" look).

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
  oblozhka    cover word; the part after | is coloured, up to the next | if there is one: "sobre|mesa", "|ha| llegado";
              no | = the whole word is coloured
  razbor      optional gloss under each part of the cover word: "on | table"
  oblozhka_podpis   small line under the cover word
  posle_uprazhneniya  optional line about the app under the conclusion of the exercise
  stroka            da = a line about the app with an App Store link before the first exercise or heading
  blok              optional "heading | text" of the app block instead of the common one
  kartinka          optional picture, credit line: “Title”. Author, year · collection · licence
                    files: docs/blog/<slug>/lamina-640.webp (list) and lamina-1200.webp (cover); no files = the word alone
  kartinka_url      its page on Wikimedia Commons
  kartinka_spisok   object-position in the list, e.g. 50% 45%
  kartinka_oblozhka "shir" (wide sheet) or "vert" (tall sheet), then object-position on the cover
Markdown subset:
  ## h2 · paragraphs · '- ' lists · pipe tables · [text](url) · bare URLs · **b** · *em*
  [[x]]            highlight (an ending in a table or example)
  ~ phrase | gloss example line in the dictionary style (consecutive lines form one block)
  [^1]             footnote; points to item 1 of the list under "## Sources"
  ^ text           caption under a table
  [exercise]       an exercise ("Type it yourself" or ".steps", see uprazhnenie.js): the HTML of blog/uprazhneniya/<slug>.html
  [app]            ignored: the app block always goes after the text, before the sources
The first sentence becomes the "Short answer" box, the rest of that paragraph follows as text.
Spanish in the English text is set in italics: *palabra* by hand, known words from tools/ispanskie.txt.
"""
import hashlib, html, json, os, re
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
                     line="Verbisto, my iPhone app for Spain Spanish, drills every person, vosotros included, and marks the stem, the ending or the accent you missed.",
                     top="Verbisto, my iPhone app, has you type the verb forms people use in Spain, vosotros included, and shows which part you got wrong.", k="Practise it"),
    "léxito": dict(id="6820599112", pt="pt=129550662&amp;", icon="/lexito/img/icon.webp", key="lexito",
                   shot="/lexito/img/carro.webp", shot_dark=None, raw=False,
                   alt="léxito showing that carro is Latin American and coche is used in Spain",
                   head="See how a word lands in Spain.",
                   line="léxito, our Spain Spanish–English dictionary for iPhone, marks slang, rude and Latin American meanings, often with the word used in Spain.",
                   top="léxito, my Spain Spanish dictionary for iPhone, tells you what a word means and whether it’s slang, rude or old-fashioned.", k="Look it up"),
}

def ct(slug):       # Apple takes a campaign token of 30 characters at most (App Store Connect Help, 27.12.2026); a longer one is cut at a word
    t = f"blog-{slug}"
    return t if len(t) <= 30 else t[:31].rsplit("-", 1)[0]

def store(name, slug):
    a = APPS[name]
    return f"https://apps.apple.com/app/apple-store/id{a['id']}?{a['pt']}ct={ct(slug)}&amp;mt=8"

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
               lambda m: f'<a href="{m[1]}">{html.escape(unquote(re.sub(r"^https?://(www[.])?", "", html.unescape(m[1]))), quote=False)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return s

def blocks(md):
    lines, i = md.strip("\n").split("\n"), 0
    starts = ("#", "|", "- ", "~ ", "^ ", "[app]", "[exercise]")
    while i < len(lines):
        ln = lines[i]
        if not ln.strip() or ln.startswith("# "):
            i += 1
        elif ln.startswith("## "):
            yield "h2", ln[3:].strip(); i += 1
        elif ln.strip() == "[app]":
            i += 1
        elif ln.strip() == "[exercise]":
            yield "exercise", None; i += 1
        elif ln.startswith("^ "):
            yield "cap", ln[2:].strip(); i += 1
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

def cell(c):
    """A table cell: all Spanish stays upright; in an English cell the Spanish words go italic."""
    return f"<td>{italics(inline(c))}</td>" if re.search(FN, c) else f'<td lang="es">{inline(c)}</td>'

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

FN = r"\b(?:I|the|and|of|is|in|to|you|there|they|we|her?self|or|for|at|not|one|two|with|standard|accepted|man|woman|thing|person|unlike|[st]h|boring|bored|smart|ready|green|rich|delicious|sharp|alive|confident|sure)\b"   # English: not a Spanish quote or cell

def _spanish():
    alts = []
    for line in (ROOT / "tools/ispanskie.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            for a in re.split(r"\|(?![^(]*\))", line):
                alts.append(a[1:] if a.startswith("=") else f"(?i:{a})")
    whole = r"¿[^?<]*\?|¡[^!<]*!"
    auto = (r"\w*(?:[aáeéo]is|ís)|(?!léxito|cliché|lláh|šá|káza|serésa|sapáto)[a-z]*[áéíóúñ][a-záéíóúñü]*|(?:Él|Cuñ|Ojal|Ój)\w*")
    return re.compile(rf"(?<![\w-])(?:{whole}|{'|'.join(alts)}|{auto})(?!\w)")
ES = _spanish()

def italics(h):
    """Spanish words and phrases in a piece of HTML -> <i lang="es">; only in the text, never inside tags."""
    def quote(m):   # a whole quotation in Spanish
        q = m.group(2)
        return f'{m.group(1)}"<i lang="es">{q}</i>"' if ES.search(q) and not re.search(FN, q) else m.group(0)
    def text(t):
        t = re.sub(r'(^|[\s(])"([^"]+)"', quote, t)
        out = re.split(r'(<i lang="es">.*?</i>)', t)
        out[::2] = [ES.sub(r'<i lang="es">\g<0></i>', x) for x in out[::2]]
        return re.sub(r'</i>( ?)<i lang="es">', r"\1", "".join(out))
    h = re.sub(r"[-\w]*<mark>.*?</mark>\w*", r"<em>\g<0></em>", h)
    out = re.split(r"(<em>.*?</em>|<[^>]+>)", h)
    out[::2] = map(text, out[::2])
    h = "".join(out)
    return h.replace("<em>", '<i lang="es">').replace("</em>", "</i>")

def polish(h):
    """Curly quotes, and no line break after the hyphen of an ending (-steis)."""
    def text(t):
        t = re.sub(r"(?<=\w)'(?=\w)", "’", t)
        t = re.sub(r'(^|[\s(\[])"', r"\1“", t).replace('"', "”")
        return re.sub(r"(?<![\w-])-(?=[a-záéíóú]|$)", "-\u2060", t)
    out = re.split(r"(<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>)", h, flags=re.S)
    for i in range(0, len(out), 2):
        if i and out[i].startswith('"') and (out[i - 1].startswith("</") or out[i - 1] == "</i>"):
            out[i] = "”" + out[i][1:]          # right after a closing tag: a closing quote
        if i and re.match(r"'\w", out[i]):
            out[i] = "’" + out[i][1:]
        out[i] = text(out[i])
    return "".join(out)

def link_apps(h, slug, used):
    """First mention of each app in running text links to its page; the page passes ct on to the App Store."""
    for name in APPS:
        if name in used:
            continue
        m = re.search(rf"(?<![\w/>\"-]){re.escape(name)}(?![\w<-])", h)
        if m and h.count("<a ", 0, m.start()) == h.count("</a>", 0, m.start()):
            h = h[:m.start()] + f'<a href="/{APPS[name]["key"]}/?ct={ct(slug)}">{name}</a>' + h[m.end():]
            used.add(name)
    return h

def nice(d):
    return date.fromisoformat(d).strftime("%-d %b %Y")

def parts(meta):
    """Cover word -> [(text, coloured?)]."""
    a = meta.get("oblozhka", meta["zagolovok"]).split("|")
    return [("", False), (a[0], True), ("", False)] if len(a) == 1 else [(a[0], False), (a[1], True), (a[2] if len(a) > 2 else "", False)]

def em(meta):
    """Width of the cover word in em, with a margin: lamina.css fits the size to the sheet (--em)."""
    w = "".join(t for t, _ in parts(meta))
    return round(sum(.33 if c in "ijltfr ·.,’'" else .85 if c in "mwMW" else .52 for c in w), 2)

def word(meta, tag="h2"):
    w = "".join(f"<b>{html.escape(t)}</b>" if k else html.escape(t) for t, k in parts(meta) if t)
    return f'<{tag} class="w" lang="es" style="--em:{em(meta)}">{w}</{tag}>'

def has_pic(slug):
    return (OUT / slug / "lamina-1200.webp").exists()

def credit(meta, short=False):
    c = meta["kartinka"]
    title, sep, rest = c.partition("”. ")
    if short:
        return html.escape((rest or c).replace("Gustave Doré, 1874 · Univ. de Sevilla", "Doré, 1874"))
    link = lambda t: f'<a href="{html.escape(meta["kartinka_url"])}">{html.escape(t)}</a>'
    return f"{link(title + '”')}. {html.escape(rest)}" if sep else link(c)

def cover(meta, slug):
    """The sheet with the picture, the cover word on its lower edge and the credit; without a picture the word alone."""
    gloss = [g.strip() for g in meta.get("razbor", "").split("|")]
    if len(gloss) == 2:     # each part of the word over its meaning
        w = "".join(f'<span class="p{" k" if k else ""}"><bdi class="ink">{html.escape(t)}</bdi><i>{html.escape(g)}</i></span>'
                    for (t, k), g in zip(parts(meta), gloss))
    else:
        w = '<bdi class="ink">' + "".join(f'<span class="k">{html.escape(t)}</span>' if k else html.escape(t) for t, k in parts(meta) if t) + "</bdi>"
    rz = (f'<figure class="rz{" join" if len(gloss) == 2 else ""}{"" if has_pic(slug) else " solo"}" style="--em:{em(meta)}"><div class="w" lang="es">{w}</div>'
          f'<figcaption>{re.sub(r"[^\s]+-[^\s]+", r"<span>\g<0></span>", html.escape(meta.get("oblozhka_podpis", "")).replace(" ·", "\u00a0·"))}</figcaption></figure>')
    if not has_pic(slug):
        return rz
    form, _, pos = meta.get("kartinka_oblozhka", "shir 50% 50%").partition(" ")
    alt = html.escape(meta["kartinka"].partition("”. ")[0].lstrip("“"))
    return (f'<figure class="lam {form}"><img src="/blog/{slug}/lamina-1200.webp" alt="{alt}" style="object-position:{pos}"></figure>'
            f'{rz}<p class="lamcr">{credit(meta)}</p>')

def app_block(name, slug, own=""):
    """own (blok: heading | text) replaces the common heading and text of the block."""
    a = APPS[name]
    head, _, line = own.partition(" | ") if own else (a["head"], "", a["line"])
    img = f'<img src="{a["shot"]}" alt="{html.escape(a["alt"])}" loading="lazy">'
    if a["shot_dark"]:
        img = f'<picture><source srcset="{a["shot_dark"]}" media="(prefers-color-scheme: dark)">{img}</picture>'
    return (f'<aside class="inapp" aria-label="{name}"><div class="phone{" raw" if a["raw"] else ""}">{img}</div><div>'
            f'<p class="k">{a["k"]}</p><h3>{italics(inline(head))}</h3><p>{italics(inline(line))}</p>'
            f'<a class="get" href="{store(name, slug)}"><img src="{a["icon"]}" alt="" width="28" height="28">Get {name} on the App Store&nbsp;→</a>'
            f'</div></aside>')

def top_line(name, slug):
    """After the opening, before the first exercise or heading: one line with a direct App Store link (only with "stroka: da")."""
    return f'<p class="toapp">{italics(html.escape(APPS[name]["top"]))} <a href="{store(name, slug)}">Get&nbsp;it on the App&nbsp;Store&nbsp;→</a></p>'

def exercise(h, meta, slug):
    """posle_uprazhneniya: the line about the app under the conclusion of the exercise, linked to the app's page."""
    if not meta.get("posle_uprazhneniya"):
        return h
    text = italics(inline(meta["posle_uprazhneniya"]))
    name = meta["prilozhenie"]
    line = f'<span class="toapp">{text} <a href="/{APPS[name]["key"]}/?ct={ct(slug)}">See&nbsp;{name}&nbsp;→</a></span>'
    if '<p class="sum">' in h:      # ".steps": the last table
        return re.sub(r'<p class="sum">.*?</p>', lambda m: m[0] + f"<p>{line}</p>", h, count=1)
    if 'class="play"' in h:         # a game with its own script: uprazhnenie.js shows the line after the last task
        return h + f'\n<p class="posle" hidden>{line}</p>'
    new = re.sub(r'data-done="([^"]*)"', lambda m: f'data-done="{m[1]}{html.escape(" " + line)}"', h, count=1)   # ".vp": uprazhnenie.js puts it in .end
    assert new != h, f"{slug}: no place for posle_uprazhneniya"
    return new

def page(title, desc, url, kind, body, extra="", cls=""):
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
<link rel="stylesheet" href="/blog/lamina.css?v={css_hash()}">
<script src="/koleso.js?v=2" defer></script>
<link rel="alternate" type="application/rss+xml" title="itoroapps blog" href="/blog/feed.xml">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
{extra}</head>
<body{f' class="{cls}"' if cls else ''}>
<header class="bar">
  <a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>
  <nav><a class="app" href="/lexito/"><img src="/img/lexito-icon.webp" alt="" width="18" height="18"><span>léxito</span></a><a class="app" href="/verbisto/"><img src="/img/verbisto-icon.webp" alt="" width="18" height="18"><span>verbisto</span></a><a href="/blog/" aria-current="page">blog</a><a href="/verbisto/conjugation/">verbs</a></nav>
</header>
{body}
<footer><span>itoro·apps — independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a> · <a href="https://www.instagram.com/lexito.verbisto.apps/" rel="me noopener">Instagram</a></span><span>No cookies, no analytics on this site.</span></footer>
</body>
</html>
"""

def css_hash():
    """In the link: browsers fetch a changed style at once. In <main>: tools/vykladka.py sees that the look has changed."""
    return hashlib.sha256((OUT / "lamina.css").read_bytes()).hexdigest()[:8]

def ld(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=1) + "\n</script>\n"

def lx(meta):
    return meta.get("prilozhenie") == "léxito"

def plate(p, lead=False, tag="h2"):
    """A sheet in the list and in "Keep reading": picture + word; without a picture the word itself fills the sheet."""
    m, slug = p["meta"], p["slug"]
    pic = has_pic(slug)
    img = (f'<img src="/blog/{slug}/lamina-{1200 if lead else 640}.webp" alt="" style="object-position:{m.get("kartinka_spisok", "50% 50%")}"'
           + ("" if lead else ' loading="lazy"') + ">")
    return (f'<a class="pl{"" if lx(m) else " verb"}{" lead" if lead else ""}{"" if pic else " slovo"}" href="/blog/{slug}/">'
            f'<figure>{img if pic else word(m, tag)}</figure>'
            f'<div class="cap"><span class="no">Nº {p["n"]:02d} · {"Words" if lx(m) else "Verbs"}{" · newest" if lead else ""}</span>'
            f'{word(m, tag) if pic else ""}<p class="q">{italics(html.escape(m["zagolovok"]))}</p></div>'
            + (f'<small class="cr">{credit(m, True)}</small>' if pic else "") + "</a>")

def short_answer(p):
    """First paragraph (markdown) -> (the answer, the rest). Short first sentences and short tails stay together."""
    ends = [m.end() for m in re.finditer(r'[.?!]["”]?(?:\[\^\d+\])*(?=\s+[A-Z¿¡"“])', p)]
    cut = next((e for e in ends if e > 40), len(p))
    return (p, "") if len(p) - cut < 80 else (p[:cut], p[cut:].strip())

def article(p, posts):
    meta, md, slug = p["meta"], p["md"], p["slug"]
    title, desc, day = meta["zagolovok"], meta["opisanie"], meta["data"]
    changed = meta.get("izmeneno", day)
    url, app = f"{SITE}/blog/{slug}/", meta.get("prilozhenie")
    bl = list(blocks(md))
    out, toc, used, in_src, first = [], [], set(), False, True
    top = top_line(app, slug) if app and meta.get("stroka") == "da" else ""
    for kind, data in bl:
        if top and kind in ("h2", "exercise"):
            out.append(top); top = ""
        if kind == "h2":
            in_src = data.lower() == "sources"
            if in_src:
                out.append(app_block(app, slug, meta.get("blok", "")) if app else "")
                out.append('<section class="notes"><h2>Sources</h2>')
                continue
            hid = slugify(data)
            toc.append((hid, data.replace("*", "")))
            out.append(f'<h2 id="{hid}">{italics(inline(data))}</h2>')
        elif kind == "p" and first:
            answer, rest = short_answer(data)
            out.append(f'<div class="answer" id="short"><p>Short answer</p><p>{italics(inline(answer))}</p></div>'
                       '<div class="by"><span class="dot" aria-hidden="true">it</span><span><a href="/about/"><b>itoroapps team</b></a>\u00a0· every\u00a0claim\u00a0sourced\u00a0below</span></div>')
            if rest:
                out.append(f"<p>{italics(link_apps(inline(rest), slug, used))}</p>")
            first = False
        elif kind == "cap":
            out.append(f'<p class="cap">{inline(data)}</p>')
        elif kind == "exercise":
            out.append(exercise((SRC / "uprazhneniya" / f"{slug}.html").read_text(encoding="utf-8").strip(), meta, slug))
        elif kind == "p":
            out.append(f"<p>{inline(data) if in_src else italics(link_apps(inline(data), slug, used))}</p>")
        elif kind == "ul" and in_src:
            out.append("<ol>" + "".join(f'<li id="n{i}">{inline(x)}</li>' for i, x in enumerate(data, 1)) + "</ol>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{italics(link_apps(inline(x), slug, used))}</li>" for x in data) + "</ul>")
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
                t += f'<tr><th scope="row">{th}</th>' + "".join(cell(c) for c in r[1:]) + "</tr>"
            out.append(f'<div class="grid"><table>{t}</tbody></table></div>')
    if not in_src and app:
        out.append(app_block(app, slug, meta.get("blok", "")))
    if in_src:
        out.append('<p class="checked">Written and checked by the <a href="/about/">itoroapps team</a> · '
                   'Found a mistake? <a href="mailto:hello@itoroapps.com">hello@itoroapps.com</a></p></section>')
    toc_html = ('<nav class="toc" aria-label="In this article"><p>In this article</p><ol><li><a href="#short">Short answer</a></li>'
                + "".join(f'<li><a href="#{i}">{html.escape(t)}</a></li>' for i, t in toc) + "</ol></nav>")
    i = next(i for i, q in enumerate(posts) if q["slug"] == slug)      # the three before it, round to the newest: every article gets links
    others = [q for q in (posts[i + 1:] + posts[:i])[:3]]
    more = ('<section class="next"><p>Keep reading</p><div class="plates">' + "".join(plate(q, tag="p") for q in others)
            + "</div></section>") if others else ""
    upd = f"Updated {nice(changed)}" if changed != day else nice(day)
    body = f"""<header class="head">
  <nav class="kicker" aria-label="Breadcrumb"><a href="/blog/">blog</a><span>{html.escape(meta.get("tema", ""))}</span><span>{p["mins"]} min read</span><time datetime="{changed}">{upd}</time></nav>
  {cover(meta, slug)}
  <h1>{italics(html.escape(title))}</h1>
</header>
<main class="body" data-css="{css_hash()}">
{toc_html}
{chr(10).join(out)}
</main>"""
    body = body[:(i := body.index("<h1>"))] + polish(body[i:]) + "\n" + more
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
             + (f'<script src="/app-banner.js?v=2" data-app="{APPS[app]["id"]}" defer></script>\n' if app else "")
             + ('<script src="/blog/uprazhnenie.js" defer></script>\n' if any(k == "exercise" for k, _ in bl) else "") + "".join(ld(x) for x in data))
    dest = OUT / slug / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page(f"{title} · itoroapps", desc, url, "article", body, extra, "lxr" if lx(meta) else "")
                    .replace('aria-current="page"', 'aria-current="true"', 1), encoding="utf-8")

def index(posts):
    url = f"{SITE}/blog/"
    desc = ("Spanish as it's spoken in Spain: vosotros, verb forms, slang and everyday words, every claim sourced. "
            "From the makers of léxito and verbisto.")
    sheets = "\n".join(plate(p, i == 0) for i, p in enumerate(posts))
    credits = "".join(f'<li>Nº {p["n"]:02d} {html.escape("".join(t for t, _ in parts(p["meta"])))}: {credit(p["meta"])}</li>'
                      for p in posts if has_pic(p["slug"]))
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "itoroapps", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": "Blog", "item": url}]}
    body = f"""<header class="mast"><h1>Spanish as <i>Spain</i><br>speaks it.</h1><p>Words, verbs and phrases of Spain. Every claim sourced. One plate per word: pictures of Spain from open archives, printed in one ink.</p></header>
<main class="sheets">
{sheets}
</main>
<section class="credits"><p>Red plates are words, in léxito. Blue plates are verbs and grammar, in Verbisto. Every picture comes from Wikimedia Commons and is printed here in one ink.</p><ol>{credits}</ol></section>"""
    blog = {"@context": "https://schema.org", "@type": "Blog", "@id": f"{url}#blog", "name": "itoroapps blog", "url": url,
            "description": desc, "inLanguage": "en", "publisher": {"@id": f"{SITE}/#org"},
            "blogPost": [{"@type": "BlogPosting", "headline": p["meta"]["zagolovok"], "url": f"{url}{p['slug']}/",
                          "datePublished": p["meta"]["data"]} for p in posts]}
    feed(posts, desc)
    crumbs = [crumbs, blog]
    (OUT / "index.html").write_text(page("Spain Spanish blog · itoroapps", desc, url, "website", body,
        f'<meta property="og:image" content="{SITE}/blog/{posts[0]["slug"]}/og.jpg">\n'
        '<meta name="twitter:card" content="summary_large_image">\n<script src="/app-banner.js?v=2" defer></script>\n'  # no app here: only remembers the network
        + "".join(ld(x) for x in crumbs)), encoding="utf-8")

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
    bad = [(p["slug"], s) for p in posts for s in re.findall(r"(?:itoroapps\.com|(?<![\w.-]))/blog/([a-z0-9-]+)/", p["md"]) if s not in live]
    if bad:
        raise SystemExit("links to articles that are not published: " + ", ".join(f"{a} → {b}" for a, b in bad))
    posts.sort(key=lambda p: p["meta"]["data"], reverse=True)
    for i, p in enumerate(posts):
        p["n"] = len(posts) - i        # issue number: the oldest article is Nº 01
    for p in posts:
        article(p, posts)
        print(f"{SITE}/blog/{p['slug']}/")
    index(posts)
    sitemap(posts)
