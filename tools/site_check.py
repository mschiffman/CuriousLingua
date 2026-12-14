"""Site-wide checks, run by tools/check.py (4_check.bat) and shown at the top of _reports/status.md.

    python -E tools\\site_check.py        (these checks alone)

What it looks for, across every course:
  1. Grammar chapters with fewer pictures than scenes (img/grammar/<course>/<slug>/1.jpg ...).
  2. Grammar chapter pages written before their pictures were there: the page holds fewer pictures than the folder
     (the pictures are written into the page, so it needs 7_grammar.bat again).
  3. Lessons with no page, and lessons with a code (F13) whose short address page (f13.html) is missing.
  4. "related" lines that name a lesson that does not exist.
  5. Links and pictures in the pages (href, src) that point to a file that is not there, or is there under a
     different spelling of capitals: that works on this computer and breaks on the website.
It reads files and changes nothing. Standard library only.
"""
import os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

ROOT = lib.ROOT
SKIP = {".git", ".claude", ".build_cache", ".wrangler", "node_modules", "_archive", "_inbox", "_reports", "media", "tools", "content", "PODCAST", "single", "workflows"}
PIC = (".jpg", ".webp", ".png")
ATTR = re.compile(r'''(?<![\w:.@-])(?:href|src)\s*=\s*(["'])([^"'<>]{1,400})\1''')   # not :src="pic(b.src)", x-bind:src, data-src: those are filled in by the page's script
_dirs = {}


def names(folder):
    if folder not in _dirs:
        try:
            _dirs[folder] = set(os.listdir(folder))
        except OSError:
            _dirs[folder] = set()
    return _dirs[folder]


def exact(path):
    """"yes" when the file or folder is there, spelled exactly so; "case" when only the capitals differ; "no"."""
    rel = os.path.relpath(path, ROOT)
    if rel == ".":
        return "yes"
    if rel.startswith(".."):
        return "no"
    cur, state = ROOT, "yes"
    for part in rel.split(os.sep):
        have = names(cur)
        if part not in have:
            m = [x for x in have if x.lower() == part.lower()]
            if not m:
                return "no"
            part, state = m[0], "case"
        cur = os.path.join(cur, part)
    return state


def target(page, link):
    """The file a link in `page` points to, or None when it leaves the site or is written by a script."""
    link = link.strip()
    if not link or link[0] == "#" or "${" in link or "{" in link or "+" in link or "(" in link or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", link) or link.startswith("//"):
        return None
    path = urllib.parse.unquote(re.split(r"[?#]", link, maxsplit=1)[0])
    if not path:
        return None
    base = ROOT if path.startswith("/") else os.path.dirname(page)
    return os.path.normpath(os.path.join(base, path.lstrip("/")))


def found(path):
    """A link is good when it names a file, a folder with an index.html, or a page without its .html (the website adds it)."""
    best = "no"
    for p in (path, path + ".html", os.path.join(path, "index.html")):
        s = exact(p)
        if s == "yes" and (os.path.isfile(p) or p is not path):
            return "yes"
        if s == "yes" and os.path.isdir(p):
            continue   # a folder: only its index.html counts
        if s == "case":
            best = "case"
    return best


def chapters(all_lessons):
    nopic, stale = [], []
    for L in all_lessons:
        ch = L.get("chapter")
        if not isinstance(ch, dict):
            continue
        n = len(ch.get("scenes", ()))
        folder = os.path.join(ROOT, "img", L["strand"], L["course"], L["slug"])
        have = [i for i in range(1, n + 1) if any(os.path.exists(os.path.join(folder, f"{i}{x}")) for x in PIC)]
        miss = [str(i) for i in range(1, n + 1) if i not in have]
        show = os.path.relpath(folder, ROOT)
        if miss:
            nopic.append(f"- `{L['id']}` ({L.get('code', '')}): picture {', '.join(miss)} of {n} missing, expected in `{show}`")
        page = os.path.join(ROOT, *L["url"].split("/"))
        if have and os.path.exists(page):
            inpage = len(set(re.findall(r'"s(\d+)":\s*"data:image', open(page, encoding="utf-8", errors="ignore").read())))
            if inpage < len(have):
                stale.append(f"- `{L['id']}` ({L.get('code', '')}): the folder has {len(have)} pictures, the page shows {inpage}. Run `7_grammar.bat`")
    return nopic, stale


