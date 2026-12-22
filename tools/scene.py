"""A dialogue recorded scene by scene, then cut into the usual one-clip-per-line files. What record_scenes.bat runs.

    python -E tools/scene.py                          asks for the lesson and the scenes
    python -E tools/scene.py <lesson>                 every scene of the lesson
    python -E tools/scene.py <lesson> --only 1 3      only scenes 1 and 3
    python -E tools/scene.py <lesson> --list          only show the scenes and their sizes
    python -E tools/scene.py <lesson> --recut         cut the takes already recorded again: no new recording, no characters
    python -E tools/scene.py <lesson> --recut --video the same, and write the video files again though the lesson has its video

A scene is one section of a dialogue lesson. ElevenLabs gets the whole scene in one request (text to dialogue), so the
two voices play it together, and it sends back the time at which every line starts and ends. The scene is then
  1. leveled as a whole, once, to the course loudness (so a whisper stays quieter than a shout),
  2. cut into the lesson's clips, 01.mp3, 02.mp3 ... (the clips it replaces are moved aside, not deleted). The times
     ElevenLabs sends are rough: one moment per change of speaker, in steps of 0.08 s, often a little inside the next
     line. So each cut is moved into a real pause near that moment, found in the sound itself (see breaks): a clip ends
     just after its line and the next begins just before its own. A change of speaker with no pause to be found is
     cut at the reported moment and listed, to listen to,
  3. checked with Whisper,
and the whole scene is also saved, with a subtitle file timed to the line, for the video of the scene. The lesson's
plain script (<slug>.md beside the lesson file), when there is one, is copied there too: make_video shows its wording.
An empty folder <slug> is made there as well, for the pictures of the video: 1.png, 2.png ... one per scene.
Cutting again (--recut) a lesson that has a "video" line writes none of this: its video is made. --video writes it anyway.

A stage direction goes in a line's "say": the page shows "text", the voices get "say".
    { "who": "E", "text": "Elle se repose.", "say": "[shocked] Elle se repose ?", "tr": { "en": "It's resting." } }
Each speaker needs a voice in the lesson file: "voice": { "E": "<voice id>", "L": "<voice id>" }.
The model is the lesson's "voice_model", else the course model in assets/data/voices.json; if ElevenLabs refuses that
model for dialogue, the request is sent again with its own default (a refused request is not billed).
Afterwards: listen on the page (preview.bat), then `python -E tools\\audio.py upload <lesson>`."""
import array
import base64
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
import lib

NOTED = []   # the note about praat-parselmouth is printed once
API = "https://api.elevenlabs.io/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_192"
VIDEO = False                   # --video: when cutting again, write the video files even for a lesson that has its video
REELS = r"G:\My Drive\_VIDEO"   # the scene recordings for videos go in a folder here (else beside the raw takes)
LEAD, TAIL = 0.05, 0.15      # seconds kept before and after a line when it is cut out
MAX_CHARS = 2000             # ElevenLabs: at most this many characters in one dialogue request
PAUSE_DB, PAUSE_MIN = 35, 0.08   # a pause: at least this long, this many dB under the loudest part of the scene
REACH, LONG, NONE = 1.5, 0.6, 0.6   # a pause may be this far from the reported moment; its length counts up to this much; what finding none costs
VOICE, SLACK, VOICED, EMPTY = 4.0, 0.1, 30, 2.0   # what a stretch in the wrong voice costs, the doubt allowed, the voiced moments (1/100 s) that make a stretch count in full; what a line with no sound costs


def scenes(L):
    """[(scene number, title, [line, ...])]; a line keeps its clip number "n"."""
    if L.get("type") != "dialogue" or not L.get("sections"):
        sys.exit(f"{L['id']} is not a dialogue with sections: nothing to record by scene")
    return [(k, sec.get("title") or f"Scene {k}", sec["lines"]) for k, sec in enumerate(L["sections"], 1)]


def voiced(l):
    """what the voice is given: the same choice as the line-by-line tool, stage directions included"""
    return lib.spoken(l.get("say") or l.get("kana") or l.get("hangul") or l.get("text") or l.get("romaji", ""))


