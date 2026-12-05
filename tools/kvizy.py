"""Verb quiz pages: docs/verbisto/quiz/<verb>/ and the index docs/verbisto/quiz/.

Forms and rules come straight from Verbisto's content (the app's JSON), so the site never
disagrees with the app. Only the tenses the app has for a verb are shown and asked.

  python3 -I tools/kvizy.py                 # the batch in BATCH
  python3 -I tools/kvizy.py tener hacer     # just these
"""
import html, json, sys
from pathlib import Path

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
        return [base + x for x in REG[tid][c].split()]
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


def page(vid, v, made):
    inf, tl = v["inf"], [t for t in TENSES if t[0] in v["t"]]
    url = f"{SITE}/verbisto/quiz/{vid}/"
    names = ", ".join(n.lower() for _, n, _ in tl)
    title = f"{inf.capitalize()} conjugation quiz: type every form, vosotros included"
    desc = (f"Practise {inf} ({v['en']}) in the {names}, the way Spain uses it. "
            f"Type each form; a mistake shows which part went wrong.")
    data = {"verb": inf, "en": v["en"], "persons": PERSONS,
            "tenses": [quiz_tense(vid, tid, n, v["t"][tid]) for tid, n, _ in tl]}
    blocks, odd, chips = [], [], []
    for tid, n, free in tl:
        t = v["t"][tid]
        reg = regular(inf, tid)
        bad = [p for p, f in enumerate(t["forms"]) if f != reg[p]]
        rows = "".join(f'<tr{" class=odd" if p in bad else ""}><th scope="row">{p_}</th><td lang="es">{mark(f, reg[p])}</td></tr>'
                       for p, (p_, f) in enumerate(zip(PERSONS, t["forms"])))
        mates = [m for m in t["mates"] if m != vid][:8]
        like = "".join((f'<a href="/verbisto/quiz/{m}/" lang="es">{m}</a>' if m in made else f'<span lang="es">{m}</span>') for m in mates)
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
            f'<a class="t-try" href="#quiz" data-t="{tid}">Practise the {n.lower()}</a>\n</section>\n')
    head = (f'<section class="odd-card" aria-labelledby="odd-h"><h2 id="odd-h">What is irregular in <span lang="es">{e(inf)}</span></h2>'
            + (f'<p>Marked: the part that breaks the regular -{inf.removesuffix("se")[-2:]} pattern.</p><ul>{"".join(odd)}</ul>' if odd else
               f'<p><span lang="es">{e(inf)}</span> is regular in every tense here: learn the endings once and they work.</p>')
            + "</section>\n"
            + f'<nav class="t-nav" aria-label="Tenses">{"".join(chips)}</nav>\n')
    blocks.insert(0, head)
    free = [tid.capitalize() for tid, _, f in tl if f]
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
<link rel="stylesheet" href="/verbisto/quiz/quiz.css?v=4">
<link rel="preload" href="/verbisto/fonts/Manrope.woff2" as="font" type="font/woff2" crossorigin>
<meta property="og:type" content="website">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/verbisto/img/og-en.jpg">
<script src="/app-banner.js?v=2" data-app="6836263523" defer></script>
<script src="/verbisto/quiz/quiz.js?v=4" defer></script>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Verbisto", "item": f"{SITE}/verbisto/"},
        {"@type": "ListItem", "position": 2, "name": "Verb quizzes", "item": f"{SITE}/verbisto/quiz/"},
        {"@type": "ListItem", "position": 3, "name": inf, "item": url}]}, ensure_ascii=False)}</script>
</head>
<body>
<header class="bar">
  <a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>
  <nav><a href="/lexito/">léxito</a><a href="/verbisto/" aria-current="true">verbisto</a><a href="/blog/">blog</a></nav>
</header>
<header class="head">
  <nav class="kicker" aria-label="Breadcrumb"><a href="/verbisto/quiz/">verb quizzes</a><span>Spain Spanish</span><span>{len(tl)} tenses</span></nav>
  <h1><span lang="es">{e(inf.capitalize())}</span> conjugation quiz</h1>
  <p class="dek"><span lang="es">{e(inf)}</span> — {e(v['en'])}. Type each form yourself, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark.</p>
