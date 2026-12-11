"""Verb quiz pages: docs/verbisto/quiz/<verb>/ and the index docs/verbisto/quiz/.

Forms and rules come straight from Verbisto's content (the app's JSON), so the site never
disagrees with the app. Only the tenses the app has for a verb are shown and asked.

  python3 -I tools/kvizy.py                 # the batch in BATCH
  python3 -I tools/kvizy.py tener hacer     # just these
"""
import hashlib, html, json, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/verbisto/quiz"
CONTENT = Path("/Users/AI/Conjugador/Conjugador/Content/Resources/es")
SITE = "https://itoroapps.com"
# first batch: the verbs people search most, all in the app
BATCH = ["ser", "estar", "tener", "ir", "hacer", "hablar", "comer", "vivir", "poder", "querer", "decir", "saber"]

TENSES = [  # id, English name, free in the app
    ("presente", "Present", True), ("indefinido", "Preterite", True), ("imperfecto", "Imperfect", False),
    ("perfecto", "Present perfect", False), ("pluscuamperfecto", "Past perfect", False), ("futuro", "Future", False)]
PERSONS = ["yo", "tú", "él / ella / usted", "nosotros", "vosotros", "ellos / ellas / ustedes"]
e = html.escape


def load():
    verbs = {}
    for tid, name, free in TENSES:
        for u in json.loads((CONTENT / f"{tid}.json").read_text(encoding="utf-8"))["units"]:
            for v in u["verbs"]:
                d = verbs.setdefault(v["verbId"], {"inf": v["infinitive"], "en": v["translation"]["en"], "t": {}})
                d["t"][tid] = {"forms": v["forms"], "unit": u["unitId"], "group": u["title"]["en"],
                               "rule": u["microRule"]["en"], "mates": [x["verbId"] for x in u["verbs"]],
                               "mf": {x["verbId"]: x["forms"] for x in u["verbs"]}}
    return verbs


ES = {"presente": "Presente", "indefinido": "P. Indefinido", "imperfecto": "Imperfecto", "perfecto": "P. Perfecto",
      "pluscuamperfecto": "Pluscuamperfecto", "futuro": "Futuro"}


def suffix(words):
    """Longest ending all the forms share: the person ending of this group (0 when the group is too small to say)."""
    if len(words) < 3:
        return 0
    n = 0
    while all(len(w) > n + 1 for w in words) and len({w[-1 - n] for w in words}) == 1:
        n += 1
    return n


REG = {  # regular person endings: a group's shared ending never counts longer than these
    "presente": {"ar": "o as a amos áis an", "er": "o es e emos éis en", "ir": "o es e imos ís en"},
    "indefinido": {"ar": "é aste ó amos asteis aron", "er": "í iste ió imos isteis ieron", "ir": "í iste ió imos isteis ieron"},
    "imperfecto": {"ar": "aba abas aba ábamos abais aban", "er": "ía ías ía íamos íais ían", "ir": "ía ías ía íamos íais ían"},
    "futuro": {k: "é ás á emos éis án" for k in ("ar", "er", "ir")}}


HABER = {"perfecto": "he has ha hemos habéis han".split(),
         "pluscuamperfecto": "había habías había habíamos habíais habían".split()}


def regular(inf, tid):
    """The six forms the verb would have if it followed its class: what the page compares against."""
    base = inf.removesuffix("se")
    stem, c = base[:-2], base[-2:].replace("ír", "ir")
    if tid in HABER:
        return [f"{h} {stem}{'ado' if c == 'ar' else 'ido'}" for h in HABER[tid]]
    if tid == "futuro":
        return [stem + c + x for x in REG[tid][c].split()]  # oír → oiré: the stress moves, the accent goes
    return [stem + x for x in REG[tid][c].split()]


