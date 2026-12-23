"""Shared helpers for the site tools: reading site.json and the lesson files, and working out
which audio clips and images each lesson needs. Standard library only."""
import html, json, os, re, unicodedata, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVEL_ORDER = ["pre-a1", "a1", "a2", "b1", "b2", "c1"]
HAND = ("game", "page")   # hand-made pages: the build lists them but never writes them
SILENT = ("grammar", "timeline", "family")   # generated pages with no recordings: never "audio soon"


def cfg():
    return json.load(open(os.path.join(ROOT, "site.json"), encoding="utf-8"))


def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def normalize(L):
    """Numbers the lines / chunks of a lesson 1, 2, 3 ... when the file leaves the numbers out."""
    if L.get("type") == "dialogue":
        if "sections" not in L:
            L["sections"] = [{"lines": L.pop("lines", [])}]
        n = 0
        for sec in L["sections"]:
            for line in sec["lines"]:
                n += 1
                line.setdefault("n", n)
    if L.get("type") == "shadow":
        for i, c in enumerate(L.get("chunks", []), 1):
            c.setdefault("n", i)
    if L.get("type") == "words":
        n = 0
        for g in L.get("groups", []):
            for w in g.get("words", []):
                n += 1
                w.setdefault("n", n)
    if L.get("type") == "text":
        n = 0
        for para in L.get("paragraphs", []):
            for s in para:
                n += 1
                s.setdefault("n", n)
    return L


def lessons():
    """Every lesson in content/, sorted the way the site lists them."""
    out = []
    base = os.path.join(ROOT, "content")
    for dirpath, _, files in os.walk(base):
        for f in files:
            if not f.endswith(".json"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), base).replace("\\", "/")
            parts = rel.split("/")
            if len(parts) != 3:
                continue
            L = normalize(json.load(open(os.path.join(dirpath, f), encoding="utf-8")))
            if L.get("retired"):   # a lesson that was renamed: clear away the old file and its pages
                stem = parts[2][:-5]
                for old in (os.path.join(dirpath, f), os.path.join(ROOT, parts[0], parts[1], stem + ".html"), os.path.join(ROOT, parts[0], parts[1], stem + ".pdf"),
                            os.path.join(ROOT, parts[0], "single", f"{parts[1]}__{stem}.html")):
                    if os.path.exists(old):
                        os.remove(old)
                        print("  removed", os.path.relpath(old, ROOT))
                continue
            L["course"], L["strand"], L["slug"] = parts[0], parts[1], parts[2][:-5]
            L["id"] = f"{L['course']}/{L['strand']}/{L['slug']}"
            L["url"] = L["id"] + ".html"
            L["file"] = os.path.join(dirpath, f)
            out.append(L)
    out.sort(key=lambda L: (L["course"], L["strand"], L.get("order", 500), natural(L["slug"])))
    return out


def native_line(card):
    """The first line of a Japanese or Korean card's note when it is written in that script: what the voice says."""
    first = card[2].split("\n")[0].strip() if len(card) > 2 and card[2] else ""
    return first if re.search(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7a3]", first) else ""


def cards_of(L):
    return [c for cat in L.get("categories", []) for c in cat["cards"]]


def card_line(L, card):
    """What the voice reads on a card without a "say" entry: the card's phrase, or on a Japanese or Korean card
    the line in that script that opens the note (not the romanization)."""
    return (L.get("course") in ("jap", "kor") and native_line(card)) or card[0]


def say_problems(L):
    """What is wrong with a cards lesson's "say" map: an entry that names no card (a typo, or a card edited after its
    entry was written, so the card would be read without its tone), or one whose words are not the card's. A card's
    letters in brackets may be read or left out: mort(e) de rire may be read morte de rire or mort de rire."""
    words = lambda s: re.sub(r"\W", "", "".join(ch for ch in unicodedata.normalize("NFD", re.sub(r"\[[^\]]*\]", "", spoken(s)).casefold())
                                                 if unicodedata.category(ch) != "Mn"))
    cards = {c[0]: c for c in cards_of(L)}
    out = []
    for key, said in (L.get("say") or {}).items():
        if key not in cards:
            out.append(f"\"say\" names no card: {key}")
        elif words(said) not in (words(card_line(L, cards[key])), words(re.sub(r"\((\w+)\)", r"\1", card_line(L, cards[key])))):
            out.append(f"\"say\" does not read the card's words: {key} -> {said}")
    return out


