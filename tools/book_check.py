"""Checks that the grammar chapters do not carry sentences from a reference book.

    python -E tools\\book_check.py "C:\\Users\\mschi\\Downloads\\Raymond Murphy.pdf"
    python -E tools\\book_check.py book.pdf eng/grammar/g026_may_and_might eng/grammar/g027_may_might_future
    python -E tools\\book_check.py book.pdf eng                 (one course)

The book is a .pdf or a .txt that stays OUTSIDE this folder: this folder is public on GitHub, so the book and
its text never go in it. A .pdf is read with pdftotext if it is installed, otherwise with pypdf (pip install pypdf).

A sentence is reported when 7 or more words in a row are also in the book, or when 5 or more in a row are and they
make up most of the sentence (80%). It looks at every sentence of a chapter: the scene lines, the examples in the
rule (in English, or the chapter's first language), the tables, the mistakes, the exercises with their answer
filled in, the quiz and the Speak lines.

Two lists come out for each chapter:
  to rewrite   rule, table, mistake, exercise, quiz: change the sentence, nothing else is touched
  recorded     scene and Speak lines: changing one means recording it again, and its video no longer matches

A short match is often ordinary English ("Do you have a car?"). Read the list; do not rewrite blindly.
Exit code 1 when there is anything in "to rewrite", so a session can stop on it.
"""
import glob, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 4   # the size of the word groups the index is built from


def book_text(path):
    if path.lower().endswith(".txt"):
        return open(path, encoding="utf-8", errors="ignore").read()
    if shutil.which("pdftotext"):
        return subprocess.run(["pdftotext", path, "-"], capture_output=True).stdout.decode("utf-8", "ignore")
    try:
        import pypdf
    except ImportError:
        sys.exit("To read a .pdf, install pdftotext or run:  pip install pypdf   (or give the book as a .txt file)")
    return "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(path).pages)


def words(s):
    return re.findall(r"[a-zà-ÿ0-9']+", s.lower().replace("’", "'").replace("‘", "'"))


def plain(s):
    return s.replace("[[", "").replace("]]", "")


def sentences(ch):
    """(kind, sentence) for everything a learner reads or hears in a chapter"""
    out = []
    for s in ch.get("scenes", []):
        for l in s["lines"]:
            out.append(("scene", plain(l.get("text", ""))))
    pts = ch.get("rule", {}).get("points", {})
    lang = "en" if "en" in pts else next(iter(pts), None)
    for x in pts.get(lang, []):
        out += [("rule", p) for p in re.split(r"(?<=[.?!])\s+|:\s", plain(x))]
    for t in ch.get("rule", {}).get("tables", []):
        out += [("table", plain(c)) for r in t["rows"] for c in r]
    out += [("mistake", plain(m["right"])) for m in ch.get("mistakes", [])]
    for p in ch.get("practice", []):
        for it in p.get("items", []):
            if "s" not in it:
                continue
            s = it["s"]
            if it.get("answers"):
                s = s.replace("___", it["answers"][0])
            elif "options" in it:
                s = s.replace("___", it["options"][it["answer"]])
            elif "labels" in p:
                s = s.replace("___", p["labels"][it["answer"]])
            out.append((p["type"], re.sub(r"\s*\([^)]*\)", "", s)))
    out += [("quiz", q["s"].replace("___", q["options"][q["answer"]])) for q in ch.get("quiz", [])]
    for s in ch.get("speak", []):
        out.append(("speak", plain(s if isinstance(s, str) else s.get("text", ""))))
    return out


def main():
    args = [a.replace("\\", "/").removesuffix(".json") for a in sys.argv[1:]]
    if not args:
        sys.exit(__doc__)
    book = words(book_text(sys.argv[1]).replace("ﬁ", "fi").replace("ﬂ", "fl"))
    if len(book) < 1000:
        sys.exit("Could not read the book: " + sys.argv[1])
    pos = {}
    for i in range(len(book) - N + 1):
        pos.setdefault(tuple(book[i:i + N]), []).append(i)

    def match(s):
        w = words(s)
        best, at = 0, 0
        for i in range(len(w) - N + 1):
            for p in pos.get(tuple(w[i:i + N]), ())[:200]:
                k = N
                while i + k < len(w) and p + k < len(book) and w[i + k] == book[p + k]:
                    k += 1
                if k > best:
                    best, at = k, i
        if best >= 7 or (best >= 5 and best / len(w) >= 0.8):
            return " ".join(w[at:at + best])

    picks = args[1:]
    rewrite = recorded = chapters = 0
    for f in sorted(glob.glob(os.path.join(ROOT, "content", "*", "*", "*.json"))):
        rel = os.path.relpath(f, os.path.join(ROOT, "content")).replace("\\", "/")[:-5]
        if picks and not any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in picks):
            continue
        ch = json.load(open(f, encoding="utf-8")).get("chapter")
        if not ch:
            continue
        chapters += 1
        found = [(k, s, m) for k, s in sentences(ch) for m in [match(s)] if m]
        a = [x for x in found if x[0] not in ("scene", "speak")]
        b = [x for x in found if x[0] in ("scene", "speak")]
        rewrite += len(a)
        recorded += len(b)
        if found:
            print(f"\n{rel}")
            for title, group in (("to rewrite", a), ("recorded", b)):
                for k, s, m in group:
                    print(f"  {title:<10} {k:<8} {s}\n  {'':<19} [{m}]")
    print(f"\n{chapters} chapters checked. To rewrite: {rewrite}. Recorded lines that match: {recorded}.")
    sys.exit(1 if rewrite else 0)


if __name__ == "__main__":
    main()
