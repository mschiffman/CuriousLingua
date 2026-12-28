"""Vowel check: where your own recording of a word puts its vowel, beside the reference recording of the same word.
What vowel.bat runs. The sister of pitch.bat: that one compares melodies, this one compares vowel colour.

    python -E tools/vowel.py                 asks for the sound
    python -E tools/vowel.py ae              every word of the /æ/ practice page
    python -E tools/vowel.py ae --only 4 12  only words 4 and 12
    python -E tools/vowel.py ae --ref-only   the reference recordings alone (a map of the sound, before you record)

The sound is the folder name of a practice page in LANGUAGES\\eng\\enunciation: the plain vowels ae, i, ii, u, aa, o,
aw, uh, uu, er, e. (The diphthongs ei, ai, oi, ou, au, ea, ia, ua are refused for now: see DIPH_READY below.) The words, in page order, are read from that page. The reference
recordings are the page's own clips in LANGUAGES\media\eng\enunciation\<sound>\ (01.m4a, 02.m4a ...), read where
they are: nothing is downloaded, and they are never copied into anything that is published. (Only if a clip is not
there is it fetched once from the page's own address into _reports/vowel/_ref/<sound>/, which is not in git.)

Your recordings go in media/my_voice/<sound>/ (media is not in git either), in one of two ways:
    take.wav            ONE recording of all the page's words, in page order, a clear pause between them (a second
                        is plenty). It is cut at the pauses, as split_words.bat does.
    01.wav, 02.wav ...  or bad.wav, bag.wav ...: one file per word, by number or by the word itself.
Any sound format ffmpeg reads will do (wav, m4a, mp3). A word's own file wins over the take, so a single word can be
done again without reading the whole list.

What it measures. A vowel's colour is in its first three resonances (formants F1, F2, F3). The tool finds the vowel
of the word (the loudest voiced stretch, listening above 500 Hz so that an m, n or l beside it is not taken for it)
and takes the formants there (for a diphthong: near its start and near its end). Two voices cannot be compared in Hz,
because mouths differ: a smaller mouth raises all three formants together. So each vowel is placed by the intervals
between its own formants, in semitones, as pitch.bat does for melody: from F1 up to F3 says how close the vowel is,
from F2 up to F3 how far back. A bigger or smaller mouth moves all three and leaves the intervals alone, and no other
recording of the speaker is needed, so it works from the first word. (With three words or more of yours, your F3 is
taken over the whole page, which is steadier. The reference stays word by word: its words are read by several people.)

The chart is a vowel chart: front on the left, close at the top. Orange: the reference. Blue: you. The cross is the
centre of the reference recordings of this sound and the oval is where most of them fall.
"off by" is how far your vowel is from that centre, in semitones (for a diphthong, the worse of its start and its end).
It is judged against the reference's own spread, because the reference words do not all land on one spot either
(several readers, different consonants around the vowel): "alike" is as near the centre as three quarters of the
reference words, "listen" is further out than nine in ten of them. For scale, measured on the reference clips: the
centres of /æ/ and /e/ are about 4.5 apart, /e/ and /ɪ/ 7.5, /ɪ/ and /iː/ 6.5, and a single reference word is
typically 2 to 3 from its own centre. So one word proves little; the whole page says more. A high voice can measure a
little more open than it is: trust "Over all the words" and the odd ones out. With four words or more, a word of
yours that sits apart from your other words is marked "unlike your other words", whatever the reference says.
A measure the tool doubts (formants where no vowel has them) is shown with a ? and is not judged.
The ear decides, and the dictionary recording is the judge.

The report is _reports/vowel/<sound>/index.html, with both recordings to play for every word.
Nothing is recorded with ElevenLabs, nothing is uploaded and no lesson file is changed.

Needs: pip install praat-parselmouth matplotlib      and ffmpeg on the PATH (as pitch.bat does)."""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
    import parselmouth
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse
except ImportError as err:
    sys.exit(f"{err}\nInstall what this tool needs:  pip install praat-parselmouth matplotlib")