def card_clips(L):
    """The clip number of each card of a cards lesson, in reading order. The cards are counted 1, 2, 3 ... in reading
    order across the groups, except a card that "clip" names: "clip": {card text: number} beside "categories" gives a
    card added later the number after the page's last clip, so that it can stand where it belongs on the page without
    moving the clips of the cards after it. Those cards are counted as if it were not there."""
    fixed, out, k = L.get("clip") or {}, [], 0
    for c in cards_of(L):
        if type(fixed.get(c[0])) is int and fixed[c[0]] > 0:   # anything else is counted, and clip_problems() names it
            out.append(fixed[c[0]])
        else:
            k += 1
            out.append(k)
    return out


def clip_problems(L):
    """What is wrong with a cards lesson's "clip" map: an entry that names no card (a typo, or a card edited after its
    entry was written: the card would then be counted in reading order and take the clip of the card after it), a
    number that is not a whole number above 0, or two cards on one clip."""
    fixed = L.get("clip") or {}
    if not fixed:
        return []
    out = [f"\"clip\" names no card: {k}" for k in fixed if k not in {c[0] for c in cards_of(L)}]
    out += [f"\"clip\" number is not a whole number above 0: {k} -> {n}" for k, n in fixed.items() if type(n) is not int or n < 1]
    seen = {}
    for c, n in zip(cards_of(L), card_clips(L)):
        seen.setdefault(n, []).append(c[0])
    out += [f"two cards on clip {n}: " + " / ".join(names) for n, names in sorted(seen.items()) if len(names) > 1]
    return out


def clips(L):
    """[(clip number, text the voice says)] for a lesson, in the order of the NN.mp3 files."""
    t = L.get("type")
    if L.get("audio_file"):   # nothing to make: the lesson plays ranges of one existing recording
        return []
    if t == "cards":   # "say": {card text: what the voice reads} beside "categories", for a tone tag: "[deadpan] Bien joué."
        say = L.get("say") or {}   # "clip": {card text: clip number}, for a card added mid-page later (card_clips)
        return sorted((n, say.get(c[0]) or card_line(L, c)) for n, c in zip(card_clips(L), cards_of(L)))
    if t == "reader":
        return sorted({(c[1], c[0]) for p in L.get("pages", []) for s in p["sentences"] for c in s})
    if t == "dialogue":
        return [(l["n"], l.get("say") or l.get("kana") or l.get("hangul") or l.get("text") or l.get("romaji", "")) for sec in L["sections"] for l in sec["lines"]]
    if t == "shadow":   # a chunk with "clip" is a part of that clip (another lesson's take): nothing to record for it
        out = {}
        for c in L.get("chunks", []):
            if c.get("clip"):
                out.setdefault(c["clip"], "")
            else:
                out[c["n"]] = c["text"]
        return sorted(out.items())
    if t == "text":
        return [(s["n"], s["text"]) for para in L.get("paragraphs", []) for s in para]
    if t in ("words", "hotspots"):   # their clips are named files in glossary_dir, made by `audio.py words`: no numbered clips
        return []
    if t in HAND:   # sentences a hand-made page plays: "clips": ["...", "..."] become 01.mp3, 02.mp3 ...
        return [(i, text) for i, text in enumerate(L.get("clips", []), 1)]
    if t == "practice":   # "listen" exercises replay clips of the lesson they belong to
        return sorted({(it["n"], "") for b in L.get("blocks", []) if b.get("kind") == "listen" for it in b["items"]})
    return []


