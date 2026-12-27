"""Verb section pages: reference (docs/verbisto/conjugation/<verb>/), practice (docs/verbisto/quiz/<verb>/), the two lists,
search.json, the verbs lines of the sitemap and llms.txt.

Forms and rules come from Verbisto's content (the app's JSON), the tenses the app does not have yet from tools/vremena-dobavka.json
(formed by the regular rules, checked in load()), so the site never disagrees with the app: where both have a tense, the app wins.

  python3 -I tools/kvizy.py                 # every verb that has a page (+ the ones in BATCH)
  python3 -I tools/kvizy.py tener hacer     # these too, then everything again
"""
import hashlib, html, json, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/verbisto/quiz"
REF = ROOT / "docs/verbisto/conjugation"
# the app's content: next to this repository's sibling checkout on the maker's machine; CONJUGADOR_CONTENT overrides
import os
CONTENT = Path(os.environ.get("CONJUGADOR_CONTENT") or Path.home() / "Conjugador/Conjugador/Content/Resources/es")
EXTRA = Path(__file__).with_name("vremena-dobavka.json")  # the tenses the app lacks, 65 verbs
SITE = "https://itoroapps.com"
# first batch: the verbs people search most, all in the app
BATCH = ["ser", "estar", "tener", "ir", "hacer", "hablar", "comer", "vivir", "poder", "querer", "decir", "saber"]

TENSES = [  # id, English name, free in the app
    ("presente", "Present", True), ("indefinido", "Preterite", True), ("imperfecto", "Imperfect", False),
    ("perfecto", "Present perfect", False), ("pluscuamperfecto", "Past perfect", False), ("futuro", "Future", False)]
KEY = {"presente": "pres", "indefinido": "pret", "imperfecto": "impf", "perfecto": "perf", "pluscuamperfecto": "past", "futuro": "fut"}
BYKEY = {k: t for t, k in KEY.items()}
MEAN = {"presente": "What is, and what usually happens.", "indefinido": "Happened and ended.",
        "imperfecto": "Was going on, kept happening, set the scene.", "perfecto": "A past still tied to now.",
        "pluscuamperfecto": "The past before the past.", "futuro": "What is still to come."}
PERSONS = ["yo", "tú", "él / ella / usted", "nosotros", "vosotros", "ellos / ellas / ustedes"]
PR = ["yo", "tú", "él, ella, usted", "nosotros", "vosotros", "ellos, ustedes"]  # the labels beside the forms
ES = {"presente": "Presente", "indefinido": "P. Indefinido", "imperfecto": "Imperfecto", "perfecto": "P. Perfecto",
      "pluscuamperfecto": "Pluscuamperfecto", "futuro": "Futuro"}
# the one live sentence we have: a real phrase with its translation (tener, preterite, vosotros)
PHRASE = {("tener", "indefinido", 4): {"pre": "Ayer", "post": "calor.", "en": "You were all hot yesterday."}}
e = html.escape
et = lambda s: html.escape(s, quote=False)


def load():
    """Every verb with its tenses: the app's data, then the missing tenses from the addition. Checks the addition on the way."""
    verbs = {}
    for tid, name, free in TENSES:
        for u in json.loads((CONTENT / f"{tid}.json").read_text(encoding="utf-8"))["units"]:
            for v in u["verbs"]:
                d = verbs.setdefault(v["verbId"], {"inf": v["infinitive"], "en": v["translation"]["en"], "t": {}, "added": []})
                d["t"][tid] = {"forms": v["forms"], "unit": u["unitId"], "group": u["title"]["en"],
                               "rule": u["microRule"]["en"], "mates": [x["verbId"] for x in u["verbs"]]}
    extra = json.loads(EXTRA.read_text(encoding="utf-8"))
    both, odd, n = [], [], 0
    for vid, o in extra.items():
        v = verbs[vid]
        for k, x in o["t"].items():
            tid = BYKEY[k]
            if tid in v["t"]:  # in both: the app is right
                both.append((vid, tid))
                continue
            plain = [re.sub("</?b>", "", f) for f in x["f"]]
            reg = regular(v["inf"], tid)
            for p, f in enumerate(x["f"]):
                n += 1
                if bold(plain[p], reg[p]) != f:  # the irregular part found here must be the one the addition marked
                    odd.append((vid, tid, p, f, bold(plain[p], reg[p])))
            m = re.fullmatch(r"<b>(.*?)</b> ?(.*)", x["rule"], re.S)
            v["t"][tid] = {"forms": plain, "unit": "extra", "group": m[1].removesuffix("."), "rule": m[2], "mates": x["same"]}
            v["added"].append(tid)
    if odd:
        sys.exit(f"the marked part of the addition differs from mark(): {odd[:5]} ({len(odd)} forms)")
    for vid, d in verbs.items():
        if vid in extra:
            assert set(d["t"]) == {t for t, _, _ in TENSES}, (vid, sorted(d["t"]))
            ts = [t for t, _, _ in TENSES if t in d["t"]]
            d["t"] = {t: d["t"][t] for t in ts}
    load.report = {"forms_checked": n, "in_both_kept_from_app": both}
    return verbs


def regular(inf, tid):  # (below: the regular endings; defined before load() runs)
    base = inf.removesuffix("se")
    stem, c = base[:-2], base[-2:].replace("ír", "ir")
    if tid in HABER:
        return [f"{h} {stem}{'ado' if c == 'ar' else 'ido'}" for h in HABER[tid]]
    if tid == "futuro":
        return [stem + c + x for x in REG[tid][c].split()]  # oír → oiré: the stress moves, the accent goes
    return [stem + x for x in REG[tid][c].split()]