def mark(form, reg):
    """The form as HTML with the part that differs from the regular one in <mark>; plain when it is regular."""
    if form == reg:
        return e(form)
    i = 0
    while i < min(len(form), len(reg)) and form[i] == reg[i]:
        i += 1
    j = 0
    while j < min(len(form), len(reg)) - i and form[-1 - j] == reg[-1 - j]:
        j += 1
    k = len(form) - j
    if k <= i:  # the form is the regular one with letters cut out: mark the letter at the cut
        k = i + 1 if i < len(form) else i
        i = k - 1
    return f"{e(form[:i])}<mark>{e(form[i:k])}</mark>{e(form[k:])}"


def sign(tid, labels=False):
    """The app's tense sign (GlyphTenseSign.swift, box 72 x 22): the axis and the 'now' tick in text colour,
    the mark in the tense's colour. With labels: the big scale of a tense block, as in the app: the axis stretched
    to the full width (x 3), thickness and dots by the height (x 26/22), 'earlier · now · later' under it."""
    kx, ky = (3, 26 / 22) if labels else (1, 1)
    X = lambda x: round(x * kx, 2)
    Y = lambda y: round(y * ky, 2)
    a = lambda x0, y0, x1, y1, w=1.2: f'<path class="a" stroke-width="{Y(w)}" d="M{X(x0)} {Y(y0)}L{X(x1)} {Y(y1)}"/>'
    dot = lambda x, r: f'<circle class="m" cx="{X(x)}" cy="{Y(11)}" r="{Y(r)}"/>'
    axis, top, mark = a(2, 11, 70, 11), 4, ""
    if tid == "indefinido":
        mark = dot(24, 4.2)
    elif tid == "perfecto":
        mark = f'<path class="ms" stroke-width="{Y(2.6)}" d="M{X(26)} {Y(11)}L{X(50) - Y(2.1)} {Y(11)}"/>' + dot(26, 4.2)
    elif tid == "imperfecto":
        d = f"M{X(6)} {Y(11)}" + "".join(f"Q{X(6 + k * 5 + 2.5)} {Y(11 + (5 if k % 2 else -5))} {X(6 + k * 5 + 5)} {Y(11)}" for k in range(8))
        mark = f'<path class="ms" stroke-width="{Y(2.4)}" d="{d}"/>'
    elif tid == "pluscuamperfecto":
        gap = Y(4.9) / kx
        axis = a(2, 11, 34 - gap, 11) + a(34 + gap, 11, 70, 11)
        mark = f'<circle class="ms" stroke-width="{Y(1.6)}" cx="{X(34)}" cy="{Y(11)}" r="{Y(3.6)}"/>' + dot(13, 4.2)
    elif tid == "futuro":
        mark = dot(62, 4.2)
    elif tid == "presente":
        top, mark = 0.8, dot(36, 3.36) + dot(50, 4.41) + dot(64, 3.36)
    svg = (f'<svg class="sg{" big" if labels else ""} tc-{tid}" viewBox="0 0 {X(72)} {Y(22)}" aria-hidden="true">'
           f'{axis}{a(50, top, 50, 18, 1.6)}{mark}</svg>')
    if labels:
        return f'<div class="t-scale tc-{tid}" aria-hidden="true">{svg}<p><span>earlier</span><span>now</span><span>later</span></p></div>'
    return svg


def quiz_tense(vid, tid, name, t):
    others = [m for m in t["mates"] if m != vid]
    cls = lambda m: m.removesuffix("se")[-2:]  # -ar / -er / -ir
    kin = [fs for m, fs in t["mf"].items() if cls(m) == cls(vid)]
    group = kin if len(kin) >= 3 else list(t["mf"].values())
    return {"id": tid, "name": name, "es": ES[tid], "forms": t["forms"], "rule": t["rule"],
            "ends": [0 if " " in f or tid not in REG else
                     min(suffix([fs[p] for fs in group]), len(REG[tid][cls(vid).replace("ír", "ir")].split()[p]))
                     for p, f in enumerate(t["forms"])],
            "same": [[m, t["mf"][m]] for m in others[:2]], "sign": sign(tid)}


LASTMOD = "__LASTMOD__"
PUBLISHER = {"@type": "Organization", "name": "itoroapps", "url": f"{SITE}/"}
DATES = Path(__file__).with_name("kvizy-daty.json")  # page → hash and the day its content last changed (sitemap lastmod)