</header>
<div class="qwrap"><section class="quiz" id="quiz" aria-label="Quiz">
<script type="application/json" id="quiz-data">{json.dumps(data, ensure_ascii=False)}</script>
<noscript><p>The quiz needs JavaScript. The full tables are below.</p></noscript>
</section></div>
<main class="body">
{"".join(blocks)}<aside class="inapp" id="app" aria-label="Verbisto"><div class="phone raw"><picture><source srcset="/verbisto/img/razbor-en-dark.webp" media="(prefers-color-scheme: dark)"><img src="/verbisto/img/razbor-en-light.webp" alt="Verbisto marking the wrong part of a verb form" loading="lazy"></picture></div><div><h3>{e(inf.capitalize())} and the other common verbs in Verbisto.</h3><p>Our iPhone app for Spain Spanish brings back the forms you get wrong until they stick. {" and ".join(free)} are free forever.</p><a class="get" href="https://apps.apple.com/app/apple-store/id6836263523?pt=129550662&amp;ct=quiz-{vid}&amp;mt=8"><img src="/verbisto/img/ikonka-120.png" alt="" width="28" height="28">Get Verbisto on the App Store</a></div></aside>
<section class="notes"><h2>Sources</h2>
<ol><li>The forms and rules on this page come from Verbisto's verb list, the same data the app uses. Check them against the Real Academia Española conjugation table: <a href="https://dle.rae.es/{e(inf)}">dle.rae.es/{e(inf)}</a></li></ol>
<p class="checked">Made by the <a href="/about/">itoroapps team</a> · Found a mistake? <a href="mailto:hello@itoroapps.com">hello@itoroapps.com</a></p></section>
</main>
<footer><span>itoro·apps — independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a></span><span>No cookies, no analytics on this site.</span></footer>
</body>
</html>
"""


def index(verbs, made):
    items = "".join(f'<li><a href="/verbisto/quiz/{m}/"><b lang="es">{m}</b><span>{e(verbs[m]["en"])}</span></a></li>' for m in made)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spanish verb conjugation quizzes, vosotros included · Verbisto</title>
<meta name="description" content="Free conjugation quizzes for the most used Spanish verbs, the way Spain speaks: type each form, see which part went wrong.">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{SITE}/verbisto/quiz/">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="/blog/blog.css">
<link rel="stylesheet" href="/verbisto/quiz/quiz.css?v=4">
<script src="/app-banner.js?v=2" data-app="6836263523" defer></script>
</head>
<body>
<header class="bar">
  <a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>
  <nav><a href="/lexito/">léxito</a><a href="/verbisto/" aria-current="true">verbisto</a><a href="/blog/">blog</a></nav>
</header>
<header class="head">
  <nav class="kicker"><a href="/verbisto/">verbisto</a><span>Spain Spanish</span></nav>
  <h1>Spanish verb quizzes</h1>
  <p class="dek">Pick a verb and type its forms, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark.</p>
</header>
<main class="body"><ul class="verbs">{items}</ul></main>
<footer><span>itoro·apps — independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a></span><span>No cookies, no analytics on this site.</span></footer>
</body>
</html>
"""


def main(args):
    verbs = load()
    want = args or BATCH
    bad = [w for w in want if w not in verbs]
    if bad:
        sys.exit(f"not in the app: {bad}")
    made = sorted({p.name for p in OUT.iterdir() if (p / "index.html").exists()} | set(want)) if OUT.exists() else sorted(want)
    for vid in made:  # every page again, so "same pattern" links reach new pages
        (OUT / vid).mkdir(parents=True, exist_ok=True)
        (OUT / vid / "index.html").write_text(page(vid, verbs[vid], set(made)), encoding="utf-8")
    (OUT / "index.html").write_text(index(verbs, made), encoding="utf-8")
    print(f"{len(made)} quiz pages: {', '.join(made)}")


if __name__ == "__main__":
    main(sys.argv[1:])