REG = {  # regular person endings
    "presente": {"ar": "o as a amos áis an", "er": "o es e emos éis en", "ir": "o es e imos ís en"},
    "indefinido": {"ar": "é aste ó amos asteis aron", "er": "í iste ió imos isteis ieron", "ir": "í iste ió imos isteis ieron"},
    "imperfecto": {"ar": "aba abas aba ábamos abais aban", "er": "ía ías ía íamos íais ían", "ir": "ía ías ía íamos íais ían"},
    "futuro": {k: "é ás á emos éis án" for k in ("ar", "er", "ir")}}


HABER = {"perfecto": "he has ha hemos habéis han".split(),
         "pluscuamperfecto": "había habías había habíamos habíais habían".split()}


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


bold = lambda form, reg: mark(form, reg).replace("<mark>", "<b>").replace("</mark>", "</b>")
bracket = lambda form, reg: mark(form, reg).replace("<mark>", "[").replace("</mark>", "]")  # search.json: the odd part in [ ]


LASTMOD = "__LASTMOD__"
METKA = '<script src="/app-banner.js?v=2" defer></script>\n'  # no data-app: no strip, only the network's mark on App Store links
PUBLISHER = {"@type": "Organization", "name": "itoroapps", "url": f"{SITE}/"}
DATES = Path(__file__).with_name("kvizy-daty.json")  # page → hash and the day its content last changed (sitemap lastmod)


def verb_term(vid, v):
    return {"@type": "DefinedTerm", "name": v["inf"], "description": v["en"], "inLanguage": "es",
            "url": f"{SITE}/verbisto/conjugation/{vid}/", "inDefinedTermSet": f"{SITE}/verbisto/conjugation/"}


def asset(path):
    """/verbisto/…/file.ext?v=<hash of the file>: the address changes when the file does."""
    p = ROOT / "docs" / path.lstrip("/")
    return f"{path}?v={hashlib.sha256(p.read_bytes()).hexdigest()[:8]}"


# Links in the HTML carry the tense as #t=: for a search engine ?t= is one more page to crawl (1300 of them), #t= is the same page. The page itself turns it into ?t=.
# one line in <head>, before the first frame: what the page needs to start in the right place. Sizes, the tense (?t= and #),
# the classes the stylesheet waits for. window.vkR runs again when the window is resized (verbs.js).
HEAD_JS = """<script>(function(){var K={presente:"pres",indefinido:"pret",imperfecto:"impf",perfecto:"perf",pluscuamperfecto:"past",futuro:"fut"},h=document.documentElement;
window.vkR=function(){var w=h.clientWidth,H=innerHeight,m=matchMedia("(max-width:1099px)").matches,b=m&&w>=600&&H<500,l=m&&(b||w<600&&H<620);
h.classList.toggle("nizko",l);h.classList.toggle("bok",b);[["--W",w+"px"],["--cw",(m?Math.min(w,672):Math.min(1200,w-80))+"px"],["--s",Math.min(1,w/1440)],["--qx",Math.min(1.35,w/1440)]].forEach(function(x){h.style.setProperty(x[0],x[1])})};
if(/^#t=/.test(location.hash))history.replaceState(history.state,"",location.pathname+"?"+location.hash.slice(1));
h.classList.add("js");vkR();h.dataset.t=K[location.hash.slice(1)]||K[new URLSearchParams(location.search).get("t")]||"pres"})()</script>
"""
# right under the table (desktop): the size of the forms and the columns are measured here, so the first frame is already right
FIT_JS = """<script>window.vkF=function(){var h=document.documentElement,t=document.querySelector(".t1"),$=function(q){return document.querySelector(q)};if(!t)return;
if(matchMedia("(max-width:1099px)").matches){$(".go1").style.width=$("#svet1").style.width=$(".h1 .l").style.width=$("h1").style.fontSize="";return}
var W=h.clientWidth,CW=Math.min(1200,W-80),S=Math.min(1,W/1440),g=document.createElement("canvas").getContext("2d"),T=[].slice.call(t.querySelectorAll("thead th[data-t]")),FS=26.5,cw,x,n=0;
g.font="100px "+getComputedStyle(h).getPropertyValue("--serif");
var len=T.map(function(th){return Math.max.apply(0,[].map.call(t.querySelectorAll("tbody td[data-t="+th.dataset.t+"]"),function(c){return g.measureText(c.textContent).width*(c.querySelector("b")?1.035:1)}))/100}),
sum=function(a){return a.reduce(function(p,q){return p+q},0)};
do{FS-=.5;cw=len.map(function(l){return Math.max(126,l*FS+28)})}while(sum(cw)>CW-120&&FS>16.5);
x=Math.max(0,Math.min(52,(CW-120-sum(cw))/T.length));cw=[120].concat(cw.map(function(c){return c+x}));
var TW=Math.round(sum(cw)),FW=Math.round(1060*S+Math.max(0,(W-1440)/2)),kr=W-FW+(-167*.84*800/370+705)*S-48*800/370*.77*S,TT=Math.floor(kr-24-(W-CW)/2),
v=document.querySelector("h1"),zw=g.measureText(v.textContent).width/100-.012*v.textContent.length;
[].forEach.call(t.querySelectorAll("col"),function(c,i){c.style.width=cw[i]+"px"});t.style.setProperty("--fs",FS+"px");t.style.width=TW+"px";
document.querySelector(".go1").style.width=Math.max(620,TW)+"px";document.querySelector("#svet1").style.width=FW+"px";
document.querySelector(".h1 .l").style.width=TT+"px";v.style.fontSize=Math.min(70,Math.floor(TT/zw))+"px";t.style.setProperty("--th",t.offsetHeight+"px")};vkF()</script>
"""