def verb_term(vid, v):
    return {"@type": "DefinedTerm", "name": v["inf"], "description": v["en"], "inLanguage": "es",
            "url": f"{SITE}/verbisto/conjugation/{vid}/", "inDefinedTermSet": f"{SITE}/verbisto/conjugation/"}


def shell(title, desc, url, crumbs, h1, dek, main, script="", before_main="", node=None):
    """One page of the verb section: the site's bars, the quiz styles, a head, then main."""
    trail = [("Verbisto", f"{SITE}/verbisto/")] + crumbs
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": k + 1, "name": n, "item": u} for k, (n, u) in enumerate(trail)]}
    if node:  # what the page is, for search and AI answers; LASTMOD is filled in by main() from the page's hash
        ld = {"@context": "https://schema.org", "@graph": [{k: v for k, v in ld.items() if k != "@context"},
              {"url": url, "inLanguage": "en", "isAccessibleForFree": True, "dateModified": LASTMOD, "publisher": PUBLISHER, **node}]}
    kick = "".join(f'<a href="{u.removeprefix(SITE)}">{e(n.lower())}</a>' for n, u in crumbs[:-1])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · Verbisto</title>
<meta name="description" content="{e(desc)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/blog/blog.css">
<link rel="stylesheet" href="/verbisto/quiz/quiz.css?v=8">
<link rel="preload" href="/verbisto/fonts/Manrope.woff2" as="font" type="font/woff2" crossorigin>
<meta property="og:type" content="website">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/verbisto/img/og-en.jpg">
<script src="/app-banner.js?v=2" data-app="6836263523" defer></script>
{script}<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="bar">
  <a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>
  <nav><a class="app" href="/lexito/"><img src="/img/lexito-icon.webp" alt="" width="18" height="18"><span>léxito</span></a><a class="app" href="/verbisto/"><img src="/img/verbisto-icon.webp" alt="" width="18" height="18"><span>verbisto</span></a><a href="/blog/">blog</a><a href="/verbisto/conjugation/" aria-current="true">verbs</a></nav>
</header>
<header class="head">
  <nav class="kicker" aria-label="Breadcrumb">{kick}<span>Spain Spanish</span></nav>
  <h1>{h1}</h1>
  <p class="dek">{dek}</p>
</header>
{before_main}<main class="body">
{main}</main>
<footer><span>itoro·apps — independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a></span><span>No cookies, no analytics on this site.</span></footer>
</body>
</html>
"""


def app_box(vid, v, tl, where):
    free = " and ".join(tid.capitalize() for tid, _, f in tl if f)
    return (f'<aside class="inapp" id="app" aria-label="Verbisto"><div class="phone raw"><picture><source srcset="/verbisto/img/razbor-en-dark.webp" media="(prefers-color-scheme: dark)">'
            f'<img src="/verbisto/img/razbor-en-light.webp" alt="Verbisto marking the wrong part of a verb form" loading="lazy"></picture></div>'
            f'<div><h3>{e(v["inf"].capitalize())} and the other common verbs in Verbisto.</h3><p>Our iPhone app for Spain Spanish brings back the forms you get wrong until they stick. {free} are free forever.</p>'
            f'<a class="get" href="https://apps.apple.com/app/apple-store/id6836263523?pt=129550662&amp;ct={where}-{vid}&amp;mt=8"><img src="/verbisto/img/ikonka-120.png" alt="" width="28" height="28">Get Verbisto on the App Store</a></div></aside>\n')


def reads(vid, v):
    """Blog articles that answer this verb's questions; an article appears here once it is published."""
    def odd(tid):
        return tid in v["t"] and v["t"][tid]["forms"] != regular(v["inf"], tid)
    want = (["spanish-past-tense-irregular-verbs"] if odd("indefinido") else []) \
        + (["spanish-future-tense-irregular-verbs"] if odd("futuro") else []) \
        + (["preterite-or-present-perfect-spain"] if "indefinido" in v["t"] and "perfecto" in v["t"] else []) \
        + ["vosotros-conjugation"]
    cards = []
    for slug in want:
        f = ROOT / "docs/blog" / slug / "index.html"
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?) · itoroapps</title>", t).group(1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t).group(1)
        cards.append(f'<a class="ref-card" href="/blog/{slug}/"><span><b>{title}</b>{desc}</span><i aria-hidden="true">→</i></a>')
    return f'<nav class="reads" aria-label="From the blog"><p>From the blog</p>{"".join(cards[:3])}</nav>\n' if cards else ""


