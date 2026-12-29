"""A long, slow video of a speaking lesson: every line said slowly and clearly, a pause after each line, one picture
per scene, wide (16:9). What slow_takes.bat and slow_video.bat run. Made for lessons written for it (short lines,
A1-A2, several related scenes: fr/speaking/f039_getting_around), not for the Emma and Lucas scenes at home.

    python -E tools/slow_video.py fr/speaking/f039_getting_around --record          lists the takes to make, asks, records them
    python -E tools/slow_video.py fr/speaking/f039_getting_around --record --test   one take only: to hear the pace first
    python -E tools/slow_video.py fr/speaking/f039_getting_around --record --redo 3 17      new takes of lines 3 and 17
    python -E tools/slow_video.py fr/speaking/f039_getting_around --stretch 0.8     slower: see "The pace" below (no characters)
    python -E tools/slow_video.py fr/speaking/f039_getting_around                   the video, from the takes
    python -E tools/slow_video.py fr/speaking/f039_getting_around --pause 2 --per-second 0.2 --beat 0.8

The takes. One take per line, in its speaker's voice (the lesson's "voice" line). They ARE the lesson's clips
(media/<aud_dir>/NN.mp3, levelled like every clip), so the page plays what the video plays; upload them with
2_audio.bat. A take that is there is left alone (--redo for a new one; the old one is moved aside). It asks before
using any ElevenLabs characters, and says how many. record_scenes.bat is not for these lessons.

The pace. --speed is ElevenLabs' own setting, but eleven_v4 was found to ignore it (25 December 2026: 129 takes at
0.8 came out at 18.9 characters a second, against 19 to 20 for the lessons recorded at the natural pace). So the
pace is made afterwards, from the takes already paid for:

    python -E tools/slow_video.py fr/speaking/f039_getting_around --stretch 0.8     every clip again from its raw take, at 0.8 of its pace

The pitch is kept. No characters are used, so try 0.85, 0.8, 0.75 and listen; 1 puts the takes back as recorded.
The number is remembered (pace.json beside the raw takes), and a take recorded later gets the same pace.

The video. In G:\\My Drive\\_VIDEO\\<course>-<slug>\\ it writes:

    <slug>_slow.mp4          1920 x 1080: each scene's picture, its title for a moment, then its lines
    <slug>_slow_fr.srt       the French lines, timed to the video
    <slug>_slow_en.srt       the English lines ("tr": "en"): upload it to YouTube as the English subtitles
    <slug>_slow_chapters.txt the scenes with their times, for the video's description (YouTube chapters)

Silence, in seconds: --pause after every line (1.8), plus --per-second for each second the line lasts (0: the pause
is the same after a short line and a long one), --beat more before a scene's last line (0.6: the punchline). The
French line stays on the screen through its pause. Nothing is recorded again when these change.

The hook. A lesson may open its video with a question that the scenes answer, to give the viewer a reason to stay:
"video_hook": "Votre train est « supprimé ». C'est une bonne nouvelle ?" (and "video_hook_en", its English, for the
English subtitles). It is shown in the middle of the first picture before scene 1, and said when it has a take:
--record makes that take with the others (it is not one of the lesson's clips: it stays beside the raw takes, as
hook.mp3), in the course's voice or the one named in "video_voice": { "question": "<voice id>" }, as for a panning
video. --redo 0 makes the hook again. A lesson with no "video_hook" opens on scene 1, as before.

Pictures: one per scene, in <course>-<slug>\\<slug>\\ (or in <course>-<slug>\\ itself), named 1, 2, 3 ... (1.png,
2.jpg, "3 tram.png"), or in name order when no name begins with a number. A wide picture fills the frame; a tall one
stands in the middle over a blurred copy of itself. A scene with no picture gets a plain dark frame, and it says so.
With no picture at all (an empty folder) no video is made: it writes the sound, <slug>_slow.mp3, with the subtitle
files and the chapter times, to hear the pace and read the captions before the pictures are there.
The captions, the corner label and the end card are make_video's own, as in pan_video. Needs Pillow and ffmpeg.
"""
import datetime
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
import lib
import pan_video

