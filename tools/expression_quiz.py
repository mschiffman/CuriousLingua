"""Writes the quiz of an expression page (type "cards") from a short draft, and checks the quiz of any expression page.

    python -E tools\\expression_quiz.py make eng/expressions/apology C:\\Users\\mschi\\Downloads\\apology_quiz.py
    python -E tools\\expression_quiz.py make eng/expressions/apology <draft> --replace    (the page already has a quiz)
    python -E tools\\expression_quiz.py check eng/expressions/apology
    python -E tools\\expression_quiz.py check eng                                        (every page of a course)

The quiz itself lives in the lesson file ("quiz", "quizTags"; the format is at the top of
assets/js/expression-quiz.js). The draft is only a quicker way to write it: each text is written once, with all its
languages side by side, and "make" spreads them into "tr". Keep the draft outside this folder and throw it away
afterwards: once the quiz is in the lesson file, that file is the quiz, and later changes are made there.

The draft is a Python file that defines QUIZ (the questions), and may define TAGS (the page's "quizTags") and REVIEW
(a sentence added to the lesson's "review" line, saying what nobody has checked yet). A text in several languages is
a tuple: the first item, then one per explanation language of the page, in the order of its "langs", leaving out the
first and "en". On an English course page ("langs": ["my", "en", "es", "fr", "hi", "vi"]) that is
(first, es, fr, hi, vi). The first item of "my" (the scene) is in Burmese; the first item of a note is in English,
and the English view shows it as it is. A wrong option or a decoy is a tag, or (tag, (note, es, fr, hi, vi)):

    REVIEW = "The quiz's Burmese scene lines are drafts: check them."
    QUIZ = [
     {"type": "match", "cards": ["Sorry!", "Excuse me.", "My mistake."]},   # a card's text without its <span> tags
     {"type": "say", "scene": "🍽️ At a restaurant · You want the waiter to come over.",
      "my": ("စားသောက်ဆိုင်မှာ စားပွဲထိုးကို ခေါ်ချင်တယ်။", "En un restaurante, …", "Au restaurant, …", "…", "…"),
      "answer": "Excuse me.",
      "wrong": {"Sorry!": ("moment", ("Sorry is for after a mistake.", "Sorry es …", "Sorry se dit …", "…", "…")),
                "Sorry to keep you waiting.": "meaning"}},
    ]
    TAGS = {"size": {"my": "Match the size: …", "es": "…", "fr": "…", "hi": "…", "vi": "…"}}

"note" (on a judge question) is written like "my". "make" writes nothing when the check finds a problem.

"check" lists what would go wrong on the page, in every language of its menu:
  a question that points at a phrase that is not a card; an unknown tag; a match with fewer than 2 or more than
  6 pairs, or two right-hand texts that are the same in one language; a scene, note, wrong option or decoy with no
  translation in a language of the menu; and, in English (an English course page), Burmese left in a card's note or
  in the quiz, with no "en" text to replace it.
Exit code 1 when there is a problem.
"""
import glob, json, os, re, runpy, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BURMESE = re.compile("[\u1000-\u109f]")
TAGS_BUILT_IN = {"time", "moment", "register", "literal", "reply", "meaning", "words"}   # TAG_BASE in expression-quiz.js


def lesson_path(name):
    """eng/expressions/apology, or a path to the .json"""
    if name.endswith(".json") and os.path.exists(name):
        return name
    return os.path.join(ROOT, "content", *name.replace("\\", "/").split("/")) + ".json"


def others(L):
    """The languages a draft's tuples carry after their first item."""
    langs = L.get("langs") or []
    return [k for k in langs[1:] if k != "en"]


# ---- make

def convert(q, langs):
    base, tr = {}, {k: {} for k in langs}
    for key, v in q.items():
        if key in ("my", "note", "cue") and isinstance(v, tuple):
            base[key] = v[0]
            for k, t in zip(langs, v[1:], strict=True):
                tr[k][key] = t
        elif key in ("wrong", "decoys"):
            base[key] = {}
            for opt, w in v.items():
                if isinstance(w, str):
                    base[key][opt] = w
                    continue
                tag, texts = w
                base[key][opt] = [tag, texts[0]]
                for k, t in zip(langs, texts[1:], strict=True):
                    tr[k].setdefault(key, {})[opt] = t
        else:
            base[key] = v
    tr = {k: v for k, v in tr.items() if v}
    if tr:
        base["tr"] = tr
    return base


def make(name, draft, replace):
    f = lesson_path(name)
    src = open(f, encoding="utf-8").read()
    L = json.loads(src)
    if L.get("type") != "cards":
        sys.exit(f"{name}: not an expression page")
    if "quiz" in L and not replace:
        sys.exit(f"{name} already has a quiz: add --replace to write over it")
    spec = runpy.run_path(draft)
    langs = others(L)
    try:
        quiz = [convert(q, langs) for q in spec["QUIZ"]]
    except ValueError as err:   # a tuple with too few or too many languages
        sys.exit(f"{draft}: a text does not have one item per language (first, {', '.join(langs)}): {err}")
    review = L.get("review") or ""
    if spec.get("REVIEW") and spec["REVIEW"] not in review:   # not twice when a quiz is written again
        review = f'{review} {spec["REVIEW"]}'.strip()
    out = {}
    for k, v in L.items():   # "review" goes after "order", where the other lessons keep it
        if k in ("review", "quiz", "quizTags"):
            continue
        out[k] = v
        if k == "order" and review:
            out["review"] = review
    if review and "review" not in out:
        out["review"] = review
    out["quiz"] = quiz
    tags = spec.get("TAGS") or (L.get("quizTags") if replace else None)
    if tags:
        out["quizTags"] = tags
    problems = check(out)
    if problems:
        print("\n".join(problems))
        sys.exit(f"{name}: nothing written ({len(problems)} problems)")
    text = json.dumps(out, ensure_ascii=False, indent=1) + ("\n" if src.endswith("\n") else "")
    open(f, "w", encoding="utf-8", newline="").write(text)
    if open(f, encoding="utf-8").read() != text:
        sys.exit(f"{f}: the file read back is not what was written")
    print(f"{name}: {len(quiz)} questions written and checked. Rebuild the page (preview.bat) and try it at #quiz.")