# The head of a reference page: the place of the app strip is kept from the first frame (it used to push the page down by 65 px),
# the pictures of the first light are asked for at once with the styles, svet.js has no defer: the first light stands with the words.
ZARAN = r'''<script>(function(){var u=navigator.userAgent;try{if((/iPhone|iPod|iPad/.test(u)||/Macintosh/.test(u)&&navigator.maxTouchPoints>1)&&!localStorage.getItem("appbanner-6836263523"))document.documentElement.classList.add("bn-mesto")}catch(_){}})()</script>
<script>(function(t,n){["-a",""].concat({pres:["1","2"],impf:["1","2","3"],past:["1"]}[t]||[]).forEach(function(x){var l=document.createElement("link");l.rel="preload";l.as="image";l.fetchPriority="high";l.href="/verbisto/conjugation/svet/"+t+x+n+".avif";l.type="image/avif";document.head.appendChild(l)})})(document.documentElement.dataset.t,matchMedia("(prefers-color-scheme:dark)").matches?"-n":"")</script>
<script src="{SVETJS}"></script>
'''


def page_head(title, desc, url, crumbs, node, scripts="", banner=True, og=None):
    """The <head> every page of the section shares: titles, canonical, social tags, the stylesheet, JSON-LD."""
    trail = [("Verbisto", f"{SITE}/verbisto/")] + crumbs
    banner = '<script src="/app-banner.js?v=2" data-app="6836263523" defer></script>\n' if banner else METKA  # the practice pages have no banner: it takes 65 px from the exercise
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": k + 1, "name": n, "item": u} for k, (n, u) in enumerate(trail)]}
    if node:  # what the page is, for search and AI answers; LASTMOD is filled in by main() from the page's hash
        ld = {"@context": "https://schema.org", "@graph": [{k: v for k, v in ld.items() if k != "@context"},
              {"url": url, "inLanguage": "en", "isAccessibleForFree": True, "dateModified": LASTMOD, "publisher": PUBLISHER, **node}]}
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, interactive-widget=resizes-content">
<title>{e(title)} · Verbisto</title>
<meta name="description" content="{e(desc)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.png">
<link rel="stylesheet" href="{asset('/verbisto/conjugation/verbs.css')}">
<script src="/koleso.js?v=2" defer></script>
<link rel="preload" href="/verbisto/fonts/Manrope.woff2" as="font" type="font/woff2" crossorigin>
<meta property="og:type" content="website">
<meta property="og:site_name" content="itoroapps">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og or SITE + '/verbisto/img/og-en.jpg'}">
<meta name="robots" content="max-image-preview:large">
{banner}{HEAD_JS}{scripts}<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
"""


LUPA = '<svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><circle cx="8.6" cy="8.6" r="5.9"/><path d="M13 13l4.6 4.6"/></svg>'


def poisk(search, cls="poisk", ph="Verb or form: ir, tuve, to go", data=""):
    """The search field: a plain GET form until the script takes it over."""
    return (f'<form class="{cls}"{data} role="search" action="{search}" method="get" autocomplete="off" data-s="{asset("/verbisto/conjugation/search.json")}" data-base="{search}">'
            f'<div class="str">{LUPA}<input type="search" name="q" aria-label="Find a verb or any of its forms" placeholder="{ph}" '
            f'autocapitalize="off" autocorrect="off" spellcheck="false" enterkeyhint="go"></div></form>')


def bar(search="/verbisto/conjugation/", pole=True):
    """Site name, the search field and the menu. The lists (pole=False) keep their field big under the title."""
    return (f'<header class="bar"><div class="w"><a class="wm" href="/" translate="no">itoro<i>·</i>apps</a>'
            + (poisk(search) if pole else '') +
            '<nav aria-label="Site"><a class="app" href="/lexito/"><img src="/img/lexito-icon.webp" alt="" width="20" height="20"><span>léxito</span></a>'
            '<a class="app" href="/verbisto/"><img src="/img/verbisto-icon.webp" alt="" width="20" height="20"><span>verbisto</span></a><u></u>'
            '<a href="/blog/">blog</a><a href="/verbisto/conjugation/" aria-current="page">verbs</a></nav></div></header>\n')


def store(vid, where):
    return f"https://apps.apple.com/app/apple-store/id6836263523?pt=129550662&amp;ct={where}-{quote(vid)}&amp;mt=8"


def app_box(vid, v, where):
    return (f'<section class="app w" id="app" aria-label="Verbisto"><div><h2>{e(v["inf"].capitalize())} and the other common verbs in Verbisto</h2>'
            '<p>Our iPhone app for Spain Spanish brings back the forms you get wrong until they stick. Present and Preterite are free forever.</p>'
            f'<a href="{store(vid, where)}"><img class="st" src="/verbisto/badges/app-store-en-us.svg" alt="Download on the App Store" width="120" height="40"></a></div>'
            '<div class="ph"><picture><source srcset="/verbisto/img/razbor-en-dark.webp" media="(prefers-color-scheme: dark)">'
            '<img class="sc" src="/verbisto/img/razbor-en-light.webp" alt="Verbisto marking the wrong part of a verb form" loading="lazy" width="1206" height="2622"></picture>'
            '<img class="fr" src="/verbisto/img/ramka-iphone17-mist-blue.webp" alt="" loading="lazy" width="675" height="1380"></div></section>\n')


# the lists' own block: one line and the link with the icon (as in the blog's blocks), no phone, so the verbs stay close. The style is here, not in verbs.css: a change there redraws every verb page
LIST_CSS = ('<style>.vapp{display:flex;align-items:center;gap:14px 28px;flex-wrap:wrap;margin-top:28px;padding-top:22px;border-top:1px solid color-mix(in srgb,currentColor 16%,transparent)}'
            '.vapp p{flex:1 1 15em;max-width:30em;margin:0;font-size:16px;line-height:1.45}.vapp a{flex:none;display:inline-flex;align-items:center;gap:8px;min-height:44px}.vapp img{width:36px;height:36px}</style>\n')


def list_app(where):
    return (f'<aside class="vapp" aria-label="Verbisto"><p>Verbisto, my iPhone app for Spain Spanish, brings back the forms you get wrong until they stick.</p>'
            f'<a href="{store("list", where)}"><img src="/img/verbisto-icon.webp" alt="" width="36" height="36"><span class="lnk">Get Verbisto on the App Store&nbsp;→</span></a></aside>')


def reads(vid, v):
    """Blog articles that answer this verb's questions; an article appears here once it is published."""
    def odd(tid):
        return tid in v["t"] and v["t"][tid]["forms"] != regular(v["inf"], tid)
    want = (["spanish-past-tense-irregular-verbs"] if odd("indefinido") else []) \
        + (["spanish-future-tense-irregular-verbs"] if odd("futuro") else []) \
        + (["preterite-or-present-perfect-spain"] if "indefinido" in v["t"] and "perfecto" in v["t"] else []) \
        + ["vosotros-conjugation"]
    links = []
    for slug in want:
        f = ROOT / "docs/blog" / slug / "index.html"
        if not f.exists():
            continue
        title = re.search(r"<title>(.*?) · itoroapps</title>", f.read_text(encoding="utf-8")).group(1)
        links.append(f'<a href="/blog/{slug}/">{title}</a>')
    return f'<nav class="more w" aria-label="From the blog"><h2>From the blog</h2>{"".join(links[:3])}</nav>\n' if links else ""


