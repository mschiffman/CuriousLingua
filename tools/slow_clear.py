"""Slow, clear takes for a panning video (tools/pan_video.py). What record_slow_clear.bat runs.
They are for the video only: they go into the video's own folder, and the site's clips are left as they are.

    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots              lists the takes to make, asks, records them
    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots --test       one take only (the first word, slowly): to hear the pace first
    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots --list       only lists them: nothing is recorded
    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots --only questions     (or: words, scene)
    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots --redo montagne line03      new takes of these
    python -E tools/slow_clear.py fr/vocabulary/montagne_hotspots --speed 0.75 --line-speed 0.9

The lesson is the hotspot page of the picture. In G:\\My Drive\\_VIDEO\\<course>-<slug>\\slow\\ it makes:

    montagne.mp3        each word with its article ("full": une montagne), said slowly (--speed, 0.8 if not said)
    montagne_n.mp3      the same, at the usual pace: the second time the word is said in the tour, and the answer in recall
    hook.mp3            the opening question ("video_hook")
    find_montagne.mp3   the question that sends the learner looking for each thing ("video_find": Où est la montagne ?);
                        a spot's "find_say" is what the voice reads in its place, when the question shown would be misread
                        ("find_say": "Où est la méza ?" for la mesa)
    quiz01.mp3 ...      the questions of "video_quiz"
    ask.mp3             the recall question ("video_ask")
                        The questions are said a little slowly (--line-speed), by the voice the lesson names in
                        "video_voice": { "question": "<ElevenLabs voice id>" } (the course's voice when it names none),
                        so that the learner hears one voice ask and another answer
    line01.mp3 ...      every line of the speaking lesson named in "video_scene", each in its speaker's voice, a little
                        slowly (--line-speed, 0.85 if not said). One take per line: the pauses are pan_video's.
                        Not made when the lesson says "video_story": false

The pace is ElevenLabs' own "speed" setting, from 0.7 (slowest) to 1.2; a voice read slowly is clearer than a recording
slowed down afterwards. A take that is already there is left alone (--redo for a new one; the old one is moved aside).
It asks before using any ElevenLabs characters, and says how many. Voices and loudness: assets/data/voices.json; a
word's own "voice" and the speaking lesson's "voice" line are followed. Then: pan_video.bat.
"""
import datetime
import json
import os
import shutil
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
import lib
import pan_video

REELS = r"G:\My Drive\_VIDEO"   # the same folder as in tools/pan_video.py
SPEED, LINE_SPEED = 0.8, 0.85


