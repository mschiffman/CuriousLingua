"""Writes the page of each grammar chapter: four scenes, Notice, the rule, common mistakes, practice, Speak, quiz.

    python -E tools/grammar_chapter.py                              every chapter
    python -E tools/grammar_chapter.py eng/grammar/g001_present_simple

A chapter is a hand-made page in the build's sense ("type": "game"): the build lists it and never writes it.
This tool writes it, from the lesson file's "chapter" block and tools/grammar_chapter.html:

    content/<course>/grammar/<slug>.json   ->   <course>/grammar/<slug>.html

It also keeps the lesson's "clips" and "clip_who" lists in step with the chapter: every scene line, every word of
"sounds" and of the "hear" exercises, every "speak" line. A clip is known by who says it and what is said, and
keeps its number for good: new clips are added at the end, and a clip no longer used keeps its place, so
recordings already made stay right. The audio tool records them like any game's clips (2_audio.bat), each in its
speaker's voice ("voice": {"E": ..., "L": ...}); 3_offline.bat makes the one-file copy.

Run it again after editing a chapter, and after an audio upload (the page carries the lesson's "aud_ext").
Pictures are optional: img/grammar/<course>/<slug>/1.jpg ... one per scene, written into the page so the offline copy has them.
A rule may have one picture of its own, shown above its points and opened full size by a tap:
"rule": {"figure": {"img": "in_on_at.jpg", "alt": "..."}}, a file in img/grammar/<course>/ (README, "Grammar chapters").
A chapter may show its sentences changing word by word ("motion": {"items": [...]}): the widget at the end of Notice,
written into the page from tools/grammar_motion.js and .css, with its drawings from img/grammar/<course>/<slug>/motion/.
The page shows a "Transcript (PDF)" button when the chapter's PDF is beside it (made by 6_transcripts.bat, tools/transcript.py).
Standard library only.
"""
import base64, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

sys.stdout.reconfigure(encoding="utf-8")
ROOT, C = lib.ROOT, lib.cfg()
SPEAKER = {"Emma": "E", "Lucas": "L", "Emi": "E", "Riku": "L"}   # the speaker keys of the lesson's "voice" line (Emi and Riku: Emma and Lucas in Japanese)
SPEECH = {"fr": "fr-FR", "en": "en-US", "ja": "ja-JP"}   # the device voice a page reads with until its clips are recorded, by the course's "lang"
FONTS = [("Noto Sans Myanmar", "noto-sans-myanmar-myanmar", "U+1000-109F,U+A9E0-A9FF,U+AA60-AA7F"),
         ("Noto Sans Devanagari", "noto-sans-devanagari-devanagari", "U+0900-097F,U+A8E0-A8FF,U+1CD0-1CFF,U+200C-200D,U+20B9,U+25CC")]
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".woff2": "font/woff2"}


def uri(path):
    return f"data:{MIME[os.path.splitext(path)[1].lower()]};base64," + base64.b64encode(open(path, "rb").read()).decode()


def slug(s):
    return re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9]+", "_", s.lower()))


def plain(s):
    return s.replace("[[", "").replace("]]", "")


def said(l):
    """What the voice reads for a scene or Speak line. A Japanese line is shown in romaji ("text") and read from its
    Japanese script: "say" (with kanji, which the voice pitches better) or else "kana". A Speak line may be plain text."""
    if isinstance(l, str):
        return plain(l)
    return l.get("say") or l.get("kana") or plain(l["text"])


def fonts(langs):
    out = []
    for family, name, rng in FONTS:
        if (family.endswith("Myanmar") and "my" not in langs) or (family.endswith("Devanagari") and "hi" not in langs):
            continue
        for w in (400, 700):
            f = os.path.join(ROOT, "assets", "fonts", f"{name}-{w}-normal.woff2")
            if os.path.exists(f):
                out.append(f"@font-face{{font-family:'{family}';font-weight:{w};font-display:swap;src:url({uri(f)}) format('woff2');unicode-range:{rng}}}")
            else:
                print(f"   font missing: assets/fonts/{os.path.basename(f)} (the device's own font is used)")
    return "\n".join(out)