def sources(inf):
    return (f'<section class="notes"><h2>Sources</h2>\n<ol><li>The forms and rules on this page come from Verbisto\'s verb list, the same data the app uses. '
            f'Check them against the Real Academia Española conjugation table: <a href="https://dle.rae.es/{e(inf)}">dle.rae.es/{e(inf)}</a></li></ol>\n'
            f'<p class="checked">Made by the <a href="/about/">itoroapps team</a> · Found a mistake? <a href="mailto:hello@itoroapps.com">hello@itoroapps.com</a></p></section>\n')


SHORT = ["yo", "tú", "él / ella / usted", "nosotros", "vosotros", "ellos / ellas / ustedes"]
# phones show one tense of the big table at a time; the chips above it switch
PICK = """<script>document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest(".conj-pick button");if(!b)return;
var c=b.closest(".conj");c.dataset.show=b.dataset.c;c.querySelectorAll(".conj-pick button").forEach(function(x){x.setAttribute("aria-pressed",x===b)});b.scrollIntoView({inline:"nearest",block:"nearest",behavior:"smooth"})});</script>
"""


def in_short(inf, v, tl):
    """One plain sentence search engines and AI answers can quote: where the verb is irregular, with real forms."""
    who = ["yo", "tú", "él", "nosotros", "vosotros", "ellos"]
    odd, ok, part = [], [], None
    for tid, n, _ in tl:
        f, reg = v["t"][tid]["forms"], regular(inf, tid)
        bad = [p for p in range(6) if f[p] != reg[p]]
        if tid in HABER and len(bad) == 6:
            part = f[0].split(" ", 1)[1]
        elif bad:
            odd.append(f"the {n.lower()} ({', '.join(f'{who[p]} {f[p]}' for p in bad[:2])})")
        else:
            ok.append(n.lower())
    if part:
        odd.append(f"the past participle ({part})")
    if not odd:
        return f"{inf.capitalize()} is a regular -{inf[-2:]} verb: every form follows the pattern."
    and_ = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    return (f"{inf.capitalize()} is irregular in {and_(odd)}"
            + (f"; regular in the {and_(ok)}." if ok else "."))