def spoken(text):
    """The words the voice reads: no markup, no bracketed variants, blanks said as a trailing '...'."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s*\([^)]*\)", "", text)
    return " ".join(text.replace("___.", "...").replace("___", "...").split())


def pending(L):
    if L.get("type") in SILENT:
        return False
    if L.get("type") in HAND and not L.get("clips"):   # a hand-made page with nothing to record
        return False
    if L.get("type") in ("words", "hotspots"):   # named files in glossary_dir: pending only while no word has one yet
        items = [w for g in L.get("groups", []) for w in g.get("words", [])] + [p for s in L.get("slides", []) for p in s.get("spots", [])]
        return not any(w.get("audio") for w in items)
    if L.get("audio_file"):   # one recording for the whole text, with a time range per sentence
        return False
    return not L.get("aud_dir") or "pending" in L.get("aud_ext", "")


def images(L):
    """Site-relative paths of the pictures a lesson uses."""
    if L.get("type") == "reader" and L.get("img_dir"):
        ext = L.get("img_ext", "jpg")
        return [f"{L['img_dir']}{p['img']}.{ext}" for p in L.get("pages", []) if p.get("img")]
    if L.get("type") in ("text", "words") and L.get("img"):
        return [L["img"]]
    if L.get("type") == "hotspots":
        return [s["img"] for s in L.get("slides", []) if s.get("img")]
    return []


def find(rel):
    """Finds a file under the site root whatever the letter case of the folders (the audio folders
    online are 'lessons/Expressions/...', on disk 'lessons/expressions/...'). Returns a path or None."""
    cur = ROOT
    for part in rel.replace("\\", "/").strip("/").split("/"):
        nxt = os.path.join(cur, part)
        if not os.path.exists(nxt):
            try:
                m = [x for x in os.listdir(cur) if x.lower() == part.lower()]
            except OSError:
                return None
            if not m:
                return None
            nxt = os.path.join(cur, m[0])
        cur = nxt
    return cur


def media_dir(L):
    """media/<aud_dir> on disk (the local copy of what is on R2). May not exist yet."""
    d = L.get("aud_dir", "")
    if not d or re.match(r"https?:", d):
        return None
    return find("media/" + d) or os.path.join(ROOT, "media", *d.strip("/").split("/"))


def clip_file(L, n):
    d = media_dir(L)
    return os.path.join(d, f"{n:02d}.mp3") if d else None


# ------------------------------------------------------------------ what search engines and shared links see
# One place for it: build.py (every generated page) and grammar_chapter.py (the chapter pages) both ask here.
_CFG = None


def _c():
    global _CFG
    if _CFG is None:
        _CFG = cfg()
    return _CFG


def brand():
    """The site's name in page titles and link previews: "brand" in site.json, else "site_name" (the name in the page header)."""
    return _c().get("brand") or _c()["site_name"]


def address(rel):
    """The public address of a page, as visitors and search engines see it: "site_url" in site.json plus the page's
    path without ".html" or "index.html" (Cloudflare serves eng/reading/amber.html at .../eng/reading/amber).
    None when site.json has no "site_url": then no page gets an address, a preview or a place in the sitemap."""
    base = _c().get("site_url")
    if not base:
        return None
    rel = rel.replace("\\", "/")
    if rel == "index.html" or rel.endswith("/index.html"):
        rel = rel[:-len("index.html")]
    elif rel.endswith(".html"):
        rel = rel[:-5]
    return base.rstrip("/") + "/" + urllib.parse.quote(rel)


