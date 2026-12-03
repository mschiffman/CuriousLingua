"""A Korean lesson's recorded clips, beside the same lines read by Supertonic. What kor_check.bat runs.

    python -E tools/kor_check.py                                    asks for the lesson, or a sentence
    python -E tools/kor_check.py kor/speaking/k016_first_meeting    every line of the lesson
    python -E tools/kor_check.py <lesson> --only 4 12               only clips 4 and 12
    python -E tools/kor_check.py <lesson> --voice M1                another Supertonic voice (M1-M5, F1-F5)
    python -E tools/kor_check.py --say "만나서 반가워요"              hear one sentence, no lesson

For each line the report has two players: the lesson's clip (the ElevenLabs take) and the same Hangul read by
Supertonic, a voice made in Korea by Supertone that runs on this computer. Listen to both; "Both" plays one after
the other. It is a check by ear: where the two disagree (a linked consonant, a tensed one, a number read the other
way), look the word up. It does not say which of the two is right. Korean has no pitch accent, so no curves are drawn.

Supertonic's reading is brought to the loudness of the Korean clips ("lufs" in assets/data/voices.json), so the two
can be compared without touching the volume.

The report is _reports/kor_check/<course>-<slug>/index.html.
Nothing is recorded with ElevenLabs and no lesson file is changed.

Needs: pip install supertonic      (kor_check.bat installs it on the first run), and ffmpeg on the PATH (as the audio tools do).
The first run downloads the voice model, about 400 MB, into your user folder (.cache\\supertonic3), not into this one."""
import html
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_VOICE = "F1"     # the Supertonic voice used as the reference
SPEED = 1.0              # 1.0 = Supertonic's normal pace
HANGUL = re.compile(r"[가-힣]")
WARNED = False            # the "could not level" note is printed once


def get(lid):
    lid = lid.replace("\\", "/").strip("/")
    for L in lib.lessons():
        if L["id"] == lid:
            return L
    sys.exit(f"no lesson {lid} (expected course/strand/slug)")


def lines(L):
    """[(label, who, what the page shows, what the voice reads, the clip's path or None)]"""
    out = []
    if L.get("type") in ("words", "hotspots"):   # named files in glossary_dir
        items = [w for g in L.get("groups", []) for w in g.get("words", [])] + [p for s in L.get("slides", []) for p in s.get("spots", [])]
        for i, w in enumerate(items, 1):
            said = w.get("say") or w.get("ipa") or ""
            clip = lib.find(f"media/{L.get('glossary_dir', '')}{w['audio']}") if w.get("audio") else None
            out.append((i, "", w.get("fr", ""), lib.spoken(said), clip))
        return out
    if L.get("type") == "dialogue":
        for sec in L["sections"]:
            for l in sec["lines"]:
                shown = l.get("rom") or l.get("romaji") or l.get("text") or ""
                said = l.get("say") or l.get("hangul") or l.get("text") or ""
                out.append((l["n"], L.get("speakers", {}).get(l.get("who"), l.get("who", "")), lib.spoken(shown), lib.spoken(said), lib.clip_file(L, l["n"])))
        return out
    cards = [c for cat in L.get("categories", []) for c in cat["cards"]] if L.get("type") == "cards" else []
    for n, text in lib.clips(L):
        shown = cards[n - 1][0] if cards and n <= len(cards) else ""
        out.append((n, "", lib.spoken(shown), lib.spoken(text), lib.clip_file(L, n)))
    return out


# ---- Supertonic ------------------------------------------------------------------------------------------------

def engine(voice):
    """(the engine, the voice style); the first call downloads the model"""
    try:
        from supertonic import TTS
    except ImportError as err:
        sys.exit(f"{err}\nInstall what this tool needs:  pip install supertonic")
    home = os.path.join(os.path.expanduser("~"), ".cache", "supertonic3")
    if not os.path.isdir(os.path.join(home, "onnx")):
        print("First run: downloading the Supertonic voice model (about 400 MB). This happens once.")
    try:
        tts = TTS()
    except Exception as err:
        sys.exit(f"Supertonic could not start: {err}")
    names = sorted(tts.voice_style_names)
    if voice not in names:
        sys.exit(f'Supertonic has no voice "{voice}". It has: ' + ", ".join(names))
    return tts, tts.get_voice_style(voice)


def target():
    """the loudness of the Korean course's clips, in LUFS"""
    try:
        return float(json.load(open(os.path.join(lib.ROOT, "assets", "data", "voices.json"), encoding="utf-8"))["kor"]["lufs"])
    except (OSError, KeyError, ValueError):
        return -16.0