def shown(l, french):
    """what a subtitle shows: the line as the page prints it"""
    text = lib.spoken(l.get("text") or l.get("romaji") or l.get("rom") or l.get("kana") or l.get("hangul") or "")
    if french:   # no line break before ? ! : ; or inside « »
        text = re.sub(r" ([?!:;»])", "\u00a0\\1", text).replace("« ", "«\u00a0")
    return text


def post(inputs, model):
    body = {"inputs": inputs}
    if model:
        body["model_id"] = model
    head = {"xi-api-key": audio.env("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(API, data=json.dumps(body).encode(), headers=head), timeout=300) as r:
        return json.load(r)


def dialogue(inputs, model):
    """(the answer, the model that made it)"""
    try:
        return post(inputs, model), model
    except urllib.error.HTTPError as err:
        why = err.read().decode(errors="replace")
        if not model or err.code not in (400, 404, 422):
            sys.exit(f"ElevenLabs refused the request ({err.code}): {why}")
        print(f"   {model} was refused for dialogue ({err.code}): {why[:300]}\n   trying again with the ElevenLabs default model")
    try:
        return post(inputs, None), "the ElevenLabs default"
    except urllib.error.HTTPError as err:
        sys.exit(f"ElevenLabs refused the request ({err.code}): {err.read().decode(errors='replace')}")


def line_times(got, count):
    """[(start, end)] of each line of the scene, in seconds, from the voice segments ElevenLabs sent"""
    spans = {}
    for s in got.get("voice_segments") or []:
        i = s["dialogue_input_index"]
        a, b = spans.get(i, (s["start_time_seconds"], s["end_time_seconds"]))
        spans[i] = (min(a, s["start_time_seconds"]), max(b, s["end_time_seconds"]))
    lost = [i + 1 for i in range(count) if i not in spans or spans[i][1] <= spans[i][0]]
    if lost:
        return None, f"no times for line(s) {lost} of the scene"
    times = [spans[i] for i in range(count)]
    if any(times[i + 1][0] < times[i][0] for i in range(count - 1)):
        return None, "the lines came back out of order"
    return times, ""


def pauses(path):
    """[(start, end)] of every pause in a recording, in seconds"""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    a, w = array.array("h", pcm[:len(pcm) // 2 * 2]), 160   # 10 ms windows
    db = [20 * math.log10(max(1.0, math.sqrt(sum(x * x for x in a[i:i + w]) / w)) / 32768) for i in range(0, len(a) - w + 1, w)]
    if not db:
        return []
    quiet, out, first = max(db) - PAUSE_DB, [], None
    for i, x in enumerate(db + [0.0]):
        if x < quiet and first is None:
            first = i
        elif x >= quiet and first is not None:
            if (i - first) * 0.01 >= PAUSE_MIN:
                out.append((first * 0.01, i * 0.01))
            first = None
    return out


def voiceprint(path):
    """What tells one voice from another, 100 times a second: (seconds, the colour of the sound as 12 numbers, voiced or
    not), or None when praat-parselmouth is not installed. The colour (MFCC) names the speaker far more surely than
    the pitch does: a man's voice goes as high as a woman's when he is indignant."""
    try:
        import numpy
        import parselmouth
    except ImportError:
        return None
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    wave = numpy.frombuffer(pcm[:len(pcm) // 2 * 2], dtype=numpy.int16).astype(numpy.float64) / 32768
    if len(wave) < 3200:
        return None
    snd = parselmouth.Sound(wave, sampling_frequency=16000)
    m, p = snd.to_mfcc(number_of_coefficients=12, time_step=0.01), snd.to_pitch_ac(time_step=0.01, pitch_floor=60, pitch_ceiling=500)
    t = m.xs()
    return t, m.to_array()[1:].T, numpy.interp(t, p.xs(), (p.selected_array["frequency"] > 0).astype(float)) > 0.99


def breaks(times, gaps, who=None, voice=None, length=None):
    """The real pause between each line and the next: [(pause start, pause end) or None], one per change of speaker,
    and the breaks to listen to: {index: why}.
    The pauses are chosen for the whole scene at once, in order. Three things count: how near a pause is to the moment
    ElevenLabs gave (those moments are off by up to half a second), how long it is (the nearest pause is often a small
    one inside a word, as in mittsu, or after a comma), and, when `who` (the voice of each line) and `voice` (see
    voiceprint) are given, whose voice is heard on each side of it: every stretch of sound between two pauses should
    sound like the speaker of the line it falls in. So a pause between two sentences of one speaker is not
    taken for a change of speaker, even when it is the nearest. A pause never serves twice."""
    n, G, INF = len(times) - 1, len(gaps), float("inf")
    if n < 1:
        return [], {}
    length = length or max(times[-1][1], gaps[-1][1] if gaps else 0.0)
    # the stretches of sound between the pauses, each with its pitch and how much voice it has
    edges = [0.0] + [x for g in gaps for x in g] + [length]
    sounds = [(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a >= 0.03]
    weight, mean, usual, spread = [0.0] * len(sounds), [None] * len(sounds), {}, None
    if who and voice:
        t, colour, voiced = voice
        spread = colour[voiced].std(0) + 1e-6 if voiced.sum() > 20 else None
        for k, (a, b) in enumerate(sounds):
            m = (t >= a) & (t < b) & voiced
            if m.sum() >= 5:
                mean[k], weight[k] = colour[m].mean(0), min(int(m.sum()), VOICED) / VOICED
        for v in set(who):   # a speaker's usual voice: what is heard in the middle half of that speaker's lines
            m = voiced & False
            for w, (a, b) in zip(who, times):
                if w == v:
                    m |= (t >= a + (b - a) / 4) & (t <= b - (b - a) / 4)
            if (m & voiced).sum() >= 20:
                usual[v] = colour[m & voiced].mean(0)

    def far(k, v):
        return float(((((mean[k] - usual[v]) / spread) ** 2).mean()) ** 0.5)

    def wrong(k, v):
        """How much more stretch k sounds like another speaker of the scene than like v: 0 when it sounds like v"""
        if mean[k] is None or spread is None or v not in usual or len(usual) < 2:
            return 0.0
        return max(0.0, far(k, v) - min(far(k, o) for o in usual if o != v) - SLACK) * weight[k]

    mid = [(a + b) / 2 for a, b in sounds]
    def within(lo, hi, v):
        """What it costs to give the line of speaker v everything heard between two moments"""
        ks = [k for k, m in enumerate(mid) if lo <= m < hi]
        return EMPTY if not ks else VOICE * sum(wrong(k, v) for k in ks) if who else 0.0

    moment = [(times[i][1] + times[i + 1][0]) / 2 for i in range(n)]
    def place(i, j):
        """Where break i is cut when it takes candidate j: the middle of pause j, or the reported moment (j == G)"""
        return moment[i] if j == G else (gaps[j][0] + gaps[j][1]) / 2

    def cost(i, j):
        if j == G:
            return NONE
        g, m = gaps[j], moment[i]
        d = 0.0 if g[0] <= m <= g[1] else min(abs(m - g[0]), abs(m - g[1]))
        return INF if d > REACH else d - min(g[1] - g[0], LONG)

    v = who or [None] * (n + 1)
    best, back = [[INF] * (G + 1) for _ in range(n)], [[0] * (G + 1) for _ in range(n)]
    for i in range(n):
        for j in range(G + 1):
            c = cost(i, j)
            if c == INF:
                continue
            here = place(i, j)
            if i == 0:
                best[i][j] = c + within(-1.0, here, v[0])
                continue
            for p in range(G + 1):
                if best[i - 1][p] == INF or (p < G and j < G and p >= j):
                    continue
                before = place(i - 1, p)
                if before >= here:
                    continue
                x = best[i - 1][p] + c + within(before, here, v[i])
                if x < best[i][j]:
                    best[i][j], back[i][j] = x, p
    ends = [best[n - 1][j] + within(place(n - 1, j), length + 1.0, v[n]) if best[n - 1][j] < INF else INF for j in range(G + 1)]
    j, picks = min(range(G + 1), key=lambda x: ends[x]), []
    for i in range(n - 1, -1, -1):
        picks.append(j)
        j = back[i][j]
    picks = picks[::-1]
    out, doubt = [gaps[j] if j < G else None for j in picks], {}
    for i, j in enumerate(picks):
        here = place(i, j)
        left = [k for k, m in enumerate(mid) if m < here][-1:]
        right = [k for k, m in enumerate(mid) if m >= here][:1]
        told = spread is not None and v[i] != v[i + 1] and v[i] in usual and v[i + 1] in usual
        if j == G:
            doubt[i] = "no pause found: cut at the moment ElevenLabs gave"
        elif any(wrong(k, v[i]) > 0.1 for k in left) or any(wrong(k, v[i + 1]) > 0.1 for k in right):
            doubt[i] = "the voice beside this cut does not sound like the speaker of its line"
        elif not told and cost(i, j) > -0.05:
            doubt[i] = "the voices cannot be told apart here, and the pause is short or far from the moment ElevenLabs gave"
    return out, doubt


def stamp(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def record(L, k, title, lines, model, aside, recut=False):
    """One scene: ask ElevenLabs (or, to cut again, read the take that is there), level, cut. Returns the clip numbers it made."""
    v = audio.VOICES[L["course"]]
    media, raw = audio.paths(L)
    os.makedirs(media, exist_ok=True)
    os.makedirs(raw, exist_ok=True)
    per, stereo, french = L.get("voice", {}), L["course"] == "eng", L["course"] == "fr"
    inputs = [{"text": voiced(l), "voice_id": per.get(l.get("who"))} for l in lines]
    rawf = os.path.join(raw, f"scene_{k:02d}.mp3")

    if recut:   # the take and its times are on disk: nothing is asked of ElevenLabs
        if not (os.path.exists(rawf) and os.path.exists(rawf[:-4] + ".json")):
            print(f"   scene {k}: no take to cut again ({rawf}). Left alone.")
            return []
        got = json.load(open(rawf[:-4] + ".json", encoding="utf-8"))
        if [x.get("text") for x in got.get("inputs", [])] != [x["text"] for x in inputs]:
            print(f"   scene {k}: its lines have changed since this take was recorded. Left alone: record it again.")
            return []
        used = got.get("model")
    else:
        got, used = dialogue(inputs, model)
        if os.path.exists(rawf):   # the scene's last take goes aside with the clips cut from it
            os.makedirs(aside, exist_ok=True)
            for f in (rawf, rawf[:-4] + ".json"):
                if os.path.exists(f):
                    shutil.move(f, os.path.join(aside, os.path.basename(f)))
        open(rawf, "wb").write(base64.b64decode(got.pop("audio_base64")))
        json.dump({"lines": [l["n"] for l in lines], "inputs": inputs, "model": used, **got}, open(rawf[:-4] + ".json", "w", encoding="utf-8"), ensure_ascii=False)
    times, why = line_times(got, len(lines))
    if not times:
        sys.exit(f"scene {k}: {why}. The recording is kept ({rawf}) but was not cut: the old clips are untouched.")

    # 1. one gain for the whole scene (the same measuring as the line-by-line tool, applied once)
    base = "pan=stereo|c0=c0|c1=c0,aresample=48000" if stereo else "aresample=44100"
    length = audio.duration(rawf)
    end = min(length, max(audio.speech_end(rawf) or length, times[-1][1] + TAIL))
    whole = f"atrim=end={end:.3f},afade=t=out:st={max(0, end - 0.06):.3f}:d=0.06,{base}"
    gain = v["lufs"] - audio.lufs(rawf, whole)
    for _ in range(3):
        finish = f"volume={gain:.2f}dB,alimiter=limit=0.891:level=false"
        loud = audio.lufs(rawf, f"{whole},{finish}")
        if abs(loud - v["lufs"]) < 0.3:
            break
        gain += v["lufs"] - loud
    out = ["-b:a", "320k"] if stereo else ["-ac", "1", "-b:a", "192k"]

    # 2. cut: each line with a little air, never into its neighbours. Between two lines the cut goes in the real
    #    pause: this clip ends just after the pause begins, the next starts just before it ends
    quiet, voice = pauses(rawf), voiceprint(rawf)
    if voice is None and not NOTED:
        NOTED.append(1)
        print("   (the voices are not compared, only the pauses: for surer cuts, pip install praat-parselmouth)")
    gaps, doubt = breaks(times, quiet, [x["voice_id"] for x in inputs], voice, length)
    cuts, starts = [], []
    for i, (a, b) in enumerate(times):
        g0, g1 = (gaps[i - 1] if i else None), (gaps[i] if i < len(times) - 1 else None)
        if i == 0:
            lo = max(0.0, a - LEAD)
        elif g0:
            lo = g0[1] - min(LEAD, (g0[1] - g0[0]) / 2)
        else:
            lo = max((times[i - 1][1] + a) / 2, a - LEAD)
        if i == len(times) - 1:
            hi = end   # where the speech of the scene ends: ElevenLabs' last moment can come before the last word (お疲れ様でした。おやすみ。 lost its おやすみ)
        elif g1:
            hi = g1[0] + min(TAIL, (g1[1] - g1[0]) / 2)
        else:
            hi = min((b + times[i + 1][0]) / 2, b + TAIL, end)
        cuts.append((lo, max(hi, lo + 0.05)))
        starts.append(a if i == 0 else g0[1] if g0 else a)   # when the line is first heard: where its subtitle begins
    made = []
    for l, (a, b) in zip(lines, cuts):
        n, clip = l["n"], lib.clip_file(L, l["n"])
        old = [(clip, f"{n:02d}.mp3"), (os.path.join(raw, f"{n:02d}.mp3"), f"raw_{n:02d}.mp3"), (os.path.join(raw, f"{n:02d}.json"), f"raw_{n:02d}.json")]
        if any(os.path.exists(f) for f, _ in old):
            os.makedirs(aside, exist_ok=True)
            for f, name in old:
                if os.path.exists(f):
                    shutil.move(f, os.path.join(aside, name))
        fade = max(0.0, b - a - 0.04)
        chain = f"atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.015,afade=t=out:st={fade:.3f}:d=0.04,{base},{finish}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", rawf, "-af", chain, *out, clip], check=True)
        made.append(n)
        print(f"   {n:02d}.mp3  {b - a:5.2f} s  {l.get('who', ''):<2} {voiced(l)}")

    # the times of every character of a line, for `audio.py chunks` (as the line-by-line takes have)
    al = got.get("alignment") or {}
    try:
        for seg_i, (l, (a, _)) in enumerate(zip(lines, cuts)):
            idx = sorted({c for s in got["voice_segments"] if s["dialogue_input_index"] == seg_i for c in range(s["character_start_index"], s["character_end_index"])})
            if al and idx and idx[-1] < len(al["characters"]):
                audio.save_timings(os.path.join(raw, f"{l['n']:02d}.json"), voiced(l), "elevenlabs-scene",
                                   {"characters": [al["characters"][c] for c in idx],
                                    "character_start_times_seconds": [round(al["character_start_times_seconds"][c] - a, 3) for c in idx],
                                    "character_end_times_seconds": [round(al["character_end_times_seconds"][c] - a, 3) for c in idx]})
    except (KeyError, IndexError, TypeError):
        pass   # no character times this time: `chunks` falls back on Whisper

    # 3. the whole scene, leveled the same way, and its subtitles, for the video.
    #    Not when cutting again a lesson whose video is made already (a "video" line in the lesson file): --video makes them anyway
    if recut and L.get("video") and not VIDEO:
        print(f"   scene {k} ({title}): {len(made)} clips, {loud:.1f} LUFS, model {used}\n   no video files: this lesson has its video already (add --video to make them again)")
        for i, why in sorted(doubt.items()):
            print(f"   LISTEN to clips {lines[i]['n']:02d} and {lines[i + 1]['n']:02d}: {why}")
        return made
    home = os.path.join(REELS, f"{L['course']}-{L['slug']}") if os.path.isdir(REELS) else os.path.join(raw, "video")
    os.makedirs(os.path.join(home, L["slug"]), exist_ok=True)   # and, inside it, the empty folder for the pictures: 1.png, 2.png ... one per scene (as tools/chapter_video.py makes)
    script = os.path.join(lib.ROOT, "content", *L["id"].split("/")) + ".md"
    if os.path.exists(script):   # the plain script goes along: make_video looks for the .md beside the audio
        shutil.copyfile(script, os.path.join(home, L["slug"] + ".md"))
    name = os.path.join(home, f"{L['slug']}{k}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", rawf, "-af", f"{whole},{finish}", *out, name + ".mp3"], check=True)
    with open(name + ".srt", "w", encoding="utf-8", newline="\r\n") as f:
        for i, l in enumerate(lines):   # a subtitle stays until the next line is heard
            last = i == len(lines) - 1
            f.write(f"{i + 1}\n{stamp(starts[i])} --> {stamp(end if last else starts[i + 1])}\n{shown(l, french)}\n\n")
    print(f"   scene {k} ({title}): {len(made)} clips, {loud:.1f} LUFS, model {used}\n   for the video: {name}.mp3 and .srt")
    for i, why in sorted(doubt.items()):
        print(f"   LISTEN to clips {lines[i]['n']:02d} and {lines[i + 1]['n']:02d}: {why}")
    return made


def run(L, only, recut=False):
    todo = [(k, t, ls) for k, t, ls in scenes(L) if not only or k in only]
    if not todo:
        sys.exit("no such scene")
    per = L.get("voice", {})
    for k, t, ls in todo:
        size = sum(len(voiced(l)) for l in ls)
        if size > MAX_CHARS:
            sys.exit(f"scene {k} ({t}) is {size:,} characters: ElevenLabs takes {MAX_CHARS:,} per request. Split the section in two.")
        nobody = sorted({str(l.get("who")) for l in ls if not per.get(l.get("who"))})
        if nobody:
            sys.exit(f'scene {k} ({t}): no voice for {", ".join(nobody)}. Add "voice": {{"E": "<voice id>", ...}} to the lesson file.')
    _, raw = audio.paths(L)
    aside = os.path.join(raw, "_replaced_" + datetime.datetime.now().strftime("%y%m%d-%H%M%S"))
    model = audio.narrator(L)[1]
    made = []
    for k, t, ls in todo:
        print(f"\n=== {L['id']}  scene {k}: {t} ===")
        got = record(L, k, t, ls, model, aside, recut)
        audio.changed(L, got)   # the 2_audio.bat menu lists the lesson until it is uploaded
        made += got
    if os.path.isdir(aside):
        print(f"\nThe clips these replace are in {aside}")
    try:
        audio.whisper(L, made)
    except (OSError, subprocess.CalledProcessError) as err:
        print(f"Whisper check skipped ({err}). Run it later: python -E tools\\audio.py check {L['id']}")
    return made


def show(L):
    for k, t, ls in scenes(L):
        print(f"  {k}  {t:<28} {len(ls):>2} lines  {sum(len(voiced(l)) for l in ls):>5,} characters")


def main():
    a = sys.argv[1:]
    global VIDEO
    recut = "--recut" in a
    VIDEO = "--video" in a
    a = [x for x in a if x not in ("--recut", "--video")]
    asked = not a
    if asked:
        a = [input("Lesson (for example fr/speaking/f009_agree): ").strip()]
    if not a[0]:
        return
    L = audio.get(a[0])
    show(L)
    if "--list" in a:
        return
    only = [int(x) for x in a[a.index("--only") + 1:] if x.isdigit()] if "--only" in a else []
    if asked:
        only = [int(x) for x in re.findall(r"\d+", input(f"Scenes to {'cut again' if recut else 'record'} (Enter = all, or numbers such as 1 3): "))]
        size = sum(len(voiced(l)) for k, _, ls in scenes(L) if not only or k in only for l in ls)
        ask = "Cut these scenes again from the takes already recorded? Nothing is recorded and no characters are used." if recut else f"Record about {size:,} characters?"
        if input(f"{ask} The clips of these scenes will be replaced (the old ones are kept aside). (y/n) ").strip().lower() != "y":
            return
    run(L, only, recut)
    print(f"\nListen on the page (preview.bat). Then upload: python -E tools\\audio.py upload {L['id']}")
    if asked and input("Upload now? (y/n) ").strip().lower() == "y":
        audio.upload(audio.get(L["id"]))


if __name__ == "__main__":
    main()