def brief(text, limit=158):
    """A text as one plain line of at most `limit` characters, cut at a word: the description under a search result."""
    text = re.sub(r"<[^>]+>", "", text or "")
    text = " ".join(re.sub(r"\*\*|__|`", "", text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    return cut[:cut.rfind(" ")].rstrip(" ,;:.") + "…"


def level_code(code):
    return code.upper().replace("PRE-A1", "Pre-A1") if code else ""


def lesson_title(L, parent=None):
    """A lesson's page title, written the way people search: "The Shopping List · A2 English Listening | <brand>".
    "seo_title" in the lesson file stands in for the lesson's title there: "Present Simple: Rules and Examples · A1
    English Grammar | <brand>". An expression page (type "cards") is titled by cards_title() instead."""
    if L.get("type") == "cards":
        return cards_title(L)
    C = _c()
    what = " ".join(x for x in (level_code(L.get("level") or (parent or {}).get("level")), C["courses"][L["course"]]["name"], C["strands"][L["strand"]][0]) if x)
    return f'{(L.get("seo_title") or "").strip() or L.get("title", L["slug"])} · {what} | {brand()}'


# ---- expression pages (type "cards") in each explanation language
# An expression page with several explanation languages ("langs") gets one page per language: the lesson's own page in
# the first language, and <course>/<strand>/<lang>/<slug>.html for each of the others (build.py, cards_page()). Search
# engines index a page in the language its text is in, so each language needs a page whose text is in it.
# Per explanation language: the search title, the description, and the name of each course's language in it.
# {topic} the lesson's name in that language, {n} the number of cards, {taught} the language being learned,
# {q} the first phrases of the page with their meaning, {level} the level (A2).
# The Burmese, Hindi and Vietnamese lines are drafts by Claude: a native speaker should check them.
EXPLAIN = {
    "en": {"title": "{topic} in {taught}: {n} Phrases with Audio",
           "desc": "{q} {n} {taught} phrases with audio, explained in English. Free, level {level}."},
    "my": {"title": "{taught}စကား – {topic}: အသံပါ စကားစု {n} ခု",
           "desc": "{q} အသံပါ {taught}စကားစု {n} ခု၊ မြန်မာလို ရှင်းပြထားသည်။ အခမဲ့၊ {level} အဆင့်။",
           "taught": {"eng": "အင်္ဂလိပ်", "jap": "ဂျပန်", "kor": "ကိုရီးယား"}},
    "es": {"title": "{topic} en {taught}: {n} frases con audio",
           "desc": "{q} {n} frases en {taught} con audio, explicadas en español. Gratis, nivel {level}.",
           "taught": {"eng": "inglés", "fr": "francés", "jap": "japonés", "kor": "coreano"}},
    "fr": {"title": "{topic} en {taught} : {n} phrases avec audio",
           "desc": "{q} {n} phrases en {taught} avec audio, expliquées en français. Gratuit, niveau {level}.",
           "taught": {"eng": "anglais", "jap": "japonais", "kor": "coréen", "spa": "espagnol"}},
    "hi": {"title": "{taught} में {topic}: ऑडियो के साथ {n} वाक्य",
           "desc": "{q} ऑडियो के साथ {n} {taught} वाक्य, हिन्दी में समझाए गए। मुफ़्त, स्तर {level}।",
           "taught": {"eng": "अंग्रेज़ी"}},
    "vi": {"title": "{topic} bằng {taught}: {n} câu có âm thanh",
           "desc": "{q} {n} câu {taught} có âm thanh, giải thích bằng tiếng Việt. Miễn phí, trình độ {level}.",
           "taught": {"eng": "tiếng Anh"}},
}
_SCRIPT = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")   # Japanese or Korean script


LANG_NAMES = {"my": "မြန်မာ", "en": "English", "es": "Español", "fr": "Français", "hi": "हिन्दी", "vi": "Tiếng Việt"}   # each explanation language in its own words, as the pages' menus name it


def explain_langs(L):
    """The explanation languages of a lesson that gets one page per language, the first being the lesson's own page:
    an expression page's "langs", a grammar chapter's "chapter": {"langs": [...]}. [] for a lesson with one."""
    if L.get("type") == "cards":
        langs = L.get("langs") or []
    elif isinstance(L.get("chapter"), dict):
        langs = L["chapter"].get("langs") or []
    else:
        langs = []
    return list(langs) if len(langs) > 1 else []


def lang_url(L, lang):
    """The page of lesson L in explanation language `lang`: eng/expressions/es/illnesses.html, eng/grammar/vi/g001_present_simple.html."""
    return f'{L["course"]}/{L["strand"]}/{lang}/{L["slug"]}.html'


def _plain(s):
    return " ".join(re.sub(r"<[^>]+>", "", str(s or "")).split())


def cards_fill(L, lang, text):
    """`text` with {topic} {n} {taught} {q} {level} filled in for the page in explanation language `lang`."""
    C = _c()
    cards = [c for cat in L.get("categories", []) for c in cat.get("cards", [])]
    first = (explain_langs(L) or [None])[0]
    own = first is None or lang == first   # the language the cards themselves are written in
    tr = {} if own else (L.get("tr") or {}).get(lang) or {}
    taught = (EXPLAIN.get(lang, {}).get("taught") or {}).get(L["course"]) or C["courses"][L["course"]]["name"]

    def phrase(c, with_meaning):
        more = c[-1] if isinstance(c[-1], dict) else {}
        meaning = c[1] if own else (more.get(lang) or [None])[0]
        note = c[2] if len(c) > 2 and isinstance(c[2], str) else ""
        script = note.split("\n")[0] if _SCRIPT.search(note.split("\n")[0]) else ""   # a Japanese or Korean card: its note opens with the phrase in script
        out = " ".join(x for x in (_plain(c[0]), _plain(script)) if x)
        return f"{out} ({_plain(meaning)})" if with_meaning and meaning else out

    def fill(q):
        return (text.replace("{topic}", tr.get("title") or L.get("title", L["slug"])).replace("{n}", str(len(cards)))
                .replace("{taught}", taught).replace("{level}", level_code(L.get("level"))).replace("{q}", q)).strip()
    if "{q}" not in text:
        return fill("")
    for q in ([phrase(c, True) for c in cards[:2]], [phrase(cards[0], True), phrase(cards[1], False)] if len(cards) > 1 else [],
              [phrase(cards[0], True)] if cards else [], [phrase(cards[0], False)] if cards else []):
        out = fill(" ".join(q))
        if q and len(out) <= 158:
            return out
    return fill(" ".join(q))


def cards_title(L, lang=None):
    """The page title of an expression page in explanation language `lang` (None: the lesson's own page). The own page
    uses "seo_title" (written in English; "{n}" is the number of cards), else the English pattern in EXPLAIN; an
    English course page adds its Burmese name (the subtitle). Another language's page uses "tr": {"<lang>":
    {"seo_title": ...}}, else that language's pattern with "tr": {"<lang>": {"title": ...}} as the topic."""
    langs = explain_langs(L)
    if lang is None or not langs or lang == langs[0]:
        text = cards_fill(L, "en", (L.get("seo_title") or "").strip() or EXPLAIN["en"]["title"])
        if langs and langs[0] == "my" and L.get("subtitle"):
            text += f' · {L["subtitle"]}'
    else:
        tr = (L.get("tr") or {}).get(lang) or {}
        text = cards_fill(L, lang, (tr.get("seo_title") or "").strip() or EXPLAIN.get(lang, EXPLAIN["en"])["title"])
    return f"{text} | {brand()}"


def cards_brief(L, lang=None):
    """The description of an expression page in explanation language `lang` (None: the lesson's own page): "seo_desc"
    (or "tr": {"<lang>": {"seo_desc": ...}}), else the first phrases and what the page is, in that language."""
    langs = explain_langs(L)
    lang = lang or (langs[0] if langs else "en")
    own = not langs or lang == langs[0]
    text = (L.get("seo_desc") if own else ((L.get("tr") or {}).get(lang) or {}).get("seo_desc")) or ""
    return brief(cards_fill(L, lang, text.strip() or EXPLAIN.get(lang, EXPLAIN["en"])["desc"]))


# ---- grammar chapters in each explanation language (tools/grammar_chapter.py)
# A chapter with several explanation languages also gets one page per language: <course>/grammar/<lang>/<slug>.html.
# Per language: the search title, and how the description ends. {topic} the chapter's name in that language ("tr"), {taught}
# the language being taught (as EXPLAIN names it), {level} the level. The English page keeps the usual title
# (lesson_title, with "seo_title"). The Burmese and Hindi lines are drafts by Claude: a native speaker should check them.
CHAPTER = {
    "en": {"more": "Scenes with audio, practice and a quiz. Free, level {level}."},
    "my": {"title": "{topic} – မြန်မာလို ရှင်းပြထားသော {taught}သဒ္ဒါ",
           "more": "အသံပါ ဇာတ်ကွက်များ၊ လေ့ကျင့်ခန်းနှင့် စစ်ဆေးမေးခွန်းများ။ အခမဲ့၊ {level} အဆင့်။"},
    "es": {"title": "{topic} en {taught}: lección con audio y ejercicios",
           "more": "Escenas con audio, práctica y una prueba. Gratis, nivel {level}."},
    "hi": {"title": "{topic} हिन्दी में: ऑडियो के साथ {taught} ग्रामर",
           "more": "ऑडियो वाले दृश्य, अभ्यास और क्विज़। मुफ़्त, स्तर {level}।"},
    "vi": {"title": "{topic} trong {taught}: bài học có âm thanh và bài tập",
           "more": "Các cảnh có âm thanh, luyện tập và bài kiểm tra. Miễn phí, trình độ {level}."},
}
STOP = {"my": "။", "hi": "।"}   # a language's own full stop


def chapter_title(L, lang=None):
    """The page title of a grammar chapter in explanation language `lang` (None: the chapter's own page, in its first
    language). In English, and for a chapter with one language: lesson_title(). Otherwise "tr": {"<lang>": {"seo_title":
    ...}}, else that language's pattern in CHAPTER with "tr": {"<lang>": {"title": ...}} (else the English title) as the topic."""
    langs = explain_langs(L)
    lang = lang or (langs[0] if langs else "en")
    if not langs or "title" not in CHAPTER.get(lang, {}):
        return lesson_title(L)
    tr = (L.get("tr") or {}).get(lang) or {}
    taught = (EXPLAIN.get(lang, {}).get("taught") or {}).get(L["course"]) or _c()["courses"][L["course"]]["name"]
    text = ((tr.get("seo_title") or "").strip() or CHAPTER[lang]["title"]).replace("{topic}", tr.get("title") or L.get("title", L["slug"]))
    return f'{text.replace("{taught}", taught).replace("{level}", level_code(L.get("level")))} | {brand()}'


def chapter_brief(L, lang=None):
    """The description of a grammar chapter in explanation language `lang` (None: its own page): "tr": {"<lang>":
    {"seo_desc": ...}} ("seo_desc" for English), else the chapter's subtitle and the first point of its rule in that
    language, then what the page holds (CHAPTER). A chapter with one language: lesson_brief()."""
    langs = explain_langs(L)
    lang = lang or (langs[0] if langs else "en")
    if not langs:
        return lesson_brief(L)
    own = (L.get("seo_desc") if lang == "en" else ((L.get("tr") or {}).get(lang) or {}).get("seo_desc")) or ""
    if own.strip():
        return brief(own)
    ch = L["chapter"]
    pick = lambda v: v.get(lang) if isinstance(v, dict) else v
    sub = _plain(pick(ch.get("subtitle")) or "")
    if sub and sub[-1] not in ".!?…။।":
        sub += STOP.get(lang, ".")
    points = pick((ch.get("rule") or {}).get("points")) or []
    point = _plain(str(points[0]).replace("[[", "").replace("]]", "")) if points else ""
    more = CHAPTER.get(lang, CHAPTER["en"])["more"].replace("{level}", level_code(L.get("level")))
    for parts in ((sub, point, more), (point, more)):
        text = " ".join(p for p in parts if p)
        if len(text) <= 158:
            return text
    room = 158 - len(more) - 1   # the rule's first point names the grammar in that language: keep it, shortened
    return f"{brief(point, room)} {more}" if point and room >= 60 else brief(" ".join(p for p in (sub, more) if p))


def lesson_brief(L, parent=None):
    """A lesson's description: "seo_desc" in the lesson file, else its subtitle and introduction, else a plain line
    saying what kind of lesson it is. An expression page (type "cards") is described by cards_brief() instead."""
    if L.get("type") == "cards":
        return cards_brief(L)
    if (L.get("seo_desc") or "").strip():
        return brief(L["seo_desc"])
    C = _c()
    text = " ".join(x.strip() + ("" if x.strip()[-1] in ".!?…" else ".") for x in (L.get("subtitle"), L.get("intro")) if x and x.strip())
    course, strand = C["courses"][L["course"]]["name"], C["strands"][L["strand"]][0].lower()
    level = level_code(L.get("level") or (parent or {}).get("level"))
    plain = f'A free {course} {strand} lesson{" at level " + level if level else ""}, with audio.'
    if parent:
        plain = f'Practice for “{parent.get("title", "")}”: a free {course} {strand} lesson{" at level " + level if level else ""}.'
    return brief(f"{text} {plain}" if len(text) < 90 else text)


def lesson_picture(L):
    """The picture a shared link to this lesson shows: the lesson's own first picture when it has one on the site."""
    for rel in images(L):
        if os.path.exists(os.path.join(ROOT, *rel.split("/"))):
            return rel
    return None


def meta(rel, title, desc="", image=None, kind="website"):
    """The lines of a page's <head> for search engines and for link previews (Facebook, Viber, WhatsApp, X): the
    description, the page's one true address, and the Open Graph card. `image` is a site-relative picture; without one
    the card shows "share_image" from site.json. Returns "" when site.json has no "site_url"."""
    url = address(rel)
    if not url:
        return ""
    e = lambda x: html.escape(x, quote=True)
    desc = brief(desc)
    image = image or _c().get("share_image")
    out = [f'<meta name="description" content="{e(desc)}">'] if desc else []
    out += [f'<link rel="canonical" href="{e(url)}">', f'<meta property="og:type" content="{kind}">', f'<meta property="og:site_name" content="{e(brand())}">',
            f'<meta property="og:title" content="{e(title.rsplit(" | ", 1)[0])}">', f'<meta property="og:url" content="{e(url)}">']
    if desc:
        out.append(f'<meta property="og:description" content="{e(desc)}">')
    if image and os.path.exists(os.path.join(ROOT, *image.split("/"))):
        out += [f'<meta property="og:image" content="{e(_c()["site_url"].rstrip("/") + "/" + urllib.parse.quote(image))}">', '<meta name="twitter:card" content="summary_large_image">']
    else:
        out.append('<meta name="twitter:card" content="summary">')
    return "\n".join(out) + "\n"