def wanted(ch):
    """[(key the page asks for, speaker key, text)] in page order."""
    rows = []
    for si, s in enumerate(ch["scenes"], 1):
        for li, l in enumerate(s["lines"], 1):
            rows.append((f"s{si}_{li:02d}", SPEAKER.get(l["who"], "E"), said(l)))
    for w in ch.get("sounds", {}).get("items", []):
        rows.append(("w_" + slug(w["word"]), "E", w["word"]))
    for p in ch.get("practice", []):
        if p["type"] == "hear":
            rows += [("w_" + slug(it["say"]), "E", it["say"]) for it in p["items"]]
    rows += [(f"p_{i:02d}", "E", said(s)) for i, s in enumerate(ch.get("speak", []), 1)]
    return rows


def motion(ch, rel, strand, course, name, keys):
    """The word-motion widget of a chapter that has "motion": (its styles, its script), or ("", "") for a chapter without.
    Each card is one sentence turning into another: "from" and "to" are id:words groups between bars, and groups with
    the same id travel together (n the subject, h the verb that moves or is added, v the main verb, p the full stop
    or question mark; any other id is a plain tile). "clip" (and "reply", the answer to it) is a scene line, s2_01,
    which Listen plays: the result of the card must be that line. "art": the card's drawing, a file name without .svg."""
    mo = ch.get("motion")
    if not mo:
        return "", ""
    words = lambda spec: re.sub(r" ([?.!])", r"\1", " ".join(x.split(":", 1)[1] for x in spec.split("|")))
    art, folder = {}, os.path.join(ROOT, "img", strand, course, name, "motion")
    for n, it in enumerate(mo["items"], 1):
        for side in ("from", "to"):
            ids = [x.split(":", 1)[0] for x in it[side].split("|")]
            if len(set(ids)) != len(ids):
                print(f"   {rel}: motion card {n}: an id is used twice in \"{side}\" (the words cannot be followed)")
        for key, side in [(it["clip"], "from" if it.get("reply") else "to")] + ([(it["reply"], "to")] if it.get("reply") else []):
            m = re.fullmatch(r"s(\d+)_(\d+)", key)
            line = m and int(m[1]) <= len(ch["scenes"]) and int(m[2]) <= len(ch["scenes"][int(m[1]) - 1]["lines"]) and ch["scenes"][int(m[1]) - 1]["lines"][int(m[2]) - 1]
            if not line or key not in keys:
                print(f"   {rel}: motion card {n}: no scene line {key} (Listen has nothing to play)")
            elif words(it[side]) != plain(line["text"]):
                print(f"   {rel}: motion card {n}: the card says \"{words(it[side])}\", the recorded line {key} says \"{plain(line['text'])}\"")
        quiz = it.get("quiz") or ["", "", [], ""]
        if quiz[1].count("___") != 1 or quiz[2].count(quiz[3]) != 1:
            print(f"   {rel}: motion card {n}: \"quiz\" needs one ___ and its answer once among the choices")
        f = os.path.join(folder, it.get("art", "") + ".svg")
        if os.path.exists(f):
            art[it["art"]] = open(f, encoding="utf-8-sig").read().strip()
        else:
            print(f"   {rel}: motion card {n}: drawing missing: img/{strand}/{course}/{name}/motion/{it.get('art', '')}.svg (the card is shown without it)")
    read = lambda f: open(os.path.join(ROOT, "tools", f), encoding="utf-8").read().strip("\n")
    js = read("grammar_motion.js").replace("/*__ART__*/{}", json.dumps(art, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    return "\n" + read("grammar_motion.css"), "\n" + js


def one(path):
    doc = json.load(open(path, encoding="utf-8"))
    ch = doc.get("chapter")
    if not ch:
        return False
    rel = os.path.relpath(path, os.path.join(ROOT, "content")).replace("\\", "/")[:-5]
    course, strand, name = rel.split("/")

    # clips: numbered once, never renumbered
    clips, who = list(doc.get("clips", [])), list(doc.get("clip_who", []))
    who += ["E"] * (len(clips) - len(who))
    number = {(w, t): n for n, (w, t) in enumerate(zip(who, clips), 1)}
    keys, added = {}, 0
    for key, w, text in wanted(ch):
        if (w, text) not in number:
            clips.append(text); who.append(w); number[(w, text)] = len(clips); added += 1
        keys[key] = number[(w, text)]
    if clips != doc.get("clips") or who != doc.get("clip_who"):
        doc["clips"], doc["clip_who"] = clips, who
        json.dump(doc, open(path, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
        if added and "pending" not in doc.get("aud_ext", "pending"):
            print(f"   {rel}: {added} new clip(s) to record (2_audio.bat)")

    img = {}
    for si in range(1, len(ch["scenes"]) + 1):
        for ext in (".jpg", ".webp", ".png"):
            f = os.path.join(ROOT, "img", strand, course, name, f"{si}{ext}")
            if os.path.exists(f):
                img[f"s{si}"] = uri(f)
                break

    scene_pics = len(img)
    fig = (ch.get("rule") or {}).get("figure")   # the rule's own picture: img/<strand>/<course>/<img>
    if fig and fig.get("img"):
        f = os.path.join(ROOT, "img", strand, course, *fig["img"].split("/"))
        if os.path.exists(f):
            img["fig"] = uri(f)
        else:
            print(f"   {rel}: the rule's picture is missing: img/{strand}/{course}/{fig['img']} (the page is written without it)")

    code = str(doc.get("code") or "").strip()
    videos = [v for v in ([doc["video"]] if isinstance(doc.get("video"), str) else list(doc.get("video") or ())) if v]   # "video": the chapter's video on YouTube, shown as a link. "" is a placeholder: no link
    L = dict(ch, code=code, title=doc["title"], level=C["levels"].get(doc.get("level"), doc.get("level") or ""), videos=videos,
             speech=SPEECH.get(C["courses"][course]["lang"], "en-US"))
    base = C["media_base"].rstrip("/") + "/" + doc["aud_dir"].strip("/") + "/"
    seen = dict(doc, course=course, strand=strand, slug=name)   # the lesson as lib's title and description helpers expect it
    picture = next((f"img/{strand}/{course}/{name}/1{ext}" for ext in (".jpg", ".webp", ".png") if os.path.exists(os.path.join(ROOT, "img", strand, course, name, "1" + ext))), None)
    # One page per explanation language, so that a search in Vietnamese finds the chapter in Vietnamese: the chapter's own
    # page in its first language, and <course>/grammar/<lang>/<slug>.html for each of the others (README, "Search engines
    # and link previews"). They all name one another (hreflang, and the "Explanations in" links); online the language
    # menu opens the page of the language chosen, offline it redraws the page as before.
    langs = lib.explain_langs(seen)
    own = f"{course}/{strand}/{name}.html"
    pages = {k: own if i == 0 else lib.lang_url(seen, k) for i, k in enumerate(langs)}
    template = open(os.path.join(ROOT, "tools", "grammar_chapter.html"), encoding="utf-8").read()
    wm_css, wm_js = motion(ch, rel, strand, course, name, keys)   # nothing at all for a chapter without "motion": its page is unchanged
    has_pdf = os.path.exists(os.path.join(ROOT, course, strand, name + ".pdf"))   # the printable transcript, one for all the explanation languages
    made, total = 0, 0
    for k in langs or [None]:
        prel = pages.get(k, own)
        lang = k if k and k != langs[0] else None   # None: the chapter's own page, which opens in the visitor's last choice
        up = "../" * (prel.count("/") - own.count("/"))   # a page in its language's folder sits one level down
        top = "../" * prel.count("/")                      # from this page to the top of the site
        title = lib.chapter_title(seen, lang)
        meta = lib.meta(prel, title, lib.chapter_brief(seen, lang), picture, "article")   # for search engines and link previews
        if pages and lib.address(prel):   # every page names all of them, itself included; x-default: the chapter's own page
            meta += "".join(f'<link rel="alternate" hreflang="{x}" href="{html.escape(lib.address(pages[x]))}">\n' for x in langs)
            meta += f'<link rel="alternate" hreflang="x-default" href="{html.escape(lib.address(own))}">\n'
        here = ' aria-current="page"'
        links = ("<span>Explanations in</span>" + "".join(
            f'<a href="{top}{pages[x]}{"?lang=" + x if pages[x] == own else ""}" hreflang="{x}"{here if pages[x] == prel else ""}>{html.escape(lib.LANG_NAMES.get(x, x))}</a>'
            for x in langs)) if pages else ""
        page = (template
                .replace('href="../../assets/img/favicon.png"', f'href="{up}../../assets/img/favicon.png"')
                .replace('<a class="back" href="index.html"', f'<a class="back" href="{up}index.html"')
                .replace("__TITLE__", html.escape(title))
                .replace("__META__", meta)
                .replace("__LANGS__", links)
                .replace("__FONTS__", fonts(ch["langs"]))
                .replace("/*__MOTION_CSS__*/", wm_css)
                .replace("/*__MOTION_JS__*/", wm_js)
                .replace("/*__PDF__*/", "/*pdf*/{const a=el(\"a\",\"dl\",\"&#11015; Transcript (PDF)\");a.href=" + json.dumps(f"{up}{name}.pdf")   # between two marks: tools/offline.py takes it out of the one-file copy
                         + ";a.download=\"\";app.append(a)}/*pdf end*/" if has_pdf else "")
                .replace("/*__DATA__*/null", json.dumps(L, ensure_ascii=False).replace("</", "<\\/"))
                .replace("/*__KEYS__*/{}", json.dumps(keys))
                .replace('/*__CLIPS__*/{local:"",base:"",ext:"mp3?v=pending"}', json.dumps({"local": "", "base": base,   # no clip folder beside a chapter's page: it plays from R2, its one-file copy has them inside
                                                                                                  "ext": doc.get("aud_ext", "mp3?v=pending"),
                                                                                                  "single": f"{up}../single/{strand}__{name}.html",   # the Download button: the one-file copy made by 3_offline.bat
                                                                                                  "file": re.sub(r"[^A-Za-z0-9]+", "_", f"{code} {doc['title']}").strip("_") + ".html"}))
                .replace("/*__IMG__*/{}", json.dumps(img))
                .replace("/*__PAGE__*/null", json.dumps({"lang": lang, "pages": {x: top + pages[x] for x in langs}}) if pages else "null"))
        out = os.path.join(ROOT, *prel.split("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        old = open(out, encoding="utf-8").read() if os.path.exists(out) else None
        if page != old:
            open(out, "w", encoding="utf-8", newline="\n").write(page)
            made += 1
        total += len(page.encode("utf-8"))
    more = f" + {len(langs) - 1} language pages" if langs else ""
    print(f"  {rel:<44} {total / 1024 / max(1, len(langs)):5.0f} KB  {len(clips)} clips  {scene_pics}/{len(ch['scenes'])} pictures{' + rule picture' if 'fig' in img else ''}{' + word motion' if wm_js else ''}{more}" + ("" if made else "   (no change)"))
    return True


if __name__ == "__main__":
    picks = [a.replace("\\", "/").removesuffix(".json") for a in sys.argv[1:]]
    n = 0
    for dirpath, _, files in os.walk(os.path.join(ROOT, "content")):
        for f in sorted(files):
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, os.path.join(ROOT, "content")).replace("\\", "/")[:-5]
            if f.endswith(".json") and (not picks or rel in picks):
                n += one(p)
    print(f"{n} chapter(s). Next: preview.bat to look, 2_audio.bat to record, 3_offline.bat for the one-file copies.")
