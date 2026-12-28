"""Builds the offline single-file copy of lesson pages: one .html with the styles, scripts, fonts,
pictures and audio inside. Open it on the tablet from the file manager ("Open with" a browser).

    python tools/offline.py --changed           every lesson whose copy is missing or out of date, in the courses given away
    python tools/offline.py all                 every lesson of those courses
    python tools/offline.py fr/expressions/greetings eng/reading/2.7_clean
    python tools/offline.py eng/reading         a whole strand (or a whole course: eng, fr)
    add --upload or --no-upload to answer the upload question beforehand
    add --keep to copy what was built into your own folder of copies ("singles_dir" in site.json), one folder per
    language (FRENCH, JAPANESE ...), and open it. What my_single.bat does.

Output: <course>/single/<strand>__<slug>.html (not in git).
A course with "offline_give": true in site.json (English) is given away: --changed and all build that course only, and
its copies are then sent to the audio storage (R2, offline/<course>/...), after a yes. assets/data/offline.json lists what
is online there; the build gives every listed lesson a "Download for offline use" button. Another course's copies are
made only when it is named, and stay on this computer.
A game page ("type": "game") gets two things: its clips, small, in <course>/<strand>/<slug>_audio/ beside
the page (which plays them before the online ones), and a one-file copy in <course>/single/ like every other
lesson, with its scripts and clips inside. A grammar chapter gets only the one-file copy: its page plays from R2.
Audio comes from media/ (the local copy). English is shrunk to 96 kbps mono (cached in
.build_cache/); French, Japanese and every shadowing page are embedded exactly as recorded.
Clips that are not on disk are left out and reported: those buttons stay silent offline.
"""
import base64, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, build

sys.stdout.reconfigure(encoding="utf-8")
ROOT, C = lib.ROOT, lib.cfg()
MIME = {".m4a": "audio/mp4", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".woff2": "font/woff2"}
BURMESE = re.compile("[က-႟]")


def uri(path, data=None):
    data = data if data is not None else open(path, "rb").read()
    return f"data:{MIME[os.path.splitext(path)[1].lower()]};base64," + base64.b64encode(data).decode()