# the private practice pages (the old LANGUAGES site); set LANGUAGES_DIR to use another copy
LANGUAGES = os.environ.get("LANGUAGES_DIR", r"C:\Users\mschi\OneDrive\Desktop\LANGUAGES")
PAGES = os.path.join(LANGUAGES, "eng", "enunciation")
REFS = os.path.join(LANGUAGES, "media", "eng", "enunciation")      # the reference clips: <sound>/01.m4a ...
MONO = {"e": "e", "ae": "æ", "i": "ɪ", "ii": "iː", "u": "ʌ", "aa": "ɑː", "o": "ɒ", "aw": "ɔː", "uh": "ʊ", "uu": "uː", "er": "ɜː"}
DIPH = {"ei": "eɪ", "ai": "aɪ", "oi": "ɔɪ", "ou": "əʊ", "au": "aʊ", "ea": "eə", "ia": "ɪə", "ua": "ʊə"}
DIPH_READY = False                # the two-point measure of a diphthong scatters too widely on the reference clips (27 Dec 2026): refused until it is steady
SOUND_EXT = (".wav", ".m4a", ".mp3", ".ogg", ".flac", ".aac", ".wma", ".webm")
FLOOR, CEILING = 60, 500          # Hz: the range in which a voice's pitch is looked for
HIGH_VOICE = 155                  # Hz: above this middle pitch the formants are looked for up to 5500 Hz, else 5000
DROP_MONO, DROP_DIPH = 4.0, 8.0   # dB under the word's loudest moment that still counts as its vowel
CLOSE, FAR = 3.5, 5.0             # semitones from the reference centre: <= CLOSE alike, > FAR listen. Used when the page has fewer than
                                  # 8 measured reference words; otherwise the reference's own spread sets them (never under these halves)
NUDGE = 3.0                       # semitones: a difference this big on one axis gets a word of advice
ODD = 3.5                         # semitones: a word of yours this far from your other words is the odd one out
BAND = (500, 4000)                # Hz: the vowel is looked for where this band is loudest
SANE = ((240, 1150), (700, 2900), (1900, 3700))   # Hz: where F1, F2 and F3 of a spoken vowel can be; outside, the measure is doubted
PAUSE_DB, PAUSE_MIN = 35.0, 0.08  # a take is cut at stretches this far under its loudest part, at least this long (s)


# ---- the practice page -------------------------------------------------------------------------------------------

def page(sound):
    """([(number, word, ipa)], address of the reference clips) of a practice page"""
    path = os.path.join(PAGES, sound, "index.html")
    if not os.path.exists(path):
        sys.exit(f"no practice page {path}\n(set LANGUAGES_DIR if the LANGUAGES folder has moved)")
    text = open(path, encoding="utf-8").read()
    words = []
    for n, cell in re.findall(r"""playAudio\(['"]audio(\d+)['"]\)"[^>]*>(.*?)</td>""", text, re.S):
        cell = html.unescape(re.sub(r"<[^>]+>", " ", cell)).strip()
        m = re.match(r"(.+?)\s*(/[^/]+/)?\s*$", cell)
        words.append((int(n), m.group(1).strip(), (m.group(2) or "").strip()))
    base = re.search(r"""audioBase\s*=\s*["']([^"']+)["']""", text)
    ext = re.search(r"""padStart\(2,\s*["']0["']\)\s*\+\s*["'](\.\w+)["']""", text)
    if not words or not base:
        sys.exit(f"{path}: no word list or no audioBase found; this page is not laid out like the vowel pages")
    return sorted(words), base.group(1), (ext.group(1) if ext else ".m4a")