def sources(vid, v, crumb, link=False):
    inf = v["inf"]
    names = [n.lower() for t, n, _ in TENSES if t in v["added"]]
    and_ = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    gap = (f' The {and_(names)} of <span lang="es">{e(inf)}</span> {"is" if len(names) == 1 else "are"} not in the app yet; '
           f'we formed {"it" if len(names) == 1 else "them"} by the same rules.') if names else ""
    return (f'<footer class="w"><nav class="trail" aria-label="Breadcrumb">{crumb}</nav>'
            f'<section class="notes"><h2>Sources</h2>\n<p>The forms and rules on this page come from Verbisto\'s verb list, the same data the app uses.{gap} '
            f'Check them against the Real Academia Española conjugation table: <a href="https://dle.rae.es/{quote(inf)}">dle.rae.es/{e(inf)}</a></p>\n'
            f'<p>Made by the <a href="/about/">itoroapps team</a> · Found a mistake? <a href="mailto:hello@itoroapps.com">hello@itoroapps.com</a></p></section>\n'
            + site_foot(link) + "</footer>\n")


def site_foot(link=False):
    return ('<p class="site"><span>' + ('<a href="/" translate="no">itoro·apps</a> — ' if link else "itoro·apps — ")
            + 'independent iPhone apps for Spain Spanish · <a href="/about/">About</a> · <a href="/legal/">Legal notice</a>'
            + (' · <a href="/verbisto/conjugation/">verbs</a>' if link else "") + '</span> <span>No cookies, no analytics on this site.</span></p>')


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


# --- the line about the verb itself and the rule's heading (what the page says, not where the app files it)
LC = ["yo", "tú", "él", "nosotros", "vosotros", "ellos"]
CH = ["", "one", "two", "three", "four", "five"]
sp = lambda x: f'<span lang="es">{x}</span>'
ZAG = {"Regular: -ar, -er, -ir.": 1, "More regular verbs.": 1, "More irregulars.": "Irregular participle.",
       "Common irregulars.": "Irregular participle.", "Most common irregulars.": "Six verbs without a rule.",
       "-ar verbs.": "Regular -ar.", "-er / -ir verbs.": "Regular -er / -ir."}
IM = [(r"\b(?:P\. )?indefinido\b", "preterite"), (r"\bimperfecto\b", "imperfect"), (r"\bperfecto\b", "present perfect"), (r"\bfuturo\b", "future")]


def svoe(inf, tid, F, reg):
    """The line under the forms: what the verb does in this tense, said with its own forms."""
    s0, l = inf[:-2], lambda a: ", ".join(sp(x) for x in a)
    if tid in HABER:
        p, k = F[0].split(" ")[1], "ado" if inf.endswith("ar") else "ido"
        return f'{sp(s0 + "-")} + {sp(k)} → {sp(p)}' if p == s0 + k else f"{sp(inf)} → {sp(p)}, the same for every person"
    if tid == "futuro":
        s = F[0][:-1]
        if all(f.startswith(s) for f in F):
            return f"{sp(inf)} + {l([f[len(s):] for f in F])}" if s == inf else f'{sp(inf)} → {sp(s + "-")}: {l(F[:3])}'
    b = [f != r for f, r in zip(F, reg)]
    n = sum(b)
    if not n and all(f.startswith(s0) for f in F):
        return f'{sp(s0 + "-")} + {l([f[len(s0):] for f in F])}'
    if n == 6:
        s = re.sub(r"iste$", "", F[1]) if tid == "indefinido" else re.sub(r"ía$", "", F[0]) if tid == "imperfecto" else ""
        ne = [i for i, f in enumerate(F) if not f.startswith(s)]
        if s and s != F[1] and s != F[0] and (tid == "imperfecto" or F[0] == s + "e") and len(ne) < 2:
            return f'{sp(inf)} → {sp(s + "-")}: {l(F[:2])}' + (f", but {LC[ne[0]]} {F[ne[0]]}" if ne else "")
        return f"None of the six follows the regular pattern: {l(F[:3])}"
    r = [f for f, x in zip(F, b) if not x]
    return (", ".join(sp(LC[i] + " " + f) for i, f in enumerate(F) if b[i])
            + f'. The other {CH[len(r)]} {"are" if len(r) > 1 else "is"} regular' + (": " + l(r) if len(r) < 3 else "") + ".")