def pages(all_lessons):
    nopage, nocode, norel = [], [], []
    ids = {L["id"] for L in all_lessons}
    for L in all_lessons:
        if L.get("type") != "link" and not os.path.exists(os.path.join(ROOT, *L["url"].split("/"))):
            nopage.append(f"- `{L['id']}`: no page `{L['url']}` yet ({'7_grammar.bat' if isinstance(L.get('chapter'), dict) else 'preview.bat or 5_publish.bat'})")
        m = re.fullmatch(r"([A-Za-z][Xx]?)0*(\d+)", str(L.get("code") or "").strip())
        if m and not os.path.exists(os.path.join(ROOT, f"{m.group(1).lower()}{m.group(2)}.html")):
            nocode.append(f"- `{L['id']}`: no short address page `{m.group(1).lower()}{m.group(2)}.html` yet (preview.bat or 5_publish.bat)")
        rel = L.get("related") or []
        for r in ([rel] if isinstance(rel, str) else rel):
            if isinstance(r, str) and r.strip("/") not in ids:
                norel.append(f"- `{L['id']}`: \"related\" names `{r}`, which is not a lesson")
    return nopage, nocode, norel


def links():
    bad = {}   # (what is wrong, the missing file) -> the pages that point to it
    count = 0
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            if not f.lower().endswith(".html"):
                continue
            page = os.path.join(dirpath, f)
            count += 1
            try:
                text = open(page, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            seen = set()
            for _, link in ATTR.findall(text):
                t = target(page, link)
                if not t or t in seen:
                    continue
                seen.add(t)
                s = found(t)
                if s != "yes":
                    bad.setdefault((s, os.path.relpath(t, ROOT).replace("\\", "/")), []).append(os.path.relpath(page, ROOT).replace("\\", "/"))
    rows = []
    for (s, t), where in sorted(bad.items(), key=lambda kv: (-len(kv[1]), kv[0][1])):
        why = "is not there" if s == "no" else "is spelled with different capitals on disk (breaks on the website)"
        rows.append(f"- `{t}` {why}: linked from {len(where)} page(s), such as `{where[0]}`")
    return rows, count


def run():
    """(the lines for status.md, the one-line summary)."""
    all_lessons = lib.lessons()
    nopic, stale = chapters(all_lessons)
    nopage, nocode, norel = pages(all_lessons)
    broken, count = links()
    out = ["## Site-wide checks", ""]
    parts = (("Grammar chapters missing pictures", nopic), ("Grammar chapter pages written before their pictures", stale), ("Lessons with no page", nopage),
             ("Short address pages missing", nocode), ('"related" lines that name no lesson', norel), (f"Links and pictures that lead nowhere ({count} pages read)", broken))
    for title, rows in parts:
        if rows:
            out += [f"### {title}: {len(rows)}", ""] + rows[:150] + ([f"- ... and {len(rows) - 150} more"] if len(rows) > 150 else []) + [""]
    if not any(rows for _, rows in parts):
        out += [f"Nothing found: every chapter has its pictures, every lesson its page, and no link in {count} pages leads nowhere.", ""]
    line = f"Site-wide  {count:>4} pages   | chapters missing pictures {len(nopic):>3} | chapter pages to rewrite {len(stale):>3} | no page {len(nopage):>3} | no short address {len(nocode):>3} | related not found {len(norel):>3} | broken links {len(broken):>3}"
    return out, line


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    lines, summary = run()
    print("\n".join(lines))
    print(summary)