def take(text, voice, model, speed, dest):
    """one take at this pace, saved to dest; a refused request is not billed"""
    body = {"text": text, "model_id": model}
    if abs(speed - 1.0) > 0.001:
        body["voice_settings"] = {"speed": speed}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_192", data=json.dumps(body).encode(),
                                 headers={"xi-api-key": audio.env("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            open(dest, "wb").write(r.read())
    except urllib.error.HTTPError as err:
        said = err.read().decode(errors="replace")
        hint = f'\nIf it is the speed that {model} will not take, try --speed 1 --line-speed 1, or give the lesson a "voice_model" that has it.' if err.code in (400, 422) else ""
        sys.exit(f"ElevenLabs refused the request ({err.code}): {said}{hint}")


def plan(L, speed, line_speed, only):
    """[(file name, what is said, voice, model, speed)] for the lesson, in the order of the video"""
    v = audio.VOICES[L["course"]]
    out = []
    if only in (None, "words"):
        for p in [p for s in L.get("slides", []) for p in s.get("spots", [])]:
            if not p.get("audio"):
                continue
            stem = os.path.splitext(p["audio"])[0]
            say = lib.spoken(p.get("say") or p.get("full") or p["fr"]).replace(" / ", ", ")   # "say" first: a spelling that steers the voice ("une méza") beats the text shown
            voice, model = p.get("voice") or v["voice"], v.get("word_model") or v["model"]
            out += [(stem + ".mp3", say, voice, model, speed), (stem + "_n.mp3", say, voice, model, 1.0)]
    if only in (None, "questions"):
        asker = (L.get("video_voice") or {}).get("question") or v["voice"]
        text = lambda key: (lambda x: x.get("text") if isinstance(x, dict) else x)(L.get(key) or {})
        if text("video_hook"):
            out.append(("hook.mp3", lib.spoken(text("video_hook")), asker, v["model"], line_speed))
        for p in [p for s in L.get("slides", []) for p in s.get("spots", [])]:
            q = pan_video.find_question(L, p)
            if q:
                out.append((f"find_{pan_video.clip_stem(p)}.mp3", lib.spoken(p.get("find_say") or q), asker, v["model"], line_speed))
        for n, q in enumerate(L.get("video_quiz") or [], 1):
            out.append((f"quiz{n:02d}.mp3", lib.spoken(q["q"]), asker, v["model"], line_speed))
        if text("video_ask"):
            out.append(("ask.mp3", lib.spoken(text("video_ask")), asker, v["model"], line_speed))
    if only in (None, "scene") and L.get("video_scene") and L.get("video_story", True):
        S = next((x for x in lib.lessons() if x["id"] == L["video_scene"]), None)
        if not S:
            sys.exit(f'"video_scene": no lesson named {L["video_scene"]}')
        voices, sv = S.get("voice") or {}, audio.VOICES[S["course"]]
        for sec in S["sections"]:
            for l in sec["lines"]:
                say = lib.spoken(l.get("say") or l.get("kana") or l.get("hangul") or l.get("text") or "")
                out.append((f"line{l['n']:02d}.mp3", say, voices.get(l.get("who")) or voices.get("narrator") or sv["voice"], S.get("voice_model") or sv["model"], line_speed))
    return out


def main(a):
    def value(flag, default):
        return float(a[a.index(flag) + 1]) if flag in a else default
    speed, line_speed = value("--speed", SPEED), value("--line-speed", LINE_SPEED)
    for s in (speed, line_speed):
        if not 0.7 <= s <= 1.2:
            sys.exit("a speed is between 0.7 (slowest) and 1.2")
    only = a[a.index("--only") + 1] if "--only" in a else None
    if only not in (None, "words", "questions", "scene"):
        sys.exit("--only words, --only questions or --only scene")
    redo = []
    if "--redo" in a:
        for x in a[a.index("--redo") + 1:]:
            if x.startswith("--"):
                break
            redo.append(x.removesuffix(".mp3") + ".mp3")
    root = a[a.index("--to") + 1] if "--to" in a else REELS
    lid = a[0].replace("\\", "/").removesuffix(".json")
    L = next((x for x in lib.lessons() if x.get("type") == "hotspots" and x["id"] == lid), None)
    if not L:
        sys.exit(f"no hotspot lesson named {lid}")
    if not os.path.isdir(root):
        sys.exit(f"{root} is not there: the video folder is expected at {REELS} (or give one with --to)")
    slow = os.path.join(root, f"{L['course']}-{L['slug']}", "slow")
    raw = os.path.join(slow, "raw")
    takes = plan(L, speed, line_speed, only)
    names = {t[0] for t in takes}
    for r in redo:
        if r not in names:
            sys.exit(f"--redo: no take named {r} (they are: {', '.join(t[0][:-4] for t in takes)})")
    todo = [t for t in takes if t[0] in redo or not os.path.exists(os.path.join(slow, t[0]))]
    if "--test" in a:
        todo = takes[:1]
    print(f"{L['id']}: {len(takes)} takes in all, {len(takes) - len(todo)} already there  ->  {slow}")
    for name, say, _, model, s in todo:
        print(f"   {name:<18} {s:.2f}  {model:<12} {say}")
    chars = sum(len(t[1]) for t in todo)
    if not todo or "--list" in a:
        print("Nothing to record." if not todo else f"{len(todo)} take(s), {chars} characters. Nothing recorded (--list).")
        return
    try:
        left = "{:,} characters left".format(audio.balance()[0])
    except Exception:
        left = "the balance could not be read"
    if input(f"Record {len(todo)} take(s), {chars} characters ({left})? (Y/N) ").strip().lower() not in ("y", "yes", "o", "oui"):
        print("Nothing recorded.")
        return
    os.makedirs(raw, exist_ok=True)
    v = audio.VOICES[L["course"]]
    for k, (name, say, voice, model, s) in enumerate(todo, 1):
        dest = os.path.join(slow, name)
        if os.path.exists(dest):   # a new take: the old one is moved aside, not deleted
            aside = os.path.join(raw, "_replaced_" + datetime.datetime.now().strftime("%y%m%d-%H%M%S"))
            os.makedirs(aside, exist_ok=True)
            shutil.move(dest, os.path.join(aside, name))
        take(say, voice, model, s, os.path.join(raw, name))
        audio.level(os.path.join(raw, name), dest, v["lufs"], stereo=False)
        print(f"   {k:2d} of {len(todo)}  {name}")
    if "--test" in a:
        print(f"Listen to {os.path.join(slow, todo[0][0])}. Too fast or too slow: --test --redo {todo[0][0][:-4]} --speed 0.75 (0.7 to 1.2). Good: run it again without --test.")
    else:
        print(f"{len(todo)} take(s) made, {chars} characters. Listen to them in {slow}; a new take: --redo <name>. Then: pan_video.bat {L['id']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
