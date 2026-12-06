"""One long recording of a word list, cut into the word clips its page plays. What split_words.bat runs.

    python -E tools/split_words.py                                              asks for everything
    python -E tools/split_words.py jap/fundamentals/numbers_0_10 "C:\\...\\take.wav"   the whole page, in page order
    python -E tools/split_words.py <lesson> <recording> --group 2               only the words of the page's second group
    python -E tools/split_words.py <lesson> <recording> --words 5-12            only words 5 to 12 (numbered in page order, as pitch.bat shows them)
    python -E tools/split_words.py <lesson> <recording> --gap 0.6               a pause of 0.6 s or more separates two words (see below)
    python -E tools/split_words.py <lesson> <recording> --dry                   only show where it would cut

For a recording made outside the audio tool: a group of words read in one go by another program (AivisSpeech) and
passed through the ElevenLabs voice changer, or read by a person. The words must be in page order, with a clear
pause between them: a second is plenty.

How it finds the words: it looks for the pauses in the sound (10 ms windows, 35 dB under the loudest part, at least
0.08 s long). It knows how many words there should be, so it takes that many stretches of sound, separated by the
longest pauses; a shorter pause is left inside its word (the little stop in hap-pyaku, in ip-pun). It prints the
shortest pause it cut at and the longest it kept: when the two are close, listen to the clips. With --gap it does not
count: every pause that long is a cut, and the number of pieces must then come out right.

Each piece is saved as the take of its word (media/elevenlabs-raw/<glossary_dir with _>/<name>) and leveled to the
course loudness into media/<glossary_dir>/<name>, exactly like a take made by `audio.py words`. A clip it replaces is
moved aside, not deleted (..._replaced_<date>), with the old take and its timing file. A word that had no clip yet gets
its file name written into the lesson file, as `audio.py words` would have.

Nothing is recorded and no ElevenLabs characters are used. Afterwards: listen on the page (preview.bat), check with
pitch.bat if it is Japanese, then `python -E tools\\audio.py upload <lesson>`. Do not ask the audio tool for a new take
of these words afterwards: it would replace them with ElevenLabs' own reading."""
import array
import datetime
import json
import math
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import audio as A

LEAD, TAIL = 0.05, 0.15          # seconds kept before and after a word
PAUSE_DB, PAUSE_MIN = 35, 0.08   # a pause: this many dB under the loudest part, at least this long
SPECK = 0.03                     # a stretch of sound shorter than this is a click, not a word
CLOSE_CALL = 0.6                 # warn when the longest pause kept is this near the shortest pause cut at