# ---- check

def check(L):
    out = []
    langs = L.get("langs") or []
    first = langs[0] if langs else None
    menu = langs[1:]
    cards = {}   # phrase -> (meaning, note, {lang: [...]})
    for cat in L.get("categories", []):
        for c in cat["cards"]:
            more = c[-1] if isinstance(c[-1], dict) else {}
            # a question names a card by its text without tags, as the page does: "The bill, please." for
            # "<span class=gray>The bill</span>, please."
            cards[re.sub(r"<[^>]*>", "", c[0])] = (c[1], c[2] if len(c) > 2 and isinstance(c[2], str) else "", more)
    english = "en" in menu and first == "my"   # the English view of a page written for Burmese speakers
    if english:
        for p, (_, note, more) in cards.items():
            if BURMESE.search(note) and not (more.get("en") or [None, None])[1]:
                out.append(f'card "{p}": its note is in Burmese and has no English ("en": ["", "<note>"])')
    tags = TAGS_BUILT_IN | set(L.get("quizTags") or {})
    for k, v in (L.get("quizTags") or {}).items():
        if isinstance(v, dict):
            for lang in langs:
                if lang not in v and not (lang == "en" and not BURMESE.search(v.get(first, ""))):
                    out.append(f'quizTags "{k}": no text in {lang}')

    def tag_of(v):
        return v[0] if isinstance(v, list) else v

    for i, q in enumerate(L.get("quiz") or []):
        where = f"quiz[{i}] ({q.get('type')})"
        tr = q.get("tr") or {}
        need = q.get("cards", []) + list(q.get("pairs", {})) + [q[k] for k in ("answer", "prompt", "phrase") if k in q]
        out += [f'{where}: "{p}" is not a card on this page' for p in need if p not in cards]
        for kind in ("wrong", "decoys"):
            for opt, v in (q.get(kind) or {}).items():
                if tag_of(v) not in tags:
                    out.append(f'{where}: unknown tag "{tag_of(v)}"')
        if q.get("type") == "judge" and q.get("tag") not in tags:
            out.append(f'{where}: unknown tag "{q.get("tag")}"')
        if q.get("type") in ("say", "reply") and not q.get("wrong"):
            out.append(f"{where}: needs at least one wrong option")
        if q.get("type") == "match":
            n = len(q.get("cards") or q.get("pairs") or [])
            if not 2 <= n <= 6:
                out.append(f"{where}: a match needs 2 to 6 pairs, not {n}")
            if "cards" in q:
                for lang in langs:
                    if lang == "en" and english:
                        continue   # left out of the English view
                    right = []
                    for p in q["cards"]:
                        if p in cards:
                            meaning, _, more = cards[p]
                            right.append(meaning if lang == first else (more.get(lang) or [meaning])[0] or meaning)
                    if len(set(right)) < len(right):
                        out.append(f"{where}: two cards have the same meaning in {lang}")
        # every text of the question, in every language of the menu
        for lang in menu:
            t = tr.get(lang) or {}
            texts = [("my", q.get("my")), ("note", q.get("note"))]
            if not q.get("scene"):
                texts.append(("cue", q.get("cue")))
            for key, text in texts:
                if not text or t.get(key):
                    continue
                if lang == "en" and english:
                    if key != "my" and BURMESE.search(text):   # the English view leaves the scene line out
                        out.append(f"{where}: its {key} is in Burmese, with no English in tr.en")
                elif key != "cue" or BURMESE.search(text):
                    out.append(f"{where}: no {key} in {lang}")
            for kind in ("wrong", "decoys"):
                for opt, v in (q.get(kind) or {}).items():
                    if not isinstance(v, list) or len(v) < 2 or (t.get(kind) or {}).get(opt):
                        continue
                    if lang == "en" and english:
                        if BURMESE.search(v[1]):
                            out.append(f'{where}: the note on "{opt}" is in Burmese, with no English in tr.en')
                    else:
                        out.append(f'{where}: the note on "{opt}" has no {lang}')
    return out


def check_all(target):
    files = [lesson_path(target)] if os.path.exists(lesson_path(target)) else sorted(
        glob.glob(os.path.join(ROOT, "content", *target.replace("\\", "/").split("/"), "**", "*.json"), recursive=True))
    bad = 0
    for f in files:
        L = json.load(open(f, encoding="utf-8"))
        if L.get("type") != "cards" or L.get("retired") or not L.get("quiz"):
            continue
        name = os.path.relpath(f, os.path.join(ROOT, "content")).replace("\\", "/")[:-5]
        if name.startswith(".."):   # a file outside content\
            name = f
        problems = check(L)
        print(f"{name}: {len(L['quiz'])} questions, " + (f"{len(problems)} problems" if problems else "OK"))
        for p in problems:
            print("   " + p)
        bad += bool(problems)
    if not files:
        sys.exit(f"nothing found for {target}")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "make":
        make(a[1], a[2], "--replace" in a)
    elif len(a) == 2 and a[0] == "check":
        sys.exit(1 if check_all(a[1]) else 0)
    else:
        print(__doc__)   # on stdout, which is UTF-8: Windows' stderr garbles the Burmese of the example
        sys.exit(2)
