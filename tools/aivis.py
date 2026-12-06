"""A Japanese lesson read aloud by AivisSpeech, line by line, before anything is recorded. What aivis.bat runs.

    python -E tools/aivis.py                                 asks for the lesson
    python -E tools/aivis.py jap/fundamentals/numbers_0_10   every word of a word list
    python -E tools/aivis.py jap/speaking/j006_greet_goodbye every line of a dialogue (expression pages and grammar patterns too)
    python -E tools/aivis.py <lesson> --only 4 12            only lines 4 and 12
    python -E tools/aivis.py <lesson> --ref "コハク/ノーマル"   another AivisSpeech voice
    python -E tools/aivis.py <lesson> --pause 1.5            seconds of silence between the lines of all.wav (1.0 when not given)

The lesson needs no clips: only its text is read. For every line AivisSpeech reads what the ElevenLabs voice would be
given (a line's "say", else its kana; a word's "say", else its kana), and the report shows the romaji, the Japanese,
the accent AivisSpeech used (ア＼メ falls after ア, アメ￣ stays up), the pitch curve of its reading and the recording
itself, one file per line: 01.wav, 02.wav ... (001.wav ... for a word list), numbered as the lesson's clips are.

all.wav is the same readings one after the other, in order, with a pause between them: the one recording to pass
through the ElevenLabs voice changer, which split_words.bat then cuts back into the clips of a word list.

Use it to hear how a line should sound before recording it, to catch a "say" that reads wrongly (a kanji read another
way, a number), and as the source for the voice changer. AivisSpeech takes its accents from a dictionary: it is a good
guide, not a judge, and it can misread a name or a rare word too.

The report is _reports/aivis/<course>-<slug>/index.html. No lesson file is changed and no ElevenLabs characters are used.
Needs AivisSpeech to be open (its engine answers on http://127.0.0.1:10101), and what pitch.py needs."""
import html
import os
import sys
import urllib.error
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import pitch as P   # the lines of a lesson, the AivisSpeech calls and the pitch curve are pitch.py's: one place for each
import numpy as np

PAGE = """<!doctype html><meta charset="utf-8"><title>AivisSpeech: {id}</title>
<style>body{{font:15px/1.45 system-ui,"Yu Gothic UI","Meiryo",sans-serif;margin:24px;color:#222;max-width:1150px}}
h1{{font-size:20px;margin:0 0 4px}} p{{margin:4px 0;color:#555}} table{{border-collapse:collapse;margin-top:14px;width:100%}}
td,th{{border-top:1px solid #ddd;padding:8px 10px;vertical-align:top;text-align:left}} th{{font-size:12px;color:#666}}
.n{{color:#888}} .ja{{font-size:17px}} .acc{{font-size:16px;color:#d9480f;letter-spacing:1px}} audio{{height:30px;width:230px;display:block;margin:2px 0}}
small{{color:#777}} a{{color:#1f6feb}} .all{{background:#f4f6f8;padding:10px 12px;border-radius:8px;margin-top:12px}}</style>
<h1>AivisSpeech reading: {id}</h1>
<p>Every line of the lesson read by AivisSpeech ({ref}). Nothing here comes from the lesson's own clips.</p>
<p>Accent: ＼ marks where the pitch falls; ￣ means it stays up. The curve is in semitones around the voice's middle pitch.</p>
<div class="all"><b>All {count} in one recording</b>, {pause} s of silence between them: <a href="all.wav" download>all.wav</a>
<audio controls preload="none" src="all.wav"></audio><small>Folder: {home}</small></div>
<table><tr><th>#</th><th>Line</th><th>Pitch</th><th>Listen</th></tr>
{rows}</table>"""