def pravilo(inf, tid, group, rule, F, reg):
    ar = inf.endswith("ar")
    h = group + "."
    z = ZAG.get(h)
    h = f'Regular -{"ar" if ar else inf[-2:].replace("í", "i")}.' if z == 1 else z or h
    if ar and tid == "presente":
        rule = re.sub(r"The -er and -ir sets differ[^.]*\. ", "", rule, count=1)
    x = f"<b>{et(h)}</b> {et(rule)}"
    for a, b in IM:
        x = re.sub(a, b, x)
    x = re.sub(r"-([^\W\d_]+)", lambda m: f'<span class="nw">-{m[1]}</span>', x)  # -ar, -er: never broken from the dash
    return f'<p class="svoe">{svoe(inf, tid, F, reg)}</p>\n<p class="rule">{x}</p>'


def tagof(f, reg):
    bad = [p for p in range(6) if f[p] != reg[p]]
    return "regular" if not bad else "all six irregular" if len(bad) == 6 else f"{len(bad)} of 6 irregular"


def intro(v, short):
    """«To have. Irregular in the present (yo tengo, tú tienes), …»"""
    s = short.split(" is ", 1)[1]
    s = re.sub(r"\(([^)]*)\)", lambda m: f'(<span lang="es">{m[1]}</span>)', et(s[0].upper() + s[1:]))
    return f'<b class="d">{et(v["en"].capitalize())}.</b><span class="en">{et(v["en"])}</span> <span class="sum">{s}</span>'


def conj_page(vid, v, made):
    """The reference page: every form in one table (from 1100) or one tense at a time (below), the rule under each tense."""
    inf, tl = v["inf"], [t for t in TENSES if t[0] in v["t"]]
    quiz, here = f"/verbisto/quiz/{quote(vid)}/", f"/verbisto/conjugation/{quote(vid)}/"
    regs = {tid: regular(inf, tid) for tid, _, _ in tl}
    cell = lambda tid, p: bold(v["t"][tid]["forms"][p], regs[tid][p])
    odd_any = any(v["t"][tid]["forms"][p] != regs[tid][p] for tid, _, _ in tl for p in range(6))
    short = in_short(inf, v, tl)
    cls = inf.removesuffix("se")[-2:].replace("ír", "ir")
    # the table
    th = "".join(f'<th scope="col" data-t="{KEY[tid]}"><button type="button"><span>{n}</span><small lang="es">{ES[tid]}</small></button></th>' for tid, n, _ in tl)
    rows = "".join(f'<tr{" class=g" if p == 3 else ""}><th scope="row">{PR[p]}</th>'
                   + "".join(f'<td data-t="{KEY[tid]}" lang="es">{cell(tid, p)}</td>' for tid, _, _ in tl) + "</tr>" for p in range(6))
    foot = "".join(f'<td data-t="{KEY[tid]}"><a href="#{tid}" aria-label="{n}: {tagof(v["t"][tid]["forms"], regs[tid])}. Read the rule">'
                   f'{tagof(v["t"][tid]["forms"], regs[tid])}&nbsp;<i aria-hidden="true">↓</i></a></td>' for tid, n, _ in tl)
    table = (f'<div class="tw w"><table class="t1"><colgroup>{"<col>" * (len(tl) + 1)}</colgroup><thead><tr><td></td>{th}</tr></thead>'
             f'<tbody>{rows}</tbody><tfoot><tr><td></td>{foot}</tr></tfoot></table></div>\n')
    captions = "".join(f'<p data-t="{KEY[tid]}"><b>{n}</b>{MEAN[tid]}</p>' for tid, n, _ in tl)
    names = "".join(f'<a href="#{tid}" data-t="{KEY[tid]}"><span>{n}</span></a>' for tid, n, _ in tl)
    # one section per tense
    bands = []
    for tid, n, _ in tl:
        t, k, reg = v["t"][tid], KEY[tid], regs[tid]
        six = "\n".join(f'<p class="lf"><small>{PR[p]}</small> <span class="es" lang="es">{cell(tid, p)}</span></p>' for p in range(6))
        mates = [m for m in t["mates"] if m != vid and m in made][:6]
        same = (f'<p class="same"><span>Built the same way:</span>' + " ".join(
            f'<a href="/verbisto/conjugation/{quote(m)}/#t={tid}" lang="es">{e(m)}</a>' for m in mates) + "</p>\n") if mates else ""
        bands.append(
            f'<section class="band {k}" id="{tid}" data-t="{k}" aria-labelledby="h-{tid}">\n<i class="cv" data-c="{k}" aria-hidden="true"></i>\n'
            f'<div class="tx"><div class="verh"><h2 id="h-{tid}">{n}<em lang="es">{ES[tid]}</em></h2>\n<p class="mean">{MEAN[tid]}</p>\n'
            f'<div class="six">{six}</div></div>\n<div class="nizh">\n{pravilo(inf, tid, t["group"], t["rule"], t["forms"], reg)}\n{same}'
            f'<p class="pr"><a class="lnk" href="{quiz}#t={tid}">Practise the {n.lower()}</a><a class="lnk up" href="{here}#t={tid}">All forms ↑</a></p>\n</div></div>\n</section>\n')
    pill = f'<a class="pill" href="{quiz}"><span>Practise <span lang="es">{e(inf)}</span></span></a>'
    getapp = f'<a class="lnk" href="{store(vid, "conj")}">Get the Verbisto app</a>'
    go1 = (f'<div class="go1 w"><p>{"In colour: the part that breaks the regular -" + cls + " pattern." if odd_any else ""}</p><div>{getapp}{pill}</div></div>\n')
    cta = f'<div class="cta">{pill}<p>{getapp}</p></div>\n'
    h1 = (f'<div class="h1 w"><div class="l"><h1><span lang="es">{e(inf.capitalize())}</span><span class="chit"> conjugation</span></h1>\n'
          f'<p class="dek">{intro(v, short)}</p></div>\n<a class="lupa" href="/verbisto/conjugation/" aria-label="Find a verb or form">{LUPA}</a>\n'
          f'<div class="imena" aria-live="polite">{captions}</div></div>\n')
    nxt, card = next_band(vid, v, tl, quiz), kart(vid, v)
    pics = f"{SITE}/verbisto/conjugation/img/{quote(vid)}"
    url = f"{SITE}/verbisto/conjugation/{vid}/"
    tnames = ", ".join(n.lower() for _, n, _ in tl)
    top = ", ".join(n.lower() for tid, n, _ in tl if tid in ("presente", "indefinido", "imperfecto"))
    crumb = f'<a href="/verbisto/">verbisto</a> / <a href="/verbisto/conjugation/">conjugation</a> / <span lang="es">{e(inf)}</span>'
    body = ('<div class="pg">' + bar() + f'<main>\n{h1}<nav class="names" aria-label="Tenses">{names}</nav>\n<div class="svet" id="svet1" aria-hidden="true"></div><script>window.SvetStart&&SvetStart()</script>\n'
            f'<p class="sr" id="skaz" role="status"></p>\n{table}{go1}{FIT_JS}<div class="stek">\n{"".join(bands)}{cta}</div>\n</main></div>\n'
            f'{card}{nxt}{app_box(vid, v, "conj")}{reads(vid, v)}{sources(vid, v, crumb)}'
            f'<script src="{asset("/verbisto/conjugation/verbs.js")}" defer></script>\n')
    return (page_head(f"{inf.capitalize()} conjugation: {top}, vosotros included",
                      f"All forms of {inf} ({v['en']}) in the {tnames}, the way Spain uses it. The irregular parts are marked.",
                      url, [("Conjugation", f"{SITE}/verbisto/conjugation/"), (inf, url)],
                      {"@type": "LearningResource", "name": f"{inf.capitalize()} conjugation", "description": short,
                       "learningResourceType": "conjugation table", "educationalUse": "reference", **({"image": f"{pics}-conjugation.webp"} if card else {}),
                       "teaches": f"All forms of the Spanish verb {inf} ({v['en']}) in the {tnames}, as used in Spain, vosotros included",
                       "about": verb_term(vid, v)}, ZARAN.replace("{SVETJS}", asset("/verbisto/conjugation/svet.js")), og=f"{pics}-og.jpg" if card else None) + f'<body class="ref">\n{body}</body>\n</html>\n')


