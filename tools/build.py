"""Builds the whole site from content/ and site.json.

    python tools/build.py

Writes index.html, <course>/index.html, <course>/level/<level>.html, <course>/<strand>/index.html,
one page per lesson and assets/data/catalog.json. Every page is generated:
edit the lesson files in content/, never the .html. Standard library only.
"""
import html, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

sys.stdout.reconfigure(encoding="utf-8")
ROOT, C = lib.ROOT, lib.cfg()
e = html.escape


def ver(*rels):
    """A short tag of a file's content (of several files' when given several). Pages load site.js and site.css as
    "site.js?v=<tag>": when the file changes, so does its address, and no browser or CDN goes on serving a saved copy
    of the old one."""
    import hashlib
    h = hashlib.md5()
    for rel in rels:
        path = os.path.join(ROOT, *rel.split("/"))
        if len(rels) == 1 or os.path.exists(path):
            h.update(open(path, "rb").read())
    return h.hexdigest()[:8]


FRESH = {f'assets/{x}"': f'assets/{x}?v={ver("assets/" + x)}"'
         for x in ("js/site.js", "css/site.css", "js/expression-flash.js", "js/expression-quiz.js", "css/cards.css", "css/expression-quiz.css")}
# motion.js loads the globe (globe.js, its borders in globe.json) and the 3D letters (hero.js) after the page, and hands
# its own tag on to them: so the tag is of all four files, and a new globe is never mixed with a saved copy of the old one.
FRESH['assets/js/motion.js"'] = 'assets/js/motion.js?v=' + ver("assets/js/motion.js", "assets/js/globe.js", "assets/js/hero.js", "assets/data/globe.json") + '"'
TYPE = {"cards": "Flashcards", "reader": "Picture reader", "dialogue": "Dialogue", "shadow": "Shadowing", "text": "Reading text", "practice": "Practice", "game": "Game", "words": "Word list", "hotspots": "Picture hotspots", "page": "Page", "link": "Link", "grammar": "Grammar notes", "timeline": "Interactive timeline", "family": "Family tree"}
ICON_PLAY = '<svg viewBox="0 0 24 24" class="h-5 w-5" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>'
ICON_LOOP = '<svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/></svg>'
ICON_TR = '<svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="11" height="11" rx="2"/><path d="M6.5 11l2-5 2 5M7.2 9.5h2.6"/><rect x="10" y="10" width="11" height="11" rx="2" fill="currentColor" stroke="none"/><path d="M13 14h5M15.5 13v1c0 2-1 3.500-2.500 4.200M14.200 16c.8 1.200 2 2 3.300 2.200" stroke="#fff" stroke-width="1.300"/></svg>'
ICON_MORE = '<svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>'
ICON_IMG = '<svg viewBox="0 0 24 24" class="h-10 w-10" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="M21 16l-5-5-8 8"/></svg>'


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def write(rel, text):
    path = os.path.join(ROOT, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def up(rel):
    return "../" * rel.count("/")


def lv(code):
    return code.upper().replace("PRE-A1", "Pre-A1") if code else "?"


# ------------------------------------------------------------------ page frame
# Motion (assets/js/motion.js): this head script hides [data-reveal] / [data-split] until motion.js shows them,
# and shows them again by itself if motion.js has not run after 3 s. Nothing is hidden for reduced motion, or on slow
# or data-saver connections, where GSAP could take seconds to arrive (the text then simply shows at once).
# Those visitors get <html class="lite">, which also leaves out the home page globe (it needs Three.js, ~600 KB).
MOTION_HEAD = ('<script>(function(d){var c=navigator.connection;if(matchMedia("(prefers-reduced-motion: reduce)").matches'
               '||(c&&(c.saveData||/2g|3g/.test(c.effectiveType||"")))){d.classList.add("lite");return}d.classList.add("motion");'
               'setTimeout(function(){if(!window.__motion)d.classList.remove("motion")},3000)})(document.documentElement)</script>\n')
# GSAP sits in assets/vendor/: tools/offline.py leaves that folder out of the single-file lessons (motion.js then does nothing).
MOTION_TAIL = ('<script defer src="{r}assets/vendor/gsap.min.js"></script>\n<script defer src="{r}assets/vendor/ScrollTrigger.min.js"></script>\n'
               '<script defer src="{r}assets/js/motion.js"></script>')


def hero_canvas(which):
    """The 3D letters behind a title (assets/js/hero.js): which = a course key, or "all"."""
    return f'<canvas class="hero-canvas" data-hero="{which}" aria-hidden="true"></canvas>'


# The pages about the site itself, linked from the footer of every page (see info_pages(), near the end of this file)
INFO = [("videos", "Videos"), ("about", "About"), ("contact", "Contact"), ("privacy", "Privacy")]   # the links at the foot of every page


PAGES = []   # every page frame() has made, for sitemap.xml


def request_live():
    """True once the request page is on the site: "request": {"status": "open"} or "closed" in site.json (see request_page())."""
    return (str((C.get("request") or {}).get("status", "draft")).strip().lower() in ("open", "closed")
            and os.path.exists(os.path.join(ROOT, "content", "pages", "request.md")))


def teacher_strip():
    """The home page's invitation to teachers, under "Pick a language and press play". Nothing while the request page is a draft."""
    if not request_live():
        return ""
    return '''<section class="wrap pb-4 pt-6"><div class="rounded-2xl border border-line bg-card p-6 shadow-sm sm:p-8" data-reveal style="border-left:6px solid rgb(var(--accent));display:flex;flex-wrap:wrap;align-items:center;gap:1.25rem 2rem">
<div style="flex:1 1 20rem"><p class="kicker">For teachers</p>
<h2 class="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Need a custom lesson for your students?</h2>
<p class="mt-2 text-muted">Tell us the topic. We write the lesson for your class, with audio, a quiz and an offline file.</p></div>
<a class="btn btn-primary px-6 py-3 text-base" href="request.html">Request a lesson</a>
</div></section>
'''


def frame(rel, title, body, course=None, tail="", cls="site", head="", foot=True, desc="", image=None, kind="website"):
    """`desc`, `image` and `kind` are for search engines and link previews: see lib.meta()."""
    r = up(rel)
    PAGES.append(rel)
    nav = "".join(
        f'<a href="{r}{k}/index.html" data-course="{k}" class="rounded-lg px-2.5 py-1.5 font-bold hover:bg-accent/10 hover:text-accent'
        f'{" bg-accent/10 text-accent" if k == course else ""}">{e(c["name"])}</a>' for k, c in C["courses"].items())
    sub = ""
    if course:
        cc = C["courses"][course]
        sub = '<div class="hidden border-t border-line sm:block"><div class="wrap flex gap-1 overflow-x-auto py-1.5 text-sm">' + "".join(
            f'<a href="{r}{course}/{s}/index.html" class="whitespace-nowrap rounded-lg px-2.5 py-1 text-muted hover:bg-accent/10 hover:text-accent">{e(C["strands"][s][0])}</a>'
            for s in cc["strands"]) + "</div></div>"
    item = 'class="block rounded-lg px-3 py-2 hover:bg-accent/10 hover:text-accent"'
    menu = "".join(f'<a {item} data-course="{k}" href="{r}{k}/index.html"><b>{e(c["name"])}</b></a>' for k, c in C["courses"].items())
    if course:
        menu += '<div class="rule my-2"></div>' + "".join(
            f'<a {item} href="{r}{course}/{s}/index.html">{e(C["strands"][s][0])}</a>' for s in C["courses"][course]["strands"])
    header = f'''<header class="sticky top-0 z-30 shrink-0 border-b border-line bg-paper/95 backdrop-blur" data-nav>
<div class="wrap flex h-12 items-center gap-2 sm:h-14">
<a href="{r}index.html" class="mr-2 font-display text-xl font-semibold tracking-tight">{e(C["site_name"])}</a>
<nav class="hidden items-center gap-0.5 text-sm sm:flex" aria-label="Courses">{nav}</nav>
<details class="relative ml-auto sm:hidden">
<summary class="flex h-9 w-9 cursor-pointer list-none items-center justify-center rounded-lg border border-line bg-card [&::-webkit-details-marker]:hidden" aria-label="Menu">
<svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></summary>
<nav class="absolute right-0 top-11 z-40 max-h-[75dvh] w-64 overflow-y-auto rounded-2xl border border-line bg-card p-2 text-base shadow-lg" aria-label="Menu">{menu}</nav>
</details>
</div>{sub}</header>'''
    off_url = C["courses"][course].get("offline_url") if course else None   # where this course's offline copies are handed out (Google Drive)
    offline = f'<a class="hover:text-accent" href="{e(off_url)}" target="_blank" rel="noopener">Offline lessons (Google Drive)</a>' if off_url else ""
    footer = f'''<footer class="mt-16 border-t border-line" data-nav><div class="wrap flex flex-wrap items-center gap-x-6 gap-y-2 py-8 text-sm text-muted">
<span class="font-display text-base font-semibold text-ink">{e(C["site_name"])}</span>
<span>Free for everyone. No account, no paywall.</span>{offline}
<nav class="flex flex-wrap gap-x-5 gap-y-2 sm:ml-auto" aria-label="About this site">{"".join(f'<a class="hover:text-accent" href="{r}{slug}.html">{name}</a>' for slug, name in INFO)}</nav></div></footer>'''
    if "site" not in cls.split():
        header = footer = ""
    if not foot:
        footer = ""
    page = f'''<!doctype html>
<html lang="en" translate="no">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>{e(title)}</title>
{lib.meta(rel, title, desc, image, kind)}<link rel="icon" type="image/png" href="{r}assets/img/favicon.png">
<link rel="stylesheet" href="{r}assets/css/site.css">
{MOTION_HEAD}{head}</head>
<body class="{cls}"{f' data-course="{course}"' if course else ""}>
{header}
{body}
{footer}
{tail}
{MOTION_TAIL.replace("{r}", r)}
</body>
</html>
'''
    for old, new in FRESH.items():
        page = page.replace(old, new)
    return page


def fold(text, drop=False):
    """Text as the search box compares it: no accents, no capitals, punctuation as spaces. `drop` closes up the
    apostrophes instead (d'accord -> daccord). find.js in strand_page() does the same to what is typed."""
    import unicodedata
    t = unicodedata.normalize("NFC", "".join(ch for ch in unicodedata.normalize("NFD", str(text)) if not "\u0300" <= ch <= "\u036f")).lower()
    t = re.sub("['\u2019\u02bc`]", "" if drop else " ", t)
    return " ".join("".join(ch if ch.isalnum() or unicodedata.category(ch)[0] == "M" else " " for ch in t).split())


def code_of(L):
    """("f", 13) for "code": "F13", ("fx", 1) for an expression page's "FX1"; None when the lesson has no code or it is
    not a letter (or a letter and X) and a number."""
    m = re.fullmatch(r"([A-Za-z][Xx]?)0*(\d+)", str(L.get("code") or "").strip())
    return (m.group(1).lower(), int(m.group(2))) if m else None


def find_text(L):
    """Every word a visitor may type to find this lesson: its number, title, heading, level, "keywords" and notes,
    and for an expression page the names of its groups and its title in each explanation language.
    The lines of a dialogue are left out: with them, an everyday word (merci, ça va) finds half the lessons."""
    parts = [L.get("title", ""), L.get("subtitle", ""), L.get("topic", ""), L.get("level", ""), L["slug"].replace("_", " ")]
    c = code_of(L)
    if c:
        parts += [f"{c[0]}{c[1]}", f"{c[0]}{c[1]:03d}", str(c[1])]
    parts += list(L.get("keywords", ())) + list(L.get("notes", ()))
    parts += [sec.get("title", "") for sec in L.get("sections", ()) if isinstance(sec, dict)]
    if isinstance(L.get("chapter"), dict):   # a grammar chapter: the titles of its scenes
        parts += [sc.get("title", "") for sc in L["chapter"].get("scenes", ()) if isinstance(sc, dict)]
    for cat in L.get("categories", ()):   # an expression page: the names of its groups, in every language it is explained in (not the cards)
        if isinstance(cat, dict):
            parts += [v for key, v in cat.items() if key != "desc" and isinstance(v, str)]
            parts += [v[0] for v in (cat.get("tr") or {}).values() if isinstance(v, list) and v and isinstance(v[0], str)]
    if isinstance(L.get("tr"), dict):   # and its own name in those languages
        parts += [v.get("title", "") for v in L["tr"].values() if isinstance(v, dict)]
    raw = " ".join(str(x) for x in parts if x)
    closed = []   # d'accord is also found as daccord
    for w in raw.split():
        w = fold(w, True) if re.search("['\u2019\u02bc`]", w) else ""
        if w and w not in closed:
            closed.append(w)
    return " ".join([fold(raw)] + closed)


def tile(L, rel, show_level=True, find=False):
    r = up(rel)
    chips = [f'<span class="chip">{TYPE.get(L.get("type"), "Lesson")}{" + quiz" if L.get("quiz") or L.get("questions") else ""}</span>']
    if code_of(L):
        chips.insert(0, f'<span class="chip">{e(str(L["code"]).strip().upper())}</span>')
    if lib.pending(L):
        chips.append('<span class="chip">audio soon</span>')
    sub = L.get("subtitle", "")
    found = f' data-level="{e(L.get("level") or "")}" data-find="{e(find_text(L))}"' if find else ""
    return f'''<a class="tile" data-reveal href="{r}{L["url"]}" data-lesson="{L["id"]}"{found}>
<div class="flex items-start justify-between gap-2"><h3 class="text-lg font-semibold leading-snug">{e(L.get("title", L["slug"]))}</h3>
{f'<span class="chip chip-accent">{lv(L.get("level"))}</span>' if show_level else ""}</div>
{f'<p class="mt-1 text-sm text-muted">{e(sub)}</p>' if sub else ""}
<div class="mt-3 flex flex-wrap gap-1.5">{"".join(chips)}</div></a>'''


def grid(items):
    return f'<div class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{"".join(items)}</div>'


def soon(text):
    return f'<p class="mt-4 rounded-2xl border-2 border-dashed border-line p-5 text-sm text-muted">{e(text)}</p>'


# ------------------------------------------------------------------ lesson shells
READER = '''<main class="flex min-h-0 flex-1 flex-col" x-data="reader">
<div class="wrap flex shrink-0 items-center gap-2 py-2">
<a class="btn px-3 py-1.5" href="__BACK__" aria-label="Back to the list" data-nav>&larr;</a>
<h1 class="min-w-0 flex-1 truncate text-lg font-semibold sm:text-2xl">__TITLE__</h1>
<span class="chip chip-accent hidden sm:inline-flex">__LEVEL__</span>
<button class="btn px-3 py-1.5" :class="rate < 1 && 'btn-on'" @click="slow()">Slow</button>
<button class="btn px-3 py-1.5" x-show="hasTr" :class="tr && 'btn-on'" @click="tr = !tr" :lang="trLang" x-text="trLabel"></button>
<span class="chip" x-text="(i + 1) + ' / ' + pages.length"></span>
</div>
<div class="wrap flex min-h-0 flex-1 flex-col gap-3 pb-2 md:flex-row md:gap-6">
<div class="shrink-0 md:w-1/2">
<img x-show="!broken[i]" :src="img(page)" :alt="page.alt || ('Picture ' + (i + 1))" @error="broken[i] = true" class="mx-auto max-h-[40dvh] w-auto max-w-full rounded-2xl border border-line bg-card object-contain md:max-h-full">
<div x-show="broken[i]" x-cloak class="ph mx-auto max-h-[40dvh] md:max-h-full">__IMG__<span x-text="page.alt || ('Picture ' + (i + 1) + ' goes here')"></span></div>
</div>
<div class="scrollpane min-h-0 flex-1 space-y-4 pr-3" x-ref="pane">
<template x-for="(s, si) in page.sentences" :key="i + '-' + si"><div>
<p class="text-2xl font-bold leading-snug sm:text-3xl"><template x-for="c in s" :key="c[1]"><button class="chunk mr-1 scroll-my-8" :class="playing === c[1] && 'playing'" @click="say(c[1])" x-text="c[0]"></button></template></p>
<p x-show="tr && page.tr && page.tr[si]" :lang="trLang" class="mt-1 px-1.5 text-lg text-accent" x-text="page.tr ? page.tr[si] : ''"></p>
</div></template>
<p x-show="pending" x-cloak class="text-sm text-muted">The audio for this lesson is not recorded yet.</p>
<div x-show="i === pages.length - 1" x-cloak class="space-y-4 pb-2 pt-4">__END__</div>
</div>
</div>
<div class="shrink-0 border-t border-line bg-paper py-2"><div class="wrap flex items-center justify-center gap-3">
<button class="btn" @click="go(-1)" :disabled="i === 0" :class="i === 0 && 'opacity-40'" aria-label="Previous page">&larr;</button>
<button class="btn btn-primary px-6" :class="pending && 'opacity-40'" :disabled="pending" @click="playPage()">__PLAY__<span x-text="busy ? 'Stop' : 'Play page'"></span></button>
<button class="btn" :disabled="!(playing || busy)" :class="[P.held && 'btn-on', !(playing || busy) && 'opacity-40']" @click="togglePause()" x-text="P.held ? 'Resume' : 'Pause'"></button>
<button class="btn" @click="go(1)" :disabled="i === pages.length - 1" :class="i === pages.length - 1 && 'opacity-40'" aria-label="Next page">&rarr;</button>
</div></div>
</main>'''

LINES = '''<section x-data="lines" class="mt-6">
<div class="flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-card p-3">
<button class="btn btn-primary" @click="playAll()">__PLAY__<span x-text="busy ? 'Stop' : 'Play all'"></span></button>
<button class="btn" :disabled="!(playing || busy)" :class="[P.held && 'btn-on', !(playing || busy) && 'opacity-40']" @click="togglePause()" x-text="P.held ? 'Resume' : 'Pause'"></button>
<button class="btn" :class="rate < 1 && 'btn-on'" @click="slow()">Slow</button>
<button class="btn" :class="gap && 'btn-on'" @click="toggleGap()" title="Play all waits after each line, so you can say it back">Time to repeat</button>
<button class="btn" :class="hide && 'btn-on'" @click="hide = !hide; shown = {}">Hide text</button>
<span class="mx-1 hidden h-6 w-px bg-line sm:block"></span>
<template x-for="k in langs" :key="k"><button class="btn" :class="trLang === k && 'btn-on'" @click="trLang = trLang === k ? '' : k" :lang="k" x-text="names[k] || k"></button></template>
<template x-if="hasScript"><span class="flex items-center gap-2"><span class="mx-1 hidden h-6 w-px bg-line sm:block"></span>
<button class="btn" :class="script === 'romaji' && 'btn-on'" @click="script = 'romaji'">__ROMAN__</button>
<button class="btn" :class="script === 'kana' && 'btn-on'" @click="script = 'kana'">__NATIVE__</button>
<button class="btn" :class="script === 'both' && 'btn-on'" @click="script = 'both'">Both</button></span></template>
</div>
<div x-show="roles.length > 1" class="mt-3 flex flex-wrap items-center gap-2 text-sm">
<span class="font-bold text-muted">Role play: I am</span>
<template x-for="(k, i) in roles" :key="k"><button class="btn py-1.5" :class="role === k && 'btn-on'" @click="role = role === k ? '' : k; shown = {}"><span class="h-3 w-3 rounded-full border" :class="'dot-' + (i < 2 ? i : 2 + (i - 2) % 3)"></span><span x-text="speakers[k]"></span></button></template>
<span x-show="role" class="text-muted">Press Play all. Say your lines in the pauses.</span>
</div>
<template x-for="(sec, si) in sections" :key="si"><div class="mt-6">
<h2 x-show="sec.title" class="text-2xl font-semibold" x-text="sec.title"></h2>
<p x-show="sec.desc" class="mt-1 text-muted" x-text="sec.desc"></p>
<ol class="mt-3 space-y-3">
<template x-for="l in sec.lines" :key="l.n"><li class="rounded-2xl border-l-4 p-3 sm:p-4" :class="[tone(l), playing === l.n && 'ring-2 ring-accent/60']">
<template x-if="!pending"><audio controls preload="metadata" class="h-10 w-full max-w-sm" :data-clip="l.n" :src="clip(l.n)"></audio></template>
<div x-show="pending" x-cloak class="inline-flex h-10 items-center gap-3 rounded-full bg-white/70 px-4 text-sm text-muted">__PLAY__<span class="tabular-nums">0:00</span><span>audio not recorded yet</span></div>
<template x-if="!veiled(l)"><div class="mt-2">
<p class="text-lg leading-relaxed" lang="__LANG__"><span x-text="main(l)"></span>
<button x-show="hasTr(l)" class="ml-1 inline-flex h-7 w-7 items-center justify-center rounded-md align-middle text-ink/70 hover:bg-white/70 hover:text-accent" :class="trOpen[l.n] && 'bg-white/80 text-accent'" @click="trOpen[l.n] = !trOpen[l.n]" aria-label="Translation" title="Translation">__TR__</button>
<button x-show="l.more" class="ml-1 inline-flex h-7 w-7 items-center justify-center rounded-md align-middle text-ink/70 hover:bg-white/70 hover:text-accent" :class="moreOpen[l.n] && 'bg-white/80 text-accent'" @click="moreOpen[l.n] = !moreOpen[l.n]" aria-label="More about this expression" title="More about this expression">__MORE__</button></p>
<p x-show="sub(l)" class="text-base" lang="__SLANG__" x-text="sub(l)"></p>
<template x-for="k in langs" :key="k"><p x-show="(trLang === k || trOpen[l.n]) && l.tr && l.tr[k]" :lang="k" class="mt-1 text-base text-ink/70" x-text="l.tr ? l.tr[k] : ''"></p></template>
<p x-show="l.note" class="mt-1 text-sm italic text-ink/60" x-text="l.note"></p>
<template x-if="l.more && moreOpen[l.n]"><div class="mt-2 space-y-1 rounded-r-xl border-l-4 border-accent/50 bg-accent/5 px-4 py-2 text-sm">
<template x-for="m in more(l)" :key="m[0]"><div><p class="font-bold" x-text="m[0]"></p>
<template x-for="(t, ti) in m[1]" :key="ti"><p class="text-ink/70" x-text="t"></p></template></div></template>
</div></template>
</div></template>
<template x-if="veiled(l)"><button class="mt-2 block text-left text-base text-ink/60 underline decoration-dotted" @click="shown[l.n] = true" x-text="role === l.who ? 'Your turn. Tap to see the line.' : 'Tap to show the text'"></button></template>
<p x-show="busy && turn === l.n" x-cloak class="mt-1 text-sm font-bold text-good">Your turn: say it back</p>
</li></template>
</ol></div></template>
<p x-show="pending" x-cloak class="mt-4 text-sm text-muted">The audio for this lesson is not recorded yet.</p>
</section>'''

# "fold": true in a dialogue with titled sections: each scene folds under its heading (number, title, how many lines).
# Folding only hides: every line stays in the page. The state is in `lines` in assets/js/site.js. (what LINES has, what a folded page has)
FOLD = (
    ('<template x-for="(sec, si) in sections" :key="si"><div class="mt-6">',
     '<div class="mt-6"><button type="button" class="btn" @click="foldAll()" x-text="allOpen ? \'Close all\' : \'Open all\'"></button></div>\n'
     '<template x-for="(sec, si) in sections" :key="si"><div class="mt-6" style="scroll-margin-top:7rem" :data-scene="si + 1">'),
    ('<h2 x-show="sec.title" class="text-2xl font-semibold" x-text="sec.title"></h2>',
     '<h2 x-show="sec.title" class="text-2xl font-semibold"><button type="button" class="flex w-full items-center gap-3 rounded-2xl border border-line bg-card px-4 py-3 text-left shadow-sm transition hover:text-accent" @click="opened[si] = !opened[si]" :aria-expanded="isOpen(si) ? \'true\' : \'false\'">'
     '<span class="shrink-0 text-base text-accent" aria-hidden="true" x-text="isOpen(si) ? \'\u25be\' : \'\u25b8\'"></span>'
     '<span class="min-w-0 flex-1"><span x-text="(si + 1) + \'. \' + sec.title"></span> <span class="whitespace-nowrap font-body text-base font-normal text-muted" x-text="\'\u00b7 \' + sec.lines.length + (sec.lines.length === 1 ? \' line\' : \' lines\')"></span></span></button></h2>'),
    ('<p x-show="sec.desc" ', '<p x-show="sec.desc && isOpen(si)" '),
    ('<ol class="mt-3 space-y-3">', '<ol x-show="isOpen(si)" class="mt-3 space-y-3">'),
)

TEXT = '''<section x-data="text" class="mt-6">
<div class="sticky top-14 z-20 flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-card/95 p-2 shadow-sm backdrop-blur sm:top-28">
<button x-show="!hasFile" class="btn btn-primary" :disabled="pending" :class="pending && 'opacity-40'" @click="playAll()">__PLAY__<span x-text="busy ? 'Stop' : 'Play all'"></span></button>
<button x-show="!hasFile" class="btn" :disabled="!(playing || busy)" :class="[P.held && 'btn-on', !(playing || busy) && 'opacity-40']" @click="togglePause()" x-text="P.held ? 'Resume' : 'Pause'"></button>
<template x-if="hasFile"><div class="flex w-full flex-wrap items-center gap-2 sm:w-auto sm:flex-1">
<button class="play" :class="on && 'playing'" @click="filePlay()" aria-label="Play" title="Play">__PLAY__</button>
<button class="play" @click="filePause()" aria-label="Pause" title="Pause"><svg viewBox="0 0 24 24" class="h-5 w-5" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z" fill="currentColor"/></svg></button>
<button class="play" @click="fileStop()" aria-label="Stop" title="Stop"><svg viewBox="0 0 24 24" class="h-5 w-5" aria-hidden="true"><path d="M7 7h10v10H7z" fill="currentColor"/></svg></button>
<input type="range" class="seek min-w-[8rem] flex-1" min="0" :max="dur || 1" step="0.1" :value="pos" @input="seek($event.target.value)" aria-label="Position in the recording">
<span class="w-24 text-right text-sm tabular-nums text-muted" x-text="clock(pos) + ' / ' + clock(dur)"></span>
</div></template>
<button class="btn" :class="rate < 1 && 'btn-on'" @click="slow()">Slow</button>
<template x-for="k in langs" :key="k"><button class="btn" :class="trLang === k && 'btn-on'" @click="trLang = trLang === k ? '' : k" :lang="k" x-text="names[k] || k"></button></template>
</div>
<div class="mt-6 grid items-start gap-8 md:grid-cols-5">
<div class="space-y-6 md:col-span-3">
<template x-for="(p, pi) in paras" :key="pi"><div>
<p class="text-xl leading-loose sm:text-2xl sm:leading-loose" lang="__LANG__"><template x-for="s in p" :key="s.n"><span class="cursor-pointer rounded-lg px-0.5 py-1 transition hover:bg-accent/10" :class="playing === s.n && 'bg-accent/20'" @click="say(s.n)"><template x-for="(part, k) in s.parts" :key="k"><span><template x-if="part.g"><span class="whitespace-nowrap"><span x-text="part.pre"></span><button class="gloss" :class="word && word.t === part.t && 'text-accent'" @click.stop="pick(part)" x-text="part.t"></button><span x-text="part.post"></span></span></template><template x-if="!part.g"><span x-text="part.t"></span></template></span></template><span> </span></span></template></p>
<p x-show="trLang" x-cloak :lang="trLang" class="mt-2 border-l-4 border-accent/30 pl-3 text-muted" x-text="line(p)"></p>
</div></template>
<p x-show="pending" x-cloak class="text-sm text-muted">The audio for this lesson is not recorded yet.</p>
</div>
<aside class="space-y-4 md:sticky md:top-48 md:col-span-2">
<img x-show="hero && !broken" :src="hero" alt="__ALT__" @error="broken = true" class="w-full rounded-2xl border border-line bg-card">
<div x-show="!hero || broken" x-cloak class="ph">__IMG__<span>__ALT__</span></div>
<p x-show="!word" class="hidden rounded-2xl border-2 border-dashed border-line p-4 text-sm text-muted md:block">Tap an underlined word to see how it is said and what it means.</p>
<div x-show="word" x-cloak class="fixed inset-x-3 bottom-3 z-30 rounded-2xl border border-accent bg-card p-4 shadow-lg md:static md:shadow-none">
<div class="flex items-start gap-3">
<button x-show="word && word.audio" class="play small" @click="hear(word.audio)" aria-label="Hear the word">__PLAY__</button>
<div class="min-w-0 flex-1">
<p class="font-display text-2xl font-semibold text-accent" lang="__LANG__" x-text="word ? word.t : ''"></p>
<p class="text-muted" x-text="word ? word.ipa : ''"></p>
<p class="mt-1 text-lg font-bold" x-text="word ? word.en : ''"></p>
<p x-show="word && word.base" class="text-sm text-muted">from <span class="font-bold" lang="__LANG__" x-text="word ? word.base : ''"></span></p>
</div><button class="btn px-3 py-1.5 md:hidden" @click="word = null" aria-label="Close">&times;</button></div>
</div>
</aside>
</div>
<section x-show="glossary.length" class="mt-10 rounded-2xl border border-line bg-card p-5">
<h2 class="text-xl font-semibold">Glossary <span class="font-body text-base font-normal text-muted">tap a word to hear it</span></h2>
<div class="mt-4 grid gap-x-6 sm:grid-cols-2 lg:grid-cols-3">
<template x-for="g in glossary" :key="g.word"><button class="flex items-center gap-3 border-b border-line py-2 text-left hover:text-accent" @click="hear(g.audio || g.word)">
<span class="play small pointer-events-none">__PLAY__</span><span class="font-bold" lang="__LANG__" x-text="g.word"></span><span class="ml-auto text-muted" x-text="g.en"></span></button></template>
</div></section>
<details x-show="!glossary.length" class="mt-10 rounded-2xl border border-line bg-card p-5">
<summary class="cursor-pointer font-display text-xl font-semibold">Word list <span class="text-base font-normal text-muted" x-text="'(' + words.length + ')'"></span></summary>
<dl class="mt-4 grid gap-x-6 gap-y-2 sm:grid-cols-2">
<template x-for="w in words" :key="w.t"><div class="flex flex-wrap items-baseline gap-x-2 border-b border-line py-1.5"><dt class="font-bold" lang="__LANG__" x-text="w.base ? w.base.split(' /')[0] : w.t"></dt><dd class="text-sm text-muted" x-text="w.base ? '/' + (w.base.split(' /')[1] || '') : w.ipa"></dd><dd class="ml-auto" x-text="w.en"></dd></div></template>
</dl></details>
</section>'''

PRACTICE = '''<section x-data="practice" class="mt-6 space-y-8">
<template x-for="(b, bi) in blocks" :key="bi"><div class="rounded-2xl border border-line bg-card p-5 sm:p-6">
<h2 x-show="b.title" class="text-2xl font-semibold" x-text="b.title"></h2>
<p x-show="b.intro" class="mt-1 text-muted" x-text="b.intro"></p>
<template x-if="b.audio && (b.kind !== 'open' || b.shown)"><div class="mt-4 space-y-2">
<template x-for="(a, k) in tracks(b)" :key="k"><div class="flex flex-wrap items-center gap-3"><span x-show="a.label" class="chip" x-text="a.label"></span><audio controls preload="none" class="min-w-0 flex-1" :src="url(a.src)"></audio></div></template>
</div></template>
<details x-show="b.transcript" class="mt-3 rounded-xl border border-line p-3"><summary class="cursor-pointer font-bold">Transcript</summary><p class="mt-2 whitespace-pre-line text-lg" lang="__LANG__" x-text="b.transcript"></p></details>

<template x-if="b.kind === 'picture'"><div class="mt-4" x-data="{ left: null, t: null }">
<div class="relative"><img :src="pic(b.src)" :alt="b.alt || ''" class="w-full rounded-2xl border border-line bg-card" :class="left === 0 && 'invisible'">
<p x-show="left === 0" x-cloak class="ph absolute inset-0">Time is up. Answer the questions below without looking.</p></div>
<div class="mt-3 flex flex-wrap items-center gap-3">
<button class="btn btn-primary" x-show="left === null" @click="left = b.seconds || 30; t = setInterval(() => { if (--left <= 0) { left = 0; clearInterval(t); } }, 1000)" x-text="'Start: ' + (b.seconds || 30) + ' seconds'"></button>
<span x-show="left > 0" x-cloak class="font-display text-3xl font-semibold text-accent" x-text="left"></span>
<button class="btn" x-show="left !== null" x-cloak @click="clearInterval(t); left = null">Show the picture again</button>
</div></div></template>

<template x-if="b.kind === 'video'"><div>
<video x-show="!offline" controls preload="metadata" playsinline class="mt-4 w-full rounded-2xl bg-ink" :src="url(b.src)"></video>
<p x-show="offline" x-cloak class="ph mt-4">The video is not included in the offline copy. It needs an internet connection.</p>
<p x-show="b.caption" class="mt-3 text-center text-muted" x-text="b.caption"></p>
</div></template>

<template x-if="b.kind === 'slides'"><div class="mt-2" x-data="{ k: 0 }" @keydown.left.window="!$event.target.matches('input, textarea') && (k = Math.max(0, k - 1))" @keydown.right.window="!$event.target.matches('input, textarea') && (k = Math.min(b.items.length - 1, k + 1))">
<img :src="pic(b.items[k])" :alt="'Slide ' + (k + 1)" class="w-full rounded-2xl border border-line bg-card">
<div class="mt-3 flex items-center justify-center gap-3">
<button class="btn" :disabled="k === 0" :class="k === 0 && 'opacity-40'" @click="k--" aria-label="Previous slide">&larr;</button>
<span class="chip" x-text="(k + 1) + ' / ' + b.items.length"></span>
<button class="btn" :disabled="k === b.items.length - 1" :class="k === b.items.length - 1 && 'opacity-40'" @click="k++" aria-label="Next slide">&rarr;</button>
</div></div></template>

<template x-if="b.kind === 'truefalse'"><ol class="mt-4 space-y-3">
<template x-for="(it, i) in b.items" :key="i"><li class="item flex flex-wrap items-center gap-3 rounded-xl border border-line p-3" :class="mark(b, i)">
<span class="min-w-0 flex-1 text-lg" lang="__LANG__" x-text="(i + 1) + '. ' + it.q"></span>
<span class="flex gap-2"><button class="btn px-4 py-1.5" :class="b.ans[i] === true && 'btn-on'" @click="set(b, i, true)">__UI_TRUE__</button>
<button class="btn px-4 py-1.5" :class="b.ans[i] === false && 'btn-on'" @click="set(b, i, false)">__UI_FALSE__</button></span>
</li></template></ol></template>

<template x-if="b.kind === 'listen'"><ol class="mt-4 space-y-5">
<template x-for="(it, i) in b.items" :key="i"><li class="item rounded-xl border border-line p-3" :class="mark(b, i)">
<div class="flex items-center gap-3"><button class="play small" :class="[pending && 'pending', heard === it.n && 'playing']" :disabled="pending" @click="hear(it.n)" aria-label="Play the line">__PLAY__</button>
<p class="text-lg font-bold" lang="__LANG__" x-text="(i + 1) + '. ' + it.q"></p></div>
<div class="mt-2 flex flex-wrap gap-2"><template x-for="(o, k) in it.options" :key="k"><button class="btn text-base" lang="__LANG__" :class="b.ans[i] === k && 'btn-on'" @click="set(b, i, k)" x-text="o"></button></template></div>
<p x-show="b.checked && it.why" x-cloak class="mt-2 text-muted" x-text="it.why"></p>
</li></template></ol></template>

<template x-if="b.kind === 'choice'"><ol class="mt-4 space-y-5">
<template x-for="(it, i) in b.items" :key="i"><li class="item rounded-xl border border-line p-3" :class="mark(b, i)">
<p class="text-lg font-bold" lang="__LANG__" x-text="(i + 1) + '. ' + it.q"></p>
<div class="mt-2 flex flex-wrap gap-2"><template x-for="(o, k) in it.options" :key="k"><button class="btn text-base" lang="__LANG__" :class="b.ans[i] === k && 'btn-on'" @click="set(b, i, k)" x-text="o"></button></template></div>
<p x-show="b.checked && it.why" x-cloak class="mt-2 text-muted" x-text="it.why"></p>
</li></template></ol></template>

<template x-if="b.kind === 'cloze'"><ol class="mt-4 space-y-3">
<template x-for="(it, i) in b.items" :key="i"><li class="item rounded-xl border border-line p-3" :class="mark(b, i)">
<p class="text-lg leading-loose" lang="__LANG__"><button x-show="it.n" class="play small mr-2 align-middle" :class="heard === it.n && 'playing'" @click="hear(it.n)" aria-label="Listen">__PLAY__</button><span x-text="(i + 1) + '. ' + (it.before || '')"></span>
<input type="text" class="blank" autocomplete="off" autocapitalize="off" spellcheck="false" :size="Math.max(7, it.answer.length + 2)" :value="b.ans[i] || ''" @input="set(b, i, $event.target.value)" :aria-label="'Blank ' + (i + 1)"><span x-text="it.after || ''"></span></p>
<p x-show="it.tr" class="text-muted" x-text="it.tr"></p>
</li></template></ol></template>

<template x-if="b.kind === 'open'"><ol class="mt-4 space-y-5">
<template x-for="(it, i) in b.items" :key="i"><li>
<p class="text-lg font-bold" lang="__LANG__" x-text="(i + 1) + '. ' + it.q"></p>
<textarea rows="3" class="mt-2 w-full rounded-xl border border-line bg-paper p-3 text-lg" lang="__LANG__" :aria-label="'Answer ' + (i + 1)"></textarea>
<p x-show="b.shown" x-cloak class="mt-2 rounded-xl bg-accent/10 p-3" lang="__LANG__"><span class="font-bold">Model answer: </span><span x-text="it.model"></span></p>
</li></template></ol></template>

<template x-if="b.kind === 'order'"><ol class="mt-4 space-y-2">
<template x-for="(it, i) in b.ans" :key="it.k"><li class="item flex items-center gap-3 rounded-xl border border-line p-2 pl-3" :class="mark(b, i)">
<span class="font-display text-xl font-semibold text-accent" x-text="i + 1"></span>
<span class="min-w-0 flex-1 text-lg" lang="__LANG__" x-text="it.text"></span>
<button class="btn px-3 py-1.5" :disabled="i === 0" :class="i === 0 && 'opacity-30'" @click="move(b, i, -1)" aria-label="Move up">&uarr;</button>
<button class="btn px-3 py-1.5" :disabled="i === b.ans.length - 1" :class="i === b.ans.length - 1 && 'opacity-30'" @click="move(b, i, 1)" aria-label="Move down">&darr;</button>
</li></template></ol></template>

<p x-show="b.note" class="mt-4 text-sm text-muted" x-text="b.note"></p>
<div x-show="!['video', 'slides', 'picture'].includes(b.kind)" class="mt-5 flex flex-wrap items-center gap-2">
<button x-show="b.kind !== 'open'" class="btn btn-primary" @click="check(b)">Check</button>
<button class="btn" @click="reveal(b)">Show answers</button>
<button class="btn" @click="reset(b)">Reset</button>
<span x-show="b.checked && b.kind !== 'open'" x-cloak class="ml-2 text-lg font-bold" :class="score(b) === total(b) ? 'text-good' : 'text-bad'" x-text="score(b) + ' / ' + total(b)"></span>
</div>
</div></template>
</section>'''

SHADOW = '''<section x-data="shadow" class="mt-6">
<div class="rounded-2xl border border-line bg-card p-4">
<p class="text-sm font-bold uppercase tracking-wide text-muted">Three passes</p>
<div class="mt-2 flex flex-wrap gap-2">
<button class="btn" :class="mode === 1 && 'btn-on'" @click="mode = 1">1 &middot; Listen and read</button>
<button class="btn" :class="mode === 2 && 'btn-on'" @click="mode = 2">2 &middot; Shadow with the text</button>
<button class="btn" :class="mode === 3 && 'btn-on'" @click="mode = 3">3 &middot; Shadow without the text</button>
</div>
<p class="mt-3 text-muted" x-show="mode === 1">Play it through. Follow the words with your eyes.</p>
<p class="mt-3 text-muted" x-show="mode === 2" x-cloak>Speak along with the voice, a split second behind it. Copy the rhythm before the words.</p>
<p class="mt-3 text-muted" x-show="mode === 3" x-cloak>Same again, from your ear only. Loop any chunk that trips you.</p>
<div class="mt-4 flex flex-wrap gap-2">
<button class="btn btn-primary" :disabled="pending" :class="pending && 'opacity-40'" @click="playAll()">__PLAY__<span x-text="busy && !loop ? 'Stop' : 'Play through'"></span></button>
<button class="btn" :disabled="pending" :class="pending && 'opacity-40'" @click="echo()">Listen, then repeat</button>
<button class="btn" :disabled="!(playing || busy)" :class="[P.held && 'btn-on', !(playing || busy) && 'opacity-40']" @click="togglePause()" x-text="P.held ? 'Resume' : 'Pause'"></button>
<button class="btn" :class="rate < 1 && 'btn-on'" @click="slow()">Slow</button>
</div></div>
<ol class="mt-5 space-y-3">
<template x-for="c in chunks" :key="c.n"><li class="flex items-center gap-3 rounded-2xl border bg-card p-3 sm:p-4" :class="playing === c.n ? 'border-accent shadow-md' : 'border-line'">
<button class="play small" :class="[pending && 'pending', playing === c.n && 'playing']" :disabled="pending" @click="loop = 0; say(c.n)" aria-label="Play">__PLAY__</button>
<div class="min-w-0 flex-1">
<p class="text-xl font-bold leading-snug" lang="__LANG__" x-show="!noText" x-text="c.text"></p>
<p class="text-xl text-muted" x-show="noText" x-cloak>&bull; &bull; &bull;</p>
<p class="mt-0.5 text-muted" x-show="c.tr && !noText" x-text="c.tr"></p>
</div>
<button class="btn px-3" :class="loop === c.n && 'btn-on'" :disabled="pending" @click="repeat(c)" aria-label="Loop this chunk" title="Loop this chunk">__LOOP__</button>
</li></template>
</ol>
<p x-show="pending" x-cloak class="mt-4 text-sm text-muted">The audio for this lesson is not recorded yet.</p>
</section>'''

# The five-step shadowing page ("ladder": true in the lesson file): listen, read and listen, echo, shadow slowly, shadow at
# natural speed. Steps 3 and 4 play the lesson's slow, clear takes ("slow_dir", made by `audio.py slow`).
SHADOW_LADDER = '''<section x-data="shadow" class="mt-6">
<div class="rounded-2xl border border-line bg-card p-4">
<p class="text-sm font-bold uppercase tracking-wide text-muted">Five steps</p>
<div class="mt-2 flex flex-wrap gap-2">
<button class="btn" :class="step === 1 && 'btn-on'" @click="setStep(1)">1 &middot; Listen</button>
<button class="btn" :class="step === 2 && 'btn-on'" @click="setStep(2)">2 &middot; Read and listen</button>
<button class="btn" :class="step === 3 && 'btn-on'" @click="setStep(3)">3 &middot; Echo</button>
<button class="btn" :class="step === 4 && 'btn-on'" @click="setStep(4)">4 &middot; Shadow, slow</button>
<button class="btn" :class="step === 5 && 'btn-on'" @click="setStep(5)">5 &middot; Shadow, natural</button>
</div>
<p class="mt-3 text-muted" x-show="step === 1">Just listen. No text yet: let your ears do the work.</p>
<p class="mt-3 text-muted" x-show="step === 2" x-cloak>Listen again, and follow the words with your eyes.</p>
<p class="mt-3 text-muted" x-show="step === 3" x-cloak>Clear. The voice says a phrase, then waits. Say it back in the silence.</p>
<p class="mt-3 text-muted" x-show="step === 4" x-cloak>Slow and clear, without stopping. Speak along with the voice, a split second behind it.</p>
<p class="mt-3 text-muted" x-show="step === 5" x-cloak>Natural speed, no text. Copy the rhythm; the words will follow.</p>
<p class="mt-2 text-sm text-muted" x-show="slowNow && !slowTake" x-cloak>The slow, clear recording is on its way. For now this is the usual recording, slowed down.</p>
<div class="mt-4 flex flex-wrap items-center gap-2">
<button class="btn btn-primary" :disabled="pending" :class="pending && 'opacity-40'" @click="start()">__PLAY__<span x-text="busy && !loop ? 'Stop' : 'Start'"></span></button>
<button class="btn" :disabled="!(playing || busy)" :class="[P.held && 'btn-on', !(playing || busy) && 'opacity-40']" @click="togglePause()" x-text="P.held ? 'Resume' : 'Pause'"></button>
<button class="btn" x-show="step === 1 || step === 5" :class="peek && 'btn-on'" @click="peek = !peek">Show the text</button>
<button class="btn" x-show="finished && step < 5" x-cloak @click="setStep(step + 1)">Next step &rarr;</button>
</div></div>
<ol class="mt-5 space-y-3">
<template x-for="c in chunks" :key="c.n"><li class="flex items-center gap-3 rounded-2xl border bg-card p-3 sm:p-4" :class="playing === c.n ? 'border-accent shadow-md' : 'border-line'">
<button class="play small" :class="[pending && 'pending', playing === c.n && 'playing']" :disabled="pending" @click="one(c)" aria-label="Play">__PLAY__</button>
<div class="min-w-0 flex-1">
<p class="mb-1 flex items-center gap-2 text-sm font-bold text-muted" x-show="who(c)" x-cloak><span class="h-3 w-3 rounded-full border" :class="dot(c)"></span><span x-text="who(c)"></span></p>
<p class="text-xl font-bold leading-snug" lang="__LANG__" x-show="!noText" x-text="c.text"></p>
<p class="text-xl text-muted" x-show="noText" x-cloak>&bull; &bull; &bull;</p>
<p class="mt-0.5 text-muted" x-show="c.tr && !noText" x-text="c.tr"></p>
<p class="mt-0.5 text-sm font-bold text-good" x-show="turn === c.n" x-cloak>Your turn</p>
</div>
<button class="btn px-3" :class="loop === c.n && 'btn-on'" :disabled="pending" @click="one(c, true)" aria-label="Loop this chunk" title="Loop this chunk">__LOOP__</button>
</li></template>
</ol>
<p x-show="pending" x-cloak class="mt-4 text-sm text-muted">The audio for this lesson is not recorded yet.</p>
</section>'''

QUIZ = '''<section x-data="quiz" x-show="qs.length" class="mt-12 rounded-2xl border border-line bg-card p-5 sm:p-6">
<h2 class="text-2xl font-semibold">Check what stuck</h2>
<div x-show="!over" class="mt-4">
<p class="chip" x-text="'Question ' + (i + 1) + ' of ' + qs.length"></p>
<p class="mt-3 text-xl font-bold" x-text="q.q"></p>
<div class="mt-4 grid gap-2">
<template x-for="(o, k) in q.options" :key="i + '-' + k"><button class="btn justify-start text-left text-base" :class="pick !== null && k === q.answer ? '!border-good !bg-good/10 !text-good' : (pick === k ? '!border-bad !bg-bad/10 !text-bad' : '')" @click="choose(k)" x-text="o"></button></template>
</div>
<p x-show="pick !== null && q.why" class="mt-4 rounded-xl bg-paper p-3 text-muted" x-text="q.why"></p>
<button x-show="pick !== null" class="btn btn-primary mt-4" @click="next()" x-text="i + 1 >= qs.length ? 'See my score' : 'Next question'"></button>
</div>
<div x-show="over" x-cloak class="mt-4">
<p class="font-display text-4xl font-semibold text-accent" x-text="score + ' / ' + qs.length"></p>
<button class="btn mt-4" @click="again()">Try again</button>
</div></section>'''

CARDS_BLOBS = '''<div class="pointer-events-none fixed left-0 top-0 z-0 h-full w-full overflow-hidden">
<div class="absolute left-[-80px] top-[-80px] h-96 w-96 rounded-full" style="background:radial-gradient(circle,rgba(26,110,245,.18) 0%,transparent 70%)"></div>
<div class="absolute bottom-[-60px] right-[-60px] h-80 w-80 rounded-full" style="background:radial-gradient(circle,rgba(0,200,255,.14) 0%,transparent 70%)"></div>
<div class="absolute right-1/4 top-1/2 h-64 w-64 rounded-full" style="background:radial-gradient(circle,rgba(26,110,245,.08) 0%,transparent 70%)"></div></div>'''


UI = {"fr": {"LISTEN": "&Eacute;coutez et choisissez.", "BRAVO": "Bravo !", "FIND": "Trouvez&nbsp;:", "FIRST": "du premier coup", "MISSING": "Touchez dans l'image le mot qui manque.", "THATIS": "&Ccedil;a, c'est&nbsp;:", "WHAT": "Qu'est-ce que c'est&nbsp;?", "SAY": "Dites le mot &agrave; voix haute, puis v&eacute;rifiez.", "ART": "Avec son article&nbsp;: un, une, des&hellip;", "SHOW": "Voir la r&eacute;ponse", "KNEW": "Je le savais", "NOTYET": "Pas encore", "TRUE": "Vrai", "FALSE": "Faux"},
      "en": {"LISTEN": "Listen and choose.", "BRAVO": "Well done!", "FIND": "Find:", "FIRST": "on the first try", "MISSING": "Tap the missing word in the picture.", "THATIS": "That is:", "WHAT": "What is this?", "SAY": "Say the word aloud, then check.", "ART": "Say a or an too, when the word needs one.", "SHOW": "Show the answer", "KNEW": "I knew it", "NOTYET": "Not yet", "TRUE": "True", "FALSE": "False"}}
# Courses taught through romanization: the two script buttons of a dialogue, and the language tag of the native line.
SCRIPT = {"ja": ("Romaji", "かな", "ja"), "ko": ("Romanized", "한글", "ko")}

# A themed word list, in the three steps every vocabulary page has. Learn: tap a word to hear it (and, when the lesson has a
# picture page, a button to it). Recall: hide one side, say the hidden word, tap the row to check; or the Quiz.
# Use: the lesson's "use" task (a small thing to say with the words), under the list.
WORDS = """<section x-data="words" class="mt-6">
<img x-show="hero" x-cloak :src="hero" :alt="alt" class="wl-hero">
<div class="mt-4 rounded-2xl border border-line bg-card p-2">
<div class="wl-step"><span class="wl-stepname">1 &middot; Learn</span>
<span class="text-sm text-muted">Tap a word to hear it.</span>__PICTURES__</div>
<div class="wl-step"><span class="wl-stepname">2 &middot; Recall</span>
<button class="btn" x-show="!quiz" :class="hideFr && 'btn-on'" @click="hide('fr')" x-text="hideFr ? 'Show the words' : 'Hide the words'"></button>
<button class="btn" x-show="!quiz" :class="hideEn && 'btn-on'" @click="hide('en')" x-text="hideEn ? 'Show English' : 'Hide English'"></button>
<button class="btn" x-show="pool().length > 3" :class="quiz && 'btn-on'" @click="quiz ? stopQuiz() : startQuiz()" x-text="quiz ? 'Back to the list' : 'Quiz'"></button>
<span class="text-sm text-muted" x-show="!quiz && hint()" x-cloak x-text="hint()"></span></div>
<template x-if="use"><div class="wl-step"><span class="wl-stepname">3 &middot; Use</span>
<a class="btn" href="#use" @click="stopQuiz()" x-text="use.button || 'Use the words'"></a>
<span class="text-sm text-muted" x-show="use.task_en" x-text="use.task_en"></span></div></template>
</div>

<div x-show="quiz" x-cloak class="mt-4 rounded-2xl border border-line bg-card p-4">
<div x-show="q">
<div class="flex flex-wrap items-center gap-3">
<button class="play" @click="q && hear(q.w)" aria-label="Hear it again">__PLAY__</button>
<p class="text-xl text-muted">__UI_LISTEN__</p>
<span class="ml-auto text-sm font-bold text-muted" x-text="asked + ' / ' + total"></span>
</div>
<div class="wl-opts mt-4"><template x-for="o in (q ? q.opts : [])" :key="o.n"><button class="btn" :class="optClass(o)" @click="choose(o)" x-text="show === 'fr' ? name(o) : label(o)" :lang="show === 'fr' ? '__LANG__' : null"></button></template></div>
</div>
<div x-show="!q" class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" x-text="'__UI_BRAVO__ ' + score + ' / ' + total"></p><span class="ml-auto"></span>
<button class="btn btn-primary" @click="startQuiz()">Again</button><button class="btn" @click="stopQuiz()">Back to the list</button>
</div>
</div>

<div x-show="!quiz">
<template x-for="(g, gi) in groups" :key="gi"><section class="mt-8">
<div class="flex flex-wrap items-center gap-3" x-show="g.title">
<button x-show="g.audio" class="play small" @click="hearName(g.audio)" aria-label="Hear the heading">__PLAY__</button>
<h2 class="text-2xl font-semibold" lang="__LANG__" x-text="g.title"></h2><span class="wl-ipa" x-show="g.ipa" x-text="g.ipa"></span>
</div>
<p class="mt-1 text-muted" x-show="g.sub" x-text="g.sub"></p>
<template x-for="(t, ti) in (g.notes || [])" :key="ti"><p class="wl-note" x-text="t"></p></template>
<div class="wl-grid mt-3">
<template x-for="w in g.words" :key="w.n"><button class="wl-row" :class="said === w.n && 'wl-on'" @click="tapRow(w)">
<span class="play small pointer-events-none">__PLAY__</span>
<span class="wl-fr"><span class="font-bold" lang="__LANG__" x-show="!hideFr || open[w.n]" x-text="name(w)"></span><span x-show="hideFr && !open[w.n]" x-cloak class="text-muted">&bull; &bull; &bull;</span>
<span x-show="w.g && (!hideFr || open[w.n] || !arts)" class="wl-g" x-text="w.g"></span><span class="wl-ipa" x-show="w.ipa && (!hideFr || open[w.n])" x-text="w.ipa"></span></span>
<span class="wl-en" x-show="w.en && (!hideEn || open[w.n])" x-text="w.en"></span><span x-show="w.en && hideEn && !open[w.n]" x-cloak class="wl-en">&bull; &bull; &bull;</span>
</button></template>
</div></section></template>
<template x-if="use"><section id="use" class="mt-10 rounded-2xl border border-line bg-card p-5">
<p class="wl-stepname">3 &middot; Use</p>
<h2 class="mt-1 text-2xl font-semibold" lang="__LANG__" x-text="use.title"></h2>
<p class="mt-2 text-xl" lang="__LANG__" x-text="use.task"></p>
<p class="mt-1 text-muted" x-show="use.task_en" x-text="use.task_en"></p>
<div class="mt-3 flex flex-wrap gap-2"><template x-for="(t, ti) in (use.starters || [])" :key="ti"><span class="wl-start" lang="__LANG__" x-text="t"></span></template></div>
<p class="wl-note" x-show="use.tip" x-text="use.tip"></p>
<div class="mt-4" x-show="use.example"><button class="btn" :class="shown && 'btn-on'" @click="shown = !shown" x-text="shown ? 'Hide the example' : 'Show an example'"></button></div>
<div x-show="shown" x-cloak class="mt-3"><p class="text-xl" lang="__LANG__" x-text="use.example"></p><p class="mt-1 text-muted" x-show="use.example_en" x-text="use.example_en"></p></div>
</section></template>
</div>
</section>"""

# Pictures with dots. Explore: tap a dot to see and hear the word. Quiz: a word is asked, tap where it is.
# Say it: one thing is lit up; the learner says its word, looks at the answer and says whether they had it.
# A spot with "w" and "h" is an unseen box over the thing itself, not a dot. Spots with a "sentence" add the Use it mode:
# the sentence is shown with its word missing, tap the thing that fills it.
HOTSPOTS = """<section x-data="hotspots" class="mt-6">
<div class="flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-card p-2">
<span class="hs-step">Learn</span>
<button class="btn" :class="mode === 'explore' && 'btn-on'" @click="setMode('explore')">Explore</button>
<span class="hs-step">Recall</span>
<button class="btn" :class="mode === 'quiz' && 'btn-on'" @click="setMode('quiz')">Quiz</button>
<button class="btn" :class="mode === 'say' && 'btn-on'" @click="setMode('say')">Say it</button>
<span class="hs-step" x-show="canUse" x-cloak>Use</span>
<button class="btn" x-show="canUse" x-cloak :class="mode === 'use' && 'btn-on'" @click="setMode('use')">Use it</button>
<span class="ml-auto"></span>
<button class="btn px-3" :disabled="i === 0" :class="i === 0 && 'opacity-40'" @click="go(i - 1)" aria-label="Previous picture">&larr;</button>
<span class="text-sm font-bold text-muted" x-text="(i + 1) + ' / ' + slides.length"></span>
<button class="btn px-3" :disabled="i === slides.length - 1" :class="i === slides.length - 1 && 'opacity-40'" @click="go(i + 1)" aria-label="Next picture">&rarr;</button>
</div>
<div class="hs-thumbs mt-3"><template x-for="(s, k) in slides" :key="k"><button class="hs-thumb" :class="k === i && 'hs-thumb-on'" @click="go(k)" :aria-label="'Picture ' + (k + 1)"><img :src="src(s.img)" alt=""></button></template></div>

<div x-show="mode === 'quiz'" x-cloak class="mt-4 rounded-2xl border border-line bg-card p-4" style="min-height:4.75rem">
<div x-show="target" class="flex flex-wrap items-center gap-3">
<button class="play small" @click="ask(target)" aria-label="Hear the word">__PLAY__</button>
<p class="text-xl"><span class="text-muted">__UI_FIND__</span> <b lang="__LANG__" x-show="!listen" x-text="name(target)"></b><span x-show="listen" x-cloak class="text-muted">&bull; &bull; &bull;</span></p>
<span class="ml-auto text-sm font-bold text-muted" x-text="done.length + ' / ' + slide.spots.length"></span>
<button class="btn py-1.5" :class="listen && 'btn-on'" @click="listen = !listen">Listen only</button>
</div>
<div x-show="!target" x-cloak class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" x-text="'__UI_BRAVO__ ' + first + ' / ' + slide.spots.length + ' __UI_FIRST__'"></p>
<span class="ml-auto"></span>
<button class="btn" @click="startQuiz()">Again</button>
<button class="btn btn-primary" x-show="i < slides.length - 1" @click="go(i + 1)">Next picture &rarr;</button>
</div>
<p x-show="last && !wrong" x-cloak class="mt-2 text-sm text-muted"><span class="font-bold text-good">&#10003;</span> <b lang="__LANG__" x-text="name(last)"></b> <span x-text="last && last.en ? ' = ' + last.en : ''"></span></p>
<p x-show="wrong" x-cloak class="mt-2 text-sm text-muted"><span class="font-bold" style="color:#B3261E">&#10007;</span> __UI_THATIS__ <b lang="__LANG__" x-text="name(wrong)"></b> <span x-text="wrong && wrong.en ? ' = ' + wrong.en : ''"></span></p>
</div>

<div x-show="mode === 'use'" x-cloak class="mt-4 rounded-2xl border border-line bg-card p-4" style="min-height:4.75rem">
<div x-show="target" class="flex flex-wrap items-center gap-3">
<p class="text-xl" lang="__LANG__"><span x-text="cut(target)[0]"></span><span class="hs-gap" :class="solved && 'hs-gap-on'" x-text="solved ? cut(target)[1] : ''"></span><span x-text="cut(target)[2]"></span></p>
<span class="ml-auto text-sm font-bold text-muted" x-text="done.length + ' / ' + total"></span>
</div>
<p x-show="target && !solved" class="mt-1 text-sm text-muted">__UI_MISSING__</p>
<p x-show="target && solved && target.sentence_en" x-cloak class="mt-1 text-muted" x-text="target && target.sentence_en"></p>
<div x-show="!target" x-cloak class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" x-text="'__UI_BRAVO__ ' + first + ' / ' + total + ' __UI_FIRST__'"></p>
<span class="ml-auto"></span>
<button class="btn" @click="startUse()">Again</button>
<button class="btn btn-primary" x-show="i < slides.length - 1" @click="go(i + 1)">Next picture &rarr;</button>
</div>
<p x-show="wrong" x-cloak class="mt-2 text-sm text-muted"><span class="font-bold" style="color:#B3261E">&#10007;</span> __UI_THATIS__ <b lang="__LANG__" x-text="name(wrong)"></b> <span x-text="wrong && wrong.en ? ' = ' + wrong.en : ''"></span></p>
</div>

<div class="hs-stage mt-4" x-ref="stage" @click="tap($event)"><img :src="src(slide.img)" :alt="slide.alt || ''">
<template x-for="(p, k) in slide.spots" :key="i + '-' + k"><button class="hs-dot" :class="[dotClass(k), p.w ? 'hs-box' : '']" :style="'left:' + p.x + '%;top:' + p.y + '%' + (p.w ? ';width:' + p.w + '%;height:' + p.h + '%' : '')" @click.stop="tap($event, k)" :aria-label="mode === 'explore' ? p.fr : 'Dot ' + (k + 1)"></button></template>
</div>

<div x-show="mode === 'explore'" class="mt-4 rounded-2xl border border-line bg-card p-4" style="min-height:4.75rem">
<div x-show="pick" x-cloak class="flex flex-wrap items-center gap-3">
<button class="play small" @click="hear(pick)" aria-label="Hear the word">__PLAY__</button>
<p class="text-2xl font-bold" lang="__LANG__" x-text="name(pick)"></p><span x-show="pick && pick.g" class="wl-g" x-text="pick && pick.g"></span><span class="text-muted" x-text="pick && pick.ipa"></span>
<span class="ml-auto text-xl text-muted" x-text="pick && pick.en"></span>
</div>
<div x-show="pick && pick.sentence" x-cloak class="mt-3 flex items-start gap-3">
<button class="play small" x-show="pick && pick.sentence_audio" @click="hearS(pick)" aria-label="Hear the sentence">__PLAY__</button>
<div><p class="text-xl" lang="__LANG__"><span x-text="cut(pick)[0]"></span><b class="hs-word" x-text="cut(pick)[1]"></b><span x-text="cut(pick)[2]"></span></p>
<p x-show="pick && pick.sentence_en" x-cloak class="mt-1 text-muted" x-text="pick && pick.sentence_en"></p></div>
</div>
<p x-show="!pick" class="text-muted" x-text="boxes ? 'Tap something in the picture to see and hear the word.' : 'Tap a dot on the picture to see and hear the word.'"></p>
</div>

<div x-show="mode === 'say'" x-cloak class="mt-4 rounded-2xl border border-line bg-card p-4" style="min-height:4.75rem">
<div x-show="target && !shown" class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" lang="__LANG__">__UI_WHAT__</p>
<span class="ml-auto text-sm font-bold text-muted" x-text="done.length + ' / ' + total"></span>
<button class="btn btn-primary" @click="reveal()">__UI_SHOW__</button>
</div>
<p x-show="target && !shown" class="mt-1 text-sm text-muted">__UI_SAY__ <span x-show="arts">__UI_ART__</span></p>
<div x-show="target && shown" x-cloak class="flex flex-wrap items-center gap-3">
<button class="play small" @click="hear(target)" aria-label="Hear the word">__PLAY__</button>
<p class="text-2xl font-bold" lang="__LANG__" x-text="name(target)"></p><span x-show="target && target.g" class="wl-g" x-text="target && target.g"></span><span class="text-muted" x-text="target && target.ipa"></span>
<span class="text-muted" x-text="target && target.en"></span>
<span class="ml-auto"></span>
<button class="btn" @click="rate(false)">__UI_NOTYET__</button>
<button class="btn btn-primary" @click="rate(true)">__UI_KNEW__</button>
</div>
<div x-show="!target" x-cloak class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" x-text="'__UI_BRAVO__ ' + first + ' / ' + total + ' __UI_FIRST__'"></p>
<span class="ml-auto"></span>
<button class="btn" @click="startSay()">Again</button>
<button class="btn btn-primary" x-show="i < slides.length - 1" @click="go(i + 1)">Next picture &rarr;</button>
</div>
</div>
</section>"""

# The few styles those two pages need beyond the site's own (kept here so the compiled site.css does not have to be rebuilt).
PICTURE_CSS = """<style>
.wl-hero{display:block;width:100%;max-height:24rem;object-fit:contain;border:1px solid #E4DCCF;border-radius:1rem;background:#fff}
.wl-grid{display:grid;gap:.5rem;grid-template-columns:repeat(auto-fill,minmax(min(100%,22rem),1fr))}
.wl-row{display:flex;align-items:center;gap:.75rem;text-align:left;border:1px solid #E4DCCF;background:#fff;border-radius:1rem;padding:.6rem .8rem;transition:border-color .15s}
.wl-row:hover,.wl-on{border-color:rgb(var(--accent))}
.wl-fr{flex:1;min-width:0;display:flex;flex-wrap:wrap;align-items:baseline;gap:.15rem .5rem;font-size:1.15rem}
.wl-g{font-size:.7rem;font-weight:700;text-transform:uppercase;line-height:1.5;color:rgb(var(--accent));border:1px solid rgb(var(--accent)/.3);background:rgb(var(--accent)/.1);border-radius:999px;padding:0 .45rem}
.wl-ipa{font-size:.9rem;color:#5B6475}
.wl-en{color:#5B6475;text-align:right;max-width:45%}
.wl-note{margin-top:.6rem;border-left:3px solid rgb(var(--accent)/.5);background:rgb(var(--accent)/.06);border-radius:.5rem;padding:.5rem .75rem;font-size:.95rem}
.wl-opts{display:grid;gap:.6rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr))}
.wl-opts .btn{min-height:3.25rem;font-size:1rem;white-space:normal}
.wl-wrong{border-color:#B3261E;color:#B3261E}
.wl-step{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;padding:.4rem .35rem}
.wl-step+.wl-step{border-top:1px solid #E4DCCF}
.wl-stepname{flex:none;min-width:5.75rem;font-size:.75rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:rgb(var(--accent))}
.wl-start{border:1px dashed rgb(var(--accent)/.55);border-radius:.6rem;padding:.3rem .75rem;font-size:1.15rem;font-weight:700}
.hs-step{font-size:.7rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:rgb(var(--accent));margin-left:.35rem}
.hs-stage{position:relative;border-radius:1rem;overflow:hidden;border:1px solid #E4DCCF;background:#fff;line-height:0}
.hs-stage img{width:100%;height:auto;display:block}
.hs-dot{position:absolute;width:2.25rem;height:2.25rem;margin:-1.125rem 0 0 -1.125rem;padding:0;border:0;border-radius:999px;background:rgb(255 255 255/.6);cursor:pointer;display:grid;place-items:center;transition:transform .15s,background .15s}
.hs-dot::after{content:"";width:.7rem;height:.7rem;border-radius:999px;background:#D7372C;box-shadow:0 0 0 2px #fff}
.hs-dot:hover{transform:scale(1.15)}
.hs-on{background:rgb(var(--accent)/.4)}.hs-on::after{background:rgb(var(--accent))}
.hs-good{background:rgb(27 117 80/.4)}.hs-good::after{background:#1B7550}
.hs-bad{background:rgb(179 38 30/.5);animation:hs-shake .3s}
@keyframes hs-shake{25%{transform:translateX(-5px)}75%{transform:translateX(5px)}}
.hs-dot.hs-box{min-width:2.25rem;min-height:2.25rem;margin:0;transform:translate(-50%,-50%);border-radius:.75rem;background:transparent;border:3px solid transparent;transition:border-color .15s,background .15s}
.hs-dot.hs-box::after{display:none}
.hs-dot.hs-box:hover{transform:translate(-50%,-50%);border-color:rgb(255 255 255/.8)}
.hs-dot.hs-box.hs-on{border-color:rgb(var(--accent));background:rgb(var(--accent)/.18)}
.hs-dot.hs-box.hs-good{border-color:#1B7550;background:rgb(27 117 80/.25)}
.hs-dot.hs-box.hs-bad{border-color:#B3261E;background:rgb(179 38 30/.25);animation:hs-shake-box .3s}
@keyframes hs-shake-box{25%{transform:translate(calc(-50% - 5px),-50%)}75%{transform:translate(calc(-50% + 5px),-50%)}}
.hs-word{text-transform:uppercase;letter-spacing:.03em;color:rgb(var(--accent))}
.hs-gap{display:inline-block;min-width:5.5em;margin:0 .15em;border-bottom:3px solid rgb(var(--accent));text-align:center;font-weight:700;text-transform:uppercase;letter-spacing:.03em;color:rgb(var(--accent))}
.hs-gap:empty::before{content:"\\00a0"}
.hs-thumbs{display:flex;gap:.5rem;overflow-x:auto;padding-bottom:.25rem}
.hs-thumb{flex:none;width:5.5rem;padding:0;border:2px solid #E4DCCF;border-radius:.6rem;overflow:hidden;background:#fff;line-height:0;cursor:pointer}
.hs-thumb img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}
.hs-thumb-on{border-color:rgb(var(--accent))}
@media (max-width:480px){.hs-dot{width:1.75rem;height:1.75rem;margin:-.875rem 0 0 -.875rem}.wl-en{max-width:40%}}
@media (prefers-reduced-motion:reduce){.hs-bad{animation:none}.hs-dot,.wl-row{transition:none}}
</style>
"""


# ------------------------------------------------------------------ grammar notes and the tense timeline
def inline(s):
    """The light markup of the lesson files -> HTML: **the form to notice**, *italic*, `code`, line breaks."""
    s = e(str(s), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r'<b class="font-bold text-accent">\1</b>', s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    s = re.sub(r"`(.+?)`", r'<code class="rounded bg-accent/10 px-1 font-bold">\1</code>', s)
    return s.replace("\n", "<br>")


EDGES = ["border-l-amber-400", "border-l-sky-400", "border-l-rose-400", "border-l-emerald-400", "border-l-violet-400"]


def grammar_block(b, lang, edge=""):
    out = f'<div class="rounded-2xl border border-line bg-card p-5{" border-l-4 " + edge if edge else ""}">'
    if b.get("label") or b.get("title"):
        out += '<div class="flex flex-wrap items-center gap-2">'
        if b.get("label"):
            out += f'<span class="chip chip-accent">{inline(b["label"])}</span>'
        if b.get("title"):
            out += f'<h3 class="text-lg font-semibold leading-snug">{inline(b["title"])}</h3>'
        out += "</div>"
    if b.get("formula"):
        out += f'<p class="mt-3 rounded-xl bg-accent/5 px-4 py-3 text-lg font-bold leading-relaxed" lang="{lang}">{inline(b["formula"])}</p>'
    if b.get("text"):
        out += f'<p class="mt-3 text-lg">{inline(b["text"])}</p>'
    if b.get("points"):
        out += '<ul class="mt-3 list-disc space-y-1.5 pl-5">' + "".join(f"<li>{inline(x)}</li>" for x in b["points"]) + "</ul>"
    if b.get("examples"):
        out += '<ul class="mt-3 space-y-2.5">' + "".join(
            f'<li><p class="text-lg leading-snug" lang="{lang}">{inline(x["fr"])}</p>' + (f'<p class="text-muted">{inline(x["en"])}</p>' if x.get("en") else "") + "</li>"
            for x in b["examples"]) + "</ul>"
    if b.get("table"):
        cell = "border-b border-line py-2 pr-4 align-top"
        out += '<div class="mt-3 overflow-x-auto"><table class="w-full text-left">'
        if b["table"].get("head"):
            out += "<thead><tr>" + "".join(f'<th class="{cell} text-sm uppercase tracking-wide text-muted">{inline(h)}</th>' for h in b["table"]["head"]) + "</tr></thead>"
        out += "<tbody>" + "".join("<tr>" + "".join(f'<td class="{cell}{" font-bold" if k == 0 else ""}">{inline(c)}</td>' for k, c in enumerate(row)) + "</tr>" for row in b["table"]["rows"]) + "</tbody></table></div>"
    if b.get("note"):
        out += f'<p class="mt-3 rounded-r-xl border-l-4 border-accent/50 bg-accent/5 px-4 py-2 text-sm">{inline(b["note"])}</p>'
    return out + "</div>"


def grammar_shell(L, lang):
    """A grammar lesson: "sections", each a list of "blocks" (label, title, formula, text, points, examples, table, note)."""
    secs = L.get("sections", [])
    out = '<nav class="mt-6 flex flex-wrap gap-2" aria-label="On this page" data-nav>' + "".join(
        f'<a class="btn py-1.5 text-sm" href="#s{i}">{inline(s.get("title", ""))}</a>' for i, s in enumerate(secs, 1) if s.get("title")) + "</nav>"
    for i, s in enumerate(secs, 1):
        blocks = s.get("blocks", [])
        wide = len(blocks) > 1
        cards = "".join(grammar_block(b, lang, EDGES[k % len(EDGES)] if i == 1 else "") for k, b in enumerate(blocks))
        out += f'<section id="s{i}" class="mt-10 scroll-mt-28"><h2 class="text-2xl font-semibold">{inline(s.get("title", ""))}</h2><div class="mt-4 grid gap-4{" lg:grid-cols-2" if wide else ""}">{cards}</div></section>'
    return out


TIMELINE = """<section x-data="timeline" class="mt-6" @keydown.left.window="$event.target.tagName !== 'INPUT' && go(-1)" @keydown.right.window="$event.target.tagName !== 'INPUT' && go(1)">
<div class="rounded-2xl border border-line bg-card p-4 sm:p-6">
<div class="flex flex-wrap items-center gap-2">
<span class="text-sm font-bold uppercase tracking-wide text-muted">Verb</span>
<template x-for="v in verbs" :key="v"><button class="btn py-1.5" :class="verb === v && 'btn-on'" @click="verb = v" lang="__LANG__" x-text="v"></button></template>
</div>

<div class="relative mt-4 h-72 select-none">
<span class="absolute left-0 top-0 text-xs font-bold uppercase tracking-widest text-muted">&larr; past</span>
<span class="absolute right-0 top-0 text-xs font-bold uppercase tracking-widest text-muted">future &rarr;</span>
<div class="absolute top-1/2 border-t-2 border-dashed border-muted/60" style="left:5%;width:15%"></div>
<div class="absolute top-1/2 -mt-px h-0.5 bg-ink" style="left:20%;right:4%"></div>
<div class="absolute w-0.5 bg-ink/70" style="left:55%;top:calc(50% - 12px);height:24px"></div>
<template x-for="t in tenses.filter((t) => t.stem)" :key="'s' + t.key"><div class="absolute border-l-2 border-dashed border-muted/60" :style="stem(t)"></div></template>
<template x-for="t in tenses.filter((t) => t.span)" :key="'b' + t.key"><button class="absolute h-2 rounded-full transition-colors" :class="cur.key === t.key ? 'bg-accent' : 'bg-accent/25 hover:bg-accent/50'" :style="span(t)" @click="pick(t.key)" :aria-label="t.name" tabindex="-1"></button></template>
<template x-for="(t, k) in tenses" :key="t.key"><button class="absolute z-10 grid h-9 w-9 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full" :style="pos(t)" @click="i = k" :aria-label="t.name" :aria-current="k === i">
<span class="block h-4 w-4 rounded-full border-2 border-accent transition-transform" :class="[t.mood ? 'bg-card' : 'bg-accent', k === i && 'scale-125']"></span></button></template>
<template x-for="(t, k) in tenses" :key="'l' + t.key"><button class="absolute hidden -translate-x-1/2 whitespace-nowrap rounded-lg px-1.5 text-sm font-bold transition-colors sm:block lg:text-base" :class="k === i ? 'text-accent' : 'text-muted hover:text-ink'" :style="label(t)" @click="i = k" lang="__LANG__" x-text="t.name" tabindex="-1"></button></template>
<div class="pointer-events-none absolute h-11 w-11 -translate-x-1/2 -translate-y-1/2 rounded-full border-4 border-accent bg-accent/15 transition-all duration-500 ease-out" :style="pos(cur)"></div>
</div>

<input type="range" class="seek w-full" min="0" :max="tenses.length - 1" step="1" x-model.number="i" aria-label="Move along the timeline" :aria-valuetext="cur.name">
<div class="flex items-center gap-2">
<button class="btn px-3 py-1.5" @click="go(-1)" :disabled="i === 0" :class="i === 0 && 'opacity-40'" aria-label="Previous tense">&larr;</button>
<p class="flex-1 text-center text-sm text-muted">Drag the slider, tap a point, or use the arrow keys.</p>
<button class="btn px-3 py-1.5" @click="go(1)" :disabled="i === tenses.length - 1" :class="i === tenses.length - 1 && 'opacity-40'" aria-label="Next tense">&rarr;</button>
</div>
</div>

<div class="mt-5 rounded-2xl border border-line bg-card p-5 sm:p-6" aria-live="polite">
<div class="flex flex-wrap items-center gap-x-3 gap-y-2">
<h2 class="text-3xl font-semibold text-accent" lang="__LANG__" x-text="cur.name"></h2>
<span class="chip" x-text="cur.en"></span>
<span class="chip chip-accent" x-show="cur.mood" x-cloak>a mood, not a moment</span>
</div>
<p class="mt-1 text-muted" x-text="cur.hint"></p>
<p class="mt-5 font-display text-4xl font-semibold tracking-tight sm:text-5xl" lang="__LANG__" x-text="form"></p>
<p class="mt-1 text-lg text-muted" x-text="gloss"></p>
<div class="mt-6 grid gap-6 md:grid-cols-2">
<div>
<h3 class="text-sm font-bold uppercase tracking-wide text-muted">When to use it</h3>
<p class="mt-1 text-lg" x-text="cur.use"></p>
<h3 class="mt-4 text-sm font-bold uppercase tracking-wide text-muted">How it is built</h3>
<p class="mt-1 rounded-xl bg-accent/5 px-4 py-3 font-bold" x-html="fmt(cur.structure)"></p>
</div>
<div>
<h3 class="text-sm font-bold uppercase tracking-wide text-muted">Examples</h3>
<ul class="mt-1 space-y-2.5"><template x-for="(x, k) in cur.examples" :key="cur.key + k"><li><p class="text-lg leading-snug" lang="__LANG__" x-html="fmt(x.fr)"></p><p class="text-muted" x-text="x.en"></p></li></template></ul>
</div>
</div>
<a x-show="cur.lesson" class="btn btn-primary mt-6" :href="cur.lesson + '.html'" data-nav><span>Open the lesson:&nbsp;</span><span lang="__LANG__" x-text="cur.name"></span><span>&nbsp;&rarr;</span></a>
</div>
<img x-show="picture" x-cloak :src="picture" :alt="pictureAlt" class="mt-8 w-full rounded-2xl border border-line bg-card">
</section>"""

# A family tree seen by whoever is "moi": tap a person to see what they are for moi, tap again to become them.
# The slider names the family a ring at a time ("stages"); Quiz asks for a relative and you tap the person.
FAMILY = """<section x-data="family" class="mt-6">
<div class="rounded-2xl border border-line bg-card p-4 sm:p-6">
<div class="flex flex-wrap items-center gap-2">
<p class="text-lg"><span class="text-muted">&laquo;&nbsp;Moi&nbsp;&raquo;&nbsp;:</span> <b x-text="meP.name"></b></p>
<button class="btn py-1.5" x-show="!quiz && me !== start" x-cloak @click="become(start)">&larr; <span x-text="startName"></span></button>
<span class="ml-auto"></span>
<button class="btn py-1.5" x-show="!quiz" :class="hide && 'btn-on'" @click="hide = !hide" x-text="hide ? 'Show the words' : 'Hide the words'"></button>
<button class="btn py-1.5" :class="quiz && 'btn-on'" @click="quiz ? stopQuiz() : startQuiz()" x-text="quiz ? 'Back to the tree' : 'Quiz'"></button>
</div>

<input type="range" class="seek mt-4 w-full" min="1" :max="stages.length" step="1" x-model.number="stage" aria-label="How much of the family to name" :aria-valuetext="cur.en">
<div class="flex items-center gap-2">
<button class="btn px-3 py-1.5" @click="stage--" :disabled="stage === 1" :class="stage === 1 && 'opacity-40'" aria-label="Less of the family">&larr;</button>
<p class="flex-1 text-center"><b lang="__LANG__" x-text="cur.fr"></b><br><span class="text-sm text-muted" x-text="stage + ' / ' + stages.length + ' · ' + cur.en"></span></p>
<button class="btn px-3 py-1.5" @click="stage++" :disabled="stage === stages.length" :class="stage === stages.length && 'opacity-40'" aria-label="More of the family">&rarr;</button>
</div>

<div x-show="quiz" x-cloak class="ft-ask mt-4">
<div x-show="q" class="flex flex-wrap items-center gap-3">
<p class="text-xl"><span class="text-muted">__UI_FIND__</span> <b lang="__LANG__" x-text="q && q.text"></b></p>
<span class="ml-auto text-sm font-bold text-muted" x-text="asked + ' / ' + total"></span>
</div>
<div x-show="!q" x-cloak class="flex flex-wrap items-center gap-3">
<p class="text-xl font-semibold" x-text="'__UI_BRAVO__ ' + first + ' / ' + total + ' __UI_FIRST__'"></p>
<span class="ml-auto"></span>
<button class="btn btn-primary" @click="startQuiz()">Again</button><button class="btn" @click="stopQuiz()">Back to the tree</button>
</div>
<p x-show="last" x-cloak class="mt-2 text-sm text-muted"><span class="font-bold text-good">&#10003;</span> <b x-text="last && last.name"></b> <span lang="__LANG__" x-text="last && '= ' + last.text"></span> <span x-text="last && '(' + last.en + ')'"></span></p>
</div>

<div class="ft-scroll mt-4" x-ref="scroll"><div class="ft-stage" :style="'height:' + height + 'px'">
<template x-for="(l, k) in lines" :key="k"><div class="ft-line" :style="l"></div></template>
<template x-for="p in people" :key="p.id"><button class="ft-card" :class="cardClass(p)" :style="pos(p)" @click="tap(p)" :aria-current="p.id === me">
<span class="ft-name" x-text="p.name"></span><span class="ft-word" lang="__LANG__" x-text="word(p)"></span>
</button></template>
</div></div>
<div class="mt-2 flex flex-wrap items-center gap-2"><span class="ft-key ft-km">masculin&nbsp;: mon</span><span class="ft-key ft-kf">f&eacute;minin&nbsp;: ma</span>
<span class="text-sm text-muted" x-show="!quiz">Tap a person to see the word. Tap again to become that person.</span></div>
</div>

<div x-show="!quiz" class="mt-5 rounded-2xl border border-line bg-card p-5 sm:p-6" style="min-height:11rem" aria-live="polite">
<template x-if="!info"><p class="text-muted">Tap someone in the tree: you will see who that person is for <b x-text="meP.name"></b>, and who <b x-text="meP.name"></b> is for them.</p></template>
<template x-if="info && info.t"><div>
<div class="flex flex-wrap items-center gap-x-3 gap-y-2">
<button class="play small" x-show="info.t.audio" @click="hear(info.t)" aria-label="Hear the word">__PLAY__</button>
<h2 class="text-3xl font-semibold" :class="'ft-t' + info.p.g" lang="__LANG__" x-text="info.mine"></h2>
<span class="chip" x-text="info.p.g === 'f' ? 'féminin' : 'masculin'"></span>
<span class="text-muted" x-text="info.t.ipa"></span>
<span class="ml-auto text-xl text-muted" x-text="info.en"></span>
</div>
<p class="mt-4 text-lg leading-snug" lang="__LANG__" x-text="info.fr1"></p><p class="text-muted" x-text="info.en1"></p>
<p class="mt-3 text-lg leading-snug" lang="__LANG__" x-text="info.fr2"></p><p class="text-muted" x-text="info.en2"></p>
</div></template>
<template x-if="info && !info.t"><div>
<h2 class="text-xl font-semibold" x-text="info.p.name"></h2>
<p class="mt-1 text-muted">French has no single word for what <b x-text="info.p.name"></b> is for <b x-text="meP.name"></b>. People say it in full, one link at a time.</p>
</div></template>
<template x-if="info"><button class="btn btn-primary mt-6" @click="become(info.p.id)"><span lang="__LANG__" x-text="'Je suis ' + info.p.name"></span><span>&nbsp;&rarr;</span></button></template>
</div>
</section>"""

# Its own few styles (kept here so the compiled site.css does not have to be rebuilt). Blue = a masculine word, pink = a feminine one.
FAMILY_CSS = """<style>
.ft-scroll{overflow-x:auto;padding:.5rem 0}
.ft-stage{position:relative;min-width:42rem}
.ft-line{position:absolute;background:#CFC5B4;border-radius:2px}
.ft-card{position:absolute;z-index:1;width:14%;height:88px;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.2rem;padding:.3rem .2rem;border:2px solid #E4DCCF;border-radius:1rem;background:#fff;text-align:center;line-height:1.15;cursor:pointer;transition:border-color .15s,background .2s,box-shadow .15s,color .2s}
.ft-card:hover{border-color:rgb(var(--accent))}
.ft-name{font-weight:700;font-size:1.05rem}
.ft-word{font-size:.82rem;font-weight:700}
.ft-word:empty{display:none}
.ft-m{border-color:#BAE6FD;background:#F0F9FF}.ft-m .ft-word,.ft-tm{color:#0369A1}
.ft-f{border-color:#FBCFE8;background:#FDF2F8}.ft-f .ft-word,.ft-tf{color:#BE185D}
.ft-dim{color:#5B6475;background:#FAF7F2;border-style:dashed}
.ft-me,.ft-me:hover{background:rgb(var(--accent));border-color:rgb(var(--accent));color:#fff;box-shadow:0 4px 14px rgb(var(--accent)/.35)}
.ft-sel{border-color:rgb(var(--accent));box-shadow:0 0 0 4px rgb(var(--accent)/.25)}
.ft-good{border-color:#1B7550;box-shadow:0 0 0 4px rgb(27 117 80/.2)}
.ft-bad{border-color:#B3261E;animation:ft-shake .3s}
@keyframes ft-shake{25%{transform:translateX(calc(-50% - 5px))}75%{transform:translateX(calc(-50% + 5px))}}
.ft-key{font-size:.72rem;font-weight:700;line-height:1.6;border-radius:999px;padding:0 .55rem;border:1px solid}
.ft-km{color:#0369A1;border-color:#BAE6FD;background:#F0F9FF}.ft-kf{color:#BE185D;border-color:#FBCFE8;background:#FDF2F8}
.ft-ask{border:1px solid #E4DCCF;background:#FAF7F2;border-radius:1rem;padding:1rem;min-height:4.75rem}
@media (prefers-reduced-motion:reduce){.ft-bad{animation:none}.ft-card{transition:none}}
</style>
"""


def crumbs(L, r):
    c = C["courses"][L["course"]]
    return (f'<nav class="flex flex-wrap items-center gap-1.5 text-sm text-muted" aria-label="Breadcrumb" data-nav>'
            f'<a class="hover:text-accent" href="{r}{L["course"]}/index.html">{e(c["name"])}</a><span>/</span>'
            f'<a class="hover:text-accent" href="{r}{L["course"]}/{L["strand"]}/index.html">{e(C["strands"][L["strand"]][0])}</a></nav>')


def data_script(L, r):
    keep = {k: v for k, v in L.items() if k not in ("file", "legacy", "url", "id", "categories", "quiz", "quizTags", "_supp", "_rel", "_langs")}
    return f'<script>window.ROOT={js(r)};window.MEDIA_BASE={js(C["media_base"])};window.LESSON={js(keep)};</script>'


def related_label(x):
    """Vocabulary: Au marché. What a link to a related lesson says when there is no room for a tile."""
    return f'{C["strands"][x["strand"]][0]}: {x.get("title", x["slug"])}'


def drive_download(link):
    """The address that downloads a file kept on Google Drive straight to the device, without showing Drive.
    `link` is the file's share link (https://drive.google.com/file/d/<id>/view?usp=sharing), or just its id.
    Any other address is used as it is. The file must be shared with "Anyone with the link"."""
    link = (link or "").strip()
    if not link:
        return ""
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^#]*&)?id=)([-\w]{20,})", link) or re.fullmatch(r"([-\w]{20,})", link)
    return f"https://drive.google.com/uc?export=download&id={m.group(1)}" if m else link


def cards_url(L, lang):
    """Where an expression page's copy in explanation language `lang` lives: eng/expressions/es/illnesses.html."""
    return lib.lang_url(L, lang)


def cards_link(X, lang):
    """A neighbouring lesson as the page in explanation language `lang` links to it: its own page in that language
    when it has one, else its page."""
    return cards_url(X, lang) if lang and lang in lib.explain_langs(X)[1:] else X["url"]


def cards_page(L, prev, nxt, off_href, off_size, related, pages, lang=None):
    """An expression page (type "cards"). `pages`: { explanation language: page } for a lesson with several
    explanation languages ({} for one); `lang`: the language of this copy (None: the lesson's own page, whose
    language the visitor's last choice may change). Each copy opens in its language (PAGE_LANG), has its own title and
    description in it, and all the copies name one another for search engines (hreflang) and for visitors (the
    "Explanations in" links). Online, the language menu goes to the copy of the language chosen (LANG_PAGES); in the
    offline copy, which has one page, it redraws the cards."""
    rel = pages[lang] if lang else L["url"]
    r = up(rel)
    course = C["courses"][L["course"]]
    langs = lib.explain_langs(L)
    tr = (L.get("tr") or {}).get(lang) or {} if lang else {}
    title, sub = L.get("title", L["slug"]), L.get("subtitle", "")
    if tr.get("title"):   # the lesson's name in this copy's language: under the title on an English page (whose title is
        if course["lang"] == "en":   # the English being taught), as the title on the others (whose subtitle is the
            sub = tr["title"]        # language being taught)
        else:
            title = tr["title"]
    elif lang == "en" and course["lang"] == "en":   # English explanations of English: the title says it, no Burmese line
        sub = ""
    sub_line = (f'<p class="mb-4 text-2xl" style="color:var(--cyan);opacity:.85;font-family:\'Playfair Display\',\'Noto Sans Myanmar\',serif">'
                f'{e(sub)}</p>') if sub else ""
    aud = L.get("aud_dir") or ""
    aud = aud if aud.startswith("http") else C["media_base"] + aud
    n = sum(len(c["cards"]) for c in L["categories"])
    strand = C["strands"][L["strand"]][0]
    link = 'style="color:rgba(255,255,255,.7)" class="hover:underline"'
    mono = "font-family:'Space Mono',monospace"
    goes = ""   # the lessons this page is paired with ("related")
    if related:
        goes = (f'<p class="mt-8 text-xs uppercase tracking-widest" style="color:rgba(255,255,255,.4);{mono}">Goes with</p>'
                f'<p class="mt-3 flex flex-wrap justify-center gap-6 text-xs uppercase tracking-widest" style="{mono}" data-nav>'
                + "".join(f'<a {link} href="{r}{x["url"]}">{e(related_label(x))}</a>' for x in related) + "</p>")
    names = ""   # the page in each explanation language, as plain links that search engines follow too
    if pages:
        here = 'aria-current="page" style="color:white"'
        names = (f'<p class="mt-6 flex flex-wrap justify-center gap-x-5 gap-y-2 text-xs uppercase tracking-widest" style="{mono}" data-nav>'
                 f'<span style="color:rgba(255,255,255,.4)">Explanations in</span>'
                 + "".join(f'<a {here if pages[k] == rel else link} href="{r}{pages[k]}" hreflang="{k}">{e(LANG_NAMES.get(k, k))}</a>' for k in langs)
                 + "</p>")
    prev_url, next_url = (cards_link(prev, lang) if prev else ""), (cards_link(nxt, lang) if nxt else "")
    body = f'''{CARDS_BLOBS}
<div class="relative z-10 flex flex-wrap items-center gap-2 px-6 pt-5 text-xs uppercase tracking-widest" style="font-family:'Space Mono',monospace;color:rgba(255,255,255,.4)" data-nav>
<a {link} href="{r}index.html">{e(C["site_name"])}</a><span>/</span>
<a {link} href="{r}{L["course"]}/index.html">{e(course["name"])}</a><span>/</span>
<a {link} href="{r}{L["course"]}/{L["strand"]}/index.html">{e(strand)}</a>
</div>
<div class="relative z-10 w-full px-6 py-12">
<div class="mb-14 text-center">
<div class="mb-3 flex items-center justify-center gap-4"><span class="badge">{e(strand.upper())}</span><span class="badge">{lv(L.get("level")).upper()}</span></div>
<h1 class="header-glow mb-2 text-5xl font-bold tracking-tight sm:text-7xl" style="font-family:'Playfair Display','Noto Sans Myanmar',serif;font-style:italic;color:white;letter-spacing:-.02em">{e(title)}</h1>
{sub_line}
<div class="header-line mx-auto w-64"></div>
<p class="mt-4 text-sm uppercase tracking-widest" style="color:rgba(255,255,255,.4);font-family:'Roboto',sans-serif">Expression Flashcards</p>
<div id="explain" class="mt-6"></div>
</div>
<div id="cards"></div>
<div class="mt-14 text-center"><div class="header-line mx-auto mb-5 w-48"></div>
<p class="text-xs uppercase tracking-widest" style="color:rgba(255,255,255,.25);font-family:'Space Mono',monospace"><span id="count">{n}</span> expressions &middot; {e(L.get("title", L["slug"]))}</p>
<p class="mt-6 flex flex-wrap justify-center gap-6 text-xs uppercase tracking-widest" style="font-family:'Space Mono',monospace" data-nav>
{f'<a {link} href="{r}{prev_url}">&larr; {e(prev.get("title", ""))}</a>' if prev else ""}
{f'<a {link} href="{r}{next_url}">{e(nxt.get("title", ""))} &rarr;</a>' if nxt else ""}
{f'<a {link} data-offline-copy href="{e(off_href)}" rel="noopener">&darr; Download for offline use{off_size}</a>' if off_href else ""}</p>{names}{goes}
</div></div>'''
    data = f'const AUD_DIR={js(aud)};const AUD_EXT={js(L.get("aud_ext", "mp3?v=pending"))};const categories={js(L["categories"])};'
    if L.get("guide"):   # a collapsed note after the cards (expression-flash.js)
        data += f'const guide={js(L["guide"])};'
    if L.get("clip"):   # cards added mid-page later: each card's clip number, in reading order (lib.card_clips)
        data += f'const CLIPS={js(lib.card_clips(L))};'
    if langs:   # the explanation languages a visitor can choose (expression-flash.js)
        data += f'const langs={js(langs)};const COURSE={js(L["course"])};const LANG_PAGES={js({k: r + pages[k] for k in langs})};'
        if lang:
            data += f'const PAGE_LANG={js(lang)};'
    if L.get("quiz"):
        data += f'const quiz={js(L["quiz"])};'
        if not langs and L["course"] != "eng":   # cards in French (or another course's language), explained in English (expression-quiz.js)
            data += f'const CARD_LANG={js(C["courses"][L["course"]]["name"])};'
    if L.get("quizTags"):
        data += f'const quizTags={js(L["quizTags"])};'
    tail = f'<script>{data}</script>\n<script src="{r}assets/js/expression-flash.js"></script>\n'
    if L.get("quiz"):
        tail += f'<script src="{r}assets/js/expression-quiz.js"></script>\n'
    tail += f'<script src="{r}assets/js/site.js"></script>\n<script src="{r}assets/js/alpine.min.js"></script>'
    head = f'<link rel="stylesheet" href="{r}assets/css/cards.css">\n<link rel="stylesheet" href="{r}assets/css/expression-quiz.css">\n'
    if pages and lib.address(rel):   # each copy names all of them, itself included; x-default: the lesson's own page
        head += "".join(f'<link rel="alternate" hreflang="{k}" href="{e(lib.address(pages[k]))}">\n' for k in langs)
        head += f'<link rel="alternate" hreflang="x-default" href="{e(lib.address(L["url"]))}">\n'
    return frame(rel, lib.cards_title(L, lang), body, L["course"], tail, cls="bg-grid relative min-h-screen", head=head,
                 desc=lib.cards_brief(L, lang), image=lib.lesson_picture(L), kind="article")


LANG_NAMES = lib.LANG_NAMES   # each explanation language in its own words


def lesson_page(L, prev, nxt, has_offline, parent=None, supplements=()):
    rel, r = L["url"], up(L["url"])
    related = L.get("_rel", ())   # the lessons this one names in "related", and the ones that name it
    course = C["courses"][L["course"]]
    title = L.get("title", L["slug"])
    seo = {"desc": lib.lesson_brief(L, parent), "image": lib.lesson_picture(L), "kind": "article"}   # for search engines and link previews
    pager = '<div class="mt-12 flex flex-wrap items-center gap-3" data-nav>'
    pager += f'<a class="btn" href="{r}{prev["url"]}">&larr; {e(prev.get("title", ""))}</a>' if prev else ""
    pager += f'<a class="btn ml-auto" href="{r}{nxt["url"]}">{e(nxt.get("title", ""))} &rarr;</a>' if nxt else ""
    pager += "</div>"
    # The page's own offline copy, one click to download it:
    #   a course with "offline_give" in site.json: 3_offline.bat uploads its copies to the audio storage and lists them in
    #   assets/data/offline.json; every listed lesson gets the button. The storage sends the file as a download.
    #   any lesson with "offline_file": a copy kept on Google Drive (see drive_download).
    # The other courses' copies are handed out on Google Drive (the course's "offline_url").
    off, off_href, off_size = "", "", ""
    if L["id"] in OFFLINE:
        got = OFFLINE[L["id"]]
        off_href = f'{C["media_base"]}offline/{L["course"]}/{urllib.parse.quote(L["strand"] + "__" + L["slug"])}.html?v={got["v"]}'
        off_size = f' ({got["bytes"] / 1048576:.1f} MB)'
    elif drive_download(L.get("offline_file")):
        off_href = drive_download(L["offline_file"])
    if off_href:   # data-offline-copy: tools/offline.py takes the button out of the copy itself
        off = f'<a class="btn" data-offline-copy href="{e(off_href)}" rel="noopener">&darr; Download for offline use{off_size}</a>'

    if L.get("type") == "cards":   # the expression-page design, kept as it was; one page per explanation language
        langs = lib.explain_langs(L)
        pages = {k: L["url"] if i == 0 else cards_url(L, k) for i, k in enumerate(langs)}
        for k in langs[1:]:
            write(pages[k], cards_page(L, prev, nxt, off_href, off_size, related, pages, k))
        return cards_page(L, prev, nxt, off_href, off_size, related, pages)

    if L.get("type") == "reader":   # one screen: the picture stays put, the text scrolls beside or under it
        end = f'''<div class="flex flex-wrap items-center gap-3" x-data="progress('{L["id"]}')" data-nav>
<button class="btn" :class="on && 'btn-on'" @click="toggle()" x-text="on ? '\\u2713 Done' : 'Mark as done'"></button>{off}
{"".join(f'<a class="btn" href="{r}{x["url"]}">{e(x.get("label", "Practice"))}</a>' for x in supplements)}{"".join(f'<a class="btn" href="{r}{x["url"]}">{e(related_label(x))}</a>' for x in related)}
{f'<a class="btn" href="{r}{nxt["url"]}">Next: {e(nxt.get("title", ""))} &rarr;</a>' if nxt else ""}</div>'''   # a reader has no room for the Supplemental section: its practice pages are buttons at the end
        if L.get("questions"):
            end = QUIZ.replace("mt-12 ", "") + end
        body = (READER.replace("__END__", end).replace("__PLAY__", ICON_PLAY).replace("__IMG__", ICON_IMG).replace("__TITLE__", e(title))
                .replace("__LEVEL__", lv(L.get("level"))).replace("__BACK__", f'{r}{L["course"]}/{L["strand"]}/index.html'))
        tail = f'{data_script(L, r)}\n<script src="{r}assets/js/site.js"></script>\n<script defer src="{r}assets/js/alpine.min.js"></script>'
        return frame(rel, lib.lesson_title(L, parent), body, L["course"], tail, cls="site flex h-dvh flex-col overflow-hidden", foot=False, **seo)

    shell = {"dialogue": LINES, "shadow": SHADOW_LADDER if L.get("ladder") else SHADOW, "practice": PRACTICE, "text": TEXT.replace("__ALT__", e(L.get("img_alt", "Picture goes here")))}.get(L.get("type"))
    shell = {"words": WORDS, "hotspots": HOTSPOTS, "timeline": TIMELINE, "family": FAMILY}.get(L.get("type"), shell)
    if L.get("type") == "grammar":
        shell = grammar_shell(L, course["lang"])
    if L.get("fold") and L.get("type") == "dialogue" and any(s.get("title") for s in L.get("sections", ())):
        for plain, folded in FOLD:
            assert plain in shell, "FOLD no longer matches LINES"
            shell = shell.replace(plain, folded)
    if shell is None:
        shell = soon("This lesson is being written.")
    for key, word in UI.get(course["lang"], UI["en"]).items():
        shell = shell.replace("__UI_" + key + "__", word)
    roman, native, slang = SCRIPT.get(course["lang"], SCRIPT["ja"])
    shell = shell.replace("__ROMAN__", roman).replace("__NATIVE__", native).replace("__SLANG__", slang)
    if L.get("type") == "words":   # Learn: a word list with a picture page says so beside "Tap a word to hear it"
        pics = next((x for x in supplements if x.get("type") == "hotspots"), None)
        shell = shell.replace("__PICTURES__", f'<a class="btn py-1.5" data-nav href="{r}{pics["url"]}">Explore the pictures &rarr;</a>' if pics else "")
    if L.get("type") == "words" and lib.pending(L):   # no clips yet: do not promise sound
        shell = shell.replace("Tap a word to hear it.", "The audio for this lesson is not recorded yet.")
    shell = shell.replace("__PLAY__", ICON_PLAY).replace("__LOOP__", ICON_LOOP).replace("__IMG__", ICON_IMG).replace("__LANG__", course["lang"]).replace("__TR__", ICON_TR).replace("__MORE__", ICON_MORE)
    chips = f'<span class="chip chip-accent">{lv(L.get("level") or (parent or {}).get("level"))}</span>'
    if code_of(L):
        chips = f'<span class="chip">{e(str(L["code"]).strip().upper())}</span>' + chips
    for k in ("topic", "register"):
        if L.get(k):
            chips += f'<span class="chip">{e(L[k])}</span>'
    extra, steps = "", ""
    if L.get("steps"):
        steps = '<section class="mt-6 rounded-2xl border border-line bg-card p-5"><h2 class="text-xl font-semibold">How to use this lesson</h2><ol class="mt-2 list-decimal space-y-1 pl-5 text-muted">' + "".join(f"<li>{e(x)}</li>" for x in L["steps"]) + "</ol></section>"
    if L.get("focus"):
        extra += '<section class="mt-8 rounded-2xl border border-line bg-card p-5"><h2 class="text-xl font-semibold">Listen for</h2><ul class="mt-2 list-disc space-y-1 pl-5 text-muted">' + "".join(f"<li>{e(x)}</li>" for x in L["focus"]) + "</ul></section>"
    if L.get("notes"):
        extra += '<section class="mt-8 rounded-2xl border border-line bg-card p-5"><h2 class="text-xl font-semibold">Notes</h2><ul class="mt-2 list-disc space-y-1 pl-5 text-muted">' + "".join(f"<li>{e(x)}</li>" for x in L["notes"]) + "</ul></section>"
    supp = ""
    if supplements:
        def supp_tile(x):
            return f'''<a class="tile" data-reveal {f'href="{e(x["href"])}" target="_blank" rel="noopener"' if x.get("type") == "link" else f'href="{r}{x["url"]}"'} data-lesson="{x["id"]}"><h3 class="text-lg font-semibold leading-snug">{e(x.get("title", x["slug"]))}</h3>
{f'<p class="mt-1 text-sm text-muted">{e(x["subtitle"])}</p>' if x.get("subtitle") else ""}
<div class="mt-3"><span class="chip">{e(x.get("label", "Practice"))}</span></div></a>'''
        # a supplement's "group" is a heading it is listed under ("Practise the lesson words"): the ones with none come first,
        # then each heading in the order the supplements name it
        heads = list(dict.fromkeys(x.get("group", "") for x in supplements))
        heads.sort(key=bool)
        what = "these words" if L.get("type") in ("words", "hotspots") else "this text"
        supp = f'<section class="mt-12" data-nav><h2 class="text-2xl font-semibold">Supplemental section</h2><p class="mt-1 text-muted">More practice with {what}.</p>' + "".join(
            (f'<h3 class="mt-8 text-xl font-semibold">{e(h)}</h3>' if h else "") + grid([supp_tile(x) for x in supplements if x.get("group", "") == h]) for h in heads) + "</section>"
    back = f'<a class="btn mt-4 py-1.5" data-nav href="{r}{parent["url"]}">&larr; {e(parent.get("title", ""))}</a>' if parent else ""
    goes = ""   # at the top, so that a visitor sent here by a video sees at once what else goes with the lesson
    videos = [v for v in ([L["video"]] if isinstance(L.get("video"), str) else list(L.get("video") or ())) if v]   # "video": the lesson's video on YouTube. A link, never the video itself. "" is a placeholder: no button
    rows = [("Goes with this lesson", "".join(f'<a class="btn py-1.5" href="{r}{x["url"]}">{e(related_label(x))}</a>' for x in related)),
            ("This lesson in other languages", "".join(f'<a class="btn py-1.5" href="{r}{x["url"]}">{e(C["courses"][x["course"]]["name"])}: {e(x.get("title", x["slug"]))}</a>' for x in L.get("_langs", ()))),
            ("The video of this lesson", "".join(f'<a class="btn py-1.5" href="{e(v)}" target="_blank" rel="noopener">&#9654; Watch on YouTube</a>' for v in videos))]
    rows = [(name, links) for name, links in rows if links]
    if rows:
        goes = '<section class="mt-5 rounded-2xl border border-line bg-card p-3" data-nav>' + "".join(
            f'<h2 class="{"mt-3 " if i else ""}text-sm font-bold text-muted">{name}</h2><div class="mt-2 flex flex-wrap gap-2">{links}</div>'
            for i, (name, links) in enumerate(rows)) + "</section>"
    pdf = ""   # the printable transcript, when tools/transcript.py has made one
    if os.path.exists(os.path.join(ROOT, L["course"], L["strand"], L["slug"] + ".pdf")):
        pdf = f'<p class="mt-4" data-nav><a class="btn py-1.5" href="{e(L["slug"])}.pdf" download>&darr; Transcript (PDF)</a></p>'
    body = f'''<main class="wrap py-6 sm:py-10">
{crumbs(L, r)}
{back}
<div class="mt-4 flex flex-wrap items-center gap-2" data-reveal>{chips}</div>
<h1 class="mt-3 text-4xl font-semibold tracking-tight sm:text-5xl" data-reveal>{e(title)}</h1>
{f'<p class="mt-2 text-xl text-muted" data-reveal>{e(L["subtitle"])}</p>' if L.get("subtitle") else ""}
{f'<p class="mt-3 max-w-2xl text-muted" data-reveal>{inline(L["intro"]) if L.get("type") in lib.SILENT else e(L["intro"])}</p>' if L.get("intro") else ""}
{goes}{pdf}
{steps}
{shell}
{(QUIZ if L.get("questions") else "") + extra if L.get("start_hidden") else extra + (QUIZ if L.get("questions") else "")}
{supp}
<div class="mt-10 flex flex-wrap items-center gap-3" x-data="progress('{L["id"]}')" data-nav>
<button class="btn" :class="on && 'btn-on'" @click="toggle()" x-text="on ? '\u2713 Done' : 'Mark as done'"></button>{off}</div>
{pager}
</main>'''
    tail = f'{data_script(L, r)}\n<script src="{r}assets/js/site.js"></script>\n<script defer src="{r}assets/js/alpine.min.js"></script>'
    return frame(rel, lib.lesson_title(L, parent), body, L["course"], tail, head=PICTURE_CSS if L.get("type") in ("words", "hotspots") else FAMILY_CSS if L.get("type") == "family" else "", **seo)


# ------------------------------------------------------------------ index pages
def strand_text(k, s):
    """The line under a strand's name: the course's own ("strand_text" in site.json) or the shared one."""
    return C["courses"][k].get("strand_text", {}).get(s, C["strands"][s][1])


def course_home(k, items):
    c, rel = C["courses"][k], f"{k}/index.html"
    levels = ""
    for code in c["levels"]:
        n = sum(1 for L in items if L.get("level") == code)
        levels += f'''<a class="tile" data-reveal href="level/{code}.html"><div class="flex items-baseline justify-between"><span class="font-display text-3xl font-semibold text-accent">{lv(code)}</span>
<span class="text-sm text-muted">{f"<span data-count={n}>{n}</span> lesson{'' if n == 1 else 's'}" if n else "soon"}</span></div>
<p class="mt-1 font-bold">{e(C["levels"][code])}</p><p class="mt-1 text-sm text-muted">{e(c["can"][code])}</p></a>'''
    strands = ""
    for s in c["strands"]:
        n = sum(1 for L in items if L["strand"] == s)
        strands += f'''<a class="tile" data-reveal href="{s}/index.html"><div class="flex items-baseline justify-between"><h3 class="text-xl font-semibold">{e(C["strands"][s][0])}</h3>
<span class="text-sm text-muted">{f'<span data-count="{n}">{n}</span>' if n else "soon"}</span></div><p class="mt-1 text-sm text-muted">{e(strand_text(k, s))}</p></a>'''
    body = f'''<main>
<section class="hero border-b border-line bg-accent/5">{hero_canvas(k)}<div class="wrap py-12 sm:py-16">
<p class="flex flex-wrap gap-2" data-reveal><span class="chip chip-accent">{e(c["for"])}</span><span class="chip">{e(c["range"])}</span></p>
<h1 class="mt-4 text-5xl font-semibold tracking-tight sm:text-6xl" data-split>{e(c["name"])} <span class="font-display italic text-accent" lang="{c.get("native_lang", c["lang"])}">{e(c["native"])}</span></h1>
<p class="mt-4 max-w-2xl text-xl text-muted" data-reveal>{e(c["tagline"])}</p>
<div class="mt-6 flex flex-wrap gap-3" data-reveal><a class="btn btn-primary" href="#levels">Start where you are</a><a class="btn" href="#skills">Pick a skill</a>{f'<a class="btn" href="{e(c["offline_url"])}" target="_blank" rel="noopener">Offline lessons</a>' if c.get("offline_url") else ""}</div>
{'<p class="mt-3 max-w-2xl text-sm text-muted">No internet? Every lesson is also one file you can download from Google Drive and open on a tablet or computer, with its pictures and sound inside.</p>' if c.get("offline_url") else '<p class="mt-3 max-w-2xl text-sm text-muted">No internet later? Every lesson has a &ldquo;Download for offline use&rdquo; button: one file, with its pictures and sound inside, that opens on a tablet or computer.</p>' if c.get("offline_give") else ""}
</div></section>
<section id="levels" class="wrap scroll-mt-28 py-12"><h2 class="text-3xl font-semibold" data-reveal>Start where you are</h2>
<p class="mt-1 text-muted" data-reveal>Not sure of your level? Pick the one whose lessons look just slightly too hard.</p>{grid([levels])}</section>
<section id="skills" class="wrap scroll-mt-28 pb-4"><h2 class="text-3xl font-semibold" data-reveal>Or pick a skill</h2>{grid([strands])}</section>
</main>'''
    write(rel, frame(rel, f"Learn {c['name']} Free: Lessons with Audio | {lib.brand()}", body, k, f'<script src="../assets/js/site.js"></script>',
                     desc=f"{c['tagline']} Free {c['name']} lessons with audio, {c['range']}: {', '.join(C['strands'][s][0].lower() for s in c['strands'])}. No account."))


def level_page(k, code, items):
    c, rel = C["courses"][k], f"{k}/level/{code}.html"
    body = f'''<main class="wrap py-8 sm:py-12">
<nav class="text-sm text-muted" data-nav><a class="hover:text-accent" href="../index.html">{e(c["name"])}</a> / Levels</nav>
<h1 class="mt-3 text-4xl font-semibold tracking-tight sm:text-5xl" data-split><span class="text-accent">{lv(code)}</span> &middot; {e(C["levels"][code])}</h1>
<p class="mt-2 max-w-2xl text-xl text-muted" data-reveal>{e(c["can"][code])}</p>
<div class="mt-4 flex flex-wrap gap-2">{"".join(f'<a class="btn py-1.5{" btn-on" if x == code else ""}" href="{x}.html">{lv(x)}</a>' for x in c["levels"])}</div>'''
    for s in c["strands"]:
        ls = [L for L in items if L["strand"] == s and L.get("level") == code]
        if not ls and code not in c.get("strand_levels", {}).get(s, c["levels"]):
            continue   # an empty category outside its levels ("strand_levels" in site.json): no heading, no reminder. One with a lesson always shows
        body += f'<section class="mt-10"><h2 class="text-2xl font-semibold" data-reveal>{e(C["strands"][s][0])}</h2>'
        body += grid([tile(L, rel, False) for L in ls]) if ls else soon(f"{C['strands'][s][0]} lessons for {lv(code)} are not written yet.")
        body += "</section>"
    write(rel, frame(rel, f"{c['name']} {lv(code)} ({C['levels'][code]}): Free Lessons | {lib.brand()}", body + "</main>", k, '<script src="../../assets/js/site.js"></script>',
                     desc=f"Free {c['name']} lessons at level {lv(code)} ({C['levels'][code].lower()}), with audio. {c['can'][code]}"))


# The search box of a strand page. It hides the tiles that do not match what is typed (every word must be found in the
# tile's data-find, see find_text()) or the level chosen; Enter opens the lesson when one is left; ?q=f13 fills the box.
FIND_JS = '''
<script>(function () {
  var box = document.querySelector("[data-find-box]");
  if (!box) return;
  var q = box.querySelector("[data-find-q]"), count = box.querySelector("[data-find-count]"), none = document.querySelector("[data-find-none]");
  var tiles = [].slice.call(document.querySelectorAll("a.tile[data-find]")), groups = [].slice.call(document.querySelectorAll("[data-find-group]"));
  var buttons = [].slice.call(box.querySelectorAll("[data-find-level]")), level = "", woke = false;
  function fold(s, drop) {
    s = s.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").normalize("NFC").toLowerCase().replace(/['\\u2019\\u02bc`]/g, drop ? "" : " ");
    return s.replace(/[^\\p{L}\\p{N}\\p{M}]+/gu, " ").trim();
  }
  function has(hay, words) { return words.every(function (w) { return hay.indexOf(" " + w) > -1; }); }   // the start of a word
  function run() {
    var a = fold(q.value, false), b = fold(q.value, true), wa = a.split(" ").filter(Boolean), wb = b.split(" ").filter(Boolean);
    function pick(test) {
      return tiles.filter(function (t) { return (!level || t.getAttribute("data-level") === level) && (!wa.length || test(" " + t.getAttribute("data-find"))); });
    }
    var shown = pick(function (hay) { return hay.indexOf(" " + a) > -1 || hay.indexOf(" " + b) > -1; });   // the words as typed, side by side
    if (!shown.length && wa.length > 1) shown = pick(function (hay) { return has(hay, wa) || has(hay, wb); });   // or else each word somewhere
    if (!woke && (wa.length || level)) {   // motion.js keeps what is further down the page hidden until it scrolls into view: show it all now
      woke = true;
      [].forEach.call(document.querySelectorAll("[data-find-group] [data-reveal]"), function (el) { el.style.opacity = el.style.visibility = el.style.transform = ""; });
    }
    tiles.forEach(function (t) { t.style.display = shown.indexOf(t) > -1 ? "" : "none"; });
    groups.forEach(function (g) { g.style.display = shown.some(function (t) { return g.contains(t); }) ? "" : "none"; });
    none.style.display = shown.length ? "none" : "";
    count.textContent = wa.length || level ? shown.length + " of " + tiles.length + " lessons" : "";
    return shown;
  }
  q.addEventListener("input", run);
  q.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { var s = run(); if (s.length === 1 && q.value.trim()) location.href = s[0].href; } });
  buttons.forEach(function (b) {
    b.addEventListener("click", function () {
      level = b.getAttribute("data-find-level");
      buttons.forEach(function (x) { x.classList.toggle("btn-on", x === b); });
      run();
    });
  });
  var first = new URLSearchParams(location.search).get("q");
  if (first) { q.value = first; run(); }
})();</script>'''


def strand_page(k, s, items):
    c, rel = C["courses"][k], f"{k}/{s}/index.html"
    ls = [L for L in items if L["strand"] == s]
    body = f'''<main class="wrap py-8 sm:py-12">
<nav class="text-sm text-muted" data-nav><a class="hover:text-accent" href="../index.html">{e(c["name"])}</a></nav>
<h1 class="mt-3 text-4xl font-semibold tracking-tight sm:text-5xl" data-split>{e(C["strands"][s][0])}</h1>
<p class="mt-2 text-xl text-muted" data-reveal>{e(strand_text(k, s))}</p>'''
    find = s in C.get("search", ["speaking"]) and len(ls) > 1   # "search" in site.json names the strands that get a search box
    if find:
        eg = next((str(L["code"]).strip().upper() for L in ls if code_of(L)), "")
        body += f'''<div class="mt-6" data-find-box data-nav>
<input type="search" data-find-q autocomplete="off" aria-label="Search these lessons" placeholder="Search{f", or type a lesson number: {e(eg)}" if eg else " these lessons"}" class="w-full rounded-xl border border-line bg-card p-3 text-lg" style="max-width:28rem">
<div class="mt-3 flex flex-wrap items-center gap-2"><button type="button" class="btn btn-on py-1.5" data-find-level="">All levels</button>{"".join(f'<button type="button" class="btn py-1.5" data-find-level="{x}">{lv(x)}</button>' for x in c["levels"] if any(L.get("level") == x for L in ls))}</div>
<p class="mt-3 text-sm text-muted" data-find-count aria-live="polite"></p></div>
<p class="mt-4 rounded-2xl border-2 border-dashed border-line p-5 text-sm text-muted" data-find-none style="display:none">No lesson matches. Try a shorter word{f", or a lesson number such as {e(eg)}" if eg else ""}.</p>'''
    topics = []
    for L in ls:
        t = L.get("topic") or "Lessons"
        if t not in topics:
            topics.append(t)
    for t in topics:
        group = sorted([L for L in ls if (L.get("topic") or "Lessons") == t],
                       key=lambda L: (lib.LEVEL_ORDER.index(L["level"]) if L.get("level") in lib.LEVEL_ORDER else 9, L.get("order", 500), lib.natural(L["slug"])))
        body += f'<section class="mt-10" data-find-group><h2 class="text-2xl font-semibold" data-reveal>{e(t)}</h2>{grid([tile(L, rel, find=find) for L in group])}</section>'
    if not ls:
        body += soon("These lessons are not written yet.")
    write(rel, frame(rel, f"{c['name']} {C['strands'][s][0]}: Free Lessons | {lib.brand()}", body + "</main>", k, '<script src="../../assets/js/site.js"></script>' + (FIND_JS if find else ""),
                     desc=f"{c['name']} {C['strands'][s][0].lower()}: {strand_text(k, s)} Free lessons with audio, {c['range']}."))


# Home page: words for the moving band under the hero, and the four steps of a lesson
GREETINGS = [("fr", "fr", "Bonjour"), ("eng", "en", "Hello"), ("jap", "ja", "こんにちは"), ("kor", "ko", "안녕하세요"), ("spa", "es", "Hola"), ("eng", "my", "မင်္ဂလာပါ"),
             ("fr", "fr", "Merci"), ("eng", "en", "Thank you"), ("jap", "ja", "ありがとう"), ("kor", "ko", "감사합니다"), ("spa", "es", "Gracias"), ("fr", "fr", "À bientôt")]
STEPS = [("Listen", "Hear it first. Read it after.", '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>'),
         ("Read", "Read it, and tap any part to hear it again.", '<path d="M12 6.5C10 5 7 4.5 4 5v13c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.5V5c-3-.5-6 0-8 1.5z"/><path d="M12 6.5V19.5"/>'),
         ("Speak", "Say it out loud, with the recording and then alone.", '<path d="M5 5h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-7l-5 4v-4H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/><path d="M8 11h.01M12 11h.01M16 11h.01"/>'),
         ("Check", "A short quiz shows what stuck.", '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>')]
ARROW = '<svg viewBox="0 0 24 24" class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def home(all_lessons):
    """The home page. The hero is the globe (assets/js/globe.js, tools/globe.py): a dark band the canvas fills.
    data-globe-slot is the square the globe sits in; each .globe-pin is the label that follows a country;
    anything with data-globe-link turns the globe to that course's country when pointed at."""
    courses = C["courses"]
    nat = lambda c: f'lang="{c.get("native_lang", c["lang"])}"'
    total = sum(1 for L in all_lessons if L["course"] in courses)
    tiles = ""
    for k, c in courses.items():
        n = sum(1 for L in all_lessons if L["course"] == k)
        tiles += f'''<a class="tile course-tile p-7" data-reveal data-course="{k}" data-globe-link="{k}" href="{k}/index.html">
<span class="go">{ARROW}</span>
<p class="font-display text-4xl font-semibold italic text-accent" {nat(c)}>{e(c["native"])}</p>
<h3 class="mt-3 text-2xl font-semibold">{e(c["name"])}</h3>
<p class="mt-2 flex flex-wrap gap-1.5"><span class="chip chip-accent">{e(c["for"])}</span><span class="chip">{e(c["range"])}</span></p>
<p class="mt-3 text-muted">{e(c["tagline"])}</p>
<p class="mt-4 text-sm font-bold text-accent"><span data-count="{n}">{n}</span> lesson{"" if n == 1 else "s"}</p></a>'''
    pill = lambda k, c: f'<a class="lang-pill" data-globe-link="{k}" data-course="{k}" href="{k}/index.html"><b>{e(c["name"])}</b></a>'   # the English name alone: the native word stays on the globe's labels and the course cards
    pills = "".join(pill(k, c) for k, c in courses.items())
    pins = "".join(f'<a class="globe-pin" data-globe="{k}" data-course="{k}" href="{k}/index.html" tabindex="-1" aria-hidden="true"><b {nat(c)}>{e(c["native"])}</b><span>{e(c["name"])}</span></a>'
                   for k, c in courses.items())
    words = "".join(f'<span data-course="{k}" lang="{lang}">{e(w)}</span>' for k, lang, w in GREETINGS)
    steps = "".join(f'''<li class="how-step" data-reveal><span class="how-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{icon}</svg></span>
<p class="how-n">Step {i}</p><h3 class="text-xl font-semibold">{name}</h3><p class="mt-1 text-muted">{e(text)}</p></li>''' for i, (name, text, icon) in enumerate(STEPS, 1))
    body = f'''<main>
<section class="space" data-globe-root>
<canvas data-hero="globe" aria-hidden="true"></canvas>
<div class="wrap space-grid">
<div class="space-copy">
<p class="eyebrow" data-reveal><i></i>Free for everyone &middot; No account</p>
<h1 data-split>Learn a language by ear, by eye and <em>out loud.</em></h1>
<p class="space-lead" data-reveal>Free lessons with real audio. Read, listen, speak, and check what stuck.</p>
<div class="space-langs" data-reveal>{pills}</div>
</div>
<div class="globe-slot" data-globe-slot><p class="globe-hint" aria-hidden="true">Drag to spin &middot; pick a country</p></div>
</div>
{pins}
<a class="space-cue" href="#courses" aria-label="See the courses"><i></i></a>
</section>
<div class="marquee" aria-hidden="true"><div class="marquee-track">{words}{words}</div></div>
<section id="courses" class="wrap scroll-mt-20 pb-6 pt-10 sm:pt-14">
<p class="kicker" data-reveal>The courses</p>
<h2 class="mt-2 max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl" data-reveal>{len(courses)} languages, <span class="text-accent"><span data-count="{total}">{total}</span> lessons</span>, all free.</h2>
<div class="mt-8 grid gap-5 {"md:grid-cols-3" if len(courses) % 3 == 0 else "md:grid-cols-2"}">{tiles}</div>
</section>
<section class="wrap py-14 sm:py-20">
<p class="kicker" data-reveal>How a lesson works</p>
<h2 class="mt-2 max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl" data-reveal>Ears first. Then eyes. Then your own voice.</h2>
<div class="how"><div class="how-line"><i data-draw></i></div><ol class="how-steps">{steps}</ol></div>
</section>
<section class="wrap pb-4"><div class="outro" data-reveal>
<h2 class="text-3xl font-semibold tracking-tight sm:text-4xl">Pick a language and press play.</h2>
<p class="mt-2 text-white/70">No sign-up. Every lesson is open.</p>
<div class="space-langs">{pills}</div>
</div></section>
{teacher_strip()}</main>'''
    names = [c["name"] for c in courses.values()]
    write("index.html", frame("index.html", f"{lib.brand()}: Free {', '.join(names[:-1])} and {names[-1]} Lessons", body, cls="site home",
                              desc=f"{total} free {', '.join(names[:-1])} and {names[-1]} lessons with real audio. Learn a language by ear, by eye and out loud. No account."))   # the count comes first: a description is cut at 158 characters (lib.brief)


# ------------------------------------------------------------------ About, Contact, Privacy Policy
# The text of About and Privacy Policy is in content/pages/about.md and privacy.md: edit those files, then build.
# The Contact form is sent by Web3Forms (a form-forwarding service: a site with no server cannot send email itself).
# Its access key is "contact": {"access_key": "..."} in site.json; the key names the mailbox, so no address is in the page.
def page_md(text):
    """A page written in simple Markdown -> (title, lead, html). "# " is the title, a "### " line straight after it the
    line under the title. Then: "## " and "### " headings, paragraphs, "- " lists, "---" for a rule, **bold**, *italic*,
    [words](address)."""
    def span(t):
        return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}"' + (' target="_blank" rel="noopener"' if m.group(2).startswith("http") else "") + f'>{m.group(1)}</a>', inline(t))
    title = lead = ""
    out, para, items = [], [], []

    def flush():
        if para:
            out.append(f"<p>{span(' '.join(para))}</p>")
        if items:
            out.append("<ul>" + "".join(f"<li>{span(x)}</li>" for x in items) + "</ul>")
        para.clear(), items.clear()
    for line in text.splitlines():
        t = line.strip()
        h = re.match(r"(#{1,3}) +(.+)", t)
        rule = re.fullmatch(r"-{3,}", t)
        if h or rule or not t or t.startswith("- ") or items:
            flush()
        if h and len(h.group(1)) == 1 and not title:
            title = h.group(2)
        elif h and len(h.group(1)) == 3 and not lead and not out:
            lead = h.group(2)
        elif h:
            out.append(f"<h{len(h.group(1))}>{span(h.group(2))}</h{len(h.group(1))}>")
        elif rule:
            out.append("<hr>")
        elif t.startswith("- "):
            items.append(t[2:])
        elif t:
            para.append(t)
    flush()
    return title, lead, "\n".join(out)


def info_head(kicker, title, lead):
    return f"""<section class="border-b border-line bg-accent/5"><div class="wrap py-10 sm:py-16">
<p class="kicker" data-reveal>{e(kicker)}</p>
<h1 class="mt-3 text-4xl font-semibold tracking-tight sm:text-6xl" data-split>{e(title)}</h1>
{f'<p class="mt-4 max-w-2xl text-xl text-muted" data-reveal>{inline(lead)}</p>' if lead else ""}
</div></section>"""


CONTACT_JS = """<script>
(function () {
  var f = document.querySelector("[data-contact]"); if (!f) return;
  var note = f.querySelector("[data-status]"), btn = f.querySelector("button[type=submit]"), t0 = Date.now();
  function say(text, cls) { note.textContent = text; note.className = "font-bold " + (cls || "text-muted"); }
  function done() { f.hidden = true; var d = document.querySelector("[data-contact-done]"); d.hidden = false; d.focus(); }
  f.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var d = Object.fromEntries(new FormData(f));
    if (!d.access_key) { say("The contact form is not switched on yet. Please come back soon.", "text-bad"); return; }
    /* spam: the hidden box only a robot ticks, or a form sent within 3 seconds of opening the page. Thanked, never sent. */
    if (d.botcheck || Date.now() - t0 < 3000) { done(); return; }
    btn.disabled = true; say("Sending…");
    fetch(f.action, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(d) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok || !j.success) throw 0; done(); }); })
      .catch(function () { btn.disabled = false; say("Sorry, your message could not be sent. Please try again in a moment.", "text-bad"); });
  });
})();
</script>"""


def info_pages():
    name = "CuriousLingua"
    for slug, kicker in (("about", "About"), ("privacy", "Privacy")):
        src = os.path.join(ROOT, "content", "pages", slug + ".md")
        if not os.path.exists(src):
            print(f"  content/pages/{slug}.md is missing: {slug}.html not built")
            continue
        title, lead, text = page_md(open(src, encoding="utf-8").read())
        more = ('<div class="mt-10 flex flex-wrap gap-3"><a class="btn btn-primary" href="index.html#courses">Choose a language</a>'
                '<a class="btn" href="contact.html">Contact us</a></div>') if slug == "about" else ""
        body = f'<main>\n{info_head(kicker, title, lead)}\n<div class="wrap py-8 sm:py-12"><article class="page-text">\n{text}\n</article>{more}</div>\n</main>'
        write(f"{slug}.html", frame(f"{slug}.html", title if lib.brand() in title else f"{title} | {lib.brand()}", body, desc=lead))
    key = C.get("contact", {}).get("access_key", "").strip()
    if not key:
        print('  contact.html: the form cannot send yet. Put the Web3Forms access key in site.json ("contact": {"access_key": "..."}).')
    body = f"""<main>
{info_head("Contact", "Get in touch", "A question, a mistake you spotted in a lesson, an idea for a story? Write to us.")}
<div class="wrap py-8 sm:py-12"><div class="page-text">
<form data-contact class="contact-form" action="https://api.web3forms.com/submit" method="POST">
<input type="hidden" name="access_key" value="{e(key)}">
<input type="hidden" name="subject" value="New message from the {name} contact form">
<input type="hidden" name="from_name" value="{name} website">
<input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none">
<div class="field"><label for="c-name">Your name</label><input id="c-name" name="name" type="text" autocomplete="name" maxlength="100" required></div>
<div class="field"><label for="c-email">Your email address</label><input id="c-email" name="email" type="email" autocomplete="email" maxlength="200" required>
<p class="hint">Only used to reply to you.</p></div>
<div class="field"><label for="c-message">Your message</label><textarea id="c-message" name="message" rows="7" maxlength="5000" required></textarea></div>
<div class="flex flex-wrap items-center gap-x-4 gap-y-2"><button type="submit" class="btn btn-primary px-6 py-3 text-base">Send message</button><span data-status role="status" aria-live="polite"></span></div>
<p class="hint">Your name, email address and message are sent to us by email and used only to answer you. See the <a href="privacy.html">Privacy Policy</a>. If you are a child, please ask a parent or teacher to write for you.</p>
</form>
<div data-contact-done hidden tabindex="-1" class="rounded-2xl border border-line bg-card p-6 shadow-sm sm:p-8">
<h2 style="margin-top:0">Thank you!</h2><p>Your message is on its way. We read everything and will reply as soon as we can.</p>
<p><a href="index.html">Back to the lessons</a></p></div>
</div></div>
</main>"""
    write("contact.html", frame("contact.html", f"Contact | {lib.brand()}", body, tail=CONTACT_JS, desc="A question, a mistake you spotted in a lesson, an idea for a story? Write to us."))
    request_page()


# ------------------------------------------------------------------ Request a custom lesson
# The text is content/pages/request.md. "request": {"status": ..., "note": ...} in site.json says what is made:
#   "draft"   a preview only, in _reports/request_preview.html (that folder is neither in git nor served): nothing reaches the site
#   "open"    request.html, with the form
#   "closed"  request.html, with the note and no form (holidays)
# The form goes to the same mailbox as the Contact form (the Web3Forms key in site.json). See README.md, "Request a custom lesson".
REQUEST_CSS = """<style>
.field select{display:block;margin-top:.4rem;width:100%;border:1px solid #D5CBBB;border-radius:.75rem;background:#fff;padding:.7rem .9rem;font:inherit;line-height:1.5;color:inherit}
.field select:focus{outline:none;border-color:rgb(var(--accent));box-shadow:0 0 0 3px rgb(var(--accent)/.2)}
.field textarea.short{min-height:5rem}
.req-note{margin-bottom:2rem;border:1px solid #E4DCCF;border-left:4px solid rgb(var(--accent));border-radius:1rem;background:#fff;padding:1rem 1.25rem}
.req-note p{margin-top:0}
.req-draft{border-left-color:#B3261E}
</style>
"""


# A teacher must give a WhatsApp or Viber number; a student must not have to.
REQUEST_JS = """<script>
(function () {
  var who = document.getElementById("r-who"), phone = document.getElementById("r-phone"); if (!who || !phone) return;
  function set() { phone.required = who.value === "A teacher"; }
  who.addEventListener("change", set); set();
})();
</script>"""


def request_page():
    src = os.path.join(ROOT, "content", "pages", "request.md")
    if not os.path.exists(src):
        return
    R = C.get("request") or {}
    status = str(R.get("status", "draft")).strip().lower()
    if status not in ("draft", "open", "closed"):
        print(f'  request page: "status" in site.json is "{status}", which is not draft, open or closed. Treated as draft.')
        status = "draft"
    note = str(R.get("note", "")).strip()
    live, preview = "request.html", "_reports/request_preview.html"
    rel = preview if status == "draft" else live
    r = up(rel)
    title, lead, text = page_md(open(src, encoding="utf-8").read())
    if r:   # the text's links are written from the top folder (contact.html); the preview sits one folder down
        text = re.sub(r'href="(?!https?:|mailto:|#)', f'href="{r}', text)
    key = C.get("contact", {}).get("access_key", "").strip()
    name = lib.brand()
    if status == "closed":
        notice = f'<div class="req-note"><p><b>Requests are closed{" " + e(note) if note else " for now"}.</b> The form will be back when we reopen.</p></div>'
    else:
        notice = f'<div class="req-note"><p><b>Requests are open.</b>{" " + e(note) if note else ""}</p></div>'
    if status == "draft":
        notice = ('<div class="req-note req-draft"><p><b>Draft: this preview is not on the website.</b> To put the page on the site, set '
                  '"request": {"status": "open"} in site.json and build.</p></div>') + notice
    def options(xs):
        return '<option value="" selected disabled>Choose…</option>' + "".join(f"<option>{e(x)}</option>" for x in xs)
    form = "" if status == "closed" else f"""<h2 id="form">Send a request</h2>
<form data-contact class="contact-form" action="https://api.web3forms.com/submit" method="POST" style="margin-top:1.25rem">
<input type="hidden" name="access_key" value="{e(key)}">
<input type="hidden" name="subject" value="Lesson request from the {name} website">
<input type="hidden" name="from_name" value="{name} website">
<input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none">
<div class="field"><label for="r-who">I am</label><select id="r-who" name="I am" required>{options(["A teacher", "A student or learner"])}</select></div>
<div class="field"><label for="r-name">Your name</label><input id="r-name" name="name" type="text" autocomplete="name" maxlength="100" required></div>
<div class="field"><label for="r-email">Your email address</label><input id="r-email" name="email" type="email" autocomplete="email" maxlength="200" required>
<p class="hint">Only used to reply to you.</p></div>
<div class="field"><label for="r-country">Your country</label><input id="r-country" name="Country" type="text" autocomplete="country-name" maxlength="80" required></div>
<div class="field"><label for="r-phone">WhatsApp or Viber number, with the country code</label><input id="r-phone" name="WhatsApp or Viber" type="tel" autocomplete="tel" maxlength="40" placeholder="+" pattern="\\+[0-9][0-9 .\\(\\)\\-]{{6,}}" title="Start with + and your country code, for example +84 912 345 678">
<p class="hint">Teachers: needed. We write to you there about your lesson and to confirm the teacher rate. Students: leave it empty.</p></div>
<div class="field"><label for="r-lang">Language of the lesson</label><select id="r-lang" name="Language" required>{options([c["name"] for c in C["courses"].values()])}</select></div>
<div class="field"><label for="r-level">Level</label><select id="r-level" name="Level" required>{options(list(C["levels"].values()) + ["Not sure"])}</select></div>
<div class="field"><label for="r-size">Kind of lesson</label><select id="r-size" name="Kind of lesson" required>{options(["Standard lesson", "Grammar-chapter lesson", "Not sure", "Only a suggestion for the site"])}</select></div>
<div class="field"><label for="r-topic">What should the lesson teach?</label><textarea id="r-topic" name="message" rows="5" maxlength="3000" required></textarea>
<p class="hint">For example: "My students mix up <i>since</i> and <i>for</i>", or "ordering food in a restaurant".</p></div>
<div class="field"><label for="r-world">Names, places and customs you would like in it</label><textarea id="r-world" class="short" name="Names, places, customs" rows="3" maxlength="2000"></textarea></div>
<div class="field"><label for="r-avoid">Anything we should leave out</label><textarea id="r-avoid" class="short" name="Leave out" rows="3" maxlength="2000"></textarea></div>
<div class="flex flex-wrap items-center gap-x-4 gap-y-2"><button type="submit" class="btn btn-primary px-6 py-3 text-base">Send request</button><span data-status role="status" aria-live="polite"></span></div>
<p class="hint">What you type here is sent to us by email and used only to answer you and to write your lesson. See the <a href="{r}privacy.html">Privacy Policy</a>. If you are a child, please ask a parent or teacher to write for you.</p>
</form>
<div data-contact-done hidden tabindex="-1" class="rounded-2xl border border-line bg-card p-6 shadow-sm sm:p-8">
<h2 style="margin-top:0">Thank you!</h2><p>Your request is on its way. We read every one and will reply as soon as we can.</p>
<p><a href="{r}index.html">Back to the lessons</a></p></div>"""
    body = (f'<main>\n{info_head("For teachers", title, lead)}\n<div class="wrap py-8 sm:py-12"><div class="page-text">\n{notice}\n'
            f'<article>\n{text}\n</article>\n{form}\n</div></div>\n</main>')
    head = REQUEST_CSS + ('<meta name="robots" content="noindex">\n' if status == "draft" else "")
    page = frame(rel, f"{title} | {name}", body, tail=CONTACT_JS + REQUEST_JS if form else "", head=head, desc=lead)
    write(rel, page)
    if status == "draft":
        PAGES.remove(rel)   # a preview is not listed in sitemap.xml
        if os.path.exists(os.path.join(ROOT, live)):   # the page was on the site and has been taken back to draft
            os.remove(os.path.join(ROOT, live))
            print("  removed request.html (the request page is a draft again)")
        print(f"  request page: draft. Preview: {preview.replace('/', os.sep)} (not on the site)")
    elif not key:
        print('  request.html: the form cannot send yet. Put the Web3Forms access key in site.json ("contact": {"access_key": "..."}).')


def videos_page(all_lessons):
    """videos.html: every lesson that has a "video", by course, each with its YouTube link and its lesson.
    The site shows no video itself: this page and the button on each lesson page are how the two are tied together."""
    def addresses(L):
        return [v for v in ([L["video"]] if isinstance(L.get("video"), str) else list(L.get("video") or ())) if v]   # "" is a placeholder: not listed
    sections, n = [], 0
    for k, c in C["courses"].items():
        ls = sorted((L for L in all_lessons if L["course"] == k and addresses(L)), key=lambda L: (code_of(L) or ("~", 0))[1])
        if not ls:
            continue
        n += len(ls)
        cards = []
        for L in ls:
            chips = ([f'<span class="chip">{e(str(L["code"]).strip().upper())}</span>'] if code_of(L) else []) + [f'<span class="chip">{e(C["strands"][L["strand"]][0])}</span>']
            watch = "".join(f'<a class="btn py-1.5" href="{e(v)}" target="_blank" rel="noopener">&#9654; Watch on YouTube</a>' for v in addresses(L))
            cards.append(f'''<div class="tile" data-reveal>
<div class="flex items-start justify-between gap-2"><h3 class="text-lg font-semibold leading-snug">{e(L.get("title", L["slug"]))}</h3>
<span class="chip chip-accent">{lv(L.get("level"))}</span></div>
{f'<p class="mt-1 text-sm text-muted">{e(L["subtitle"])}</p>' if L.get("subtitle") else ""}
<div class="mt-3 flex flex-wrap gap-1.5">{"".join(chips)}</div>
<div class="mt-3 flex flex-wrap gap-2">{watch}<a class="btn py-1.5" href="{L["url"]}">Open the lesson</a></div></div>''')
        sections.append(f'<section class="mt-12" id="{k}"><h2 class="text-2xl font-semibold">{e(c["name"])}</h2><p class="mt-1 text-muted">{len(ls)} video{"" if len(ls) == 1 else "s"}</p>{grid(cards)}</section>')
    lead = ("The videos are on YouTube. Each one has a lesson here, with the words line by line, the sound, notes and a quiz. "
            "The code at the end of a video's title is its lesson: F13 is curiouslingua.com/f13.")
    body = (f'<main>\n{info_head("Videos", "Every video, with its lesson", lead)}\n<div class="wrap pb-4">'
            + ("".join(sections) if sections else soon("No videos yet.")) + "</div>\n</main>")
    write("videos.html", frame("videos.html", f"Lesson Videos | {lib.brand()}", body, desc="Every lesson video, by language, each with its lesson on the site. The code at the end of a video's title is its lesson."))
    return n


def offline_index(all_lessons, have):
    rel = "offline/index.html"
    body = '''<main class="wrap py-8 sm:py-12"><h1 class="text-4xl font-semibold tracking-tight sm:text-5xl">Offline lessons</h1>
<p class="mt-2 max-w-2xl text-xl text-muted">Each file is one complete lesson: text, pictures, audio and fonts inside. Download it, then open it with a browser from your file manager. No internet needed.</p>'''
    for k, c in C["courses"].items():
        ls = [L for L in all_lessons if L["course"] == k and L["id"] in have]
        body += f'<section class="mt-10" data-course="{k}"><h2 class="text-2xl font-semibold">{e(c["name"])}</h2>'
        if ls:
            body += '<ul class="mt-3 divide-y divide-line rounded-2xl border border-line bg-card">' + "".join(
                f'<li class="flex items-center gap-3 px-4 py-3"><span class="chip chip-accent">{lv(L.get("level"))}</span><span class="flex-1 font-bold">{e(L.get("title", L["slug"]))}</span>'
                f'<span class="text-sm text-muted">{have[L["id"]] / 1048576:.1f} MB</span><a class="btn py-1.5" download href="../{k}/single/{L["strand"]}__{L["slug"]}.html">Download</a></li>' for L in ls) + "</ul>"
        else:
            body += soon("No offline files built yet. Run 3_offline.bat.")
        body += "</section>"
    write(rel, frame(rel, f"Offline lessons | {lib.brand()}", body + "</main>"))


def forward(rel, target, title):
    """A page that only sends the visitor on to `target` (an address relative to the page)."""
    t = e(target)
    full = e(lib.address(os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace("\\", "/")) or target)   # the page it stands for, as search engines know it
    write(rel, f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{e(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<link rel="canonical" href="{full}"><meta http-equiv="refresh" content="0; url={t}">
<script>location.replace({js(target)} + location.hash)</script></head>
<body><p><a href="{t}">{e(title)}</a></p></body></html>
''')


def forward_pages(all_lessons):
    """Short addresses and old addresses, as pages that forward to the lesson.
    "code": "F13" in a lesson file makes f13.html and f013.html at the top of the site, so that curiouslingua.com/f13
    opens the lesson. "was": ["jy_crois_pas"] lists the names the lesson file had before (same course and strand):
    each old address forwards to the new one, so links already given out go on working."""
    ids, seen, n = {L["id"] for L in all_lessons}, {}, 0
    for L in all_lessons:
        title = f'{L.get("title", L["slug"])} | {C["site_name"]}'
        code = str(L.get("code") or "").strip()
        if code:
            m = re.fullmatch(r"([A-Za-z][Xx]?)0*(\d+)", code)
            if not m:
                print(f'  {L["id"]}: "code" must be a letter and a number, like F13, or FX1 for an expression page (it is {code})')
            elif m.group(0).lower() in seen or (m.group(1).lower(), int(m.group(2))) in seen:
                print(f'  {L["id"]}: code {code} is already used by {seen[(m.group(1).lower(), int(m.group(2)))]}')
            else:
                letter, num = m.group(1).lower(), int(m.group(2))
                seen[(letter, num)] = L["id"]
                for name in {f"{letter}{num}", f"{letter}{num:03d}"}:
                    forward(name + ".html", L["url"], f"{letter.upper()}{num} · {title}")
                    n += 1
        for old in L.get("was", ()):
            oid = f'{L["course"]}/{L["strand"]}/{old}'
            if oid in ids:
                print(f'  {L["id"]}: "was" names {old}, but a lesson has that name now')
                continue
            forward(oid + ".html", L["slug"] + ".html", title)
            n += 1
    return n


def sitemap(all_lessons):
    """sitemap.xml: the address of every page the build made, and of every hand-made lesson page (a grammar chapter, a
    mind map), for search engines, each with the day its page last changed (<lastmod>). robots.txt names it, and keeps
    the one-file download copies out of search results (each is a second copy of a page that is already listed).
    Nothing is written without "site_url" in site.json.
    The day: .build_cache/sitemap_dates.json keeps a fingerprint of each page and the day it last changed. A page whose
    fingerprint is new or different gets today; the version tags of the site's own scripts and styles (site.js?v=...)
    are left out of the fingerprint, so a change of design does not make every page look new."""
    import datetime, hashlib
    if not lib.address("index.html"):
        print('  no sitemap.xml: site.json has no "site_url"')
        return 0
    rels = list(PAGES) + [L["url"] for L in all_lessons if L.get("type") in lib.HAND and os.path.exists(os.path.join(ROOT, L["url"]))]
    rels += [x for x in chapter_pages(all_lessons) if os.path.exists(os.path.join(ROOT, *x.split("/")))]   # a grammar chapter's page in each other language
    cache = os.path.join(ROOT, ".build_cache", "sitemap_dates.json")
    try:
        old = json.load(open(cache, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    today, dates = datetime.date.today().isoformat(), {}
    for rel in rels:
        url = lib.address(rel)
        try:
            page = open(os.path.join(ROOT, *rel.split("/")), "rb").read()
        except OSError:
            continue
        mark = hashlib.md5(re.sub(rb'(assets/[^"?]+)\?v=[0-9a-f]{8}"', rb'\1"', page)).hexdigest()
        was = old.get(url)
        dates[url] = [mark, was[1] if was and was[0] == mark else today]
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dates, f, indent=0, sort_keys=True)
    urls = sorted(dates, key=lambda u: (u.count("/"), u))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{e(u)}</loc><lastmod>{dates[u][1]}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /*/single/\n\nSitemap: {lib.address('sitemap.xml')}\n")
    return len(urls)


def chapter_pages(all_lessons):
    """The pages of the grammar chapters in their other explanation languages, as tools/grammar_chapter.py
    (7_grammar.bat) writes them: eng/grammar/vi/g001_present_simple.html."""
    return [lib.lang_url(L, k) for L in all_lessons if L.get("type") in lib.HAND for k in lib.explain_langs(L)[1:]]


def clear_old_copies(all_lessons):
    """Takes away the pages in one explanation language that no lesson has any more (a language taken out of a lesson's
    "langs", a lesson renamed or retired): <course>/<strand>/<lang>/<slug>.html that is neither an expression page this
    build wrote nor a grammar chapter's page in one of its languages."""
    made, n = set(PAGES) | set(chapter_pages(all_lessons)), 0
    for k, c in C["courses"].items():
        for s in c["strands"]:
            for lang in LANG_NAMES:
                d = os.path.join(ROOT, k, s, lang)
                if not os.path.isdir(d):
                    continue
                for f in os.listdir(d):
                    if f.endswith(".html") and f"{k}/{s}/{lang}/{f}" not in made:
                        os.remove(os.path.join(d, f))
                        n += 1
                if not os.listdir(d):
                    os.rmdir(d)
    if n:
        print(f"  removed {n} old page(s) of a language a lesson no longer has")
    return n


def offline_copies():
    """The offline copies that are online, as 3_offline.bat left them: { "<lesson id>": { "v": "<tag>", "bytes": n } }"""
    p = os.path.join(ROOT, "assets", "data", "offline.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


OFFLINE = {}


def main():
    global OFFLINE
    OFFLINE = offline_copies()
    all_lessons = lib.lessons()
    have = {}
    for L in all_lessons:
        p = os.path.join(ROOT, L["course"], "single", f"{L['strand']}__{L['slug']}.html")
        if os.path.exists(p):
            have[L["id"]] = os.path.getsize(p)
    catalog = []
    extras = [L for L in all_lessons if L.get("supplement_of")]      # pages that hang under another lesson
    all_lessons = [L for L in all_lessons if not L.get("supplement_of")]
    for X in extras:
        pid = f"{X['course']}/{X['strand']}/{X['supplement_of']}"
        parent = next((L for L in all_lessons if L["id"] == pid), None)
        if parent is None:
            print(f"  {X['id']}: supplement_of points to a lesson that does not exist ({pid})")
            continue
        parent.setdefault("_supp", []).append(X)
        if X.get("type") == "link":   # a supplement kept somewhere else ("href"): its tile opens that address
            continue
        if X.get("type") in lib.HAND:   # a hand-made supplement (a mind map page): linked from its lesson, never generated
            if not os.path.exists(os.path.join(ROOT, X["url"])):
                print(f"  {X['id']}: page {X['url']} is missing")
            continue
        write(X["url"], lesson_page(X, None, None, X["id"] in have, parent=parent))
    by_id = {L["id"]: L for L in all_lessons}
    names = {}   # "related": ["fr/vocabulary/marche", ...] links two lessons, and each shows the other. Direct links only: a link is never passed on through a third lesson
    for L in all_lessons:
        for rid in L.get("related", ()):
            X = by_id.get(rid.strip("/")) or by_id.get(f'{L["course"]}/{rid.strip("/")}')
            if X is None or X is L:
                print(f"  {L['id']}: related names a lesson that does not exist ({rid})")
                continue
            if not any(m is X for m in names.setdefault(L["id"], [])):
                names[L["id"]].append(X)
    for L in all_lessons:   # first the lessons this one names, in the order written, then the lessons that name it
        rel = list(names.get(L["id"], ()))
        rel += [X for X in all_lessons if X is not L and any(m is L for m in names.get(X["id"], ())) and not any(m is X for m in rel)]
        if rel:
            L["_rel"] = rel
    order = list(C["courses"])
    for L in all_lessons:   # "scene": 13 in a lesson: the lessons of the other courses with that number, in the same strand, teach the same thing
        if L.get("scene") is not None:
            L["_langs"] = sorted((X for X in all_lessons if X is not L and X.get("scene") == L["scene"] and X["strand"] == L["strand"] and X["course"] != L["course"]),
                                 key=lambda X: order.index(X["course"]))
    for k, c in C["courses"].items():
        items = [L for L in all_lessons if L["course"] == k]
        for s in c["strands"]:
            ls = [L for L in items if L["strand"] == s]
            for i, L in enumerate(ls):
                if L.get("type") in lib.HAND:   # a hand-made page that already sits at L["url"]: listed, never generated
                    if not os.path.exists(os.path.join(ROOT, L["url"])):
                        print(f"  {L['id']}: game page {L['url']} is missing")
                else:
                    write(L["url"], lesson_page(L, ls[i - 1] if i else None, ls[i + 1] if i + 1 < len(ls) else None, L["id"] in have, supplements=L.get("_supp", ())))
                catalog.append({"id": L["id"], "url": L["url"], "course": k, "strand": s, "level": L.get("level"), "level_provisional": bool(L.get("level_provisional")),
                                "topic": L.get("topic"), "type": L.get("type"), "title": L.get("title"), "clips": len(lib.clips(L)), "images": len(lib.images(L)),
                                "audio": "pending" if lib.pending(L) else "wired", "quiz": bool(L.get("quiz") or L.get("questions"))})
            strand_page(k, s, items)
        stray = [L["id"] for L in items if L["strand"] not in c["strands"]]
        if stray:
            print("  not built (strand not in site.json):", ", ".join(stray))
        for code in c["levels"]:
            level_page(k, code, items)
        course_home(k, items)
    home(all_lessons)
    info_pages()
    videos = videos_page(all_lessons)
    old = os.path.join(ROOT, "offline", "index.html")   # the site no longer has a downloads page (see lesson_page)
    if os.path.exists(old):
        os.remove(old)
        print("  removed offline/index.html")
    fwd = forward_pages(all_lessons + extras)
    clear_old_copies(all_lessons + extras)
    listed = sitemap(all_lessons + extras)
    write("assets/data/catalog.json", json.dumps(catalog, ensure_ascii=False, indent=1) + "\n")
    print(f"built {len(catalog)} lesson pages and {len(extras)} supplement pages, {len(have)} with an offline copy, {fwd} forwarding pages, {videos} videos listed on videos.html, {listed} addresses in sitemap.xml")


if __name__ == "__main__":
    main()