def conj_page(vid, v, made):
    """The reference page: the whole verb in one table, then what is odd, then one block per tense."""
    inf, tl = v["inf"], [t for t in TENSES if t[0] in v["t"]]
    quiz = f"/verbisto/quiz/{vid}/"
    head = "".join(f'<th scope="col" class="tc-{tid}" data-c="{tid}">{sign(tid)}<span>{ES[tid]}</span></th>' for tid, _, _ in tl)
    rows = "".join(f'<tr><th scope="row">{who}</th>' + "".join(
        f'<td class="tc-{tid}" data-c="{tid}" lang="es">{mark(v["t"][tid]["forms"][p], regular(inf, tid)[p])}</td>' for tid, _, _ in tl) + "</tr>"
        for p, who in enumerate(SHORT))
    pick = "".join(f'<button type="button" class="tc-{tid}" data-c="{tid}" aria-pressed="{str(k == 0).lower()}">{sign(tid)}{ES[tid]}</button>'
                   for k, (tid, _, _) in enumerate(tl))
    table = (f'<section class="conj" data-show="{tl[0][0]}" aria-label="All forms of {e(inf)}">'
             f'<div class="conj-pick" role="group" aria-label="Tense">{pick}</div>'
             f'<p class="conj-note">Marked: the part that breaks the regular -{inf.removesuffix("se")[-2:]} pattern.</p>'
             f'<div class="conj-scroll"><table><thead><tr><td></td>{head}</tr></thead><tbody>{rows}</tbody></table></div></section>\n'
             f'<a class="conj-cta" href="{quiz}"><span><b>Practise <span lang="es">{e(inf)}</span></b>12 questions. You type each form; a mistake shows which part is off.</span><i aria-hidden="true">→</i></a>\n')
    blocks, odd, chips = [], [], []
    for tid, n, free in tl:
        t = v["t"][tid]
        reg = regular(inf, tid)
        bad = [p for p, f in enumerate(t["forms"]) if f != reg[p]]
        rows = "".join(f'<tr{" class=odd" if p in bad else ""}><th scope="row">{p_}</th><td lang="es">{mark(f, reg[p])}</td></tr>'
                       for p, (p_, f) in enumerate(zip(PERSONS, t["forms"])))
        mates = [m for m in t["mates"] if m != vid and m in made][:8]
        like = "".join(f'<a href="/verbisto/conjugation/{m}/" lang="es">{m}</a>' for m in mates if m in made)
        tag = "regular" if not bad else "all six irregular" if len(bad) == 6 else f"{len(bad)} of 6 irregular"
        chips.append(f'<a href="#{tid}" class="tc-{tid}{" odd" if bad else ""}">{sign(tid)}<span>{ES[tid]}<small>{tag}</small></span></a>')
        if bad:
            if tid in HABER and len(bad) == 6:  # one participle carries the whole tense: show it once
                got = t["forms"][0].split(" ", 1)[1]
                shown = f'{HABER[tid][0]}, {HABER[tid][1]}… + {mark(got, reg[0].split(" ", 1)[1])}'
            else:
                shown = " · ".join(mark(t["forms"][p], reg[p]) for p in bad[:3]) + (" …" if len(bad) > 3 else "")
            odd.append(f'<li><a href="#{tid}" class="tc-{tid}"><span>{sign(tid)}{ES[tid]}</span><b lang="es">{shown}</b></a></li>')
        blocks.append(
            f'<section class="tense tc-{tid}{" is-odd" if bad else ""}" id="{tid}">\n'
            f'<div class="t-text"><h2>{n} <small lang="es">{ES[tid]}</small></h2>\n'
            f'{sign(tid, True)}<p class="t-tag">{tag}</p>\n'
            f'<p class="rule"><b>{e(t["group"])}.</b> {e(t["rule"])}</p>\n'
            + (f'<div class="t-same"><p>Built the same way: <b>{e(t["group"])}</b></p><div>{like}</div></div>\n' if like else "")
            + f'</div>\n<table class="t-forms"><tbody>{rows}</tbody></table>\n'
            f'<a class="t-try" href="{quiz}?t={tid}">Practise the {n.lower()}</a>\n</section>\n')
    head = (f'<section class="odd-card" aria-labelledby="odd-h"><h2 id="odd-h">What is irregular in <span lang="es">{e(inf)}</span></h2>'
            + (f'<p>Marked: the part that breaks the regular -{inf.removesuffix("se")[-2:]} pattern.</p><ul>{"".join(odd)}</ul>' if odd else
               f'<p><span lang="es">{e(inf)}</span> is regular in every tense here: learn the endings once and they work.</p>')
            + "</section>\n"
            + f'<nav class="t-nav" aria-label="Tenses">{"".join(chips)}</nav>\n')
    url = f"{SITE}/verbisto/conjugation/{vid}/"
    names = ", ".join(n.lower() for _, n, _ in tl)
    top = ", ".join(n.lower() for tid, n, _ in tl if tid in ("presente", "indefinido", "imperfecto"))
    return shell(f"{inf.capitalize()} conjugation: {top}, vosotros included",
                 f"All forms of {inf} ({v['en']}) in the {names}, the way Spain uses it. The irregular parts are marked.",
                 url, [("Conjugation", f"{SITE}/verbisto/conjugation/"), (inf, url)],
                 f'<span class="verb" lang="es">{e(inf.capitalize())}</span> conjugation',
                 f'<span lang="es">{e(inf)}</span> — {e(v["en"])}. {e(in_short(inf, v, tl))} All {len(tl)} tenses the way Spain speaks, vosotros included.',
                 head + "".join(blocks) + reads(vid, v) + app_box(vid, v, tl, "conj") + sources(inf), script=PICK, before_main=table,
                 node={"@type": "LearningResource", "name": f"{inf.capitalize()} conjugation", "description": in_short(inf, v, tl),
                       "learningResourceType": "conjugation table", "educationalUse": "reference",
                       "teaches": f"All forms of the Spanish verb {inf} ({v['en']}) in the {names}, as used in Spain, vosotros included",
                       "about": verb_term(vid, v)})