REELS, FPS, SOUND = pan_video.REELS, pan_video.FPS, pan_video.SOUND
SPEED = 0.8         # the takes: ElevenLabs' own pace, 0.7 (slowest) to 1.2
PAUSE = 1.8         # silence after every line: time to take it in
PER_SECOND = 0.0    # ... and this much more for each second the line lasts
BEAT = 0.6          # more silence before a scene's last line
LEAD = 1.0          # silence before the first title
TITLE = 2.5         # a scene's title over its picture, before its first line
GAP = 1.2           # silence after a scene's last pause, before the next picture
HOOK_TIME = 4.0     # the hook, when it is only shown: seconds it stays up
HOOK_TAIL = 1.5     # ... and when it is said: silence after it, the question still up
HOOK_SIZE = 1.3     # the hook's size, against the captions'
TITLE_SIZE = 1.7    # a title's size, against the captions'
PICTURES = (".png", ".jpg", ".jpeg", ".webp")


def pace(L, set_to=None):
    """how much the takes are slowed after recording (1 = as recorded): kept beside the raw takes"""
    f = os.path.join(audio.paths(L)[1], "pace.json")
    if set_to is not None:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps({"stretch": set_to}) + "\n")
        return set_to
    try:
        return float(json.load(open(f, encoding="utf-8"))["stretch"])
    except (OSError, ValueError, KeyError, TypeError):
        return 1.0


def hook(L):
    """the video's opening question: (what is said, its raw take, its take as the video plays it), or None when the lesson has none"""
    text = lib.spoken(L.get("video_hook") or "")
    if not text:
        return None
    raw = audio.paths(L)[1]
    return text, os.path.join(raw, "hook_raw.mp3"), os.path.join(raw, "hook.mp3")


def clip_from(L, n, rawf, stretch, dest=None):
    """the lesson's clip n (or dest) from its raw take: slowed (the pitch kept), then levelled like every clip"""
    v = audio.VOICES[L["course"]]
    stereo = L["course"] == "eng"
    dest = dest or lib.clip_file(L, n)
    if abs(stretch - 1.0) < 0.001:
        return audio.level(rawf, dest, v["lufs"], stereo=stereo)
    with tempfile.TemporaryDirectory() as tmp:
        slowed = os.path.join(tmp, "slow.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", rawf, "-af", f"atempo={stretch:.3f}", slowed], check=True)
        return audio.level(slowed, dest, v["lufs"], stereo=stereo)


def restretch(L, stretch):
    """every clip again from its raw take, at this pace: nothing is recorded"""
    media, raw = audio.paths(L)
    os.makedirs(media, exist_ok=True)
    tx = audio.texts(L)
    have = [n for n in tx if os.path.exists(os.path.join(raw, f"{n:02d}.mp3"))]
    if not have:
        sys.exit(f"{L['id']}: no raw takes in {raw}: record first (slow_takes.bat)")
    pace(L, stretch)
    before = sum(audio.duration(lib.clip_file(L, n)) for n in have if os.path.exists(lib.clip_file(L, n)))
    for i, n in enumerate(have, 1):
        clip_from(L, n, os.path.join(raw, f"{n:02d}.mp3"), stretch)
        print(f"\r   {i} of {len(have)}", end="", flush=True)
    h = hook(L)
    if h and os.path.exists(h[1]):
        clip_from(L, 0, h[1], stretch, h[2])
    audio.changed(L, have)
    after = sum(audio.duration(lib.clip_file(L, n)) for n in have)
    print(f"\r{L['id']}: {len(have)} clips made again at {stretch} of the recorded pace ({before:.0f} s of sound before, {after:.0f} s now). No characters used.")
    if len(have) < len(tx):
        print(f"   {len(tx) - len(have)} line(s) have no raw take and were left alone.")
    print("   Listen to a few clips. Next:")
    print(f"   slow_video.bat {L['id']}      the video (with no pictures yet: the sound as .mp3, and the subtitles)")
    print("   2_audio.bat                              to upload the clips")