def kart(vid, v):
    """The card: one picture with all the forms, to save and for image search (drawn by tools/karty/sborka.py)."""
    if not (REF / "img" / f"{vid}-conjugation.webp").exists():
        return ""
    f, inf = f"/verbisto/conjugation/img/{quote(vid)}-conjugation", e(v["inf"].capitalize())
    return (f'<section class="kart w" aria-labelledby="h-kart"><img src="{f}.webp" alt="{inf} ({e(v["en"])}) conjugation chart: present, preterite, imperfect, future, '
            f'present perfect and past perfect, vosotros included" width="1000" height="1500" loading="lazy" decoding="async"><div><h2 id="h-kart"><span lang="es">{inf}</span> conjugation chart</h2>'
            f'<p>All six tenses in one picture, vosotros included.</p><a class="lnk" href="{f}.jpg" download>Save the picture</a></div></section>\n')


def next_band(vid, v, tl, quiz):
    """The dark band: the first question of the practice, without the table."""
    kt = "indefinido" if "indefinido" in v["t"] else tl[0][0]
    ph = PHRASE.get((vid, kt, 4))
    task = "" if ph else f'<p class="zadn"><b lang="es">{e(v["inf"])}</b> {e(v["en"])} &nbsp;·&nbsp; {dict((t, n) for t, n, _ in tl)[kt].lower()}</p>'
    big = f'Ayer <u></u> <br class="m">calor.' if ph else "vosotros <u></u>"
    return (f'<section class="next" data-t="{KEY[kt]}"><i class="cv" data-c="konec" aria-hidden="true"></i><div class="tx{" t0" if ph else ""}">{task}'
            f'<div class="big" lang="es">{big}</div>\n<p>Now without the table. 12 questions: you type each form,<br class="d"> and a mistake shows which part is off.</p>'
            f'<a class="pill" href="{quiz}"><span>Practise <span lang="es">{e(v["inf"])}</span></span></a></div></section>\n')


def quiz_tense(inf, tid, name, t):
    reg = regular(inf, tid)
    c = inf.removesuffix("se")[-2:].replace("ír", "ir")
    return {"id": tid, "k": KEY[tid], "name": name, "es": ES[tid], "forms": t["forms"],
            "h": [bold(f, reg[p]) for p, f in enumerate(t["forms"])],
            "reg": REG[tid][c].split() if tid in REG else None}