def page(vid, v, made):
    """The quiz page: the quiz alone; the reference is a page of its own."""
    inf, tl = v["inf"], [t for t in TENSES if t[0] in v["t"]]
    url = f"{SITE}/verbisto/quiz/{vid}/"
    names = ", ".join(n.lower() for _, n, _ in tl)
    data = {"verb": inf, "en": v["en"], "persons": PERSONS, "ref": f"/verbisto/conjugation/{vid}/",
            "tenses": [quiz_tense(vid, tid, n, v["t"][tid]) for tid, n, _ in tl]}
    quiz = (f'<div class="qwrap"><section class="quiz" id="quiz" aria-label="Quiz">\n'
            f'<script type="application/json" id="quiz-data">{json.dumps(data, ensure_ascii=False)}</script>\n'
            f'<noscript><p>The quiz needs JavaScript. <a href="{data["ref"]}">All forms of {e(inf)}</a> are on their own page.</p></noscript>\n'
            f'</section></div>\n')
    ref = (f'<a class="ref-card" href="{data["ref"]}"><span><b>All forms of <span lang="es">{e(inf)}</span></b>'
           f'Every tense in one table, the irregular parts marked, the rule for each tense.</span><i aria-hidden="true">→</i></a>\n')
    return shell(f"{inf.capitalize()} conjugation quiz: type every form, vosotros included",
                 f"Practise {inf} ({v['en']}) in the {names}, the way Spain uses it. Type each form; a mistake shows which part went wrong.",
                 url, [("Verb quizzes", f"{SITE}/verbisto/quiz/"), (inf, url)],
                 f'<span class="verb" lang="es">{e(inf.capitalize())}</span> quiz',
                 f'<span lang="es">{e(inf)}</span> — {e(v["en"])}. Type each form yourself, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark.',
                 ref + app_box(vid, v, tl, "quiz") + sources(inf),
                 script='<script src="/verbisto/quiz/quiz.js?v=5" defer></script>\n', before_main=quiz,
                 node={"@type": "Quiz", "name": f"{inf.capitalize()} conjugation quiz", "educationalUse": "practice",
                       "description": f"Type every form of {inf} ({v['en']}) in the {names}; a mistake shows which part went wrong.",
                       "about": verb_term(vid, v)})


def index(verbs, made, kind):
    quiz = kind == "quiz"
    base = "/verbisto/quiz/" if quiz else "/verbisto/conjugation/"
    items = "".join(f'<li><a href="{base}{m}/"><b lang="es">{m}</b><span>{e(verbs[m]["en"])}</span></a></li>' for m in made)
    title = "Spanish verb quizzes" if quiz else "Spanish verb conjugation"
    dek = (f"Pick one of {len(made)} common verbs and type its forms, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark." if quiz else
           f"Every form of {len(made)} of the most used verbs, the way Spain speaks, vosotros included. The irregular parts are marked.")
    return shell(f"{title}, vosotros included", dek, f"{SITE}{base}", [(title, f"{SITE}{base}")], title, dek, f'<ul class="verbs">{items}</ul>\n',
                 node={"@type": "CollectionPage", "name": title, "description": dek, "mainEntity": {"@type": "ItemList", "numberOfItems": len(made),
                       "itemListElement": [{"@type": "ListItem", "position": k + 1, "name": m, "url": f"{SITE}{base}{quote(m)}/"} for k, m in enumerate(made)]}})