def fetch(sound, base, ext, n, home):
    """the reference clip of word n: the local one, else downloaded once; None if it cannot be had"""
    for folder in (sound, (MONO | DIPH).get(sound, sound)):        # one folder is named in IPA (eɪ)
        d = os.path.join(REFS, folder)
        for f in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
            if os.path.splitext(f)[0] == f"{n:02d}" and f.lower().endswith(SOUND_EXT):
                return os.path.join(d, f)
    dest = os.path.join(home, f"{n:02d}{ext}")
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return dest
    try:
        req = urllib.request.Request(f"{base}{n:02d}{ext}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        open(dest, "wb").write(data)
        return dest
    except (urllib.error.URLError, OSError) as err:
        print(f"  {n:02d}  no reference: {base}{n:02d}{ext} ({err})")
        return None


# ---- sound -------------------------------------------------------------------------------------------------------

def load(path):
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ac", "1", "-ar", "22050", wav], check=True)
        return parselmouth.Sound(wav)


def interval(low, high):
    """semitones from one formant up to another"""
    return 12 * float(np.log2(high / low))


def measure(snd, diph):
    """The stressed vowel of a one-word recording: {"dur": seconds, "f0": Hz, "pts": [(F1, F2, F3), ...], "xy": [(back, close), ...]}
    with one point for a plain vowel and two (start, end) for a diphthong; None when no vowel is found."""
    step = 0.005
    pitch = snd.to_pitch_ac(time_step=step, pitch_floor=FLOOR, pitch_ceiling=CEILING)
    # loudness above 500 Hz only: the hum of an m, n, l or v beside the vowel is below that, the vowel is not
    inten = parselmouth.praat.call(snd, "Filter (pass Hann band)", BAND[0], BAND[1], 100).to_intensity(minimum_pitch=100, time_step=step)
    t, db = inten.xs(), inten.values[0]
    voiced = np.array([not np.isnan(pitch.get_value_at_time(x)) for x in t])
    if voiced.sum() < 4:
        return None
    voiced = np.convolve(voiced, np.ones(7), "same") > 0       # a short vowel is not voiced from end to end: allow 15 ms either side
    k = int(np.argmax(np.where(voiced, db, -np.inf)))
    floor = db[k] - (DROP_DIPH if diph else DROP_MONO)
    a = b = k
    while a > 0 and voiced[a - 1] and db[a - 1] >= floor:
        a -= 1
    while b < len(t) - 1 and voiced[b + 1] and db[b + 1] >= floor:
        b += 1
    if t[b] - t[a] < 0.02:
        return None
    hz = pitch.selected_array["frequency"]
    f0 = float(np.median(hz[hz > 0]))
    if diph:
        spans = [(0.15, 0.35), (0.65, 0.85)]
        lo, hi = a, b
    else:                       # the heart of the vowel: the frames around the loudest moment, not the l, m or n beside it
        lo = hi = k
        for near in (2.0, 3.0, DROP_MONO):
            while lo > a and db[lo - 1] >= db[k] - near:
                lo -= 1
            while hi < b and db[hi + 1] >= db[k] - near:
                hi += 1
            if t[hi] - t[lo] >= 0.025:
                break
        spans = [(0.0, 1.0)]
    first = 5500 if f0 > HIGH_VOICE else 5000
    best = None
    for top in (first, 10500 - first, 5250, 4750, 5750):       # a formant can be missed or doubled at one setting: try the next
        formant = snd.to_formant_burg(time_step=step, max_number_of_formants=5, maximum_formant=top, window_length=0.025, pre_emphasis_from=50)
        pts = []
        for s0, s1 in spans:
            xs = np.linspace(t[lo] + s0 * (t[hi] - t[lo]), t[lo] + s1 * (t[hi] - t[lo]), 9)
            got = [[formant.get_value_at_time(i, x) for x in xs] for i in (1, 2, 3)]
            pts.append(tuple(float(np.nanmedian(g)) if not np.all(np.isnan(g)) else float("nan") for g in got))
        if any(np.isnan(v) for p in pts for v in p):
            continue
        sane = all(SANE[0][0] <= f1 <= SANE[0][1] and SANE[1][0] <= f2 <= SANE[1][1] and SANE[2][0] <= f3 <= SANE[2][1] and f2 - f1 >= 200 and f3 - f2 >= 250
                   for f1, f2, f3 in pts)
        if best is None:
            best = (pts, sane)
        if sane:
            best = (pts, True)
            break
    if best is None:
        return None
    pts, sane = best
    return {"dur": float(t[b] - t[a]), "f0": f0, "pts": pts, "sure": sane, "xy": [(interval(f2, f3), interval(f1, f3)) for f1, f2, f3 in pts]}


def cut(take, count, dest):
    """One recording of `count` words, cut at its longest pauses into dest/NN.wav; returns {number: file} (numbers 1..count)."""
    snd = load(take)
    inten = snd.to_intensity(minimum_pitch=100, time_step=0.01)
    t, db = inten.xs(), inten.values[0]
    loud = db > db.max() - PAUSE_DB
    runs, start = [], None            # stretches of sound
    for i, on in enumerate(loud):
        if on and start is None:
            start = i
        if start is not None and (not on or i == len(loud) - 1):
            runs.append([t[start], t[i]])
            start = None
    merged = []                       # a pause shorter than PAUSE_MIN is inside a word
    for r in runs:
        if merged and r[0] - merged[-1][1] < PAUSE_MIN:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    merged = [r for r in merged if r[1] - r[0] >= 0.05]      # a click is not a word
    if len(merged) < count:
        sys.exit(f"{take}: {len(merged)} stretches of sound found, but the page has {count} words. Leave a clear pause between the words, "
                 f"or record the missing words as their own files.")
    while len(merged) > count:        # too many pieces: the shortest pause is inside a word
        gaps = [merged[i + 1][0] - merged[i][1] for i in range(len(merged) - 1)]
        i = int(np.argmin(gaps))
        merged[i][1] = merged.pop(i + 1)[1]
    gaps = [merged[i + 1][0] - merged[i][1] for i in range(len(merged) - 1)]
    if gaps:
        print(f"  take cut into {count} words; shortest pause cut at: {min(gaps):.2f} s" + ("  <<< short: check the clips" if min(gaps) < 0.25 else ""))
    out = {}
    for i, (a, b) in enumerate(merged, 1):
        out[i] = os.path.join(dest, f"mine_{i:02d}.wav")
        snd.extract_part(max(0, a - 0.08), min(snd.xmax, b + 0.12)).save(out[i], "WAV")
    return out


def mine(sound, words, home):
    """{number: file} of your recordings of this sound's words"""
    d = os.path.join(ROOT, "media", "my_voice", sound)
    os.makedirs(d, exist_ok=True)
    files = {os.path.splitext(f)[0].lower(): os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(SOUND_EXT)}
    out = {}
    if "take" in files:
        print(f"Your take: {files['take']}")
        out.update({words[i - 1][0]: f for i, f in cut(files["take"], len(words), home).items()})
    for n, word, _ in words:
        for name in (f"{n:02d}", str(n), word.lower(), word.lower().replace(" ", "_")):
            if name in files:
                out[n] = files[name]
                break
    return out, d


# ---- the report --------------------------------------------------------------------------------------------------

def chart(dest, rows, diph, centre, reach):
    fig, ax = plt.subplots(figsize=(7.4, 5.6), dpi=110)
    if centre is not None:
        ax.add_patch(Ellipse(centre[0], 2 * reach, 2 * reach, fc="#d9480f", alpha=0.07, ec="#d9480f", lw=0.8, ls=":"))
        ax.plot(*centre[0], "+", color="#d9480f", ms=14, mew=1.6)
    for r in rows:
        for who, colour, mark in (("ref", "#d9480f", "o"), ("mine", "#1f6feb", "s")):
            m = r[who]
            if not m:
                continue
            xy = m["xy"]
            ax.plot(xy[0][0], xy[0][1], mark, color=colour, ms=6 if who == "mine" else 4.5, alpha=0.95 if who == "mine" else 0.55, mfc=colour if m["sure"] else "none")
            if diph:
                ax.annotate("", xy=xy[1], xytext=xy[0], arrowprops=dict(arrowstyle="->", color=colour, lw=1.3 if who == "mine" else 0.8, alpha=0.8 if who == "mine" else 0.4))
            ax.annotate(r["word"] + ("" if m["sure"] else " ?"), xy[0], xytext=(5, 4), textcoords="offset points", fontsize=8 if who == "mine" else 6.5, color=colour,
                        alpha=1 if who == "mine" else 0.7)
    ax.set_aspect("equal", adjustable="datalim")
    ax.plot([], [], "o", color="#d9480f", label="reference")
    ax.plot([], [], "s", color="#1f6feb", label="you")
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.set_xlabel("front  <-                F2 up to F3 (semitones)                ->  back", fontsize=8)
    ax.set_ylabel("open  <-        F1 up to F3 (semitones)        ->  close", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.margins(0.18)
    ax.grid(color="#eee", lw=0.6)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(pad=0.6)
    fig.savefig(dest)
    plt.close(fig)


def advice(dx, dy):
    """what to change, from where your vowel sits against the reference (dx: further back, dy: closer)"""
    say = []
    if abs(dy) > NUDGE:
        say.append("too close: open the mouth more" if dy > 0 else "too open: close the mouth a little")
    if abs(dx) > NUDGE:
        say.append("too far back: tongue forward" if dx > 0 else "too far forward: tongue back")
    return "; ".join(say)


PAGE = """<!doctype html><meta charset="utf-8"><title>Vowel: {sound}</title>
<style>body{{font:15px/1.45 system-ui,sans-serif;margin:24px;color:#222;max-width:1100px}}
h1{{font-size:20px;margin:0 0 4px}} p{{margin:4px 0;color:#555}} table{{border-collapse:collapse;margin-top:14px;width:100%}}
td,th{{border-top:1px solid #ddd;padding:7px 10px;vertical-align:middle;text-align:left}} th{{font-size:12px;color:#666}}
.n{{color:#888}} .w{{font-size:17px}} .ipa{{color:#777}} audio{{height:30px;width:200px;display:block;margin:2px 0}}
.s{{font-weight:600;padding:2px 8px;border-radius:10px;white-space:nowrap}} .ok{{background:#e6f4ea;color:#1e7b34}} .mid{{background:#fff4d6;color:#8a6100}}
.far{{background:#fde7e4;color:#b3261e}} .doubt{{background:#eee;color:#666}} small{{color:#777}}</style>
<h1>Vowel check: /{ipa}/ <small>({sound})</small></h1>
<p>A vowel chart: front on the left, close at the top. Orange: the reference recordings. Blue: you. The cross is the centre of the reference; the oval is where nine in ten of its words fall.{arrows}</p>
<p><b>off by</b> is how far your vowel is from that centre, in semitones. On this page: up to {close:.1f} is alike (three quarters of the reference words are that near), over {far:.1f} means listen. One word proves little; the whole page says more. The ear decides.</p>
{note}<p><img src="chart.png?{stamp}" width="740" alt=""></p>
<table><tr><th>#</th><th>Word</th><th>off by</th><th>What to try</th><th>Formants (F1, F2 Hz)</th><th>Listen</th></tr>
{rows}</table>"""


def run(sound, only, ref_only):
    if sound not in MONO and sound not in DIPH:
        sys.exit(f'"{sound}" is not a vowel page this tool can measure. It measures a word\'s stressed vowel: '
                 + ", ".join(list(MONO) + list(DIPH)) + ".\n(schwa, the consonants and the word endings are for the ear.)")
    diph = sound in DIPH
    if diph and not DIPH_READY:
        sys.exit(f'/{DIPH[sound]}/ is a diphthong, and this tool is not ready for those: on the reference clips themselves its measure of where a diphthong\n'
                 "starts and ends is not steady enough to judge anyone by. The plain vowels work: " + ", ".join(MONO) + ".")
    words, base, ext = page(sound)
    home = os.path.join(ROOT, "_reports", "vowel", sound)
    cache = os.path.join(ROOT, "_reports", "vowel", "_ref", sound)
    os.makedirs(home, exist_ok=True)
    os.makedirs(cache, exist_ok=True)
    print(f"Reference: {os.path.join(REFS, sound)}" if os.path.isdir(os.path.join(REFS, sound)) or os.path.isdir(os.path.join(REFS, (MONO | DIPH)[sound]))
          else f"Reference: no folder for this sound in {REFS}; trying {base}")
    got, folder = ({}, os.path.join(ROOT, "media", "my_voice", sound)) if ref_only else mine(sound, words, home)
    if not got and not ref_only:
        print(f"No recording of yours yet in {folder}\n(take.wav for the whole list, or 01.wav, 02.wav ... ; see the top of tools\\vowel.py). Showing the reference alone.")
    rows, flagged = [], []
    for n, word, ipa in words:
        if only and n not in only:
            continue
        r = {"n": n, "word": word, "ipa": ipa, "ref": None, "mine": None, "ref_file": "", "mine_file": ""}
        src = fetch(sound, base, ext, n, cache)
        for who, path in (("ref", src), ("mine", got.get(n))):
            if not path:
                continue
            try:
                r[who] = measure(load(path), diph)
            except subprocess.CalledProcessError:
                print(f"  {n:02d}  ffmpeg could not read {path}")
                continue
            name = f"{who}_{n:02d}{os.path.splitext(path)[1].lower()}"      # a copy beside the report, so the page can play it
            if os.path.abspath(path) != os.path.abspath(os.path.join(home, name)):
                shutil.copyfile(path, os.path.join(home, name))
            r[who + "_file"] = name
            if r[who] is None:
                print(f"  {n:02d}  no vowel found in {path}")
        rows.append(r)
    if not rows:
        sys.exit("no such word")
    yours = [r["mine"] for r in rows if r["mine"]]
    if len(yours) >= 3:      # one mouth made all of your words: its own F3 over the page is steadier than each word's
        f3 = float(np.median([p[2] for m in yours for p in m["pts"]]))
        for m in yours:
            m["xy"] = [(interval(f2, f3), interval(f1, f3)) for f1, f2, _ in m["pts"]]
    refs = np.array([r["ref"]["xy"] for r in rows if r["ref"] and r["ref"]["sure"]])      # word x (start[, end]) x (back, close)
    centre, close, far = None, CLOSE, FAR
    if len(refs):
        centre = np.median(refs, axis=0)
        spread = np.hypot(*(refs - centre).T).max(axis=0)                 # each reference word's own distance from the centre
        if len(refs) >= 8:
            close, far = max(CLOSE / 2, float(np.percentile(spread, 75))), max(FAR / 2, float(np.percentile(spread, 90)))
            far = max(far, close + 0.5)
    sure = [m for m in yours if m["sure"]]
    own = np.median(np.array([m["xy"] for m in sure]), axis=0) if len(sure) >= 4 else None      # where your vowel usually is (start and end)
    out_rows = []
    for r in rows:
        d, tip, kind, m = None, "", "", r["mine"]
        if m and centre is not None:
            d = float(np.hypot(*(np.array(m["xy"]) - centre).T).max())
            if not m["sure"]:
                kind, tip = "doubt", "the measure is doubted: listen, or record it again"
            else:
                kind = "ok" if d <= close else "mid" if d <= far else "far"
                if kind == "far":
                    tip = advice(*(np.array(m["xy"][0]) - centre[0]))
                if own is not None and float(np.hypot(*(np.array(m["xy"]) - own).T).max()) > ODD:
                    tip = (tip + "; " if tip else "") + "unlike your other words"
                    kind = "far" if kind == "far" else "mid"
                if kind == "far" or "unlike" in tip:
                    flagged.append(r["word"])
        mark = "<<< listen" if kind == "far" or "unlike" in tip else "?" if kind == "doubt" else ""
        print(f"  {r['n']:02d}  {'' if d is None else format(d, '4.1f'):>4}  {mark:<10}  {r['word']}  {tip}")

        def hz(x):
            return "" if not x else " &rarr; ".join(f"{p[0]:.0f}, {p[1]:.0f}" for p in x["pts"]) + ("" if x["sure"] else " ?")

        badge = "" if d is None else '<span class="s %s">%s</span>' % (kind, "?" if kind == "doubt" else format(d, ".1f"))
        out_rows.append(
            f'<tr><td class="n">{r["n"]:02d}</td><td><span class="w">{html.escape(r["word"])}</span> <span class="ipa">{html.escape(r["ipa"])}</span></td>'
            f'<td>{badge}</td><td>{html.escape(tip)}</td>'
            f'<td><small>ref</small> {hz(r["ref"])}<br><small>you</small> {hz(r["mine"])}</td><td>'
            + (f'<small>reference</small><audio controls preload="none" src="{r["ref_file"]}"></audio>' if r["ref_file"] else "<small>no reference</small>")
            + (f'<small>you</small><audio controls preload="none" src="{r["mine_file"]}"></audio>' if r["mine_file"] else "") + "</td></tr>")
    chart(os.path.join(home, "chart.png"), rows, diph, centre, far)
    note = "" if got else f"<p><b>The reference alone.</b> Put your recordings in <code>{html.escape(folder)}</code> and run this again.</p>"
    if centre is not None and len(sure) >= 3:
        tip = advice(*(np.median(np.array([m["xy"][0] for m in sure]), axis=0) - centre[0]))
        note += f"<p><b>Over all the words:</b> {html.escape(tip) if tip else 'your vowel sits where the reference does.'}</p>"
        print("\nOver all the words: " + (tip or "your vowel sits where the reference does."))
    out = os.path.join(home, "index.html")
    open(out, "w", encoding="utf-8").write(PAGE.format(
        sound=sound, ipa=(MONO | DIPH)[sound], close=close, far=far, note=note, rows="\n".join(out_rows), stamp=int(os.path.getmtime(os.path.join(home, "chart.png"))),
        arrows=" An arrow runs from where the diphthong starts to where it ends." if diph else ""))
    if got:
        print("Words to listen to: " + (", ".join(flagged) if flagged else f"none over {far:.1f}"))
    print(f"Report: {out}")
    return out


def main():
    a = sys.argv[1:]
    sound = next((x for x in a if not x.startswith("-") and not x.isdigit()), "")
    if not sound:
        sound = input("Sound (the page's folder name, for example ae, i, ii, u, ei): ").strip()
    if not sound:
        return
    only = []
    if "--only" in a:
        for x in a[a.index("--only") + 1:]:
            if not x.isdigit():
                break
            only.append(int(x))
    out = run(sound.lower().strip("/\\"), only, "--ref-only" in a)
    if "--open" in a and hasattr(os, "startfile"):
        os.startfile(out)


if __name__ == "__main__":
    main()