def page(vid, v, made):
    """The practice page: the first screen is the question; the rest of the page is below it."""
    inf, tl = v["inf"], [t for t in TENSES if t[0] in v["t"]]
    url = f"{SITE}/verbisto/quiz/{vid}/"
    names = ", ".join(n.lower() for _, n, _ in tl)
    ref = f"/verbisto/conjugation/{quote(vid)}/"
    data = {"verb": inf, "en": v["en"], "ref": ref,
            "tenses": [quiz_tense(inf, tid, n, v["t"][tid]) for tid, n, _ in tl],
            "phrase": {f"{tid}:{p}": x for (w, tid, p), x in PHRASE.items() if w == vid}}
    first = (f'<div class="prk" id="prk"><div class="svet" id="svet2" aria-hidden="true"></div><main class="w">'
             f'<div class="pbar"><a id="back" href="{ref}"><span>‹ All forms of <span lang="es">{e(inf)}</span></span></a><span id="n"></span></div>'
             f'<div id="verh"></div>\n<form id="f" autocomplete="off"></form>\n'
             f'<script type="application/json" id="quiz-data">{json.dumps(data, ensure_ascii=False)}</script>\n'
             f'<noscript><p class="nojs">The quiz needs JavaScript. <a href="{ref}">All forms of {e(inf)}</a> are on their own page.</p></noscript>\n'
             f'</main></div>\n')
    crumb = f'<a href="/verbisto/">verbisto</a> / <a href="/verbisto/quiz/">verb quizzes</a> / <span lang="es">{e(inf)}</span>'
    rest = (f'<div class="rest"><div class="w"><h1><span lang="es">{e(inf.capitalize())}</span> quiz</h1>\n'
            f'<p class="dek"><span lang="es">{e(inf)}</span> — {e(v["en"])}. Type each form yourself, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark.</p>\n'
            f'<p class="all"><a class="lnk" href="{ref}">All forms of <span lang="es">{e(inf)}</span></a></p></div></div>\n')
    body = (first + rest + app_box(vid, v, "quiz") + sources(vid, v, crumb, True))
    # in the head and before the first frame: the light of the page before must be taken over in that frame
    scripts = (f'<script src="{asset("/verbisto/conjugation/svet.js")}"></script>\n'
               f'<script src="{asset("/verbisto/quiz/praktika.js")}" defer blocking="render"></script>\n')
    return (page_head(f"{inf.capitalize()} conjugation quiz: type every form, vosotros included",
                      f"Practise {inf} ({v['en']}) in the {names}, the way Spain uses it. Type each form; a mistake shows which part went wrong.",
                      url, [("Verb quizzes", f"{SITE}/verbisto/quiz/"), (inf, url)],
                      {"@type": "Quiz", "name": f"{inf.capitalize()} conjugation quiz", "educationalUse": "practice",
                       "description": f"Type every form of {inf} ({v['en']}) in the {names}; a mistake shows which part went wrong.",
                       "about": verb_term(vid, v)}, scripts, banner=False) + f'<body class="pk">\n{body}</body>\n</html>\n')


def index(verbs, made, kind):
    quiz = kind == "quiz"
    base = "/verbisto/quiz/" if quiz else "/verbisto/conjugation/"
    letters = {}  # by the first letter, in the order of made
    for m in made:
        letters.setdefault(m[0].upper(), []).append(f'<li><a href="{base}{quote(m)}/"><b lang="es">{e(m)}</b> <span>{e(verbs[m]["en"])}</span></a></li>')
    groups = "".join(f'<section><h2>{k}</h2><ul>{"".join(x)}</ul></section>' for k, x in letters.items())
    title = "Spanish verb quizzes" if quiz else "Spanish verb conjugation"
    dek = (f"Pick one of {len(made)} common verbs and type its forms, vosotros included. A mistake shows which part went wrong: the stem, the ending or the accent mark." if quiz else
           f"Every form of {len(made)} of the most used verbs, the way Spain speaks, vosotros included. The irregular parts are marked.")
    url = f"{SITE}{base}"
    crumb = f'<a href="/verbisto/">verbisto</a> / {"verb quizzes" if quiz else "conjugation"}'
    ph = "Verb: ir, tener, to go" if quiz else "Verb or form: ir, tuve, to go"
    tryl = "".join(f'<a href="{base}{x}/" lang="es">{x}</a>' for x in ("ser", "estar", "tener", "ir", "hacer"))
    tail = ('<p class="nazad w">First the forms? <a href="/verbisto/conjugation/">Spanish verb conjugation</a></p>' if quiz else
            '\n<section class="next"><i class="cv" aria-hidden="true"></i><div class="tx"><div class="big">Type it yourself.</div>\n'
            '<p>Every verb has its own practice: 12 questions, you type each form,<br class="d"> and a mistake shows which part is off.</p>'
            '<a class="pill" href="/verbisto/quiz/">Pick a verb to practise</a></div></section>')
    # the frame of the light stands as on a verb's page: a child of <main>, before the column
    body = (bar(base, pole=False) + '<main><div class="svet" id="svet1" aria-hidden="true"></div><script>window.SvetStart&&SvetStart()</script>'
            f'<div class="lh w"><h1>{title}</h1>\n<p class="dek">{dek}</p>\n'
            + poisk(base, "poisk big", ph, ' data-ph="Verb: ir, tener, to go" data-ph-short="Verb"' if quiz else "")
            + f'<a class="lupa pole" href="{base}" aria-label="Find a verb or form">{LUPA}<span>{ph}</span></a>\n<p class="try">Try:{tryl}</p>\n{list_app("quiz" if quiz else "conj")}</div>\n'
            f'<div class="vl w">{groups}</div>{tail}</main>\n<footer class="w"><nav class="trail" aria-label="Breadcrumb">{crumb}</nav>{site_foot()}</footer>\n'
            f'<script src="{asset("/verbisto/conjugation/verbs.js")}" defer></script>\n')
    return (page_head(f"{title}, vosotros included", dek, url, [(title, url)],
                      {"@type": "CollectionPage", "name": title, "description": dek, "mainEntity": {"@type": "ItemList", "numberOfItems": len(made),
                       "itemListElement": [{"@type": "ListItem", "position": k + 1, "name": m, "url": f"{SITE}{base}{quote(m)}/"} for k, m in enumerate(made)]}},
                      ('<script>document.documentElement.dataset.t="pret"</script>\n' if quiz else "") + ZARAN.replace("{SVETJS}", asset("/verbisto/conjugation/svet.js")) + LIST_CSS)
            + f'<body class="lst">\n{body}</body>\n</html>\n')