def measure(path, chain):
    """(integrated loudness in LUFS, highest peak in dB) of a sound file after a filter chain"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", chain + ",volumedetect,ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    peak = re.findall(r"max_volume:\s+(-?[\d.]+) dB", r.stderr)
    return (float(loud[-1]) if loud else -70.0), (float(peak[-1]) if peak else 0.0)


def level(raw, dest, want):
    """Writes `raw` to `dest` at the loudness of the lesson clips: measure, then apply the gain (as tools/audio.py does).
    A word too short to measure is raised until its peak is just under full scale."""
    loud, peak = measure(raw, "anull")
    gain = want - loud if loud > -50 else -1.0 - peak
    chain = f"volume={gain:.2f}dB,alimiter=limit=0.891:level=false"
    if loud > -50:
        for _ in range(3):   # the limiter shaves some loudness off; correct for it
            got = measure(raw, chain)[0]
            if abs(got - want) < 0.3:
                break
            gain += want - got
            chain = f"volume={gain:.2f}dB,alimiter=limit=0.891:level=false"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain, dest], check=True)


def read_aloud(tts, style, text, dest):
    global WARNED
    wav, _ = tts.synthesize(text, voice_style=style, lang="ko", speed=SPEED)
    raw = dest[:-4] + "_raw.wav"
    tts.save_audio(wav, raw)
    try:
        level(raw, dest, target())
        os.remove(raw)
    except (OSError, subprocess.CalledProcessError) as err:   # no ffmpeg: keep Supertonic's own volume
        os.replace(raw, dest)
        if not WARNED:
            print(f"  (could not level the reference, so it keeps Supertonic's own volume: {err})")
            WARNED = True


# ---- the report ------------------------------------------------------------------------------------------------

PAGE = """<!doctype html><meta charset="utf-8"><title>Korean check: {id}</title>
<style>body{{font:15px/1.45 system-ui,"Malgun Gothic",sans-serif;margin:24px;color:#222;max-width:1000px}}
h1{{font-size:20px;margin:0 0 4px}} p{{margin:4px 0;color:#555}} table{{border-collapse:collapse;margin-top:14px;width:100%}}
td,th{{border-top:1px solid #ddd;padding:8px 10px;vertical-align:top;text-align:left}} th{{font-size:12px;color:#666}}
.n{{color:#888}} .ko{{font-size:19px}} audio{{height:30px;width:230px;display:block;margin:2px 0}} small{{color:#777}}
button{{font:inherit;padding:4px 12px;border:1px solid #bbb;border-radius:8px;background:#f6f6f6;cursor:pointer}}</style>
<h1>Korean check: {id}</h1>
<p>For each line: the lesson's clip, and the same Hangul read by Supertonic (voice {voice}), a Korean-made voice on this computer.</p>
<p>Listen for the places where they differ: linked and tensed consonants, numbers, names. A difference means look it up, not that the clip is wrong.</p>
<table><tr><th>#</th><th>Line</th><th>Clip</th><th>Supertonic</th><th></th></tr>
{rows}</table>
<script>
function both(b){{var a=b.closest("tr").querySelectorAll("audio");if(a.length<2)return;
a[0].currentTime=0;a[1].currentTime=0;a[0].onended=function(){{a[0].onended=null;a[1].play()}};a[0].play()}}
</script>"""


def run(L, only, voice):
    if L["course"] != "kor":
        sys.exit("This check is for the Korean course. For Japanese, use pitch.bat.")
    todo = [x for x in lines(L) if x[3] and (not only or x[0] in only)]
    if not todo:
        sys.exit("no such clip" if only else "this lesson has no lines to read")
    home = os.path.join(lib.ROOT, "_reports", "kor_check", f"{L['course']}-{L['slug']}")
    os.makedirs(home, exist_ok=True)
    tts, style = engine(voice)
    print(f"Reference: Supertonic {voice}")
    rows = []
    for n, who, shown, said, clip in todo:
        wav = f"ref_{n:02d}.wav"
        try:
            read_aloud(tts, style, said, os.path.join(home, wav))
        except Exception as err:
            print(f"  {n:02d}  Supertonic could not read this line ({err})")
            wav = ""
        have = bool(clip) and os.path.exists(clip)
        print(f"  {n:02d}  {'            ' if have else 'no clip yet '} {said}")
        rel = html.escape(os.path.relpath(clip, home).replace("\\", "/")) if have else ""
        rows.append(
            f'<tr><td class="n">{n:02d}</td>'
            f'<td><b>{html.escape(who)}</b>{"<br>" if who else ""}<span class="ko">{html.escape(said)}</span><br><small>{html.escape(shown)}</small></td>'
            + (f'<td><audio controls preload="none" src="{rel}"></audio></td>' if have else "<td><small>no clip yet</small></td>")
            + (f'<td><audio controls preload="none" src="{wav}"></audio></td>' if wav else "<td><small>not read</small></td>")
            + ('<td><button onclick="both(this)">Both</button></td>' if have and wav else "<td></td>") + "</tr>")
    out = os.path.join(home, "index.html")
    open(out, "w", encoding="utf-8").write(PAGE.format(id=L["id"], voice=html.escape(voice), rows="\n".join(rows)))
    print(f"Report: {out}")
    return out


def say(text, voice):
    """Supertonic reads one sentence; returns the sound file"""
    home = os.path.join(lib.ROOT, "_reports", "kor_check", "_say")
    os.makedirs(home, exist_ok=True)
    tts, style = engine(voice)
    out = os.path.join(home, "say.wav")
    read_aloud(tts, style, lib.spoken(text), out)
    print(f"Supertonic {voice}: {text}\nSound: {out}")
    return out


def main():
    a = sys.argv[1:]
    voice = a[a.index("--voice") + 1] if "--voice" in a and a.index("--voice") + 1 < len(a) else DEFAULT_VOICE
    text = a[a.index("--say") + 1] if "--say" in a and a.index("--say") + 1 < len(a) else ""
    lesson = "" if text else next((x for x in a if "/" in x and not x.startswith("-")), "")
    if not lesson and not text:
        typed = input("Lesson (for example kor/speaking/k016_first_meeting), or a Korean sentence to hear: ").strip()
        if HANGUL.search(typed):
            text = typed
        else:
            lesson = typed
    if not lesson and not text:
        return
    only = []
    if "--only" in a:
        for x in a[a.index("--only") + 1:]:
            if not x.isdigit():
                break
            only.append(int(x))
    out = say(text, voice) if text else run(get(lesson), only, voice)
    if "--open" in a and hasattr(os, "startfile"):
        os.startfile(out)


if __name__ == "__main__":
    main()