def sounds(path):
    """[(start, end)] of every stretch of sound in a recording, in seconds, and the recording's length"""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    a, w = array.array("h", pcm[:len(pcm) // 2 * 2]), 160   # 10 ms windows
    db = [20 * math.log10(max(1.0, math.sqrt(sum(x * x for x in a[i:i + w]) / w)) / 32768) for i in range(0, len(a) - w + 1, w)]
    if not db:
        sys.exit(f"ffmpeg could not read any sound from {path}")
    quiet, runs, first = max(db) - PAUSE_DB, [], None
    for i, x in enumerate(db + [-200.0]):
        if x >= quiet and first is None:
            first = i
        elif x < quiet and first is not None:
            runs.append([first * 0.01, i * 0.01])
            first = None
    joined = []
    for r in runs:   # a silence too short to be a pause belongs to the sound around it
        if joined and r[0] - joined[-1][1] < PAUSE_MIN:
            joined[-1][1] = r[1]
        else:
            joined.append(r)
    return [tuple(r) for r in joined if r[1] - r[0] >= SPECK], len(db) * 0.01


def pieces(runs, count, gap):
    """Groups the stretches of sound into `count` words. Returns ([(start, end)] per word, shortest pause cut at, longest pause kept)."""
    gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
    if gap is not None:
        cuts = [i for i, g in enumerate(gaps) if g >= gap]
        if len(cuts) != count - 1:
            listing = ", ".join(f"{g:.2f}" for g in sorted(gaps, reverse=True)[:count + 6])
            sys.exit(f"With --gap {gap} the recording falls into {len(cuts) + 1} piece(s), and {count} word(s) were expected.\n"
                     f"The pauses in it, longest first (seconds): {listing}\nChoose a --gap between two of these, or leave --gap out and let the tool count.")
    else:
        if len(runs) < count:
            sys.exit(f"Only {len(runs)} stretch(es) of sound were found, and {count} word(s) were expected.\n"
                     "Either the recording does not hold all these words, or two words have no pause between them. Use --group or --words to name the words it holds.")
        cuts = sorted(sorted(range(len(gaps)), key=lambda i: -gaps[i])[:count - 1])
    kept = [g for i, g in enumerate(gaps) if i not in cuts]
    out, a = [], 0
    for c in cuts + [len(runs) - 1]:
        out.append((runs[a][0], runs[c][1]))
        a = c + 1
    return out, min((gaps[i] for i in cuts), default=None), max(kept, default=0.0)


def chosen(doc, groups, span):
    """[(number in page order, group title, word dict)] of the words to fill"""
    every, n = [], 0
    for gi, g in enumerate(doc.get("groups", []), 1):
        for w in g.get("words", []):
            n += 1
            every.append((n, gi, g.get("title", ""), w))
    if groups:
        every = [x for x in every if x[1] in groups]
    if span:
        every = [x for x in every if span[0] <= x[0] <= span[1]]
    return [(n, title, w) for n, _, title, w in every]


def names(L, doc, todo):
    """The file each word's clip is saved under: the one it has, else the one `audio.py words` would give it. True when one was added."""
    numbered = L["course"] in ("jap", "kor") or doc.get("clip_names") == "number"
    every = [w for g in doc.get("groups", []) for w in g.get("words", [])]
    taken, added = {w["audio"].split("?")[0] for w in every if w.get("audio")}, False
    for n, _, w in todo:
        if w.get("audio"):
            continue
        name = next(f"{i:03d}.mp3" for i in range(n, 2000) if f"{i:03d}.mp3" not in taken) if numbered else A.word_file(w["fr"])
        taken.add(name)
        w["audio"], added = name, True
    return added


def run(L, src, groups, span, gap, dry):
    if L.get("type") != "words" or not L.get("glossary_dir"):
        sys.exit(f'{L["id"]}: this tool is for a word list with "glossary_dir" set (Fundamentals, Sounds, vocabulary lists)')
    if not os.path.isfile(src):
        sys.exit(f"no such recording: {src}")
    doc = json.load(open(L["file"], encoding="utf-8"))
    todo = chosen(doc, groups, span)
    if not todo:
        sys.exit("no words chosen: check --group and --words against the page")
    runs, length = sounds(src)
    cut, shortest, longest = pieces(runs, len(todo), gap)
    added = names(L, doc, todo)
    v, gd = A.VOICES[L["course"]], L["glossary_dir"].strip("/")
    media = lib.find("media/" + gd) or os.path.join(lib.ROOT, "media", *gd.split("/"))
    raw = os.path.join(lib.ROOT, "media", "elevenlabs-raw", gd.replace("/", "_"))
    print(f"\n{L['id']}: {len(todo)} word(s), recording of {length:.1f} s, {len(runs)} stretch(es) of sound")
    if len(todo) > 1:
        print(f"Shortest pause cut at: {shortest:.2f} s. Longest pause kept inside a word: {longest:.2f} s.")
        if longest >= CLOSE_CALL * shortest:
            print("  <<< These two are close: a word may have been cut in two, or two words joined. Listen to the clips.")
    print()
    bounds = []
    for i, (s, e) in enumerate(cut):   # a clip begins a little before its word and ends a little after, never past the middle of the pause
        lo = 0.0 if i == 0 else (cut[i - 1][1] + s) / 2
        hi = length if i == len(cut) - 1 else (e + cut[i + 1][0]) / 2
        bounds.append((max(lo, s - LEAD), min(hi, e + TAIL)))
    for (n, title, w), (s, e) in zip(todo, bounds):
        print(f"  {n:3d}  {w['audio'].split('?')[0]:<22} {s:7.2f} - {e:7.2f}  ({e - s:4.2f} s)  {w.get('fr', '')}")
    if dry:
        print("\n--dry: nothing was written.")
        return
    os.makedirs(media, exist_ok=True)
    os.makedirs(raw, exist_ok=True)
    aside = os.path.join(raw, "_replaced_" + datetime.datetime.now().strftime("%y%m%d-%H%M%S"))
    moved = 0
    for (n, title, w), (s, e) in zip(todo, bounds):
        name = w["audio"].split("?")[0]
        dest, take = os.path.join(media, name), os.path.join(raw, name)
        for old in (dest, take, take[:-4] + ".json"):   # the timing file of an ElevenLabs take would mislead the leveling: it goes aside too
            if os.path.exists(old):
                os.makedirs(aside, exist_ok=True)
                shutil.move(old, os.path.join(aside, ("clip_" if old == dest else "") + os.path.basename(old)))
                moved += old == dest
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-b:a", "320k", take], check=True)
        A.level(take, dest, v["lufs"], stereo=L["course"] == "eng")
    if added:
        open(L["file"], "w", encoding="utf-8", newline="\n").write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
        print("\nThe lesson file now names the clips of the words that had none.")
    print(f"\n{len(todo)} clip(s) written to {media}" + (f"\n{moved} clip(s) they replace were moved to {aside}" if moved else ""))
    print(f"Next: preview.bat to listen on the page" + (", pitch.bat to check the pitch" if L["course"] == "jap" else "") + f", then:  python -E tools\\audio.py upload {L['id']}")


def main():
    a = sys.argv[1:]
    flags = ("--group", "--words", "--gap", "--dry")
    plain, i = [], 0
    while i < len(a):
        if a[i] in ("--group", "--words", "--gap"):
            i += 1
            while i < len(a) and not a[i].startswith("--"):
                i += 1
            continue
        if a[i] not in flags:
            plain.append(a[i])
        i += 1

    def after(flag):
        if flag not in a:
            return []
        out = []
        for x in a[a.index(flag) + 1:]:
            if x.startswith("--"):
                break
            out.append(x)
        return out

    asked = not plain
    lesson = plain[0] if plain else input("Word list (for example jap/fundamentals/numbers_0_10): ").strip()
    if not lesson:
        return
    src = plain[1] if len(plain) > 1 else input("The recording (drag the file here): ").strip()
    src = src.strip().strip('"')
    if not src:
        return
    groups = [int(x) for x in after("--group") if x.isdigit()]
    span, gap = None, None
    if after("--words"):
        lo, _, hi = after("--words")[0].partition("-")
        span = (int(lo), int(hi or lo))
    if after("--gap"):
        gap = float(after("--gap")[0])
    L = A.get(lesson)
    if asked and not groups and not span:
        doc = json.load(open(L["file"], encoding="utf-8"))
        n = 0
        print()
        for gi, g in enumerate(doc.get("groups", []), 1):
            k = len(g.get("words", []))
            print(f"  group {gi}: words {n + 1}-{n + k}  {g.get('title', '')}")
            n += k
        which = input("Which words does the recording hold? Enter = all of them, a group number (2), or a range (5-12): ").strip()
        if "-" in which:
            lo, _, hi = which.partition("-")
            span = (int(lo), int(hi))
        elif which.isdigit():
            groups = [int(which)]
    run(L, src, groups, span, gap, "--dry" in a)


if __name__ == "__main__":
    main()
