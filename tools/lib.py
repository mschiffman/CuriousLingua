"""Shared helpers for the site tools: reading site.json and the lesson files, and working out
which audio clips and images each lesson needs. Standard library only."""
import html, json, os, re, urllib.parse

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


def clips(L):
    """[(clip number, text the voice says)] for a lesson, in the order of the NN.mp3 files."""
    t = L.get("type")
    if L.get("audio_file"):   # nothing to make: the lesson plays ranges of one existing recording
        return []
    if t == "cards":
        cards = [c for cat in L.get("categories", []) for c in cat["cards"]]
        if L.get("course") in ("jap", "kor"):   # the voice reads the Japanese or Korean line that opens the note, not the romanization on the card
            return [(i, native_line(c) or c[0]) for i, c in enumerate(cards, 1)]
        return [(i, c[0]) for i, c in enumerate(cards, 1)]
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
    """A lesson's page title, written the way people search: "The Shopping List · A2 English Listening | <brand>"."""
    C = _c()
    what = " ".join(x for x in (level_code(L.get("level") or (parent or {}).get("level")), C["courses"][L["course"]]["name"], C["strands"][L["strand"]][0]) if x)
    return f'{L.get("title", L["slug"])} · {what} | {brand()}'


def lesson_brief(L, parent=None):
    """A lesson's description: its subtitle and introduction, else a plain line saying what kind of lesson it is."""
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