def record(L, speed, redo, test):
    """the slow takes of the lines that have none (and of the lines in redo), as the lesson's clips"""
    v = audio.VOICES[L["course"]]
    media, raw = audio.paths(L)
    os.makedirs(media, exist_ok=True)
    os.makedirs(raw, exist_ok=True)
    tx, speaker, per, stretch = audio.texts(L), audio.who(L), L.get("voice", {}), pace(L)
    h = hook(L)
    unknown = [n for n in redo if n not in tx and not (n == 0 and h)]
    if unknown:
        sys.exit(f"--redo: no line {', '.join(map(str, unknown))} (the lesson has lines 1 to {len(tx)}" + ("; 0 is the hook)" if h else ")"))
    todo = [n for n in tx if n in redo or not os.path.exists(lib.clip_file(L, n))]
    if test:
        todo = todo[:1]
    ask = bool(h) and not test and (0 in redo or not os.path.exists(h[1]))   # the opening question has a take of its own
    if not todo and not ask:
        print(f"{L['id']}: every line has its take ({len(tx)}). A new one: --redo and the line's number.")
        return
    size = sum(len(tx[n]) for n in todo) + (len(h[0]) if ask else 0)
    print(f"{L['id']}: {len(todo)} take(s) to make, about {size:,} characters" + (f"; each slowed to {stretch} of its pace afterwards" if abs(stretch - 1.0) > 0.001 else ""))
    for n in todo[:5]:
        print(f"   {n:02d}  {L['speakers'].get(speaker.get(n), speaker.get(n) or ''):<12} {tx[n]}")
    if len(todo) > 5:
        print(f"   ... and {len(todo) - 5} more")
    if ask:
        print(f"   and the hook: {h[0]}")
    try:
        left, limit = audio.balance()
        print(f"ElevenLabs: {left:,} characters left of {limit:,}")
    except Exception:
        pass
    if input("Record them? (y/n) ").strip().lower() not in ("y", "yes", "o", "oui"):
        print("Nothing recorded.")
        return
    old = [n for n in todo if os.path.exists(lib.clip_file(L, n))]
    if old:   # a take that is replaced is kept, with its raw recording and its timings
        aside = os.path.join(raw, "_replaced_" + datetime.datetime.now().strftime("%y%m%d-%H%M%S"))
        os.makedirs(aside)
        for n in old:
            for f, name in ((lib.clip_file(L, n), f"{n:02d}.mp3"), (os.path.join(raw, f"{n:02d}.mp3"), f"raw_{n:02d}.mp3"),
                            (os.path.join(raw, f"{n:02d}.json"), f"raw_{n:02d}.json")):
                if os.path.exists(f):
                    shutil.move(f, os.path.join(aside, name))
    for n in todo:
        voice = per.get(speaker.get(n)) or audio.narrator(L)[0]
        rawf = os.path.join(raw, f"{n:02d}.mp3")
        audio.tts(tx[n], voice, audio.narrator(L)[1], rawf, speed=None if abs(speed - 1.0) < 0.001 else speed)
        got = clip_from(L, n, rawf, stretch)
        audio.changed(L, [n])
        print(f"{n:02d}.mp3 {got:6.1f} LUFS  {tx[n]}")
    if ask:
        voice = (L.get("video_voice") or {}).get("question") or audio.narrator(L)[0]
        audio.tts(h[0], voice, audio.narrator(L)[1], h[1], speed=None if abs(speed - 1.0) < 0.001 else speed)
        got = clip_from(L, 0, h[1], stretch, h[2])
        print(f"hook   {got:6.1f} LUFS  {h[0]}")
    if test:
        print(f"Listen to {lib.clip_file(L, todo[0])}. Good: run it again without --test. The pace is set afterwards, for all the takes at once: --stretch 0.8.")
        return
    if todo:
        audio.whisper(L, todo)
    left = audio.missing(L)
    print(f"{L['id']}: {len(todo)} take(s) made, {len(left)} line(s) still without one.")
    if left:
        return
    print()
    if abs(stretch - 1.0) < 0.001:   # the takes are at the natural pace until they are slowed
        print("Next, to slow them down (no characters are used; try 0.85 or 0.75 too, and listen):")
        print(f"   slow_takes.bat {L['id']} --stretch 0.8")
        print("Then:")
    else:
        print(f"These takes were slowed to {stretch} of their pace, like the others. Next:")
    print(f"   slow_video.bat {L['id']}      the video (with no pictures yet: the sound as .mp3, and the subtitles)")
    print("   2_audio.bat                              to upload the clips")