def main(args):
    verbs = load()
    want = args or BATCH
    bad = [w for w in want if w not in verbs]
    if bad:
        sys.exit(f"not in the app: {bad}")
    # a page needs the present and one more tense: "acostarse" with only the perfect tenses would answer nobody's search
    thin = [w for w in want if "presente" not in verbs[w]["t"] or len(verbs[w]["t"]) < 2]
    if thin:
        sys.exit(f"too few tenses in the app for a page: {thin}")
    made = sorted({p.name for p in OUT.iterdir() if (p / "index.html").exists()} | set(want)) if OUT.exists() else sorted(want)
    REF = OUT.parent / "conjugation"
    dates = json.loads(DATES.read_text(encoding="utf-8")) if DATES.exists() else {}
    today = datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
    def write(path, html):  # lastmod moves only when the page itself changed, so the date stays honest
        key = path.parent.relative_to(OUT.parent.parent).as_posix() + "/"
        h = hashlib.sha256(html.encode()).hexdigest()[:16]
        if dates.get(key, {}).get("h") != h:
            dates[key] = {"h": h, "d": today}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html.replace(LASTMOD, dates[key]["d"]), encoding="utf-8")
    for vid in made:  # every page again, so "same pattern" links reach new pages
        for d, build in ((OUT, page), (REF, conj_page)):
            write(d / vid / "index.html", build(vid, verbs[vid], set(made)))
    write(OUT / "index.html", index(verbs, made, "quiz"))
    write(REF / "index.html", index(verbs, made, "conj"))
    DATES.write_text(json.dumps(dates, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    sm = OUT.parent / "sitemap.xml"  # quiz/conjugation lines rebuilt, the rest kept
    keep = [l for l in sm.read_text(encoding="utf-8").splitlines()
            if "/verbisto/quiz/" not in l and "/verbisto/conjugation/" not in l and l.strip() != "</urlset>"]
    new = [f"  <url><loc>{SITE}/verbisto/{k}/{quote(m)}</loc><lastmod>{dates[f'verbisto/{k}/{m}']['d']}</lastmod></url>"  # oír → o%C3%ADr: sitemaps want escaped URLs
           for k in ("conjugation", "quiz") for m in ["", *(f"{x}/" for x in made)]]
    sm.write_text("\n".join(keep + new + ["</urlset>"]) + "\n", encoding="utf-8")
    ll = OUT.parent / "llms.txt"  # the pages line and a "## Verbs" section with one quotable fact per verb follow the pages
    lines, out, skip = ll.read_text(encoding="utf-8").split("\n"), [], False
    for l in lines:
        if l.startswith("## "):
            skip = l == "## Verbs"
            if l == "## Optional":
                out += ["## Verbs", "", "One line per verb: the meaning, then where it is irregular (forms as used in Spain). The quiz for each verb is the same address with /quiz/ instead of /conjugation/.", ""]
                out += [f"- [{m}]({SITE}/verbisto/conjugation/{quote(m)}/): {verbs[m]['en']}. "
                        + in_short(verbs[m]["inf"], verbs[m], [t for t in TENSES if t[0] in verbs[m]["t"]]) for m in made] + [""]
        if skip:
            continue
        out.append(f"- Each verb has two pages, {SITE}/verbisto/conjugation/<verb>/ (all forms, irregular parts marked, the rule for each tense) "
                   f"and {SITE}/verbisto/quiz/<verb>/ (a typing quiz). {len(made)} verbs, listed with what is irregular in each under Verbs below."
                   if l.startswith("- Each verb has two pages") else l)
    ll.write_text("\n".join(out), encoding="utf-8")
    print(f"{len(made)} quiz pages: {', '.join(made)}")


if __name__ == "__main__":
    main(sys.argv[1:])