def join(files, dest, pause):
    """the recordings one after the other, with `pause` seconds of silence between them; False when they do not share a format"""
    out, fmt = None, None
    for k, f in enumerate(files):
        with wave.open(f, "rb") as w:
            p = (w.getnchannels(), w.getsampwidth(), w.getframerate())
            if fmt is None:
                fmt, out = p, wave.open(dest, "wb")
                out.setnchannels(p[0]); out.setsampwidth(p[1]); out.setframerate(p[2])
            elif p != fmt:
                out.close()
                os.remove(dest)
                return False
            if k:
                out.writeframes(b"\x00" * (int(pause * p[2]) * p[0] * p[1]))
            out.writeframes(w.readframes(w.getnframes()))
    if out:
        out.close()
    return out is not None


def run(L, only, wanted, pause):
    if L["course"] != "jap":
        sys.exit("AivisSpeech reads Japanese only: give a lesson of the Japanese course")
    todo = [x for x in P.lines(L) if not only or x[0] in only]
    if not todo:
        sys.exit("no such line" if only else "this lesson has no lines to read")
    sid, ref_name = P.reference(wanted)
    if sid is None:
        sys.exit(ref_name)
    print(f"Voice: {ref_name}")
    home = os.path.join(lib.ROOT, "_reports", "aivis", f"{L['course']}-{L['slug']}")
    os.makedirs(home, exist_ok=True)
    wide = 3 if L.get("type") == "words" else 2
    rows, made = [], []
    for n, who, shown, said, _ in todo:
        name = f"{n:0{wide}d}"
        if not said:
            print(f"  {name}  nothing to read")
            continue
        wav = os.path.join(home, name + ".wav")
        try:
            acc = P.read_aloud(said, sid, wav)
        except (urllib.error.URLError, OSError, ValueError) as err:
            print(f"  {name}  AivisSpeech could not read this line ({err})")
            rows.append(f'<tr><td class="n">{name}</td><td>{html.escape(shown)}<br><span class="ja">{html.escape(said)}</span></td><td colspan="2"><small>AivisSpeech could not read this line</small></td></tr>')
            continue
        made.append(wav)
        P.draw(os.path.join(home, name + ".png"), (np.array([]), np.array([])), P.contour(wav))
        print(f"  {name}  {acc}   {shown}")
        rows.append(
            f'<tr><td class="n">{name}</td>'
            f'<td><b>{html.escape(who)}</b><br>{html.escape(shown)}<br><span class="ja">{html.escape(said)}</span><br><span class="acc">{html.escape(acc)}</span></td>'
            f'<td><img src="{name}.png" width="480" alt=""></td>'
            f'<td><audio controls preload="none" src="{name}.wav"></audio><small><a href="{name}.wav" download>{name}.wav</a></small></td></tr>')
    if not made:
        sys.exit("AivisSpeech read none of the lines")
    if not join(made, os.path.join(home, "all.wav"), pause):
        print("all.wav was not made: the readings do not share one sound format")
    out = os.path.join(home, "index.html")
    open(out, "w", encoding="utf-8").write(PAGE.format(id=L["id"], ref=html.escape(ref_name), count=len(made), pause=f"{pause:g}", home=html.escape(home), rows="\n".join(rows)))
    print(f"\n{len(made)} line(s) read. One file each, and all.wav with {pause:g} s between them, in:\n  {home}\nReport: {out}")
    return out


def main():
    a = sys.argv[1:]
    lesson = next((x for x in a if "/" in x and not x.startswith("-") and (a.index(x) == 0 or a[a.index(x) - 1] != "--ref")), "")
    if not lesson:
        lesson = input("Japanese lesson (for example jap/fundamentals/numbers_0_10): ").strip()
    if not lesson:
        return
    only = []
    if "--only" in a:
        for x in a[a.index("--only") + 1:]:
            if not x.isdigit():
                break
            only.append(int(x))
    wanted = a[a.index("--ref") + 1] if "--ref" in a and a.index("--ref") + 1 < len(a) else P.DEFAULT_REF
    pause = float(a[a.index("--pause") + 1]) if "--pause" in a and a.index("--pause") + 1 < len(a) else 1.0
    out = run(P.get(lesson), only, wanted, pause)
    if "--open" in a and hasattr(os, "startfile"):
        os.startfile(out)


if __name__ == "__main__":
    main()