def pictures(folders, n):
    """the picture of each of the n scenes (a path or None): by the number its name begins with, else in name order"""
    files = []
    for d in folders:
        if os.path.isdir(d):
            files = sorted((f for f in os.listdir(d) if f.lower().endswith(PICTURES)), key=lib.natural)
            if files:
                files = [os.path.join(d, f) for f in files]
                break
    by = {}
    for f in files:
        head = lib.natural(os.path.basename(f))
        k = next((x for x in head[:2] if isinstance(x, int)), None) if head and (head[0] == "" or isinstance(head[0], int)) else None
        if k is not None:
            by.setdefault(k, f)
    if by:
        return [by.get(k) for k in range(1, n + 1)]
    return [files[k] if k < len(files) else None for k in range(n)]


def frame(path, W, H):
    """a picture made to fill the video's frame"""
    from PIL import Image, ImageEnhance, ImageFilter
    Image.MAX_IMAGE_PIXELS = None
    if not path:
        return Image.new("RGB", (W, H), (26, 30, 38))
    im = Image.open(path).convert("RGB")
    w, h = im.size

    def cover(pic):
        s = max(W / w, H / h)
        big = pic.resize((math.ceil(w * s), math.ceil(h * s)), Image.LANCZOS)
        x, y = (big.size[0] - W) // 2, (big.size[1] - H) // 2
        return big.crop((x, y, x + W, y + H))
    if w / h >= 1.2:   # a wide picture: it fills the frame, and what overflows is cut evenly
        return cover(im)
    back = ImageEnhance.Brightness(cover(im).filter(ImageFilter.GaussianBlur(W // 40))).enhance(0.55)
    s = H / h   # a tall or square one: whole, in the middle, over a blurred copy of itself
    front = im.resize((max(1, round(w * s)), H), Image.LANCZOS)
    back.paste(front, ((W - front.size[0]) // 2, 0))
    return back


def shape(path):
    """a picture's width against its height"""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(path) as im:
        return im.size[0] / im.size[1]


def srt_time(t):
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def clock(t):
    s = int(t)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def build(L, root, pause, per_second, beat):
    sys.path.insert(0, root)
    try:
        import make_video as mv   # the captions, the corner label and the end card are its own
    except ImportError:
        sys.exit(f"make_video.py is not in {root}: the captions are made by it")
    if L.get("type") != "dialogue" or not L.get("sections"):
        sys.exit(f"{L['id']}: a slow video is made from a dialogue with scenes")
    W, H = 1920, 1080
    name, secs = L["slug"], L["sections"]
    home = os.path.join(root, f"{L['course']}-{name}")
    os.makedirs(os.path.join(home, name), exist_ok=True)
    none = [l["n"] for s in secs for l in s["lines"] if not os.path.exists(lib.clip_file(L, l["n"]) or "")]
    if none:
        sys.exit(f"{L['id']}: {len(none)} line(s) have no take yet (first: line {none[0]}). slow_takes.bat first.")
    pics = pictures([os.path.join(home, name), home], len(secs))
    code = L.get("code")
    link = f"{mv.SITE}/{str(code).strip().lower()}" if code else None

    tr, titles, starts, subs = pan_video.Track(), [], [], []
    tr.t = LEAD
    h, opening, said = hook(L), None, False
    if h:   # the opening question, over the first picture
        a = tr.t
        d = tr.say(h[2]) if os.path.exists(h[2]) else 0.0
        said = d > 0
        b = a + (d + HOOK_TAIL if said else HOOK_TIME)
        opening = (a, b, L["video_hook"])
        subs.append((a, b, L["video_hook"], L.get("video_hook_en", "")))
        tr.t = b + 0.6
    for k, sec in enumerate(secs):
        starts.append(tr.t if k else 0.0)
        if sec.get("title"):
            titles.append((tr.t, tr.t + TITLE, f"{k + 1}. {sec['title']}"))
            tr.t += TITLE
        last = len(sec["lines"]) - 1
        for i, l in enumerate(sec["lines"]):
            if i and i == last:
                tr.t += beat
            a = tr.t
            d = tr.say(lib.clip_file(L, l["n"]))
            wait = pause + per_second * d
            b = a + d + max(0.3, wait - 0.15)   # the line stays up through its pause
            tr.caption(a, b, l.get("text", ""))
            subs.append((a, b, l.get("text", ""), (l.get("tr") or {}).get("en", "")))
            tr.t = a + d + wait
        tr.t += GAP
    speech = tr.t
    total = speech + (mv.END_CARD if link else 0)
    look = mv.PLATFORMS["YouTube"]
    print(f"  {L['id']:<44} {len(secs)} scenes, {sum(len(x['lines']) for x in secs)} lines, {clock(total)}, {W} x {H}")
    print(f"      pause {pause} s" + (f" + {per_second} s per second of speech" if per_second else "") + f", {beat} s more before each scene's last line")
    if opening:
        print("      hook: " + ("said and shown" if said else "shown only (slow_takes.bat makes its take)"))
    without = [str(k + 1) for k, p in enumerate(pics) if not p]
    if not any(pics):
        print(f"      no pictures in {os.path.join(home, name)}: the sound and the subtitles only, no video")
    elif without:
        print(f"      no picture for scene {', '.join(without)}: a plain dark frame. Pictures go in {os.path.join(home, name)}, named 1, 2, 3 ...")
    tall = [str(k + 1) for k, p in enumerate(pics) if p and shape(p) < 1.2]
    if tall:
        print(f"      tall picture for scene {', '.join(tall)}: shown whole over a blurred copy. A wide (16:9) one fills the frame.")

    stem = os.path.join(home, f"{name}_slow")
    for lang, col in (("fr", 2), ("en", 3)):
        rows = [(a, b, c[col - 2]) for a, b, *c in subs if c[col - 2]]
        if rows:
            with open(f"{stem}_{lang}.srt", "w", encoding="utf-8", newline="\n") as f:
                for i, (a, b, text) in enumerate(rows, 1):
                    f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n\n")
    with open(f"{stem}_chapters.txt", "w", encoding="utf-8", newline="\n") as f:
        for k, sec in enumerate(secs):
            f.write(f"{clock(starts[k])} {k + 1}. {sec.get('title', '')}".rstrip() + "\n")

    def sound_to(path):
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SOUND)
            tr.sound.extend(bytes(max(0, round(total * SOUND) * 4 - len(tr.sound))))
            w.writeframes(bytes(tr.sound))

    if not any(pics):   # no pictures yet: the sound alone, to hear the pace
        mp3 = f"{stem}.mp3"
        with tempfile.TemporaryDirectory() as tmp:
            sound_to(os.path.join(tmp, "sound.wav"))
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", "sound.wav", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", "sound.mp3"]
            if subprocess.run(cmd, cwd=tmp).returncode:
                sys.exit("\n  ffmpeg stopped: nothing usable was written")
            try:
                shutil.copyfile(os.path.join(tmp, "sound.mp3"), mp3)
            except PermissionError:   # the last one is open in a player, or Google Drive is still sending it
                old, mp3 = mp3, mp3[:-4] + datetime.datetime.now().strftime("_%H%M") + ".mp3"
                shutil.copyfile(os.path.join(tmp, "sound.mp3"), mp3)
                print(f"      {os.path.basename(old)} is open in another program and could not be replaced: the new one has another name.")
        print(f"      ->  {mp3}")
        print(f"          {os.path.basename(stem)}_fr.srt, _en.srt (subtitles), _chapters.txt (for the description)")
        print("      Put the pictures in the folder (1, 2, 3 ...) and run it again for the video.")
        return

    mp4 = f"{stem}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        from pathlib import Path
        mv.write_captions(Path(tmp) / "captions.ass", tr.cues, W, H, look["bottom"][mv.SLIDES], look["box"][mv.SLIDES], look.get("side"), link, speech, total)
        size = round(H * mv.WIDE["font_size"] * TITLE_SIZE)
        with open(os.path.join(tmp, "captions.ass"), "a", encoding="utf-8") as f:   # the scene titles: the captions' own style, bigger, in the middle
            if opening:
                f.write(f"Dialogue: 2,{mv.ass_time(opening[0])},{mv.ass_time(opening[1])},Cap,,0,0,0,,{{\\an5\\pos({W // 2},{round(H * 0.45)})\\fs{round(H * mv.WIDE['font_size'] * HOOK_SIZE)}\\b1\\fad(300,300)}}{opening[2]}\n")
            for a, b, text in titles:
                f.write(f"Dialogue: 2,{mv.ass_time(a)},{mv.ass_time(b)},Cap,,0,0,0,,{{\\an5\\pos({W // 2},{round(H * 0.42)})\\fs{size}\\b1\\fad(300,300)}}{text}\n")
        sound_to(os.path.join(tmp, "sound.wav"))
        edges = [round(s * FPS) for s in starts] + [round(total * FPS)]
        cmd, chain = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y"], ""
        for k, p in enumerate(pics):
            frame(p, W, H).save(os.path.join(tmp, f"s{k}.png"))
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{(edges[k + 1] - edges[k]) / FPS:.4f}", "-i", f"s{k}.png"]
            chain += f"[{k}:v]"
        cmd += ["-i", "sound.wav", "-filter_complex", f"{chain}concat=n={len(pics)}:v=1:a=0,subtitles=captions.ass,format=yuv420p[v]",
                "-map", "[v]", "-map", f"{len(pics)}:a", "-c:v", "libx264", "-crf", "18", "-tune", "stillimage", "-r", str(FPS),
                "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", "video.mp4"]
        if subprocess.run(cmd, cwd=tmp).returncode:
            sys.exit("\n  ffmpeg stopped: nothing usable was written")
        try:   # made on this computer's own disk, then put in the video folder
            shutil.copyfile(os.path.join(tmp, "video.mp4"), mp4)
        except PermissionError:   # the last video is open in a player, or Google Drive is still sending it
            old, mp4 = mp4, mp4[:-4] + datetime.datetime.now().strftime("_%H%M") + ".mp4"
            shutil.copyfile(os.path.join(tmp, "video.mp4"), mp4)
            print(f"      {os.path.basename(old)} is open in another program and could not be replaced: the new video has another name.")
    print(f"      ->  {mp4}")
    print(f"          {os.path.basename(stem)}_fr.srt, _en.srt (subtitles to upload), _chapters.txt (for the description)")


if __name__ == "__main__":
    args = sys.argv[1:]
    flags = {f: f in args for f in ("--record", "--test")}
    args = [a for a in args if a not in flags]
    opt, redo = {}, []
    for key in ("--to", "--speed", "--pause", "--per-second", "--beat", "--stretch"):
        if key in args:
            i = args.index(key)
            if i + 1 >= len(args):
                sys.exit(f"{key} needs a value")
            opt[key] = args[i + 1]
            del args[i:i + 2]
    if "--redo" in args:
        i = args.index("--redo")
        j = i + 1
        while j < len(args) and args[j].isdigit():
            redo.append(int(args[j]))
            j += 1
        if not redo:
            sys.exit("--redo needs the numbers of the lines: --redo 3 17")
        del args[i:j]
    try:
        speed, pause, per_second, beat = (float(opt.get(k, d)) for k, d in (("--speed", SPEED), ("--pause", PAUSE), ("--per-second", PER_SECOND), ("--beat", BEAT)))
    except ValueError:
        sys.exit("--speed, --pause, --per-second and --beat take a number")
    if not 0.7 <= speed <= 1.2:
        sys.exit("a speed is between 0.7 (slowest) and 1.2")
    if len(args) != 1:
        sys.exit(__doc__)
    L = audio.get(args[0].removesuffix(".json"))
    stretch = None
    if "--stretch" in opt:
        try:
            stretch = float(opt["--stretch"])
        except ValueError:
            sys.exit("--stretch takes a number: 0.8")
        if not 0.5 <= stretch <= 1.0:
            sys.exit("--stretch is between 0.5 (half the pace) and 1 (as recorded)")
    if stretch is not None:
        if flags["--test"] or redo:
            sys.exit("--stretch makes every clip again from its raw take: give it on its own")
        restretch(L, stretch)
    elif flags["--record"] or flags["--test"] or redo:
        record(L, speed, redo, flags["--test"])
    else:
        root = opt.get("--to", REELS)
        if not os.path.isdir(root):
            sys.exit(f"{root} is not there: the video folder is expected at {REELS} (or give one with --to)")
        build(L, root, pause, per_second, beat)