def small(path):
    """96 kbps mono copy of an English clip, cached; the original if that would not be smaller."""
    cache = os.path.join(ROOT, ".build_cache")
    os.makedirs(cache, exist_ok=True)
    st = os.stat(path)
    out = os.path.join(cache, hashlib.md5(f"v2|{path}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest() + ".mp3")
    if not os.path.exists(out):
        # The English clips are the same voice on both channels. A plain "-ac 1" adds the two together, which made
        # the copy about 3 dB louder than the clip and clipped its peaks; averaging them keeps the level as recorded.
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", "pan=mono|c0=0.5*c0+0.5*c1", "-b:a", "96k", out])
        if r.returncode:
            return open(path, "rb").read()
    data = open(out, "rb").read()
    return data if len(data) < st.st_size else open(path, "rb").read()


def fonts(css, families):
    """Keeps only the @font-face blocks a page needs and embeds their files."""
    def face(m):
        block = m.group(0)
        fam = re.search(r'font-family:\s*"?([^;"}]+)', block).group(1).strip()
        if fam not in families:
            return ""
        return re.sub(r'url\("?\.\./fonts/([^")]+)"?\)', lambda u: f'url({uri(os.path.join(ROOT, "assets", "fonts", u.group(1)))})', block)
    return re.sub(r"@font-face\s*\{[^}]*\}", face, css)


def icon(src):
    """The site's icon, written into the page: an offline copy cannot load a separate file."""
    data = uri(os.path.join(ROOT, "assets", "img", "favicon.png"))
    return re.sub(r'<link rel="icon"[^>]*>', lambda m: f'<link rel="icon" type="image/png" href="{data}">', src)


def one(L):
    page =os.path.join(ROOT, *L["url"].split("/"))
    src = open(page, encoding="utf-8").read()
    here = os.path.dirname(page)
    r = "../" * L["url"].count("/")
    fam = {"Playfair Display", "Roboto", "Space Mono"} if L.get("type") == "cards" else {"Fraunces", "Atkinson Hyperlegible"}
    if BURMESE.search(src):
        fam.add("Noto Sans Myanmar")

    def style(m):
        css = open(os.path.normpath(os.path.join(here, m.group(1).split("?")[0])), encoding="utf-8").read()
        return "<style>" + fonts(css, fam) + "</style>"
    src = re.sub(r'<link rel="stylesheet" href="([^"]+)">', style, src)
    src = icon(src)
    src = re.sub(r'\s*<a [^>]*data-offline-copy[^>]*>.*?</a>', "", src, flags=re.S)   # the copy does not offer itself (and so does not change when its own tag does)

    embed, missing, full = {}, [], L["course"] != "eng" or L.get("type") == "shadow" or bool(L.get("audio_file"))
    aud = L.get("aud_dir") or ""
    base = aud if aud.startswith("http") else C["media_base"] + aud
    if not lib.pending(L):
        for n, _ in lib.clips(L):
            f = lib.clip_file(L, n)
            if f and os.path.exists(f):
                embed[f"{base}{n:02d}.{L.get('aud_ext', 'mp3')}"] = uri(f, None if full else small(f))
            else:
                missing.append(n)
        for p in L.get("pages", []):   # a story's page clips (p01.mp3 ...), played by Play page
            if p.get("audio"):
                f = os.path.join(lib.media_dir(L), p["audio"] + ".mp3")
                if os.path.exists(f):
                    embed[f"{base}{p['audio']}.{L.get('aud_ext', 'mp3')}"] = uri(f, None if full else small(f))
                else:
                    missing.append(p["audio"])
    if L.get("slow_dir") and L.get("slow_ext") and "pending" not in L["slow_ext"]:   # a shadowing lesson's slow, clear takes, as recorded
        split = {c.get("clip") or c["n"] for c in L.get("chunks", []) if c.get("te")}   # clips that also have a phrase-by-phrase take
        for n in sorted({c.get("clip") or c["n"] for c in L.get("chunks", [])}):
            for name in ([] if L.get("echo_only") else [f"{n:02d}"]) + ([f"echo/{n:02d}"] if n in split else []):   # "echo_only": no one-flow takes
                f = lib.find(f"media/{L['slow_dir']}{name}.mp3")
                if f:
                    embed[f"{C['media_base']}{L['slow_dir']}{name}.{L['slow_ext']}"] = uri(f)
                else:
                    missing.append(f"slow {name}")
    ver = "?v=" + L["audio_ver"] if L.get("audio_ver") else ""   # the page asks for the recording and glossary clips with this tag
    if L.get("audio_file"):
        f = lib.find("media/" + L["audio_file"])
        if f:
            embed[C["media_base"] + L["audio_file"] + ver] = uri(f)
        else:
            missing.append(L["audio_file"])
    named = [w for g in L.get("groups", []) for w in g.get("words", []) if w.get("audio")] + [p for s in L.get("slides", []) for p in s.get("spots", []) if p.get("audio")]
    named += [{"audio": p[k]} for s in L.get("slides", []) for p in s.get("spots", []) for k in ("sentence_audio", "ask_audio") if p.get(k)]   # a hotspot's example sentences and Quiz questions
    for g in L.get("glossary", []) + [{"audio": x} for x in dict.fromkeys(w["audio"] for w in named)]:   # word lists and hotspot pictures play named files too
        name = g.get("audio") or g["word"]
        name = name if "." in name else name + ".mp3"
        f = lib.find("media/" + L.get("glossary_dir", "") + name)
        if f:
            embed[C["media_base"] + L.get("glossary_dir", "") + name + ver] = uri(f)
        else:
            missing.append(name)
    noimg = 0
    for rel in lib.images(L):
        f = lib.find(rel)
        if f:
            embed[r + rel] = uri(f)
        else:
            noimg += 1

    def script(m):
        code = open(os.path.normpath(os.path.join(here, m.group(1).split("?")[0])), encoding="utf-8").read()
        return "<script>" + code.replace("</script", "<\\/script") + "</script>"
    src = re.sub(r'<script(?: defer)? src="[^"]*assets/vendor/[^"]+"></script>\n?', "", src)   # GSAP stays online only: motion.js then does nothing
    src = re.sub(r'<script(?: defer)? src="([^"]+)"></script>', script, src)
    src = src.replace("<body ", "<body data-offline ", 1)
    src = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n<script>const EMBED=" + json.dumps(embed) + ";</script>", src, count=1)
    out = os.path.join(ROOT, L["course"], "single", f"{L['strand']}__{L['slug']}.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write(src)
    note = []
    if lib.pending(L):
        note.append("no audio yet")
    if missing:
        note.append(f"{len(missing)} clip(s) not on disk")
    if noimg:
        note.append(f"{noimg} picture(s) not on disk")
    print(f"  {L['id']:<46} {os.path.getsize(out) / 1048576:5.1f} MB  {'full-quality audio' if full else '96 kbps audio'}" + ("   <<< " + ", ".join(note) if note else ""))


def game_dir(L):
    return os.path.join(ROOT, L["course"], L["strand"], L["slug"] + "_audio")


def single_file(L):
    return os.path.join(ROOT, L["course"], "single", f"{L['strand']}__{L['slug']}.html")


def game(L):
    """A game page is hand-made, so nothing is embedded in it. Its clips are copied, small (96 kbps mono),
    into <slug>_audio beside the page, and the page plays those first: it then has its voice without internet.
    A grammar chapter gets no such folder: its page plays from R2, and its one-file copy is enough offline."""
    beside = not L.get("chapter")
    dest = game_dir(L)
    if beside:
        os.makedirs(dest, exist_ok=True)
    want, missing, inside = set(), [], {}
    for n, _ in lib.clips(L):
        f = lib.clip_file(L, n)
        if f and os.path.exists(f):
            data = small(f)
            inside[n] = uri(f"{n:02d}.mp3", data)
            if beside:
                want.add(f"{n:02d}.mp3")
                open(os.path.join(dest, f"{n:02d}.mp3"), "wb").write(data)
        else:
            missing.append(n)
    if beside:
        for old in os.listdir(dest):   # clips the game no longer has
            if old.endswith(".mp3") and old not in want:
                os.remove(os.path.join(dest, old))
        size = sum(os.path.getsize(os.path.join(dest, x)) for x in want)
        print(f"  {L['id']:<46} {size / 1048576:5.1f} MB  {len(want)} clips beside the page, 96 kbps" + (f"   <<< {len(missing)} clip(s) not on disk" if missing else ""))
    elif missing:
        print(f"  {L['id']:<46} <<< {len(missing)} clip(s) not on disk")

    # The same game as ONE file, like the other offline lessons: the scripts it loads and its clips are written
    # into the page. The link to Google Fonts is dropped (the device's own fonts are used) and so is the Back button.
    page = os.path.join(ROOT, *L["url"].split("/"))
    src = open(page, encoding="utf-8").read()

    def script(m):
        code = open(os.path.join(os.path.dirname(page), m.group(1)), encoding="utf-8").read()
        return "<script>" + code.replace("</script", "<\\/script") + "</script>"
    src = re.sub(r'<script src="([^":]+)"></script>', script, src)
    src = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n?', "", src)
    src = icon(src)
    src = re.sub(r'\s*<a class="back".*?</a>', "", src, flags=re.S)
    src = re.sub(r"/\*pdf\*/.*?/\*pdf end\*/", "", src, flags=re.S)   # a chapter's Transcript button: the PDF is not beside the copy
    src = src.replace("<body>", "<body data-offline>\n<script>window.GAME_CLIPS=" + json.dumps(inside) + ";</script>", 1)
    out = single_file(L)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write(src)
    print(f"  {L['id']:<46} {os.path.getsize(out) / 1048576:5.1f} MB  one file: {os.path.relpath(out, ROOT)}")


def stale(L):
    if L.get("type") == "game":
        one_file, page = single_file(L), os.path.join(ROOT, *L["url"].split("/"))
        if not os.path.exists(one_file) or os.path.getmtime(page) > os.path.getmtime(one_file):
            return True
        if L.get("chapter"):   # no folder beside the page: a clip newer than the one-file copy
            t = os.path.getmtime(one_file)
            return any(f and os.path.exists(f) and os.path.getmtime(f) > t for f in (lib.clip_file(L, n) for n, _ in lib.clips(L)))
        pairs = [(lib.clip_file(L, n), os.path.join(game_dir(L), f"{n:02d}.mp3")) for n, _ in lib.clips(L)]
        return any(f and os.path.exists(f) and (not os.path.exists(o) or os.path.getmtime(f) > os.path.getmtime(o)) for f, o in pairs)
    out = os.path.join(ROOT, L["course"], "single", f"{L['strand']}__{L['slug']}.html")
    if not os.path.exists(out):
        return True
    t = os.path.getmtime(out)
    files = [L["file"]] + [f for f in (lib.clip_file(L, n) for n, _ in lib.clips(L)) if f] + [f for f in (lib.find(x) for x in lib.images(L)) if f]
    return any(os.path.exists(f) and os.path.getmtime(f) > t for f in files)


GIVEN = [k for k, c in C["courses"].items() if c.get("offline_give")]   # the courses whose copies are given away
LIST = os.path.join(ROOT, "assets", "data", "offline.json")


def give(answer=None):
    """Sends the copies of the courses given away to the audio storage, where a page's Download button fetches them, and
    writes assets/data/offline.json: what is online there now. Only new and changed files are sent. It asks first
    (answer: True or False says it beforehand). A grammar chapter is left out: its page has its own copy, on the site."""
    mine = {}
    for L in lib.lessons():
        f = single_file(L)
        if L["course"] in GIVEN and not L.get("chapter") and os.path.exists(f):
            mine[f"offline/{L['course']}/{L['strand']}__{L['slug']}.html"] = (L["id"], f)
    if not mine:
        return
    try:
        import audio
        s3 = audio.r2()   # first: it sets up the certificates, which must happen before boto3 is loaded (else: "maximum recursion depth exceeded")
        from boto3.s3.transfer import TransferConfig
    except Exception as err:   # no keys, or boto3 is not installed
        print(f"upload skipped: could not open the storage ({type(err).__name__}: {err})")
        return
    online = {}
    for course in GIVEN:
        for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=audio.BUCKET, Prefix=f"offline/{course}/"):
            online.update({o["Key"]: (o["ETag"].strip('"'), o["Size"]) for o in pg.get("Contents", [])})
    md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
    sums = {k: md5(f) for k, (_, f) in mine.items()}
    todo = [k for k in mine if online.get(k, ("",))[0] != sums[k]]
    if todo:
        size = sum(os.path.getsize(mine[k][1]) for k in todo) / 1048576
        if answer is None and not (sys.stdin and sys.stdin.isatty()):   # run from a window with nobody to ask (lesson_app.bat)
            print(f"{len(todo)} offline file(s), {size:.0f} MB, are new or changed and not uploaded yet: run 3_offline.bat to send them")
            answer = False
        if answer is None:
            answer = input(f"{len(todo)} offline file(s), {size:.0f} MB, are new or changed. Upload them, so their pages can offer them? (Y/N) ").strip().lower().startswith("y")
        if answer:
            one_piece = TransferConfig(multipart_threshold=5 * 1024 ** 3)   # sent whole: the storage's tag is then the file's checksum, which is how a changed file is told
            for i, k in enumerate(todo, 1):
                s3.upload_file(mine[k][1], audio.BUCKET, k, Config=one_piece, ExtraArgs={
                    "ContentType": "text/html; charset=utf-8", "ContentDisposition": f'attachment; filename="{k.rsplit("/", 1)[1]}"'})
                online[k] = (sums[k], os.path.getsize(mine[k][1]))
                print(f"  sent {i}/{len(todo)}  {k}")
        else:
            print("not uploaded: the pages go on offering the copies that are online now")
    listed = {mine[k][0]: {"v": online[k][0][:10], "bytes": online[k][1]} for k in sorted(mine) if k in online}
    old = json.load(open(LIST, encoding="utf-8")) if os.path.exists(LIST) else {}
    if listed != old:
        open(LIST, "w", encoding="utf-8", newline="\n").write(json.dumps(listed, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"offline copies online: {len(listed)} of {len(mine)} (assets/data/offline.json). 5_publish.bat puts the buttons on the site.")


def keep(lessons):
    """Copies the copies just built into "singles_dir" (site.json), in a folder named after the language, and opens it."""
    import shutil
    root = C.get("singles_dir")
    if not root or not os.path.isdir(root):
        print(f'not copied: "singles_dir" in site.json is {root or "not set"}' + (", which is not there" if root else ""))
        return
    last = None
    for L in lessons:
        f = single_file(L)
        if os.path.exists(f):
            last = os.path.join(root, C["courses"][L["course"]]["name"].upper())
            os.makedirs(last, exist_ok=True)
            shutil.copy2(f, os.path.join(last, os.path.basename(f)))
            print(f"  copied to {os.path.join(last, os.path.basename(f))}")
    if last and hasattr(os, "startfile"):
        os.startfile(last)


def main():
    args = [a.replace("\\", "/").strip("/") for a in sys.argv[1:]]
    answer = True if "--upload" in args else False if "--no-upload" in args else None
    kept = "--keep" in args
    args = [a for a in args if a not in ("--upload", "--no-upload", "--keep")]
    if not args:
        sys.exit(__doc__)
    build.main()   # the copies are made from freshly built pages
    todo = [L for L in lib.lessons() if L["course"] in C["courses"] and L["strand"] in C["courses"][L["course"]]["strands"]
            and L.get("type") not in ("page", "link") and (L.get("type") != "game" or L.get("clips"))]   # hand-made pages: only a game with recordings has something to copy
    if args == ["--changed"]:
        todo = [L for L in todo if L["course"] in GIVEN and stale(L)]
    elif args == ["all"]:
        todo = [L for L in todo if L["course"] in GIVEN]
    else:
        todo = [L for L in todo if any(L["id"] == a or L["id"].startswith(a + "/") for a in args)]
    if not todo:
        print("nothing to build")
    for L in todo:
        game(L) if L.get("type") == "game" else one(L)
    if todo:
        print(f"{len(todo)} offline file(s) written")
    if kept:
        keep(todo)
    give(answer)
    build.main()   # so the pages link to the copies that are online


if __name__ == "__main__":
    main()