def search_json(verbs, made):
    """[verb, meaning, {tense: forms}] for the search; [ ] hold the odd part, the compound tenses keep only the participle."""
    rows = []
    for m in made:
        v, o = verbs[m], {}
        for tid, _, _ in TENSES:
            if tid in v["t"]:
                f, reg = v["t"][tid]["forms"], regular(v["inf"], tid)
                o[KEY[tid]] = bracket(f[0].split(" ", 1)[1], reg[0].split(" ", 1)[1]) if tid in HABER else " ".join(bracket(x, reg[p]) for p, x in enumerate(f))
        rows.append([v["inf"], v["en"], o])
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":"))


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
    dates = json.loads(DATES.read_text(encoding="utf-8")) if DATES.exists() else {}
    today = datetime.now(ZoneInfo("Europe/Madrid")).date().isoformat()
    def write(path, html):  # lastmod moves only when the page itself changed, so the date stays honest
        key = path.parent.relative_to(OUT.parent.parent).as_posix() + "/"
        h = hashlib.sha256(html.replace(METKA, "").encode()).hexdigest()[:16]  # a service line is not a change of content
        if dates.get(key, {}).get("h") != h:
            dates[key] = {"h": h, "d": today}
        path.parent.mkdir(parents=True, exist_ok=True)
        text = html.replace(LASTMOD, dates[key]["d"])
        if not path.exists() or path.read_text(encoding="utf-8") != text:  # a second run touches nothing
            path.write_text(text, encoding="utf-8")
    sj = REF / "search.json"
    sj.parent.mkdir(parents=True, exist_ok=True)
    new = search_json(verbs, made)
    if not sj.exists() or sj.read_text(encoding="utf-8") != new:
        sj.write_text(new, encoding="utf-8")
    for vid in made:  # every page again, so "same pattern" links reach new pages
        for d, build in ((OUT, page), (REF, conj_page)):
            write(d / vid / "index.html", build(vid, verbs[vid], set(made)))
    write(OUT / "index.html", index(verbs, made, "quiz"))
    write(REF / "index.html", index(verbs, made, "conj"))
    text = json.dumps(dates, ensure_ascii=False, indent=0, sort_keys=True) + "\n"
    if not DATES.exists() or DATES.read_text(encoding="utf-8") != text:
        DATES.write_text(text, encoding="utf-8")
    sm = OUT.parent / "sitemap.xml"  # quiz/conjugation lines rebuilt, the rest kept
    keep = [l for l in sm.read_text(encoding="utf-8").splitlines()
            if "/verbisto/quiz/" not in l and "/verbisto/conjugation/" not in l and l.strip() != "</urlset>"]
    pic = lambda k, m: (f"<image:image><image:loc>{SITE}/verbisto/conjugation/img/{quote(m[:-1])}-conjugation.webp</image:loc></image:image>"
                        if k == "conjugation" and m and (REF / "img" / f"{m[:-1]}-conjugation.webp").exists() else "")
    keep = [l.replace("<urlset ", '<urlset xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" ') if l.startswith("<urlset ") and "xmlns:image" not in l else l for l in keep]
    lines = [f"  <url><loc>{SITE}/verbisto/{k}/{quote(m)}</loc><lastmod>{dates[f'verbisto/{k}/{m}']['d']}</lastmod>{pic(k, m)}</url>"  # oír → o%C3%ADr: sitemaps want escaped URLs
             for k in ("conjugation", "quiz") for m in ["", *(f"{x}/" for x in made)]]
    text = "\n".join(keep + lines + ["</urlset>"]) + "\n"
    if sm.read_text(encoding="utf-8") != text:
        sm.write_text(text, encoding="utf-8")
    ll = OUT.parent / "llms.txt"  # the pages line and a "## Verbs" section with one quotable fact per verb follow the pages
    rows, out, skip = ll.read_text(encoding="utf-8").split("\n"), [], False
    for l in rows:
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
    text = "\n".join(out)
    if ll.read_text(encoding="utf-8") != text:
        ll.write_text(text, encoding="utf-8")
    print(f"{len(made)} verbs, {2 * len(made) + 2} pages; addition: {load.report['forms_checked']} forms checked, "
          f"{len(load.report['in_both_kept_from_app'])} tenses in both (app kept)")
    sys.path.insert(0, str(Path(__file__).parent / "karty"))
    import sborka
    if old := sborka.starye({m: (REF / m / "index.html").read_text(encoding="utf-8") for m in made}):
        print("cards to redraw (tools/karty/sborka.py, then this again):", " ".join(old))


if __name__ == "__main__":
    main(sys.argv[1:])
