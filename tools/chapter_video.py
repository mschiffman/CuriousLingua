"""The files make_video needs for a grammar chapter's reel, made from the clips already recorded: no new takes,
no ElevenLabs characters, but for the opening question of a chapter that has one (see "The hook" below).
What grammar_video.bat runs.

    python -E tools/chapter_video.py                                   lists the chapters and asks which ones
    python -E tools/chapter_video.py eng/grammar/g001_present_simple   one chapter (or several)
    python -E tools/chapter_video.py --all                             every chapter whose scene clips are recorded

Started with no chapter named, it shows every chapter with "video made" or "no video yet" (a chapter has a video
once its lesson file has a "video" line) and asks. Enter takes the chapters with no video yet, so a new batch does
not write the folders of the old ones again; numbers such as 12 14 take those chapters (a number alone takes every
chapter with that number, c1 only the French one); all takes every one.

It writes, in G:\\My Drive\\_VIDEO\\<course>-<slug>\\ (the folder record_scenes.bat uses for a speaking lesson):

    <slug>1.mp3, <slug>2.mp3 ...   each scene: its lines joined, with a short pause between them
    <slug>1.srt, <slug>2.srt ...   one caption per line, timed to the clips
    <slug>.md                      the wording, a "Slide N" part per scene, and the lesson's "Code: G1"
    <slug>\\                        an empty folder for the pictures: 1.png, 2.png ... one per scene,
                                   tall (9:16) for a reel. The chapter's own pictures are wide, for the page.

Then make_video.bat: tick the parts, "Stitch for ...". The name (g001_...) puts curiouslingua.com/g1 on the video.
Run it again after a new take of a line: the scene is joined again from the clips.

The hook. A chapter may open its reel with a question, to give the viewer a reason to stay: "video_hook" in the lesson
file, as for a speaking lesson (README.md, "The video's hook"). It is said and captioned at the start of part 1, over
picture 1, then a short pause, then scene 1: make_video needs nothing new. The hook is not a clip of the page. Its take
is made here, once, the first time the chapter's files are written: the tool shows the words and their number of
characters and asks before recording. It is read by the voice named in "video_voice": { "question": "<voice id>" }
(the course's voice when the lesson names none; name one when the hook is in another language than the course's),
levelled like the clips, and kept beside the lesson's raw takes (media\elevenlabs-raw\<lesson>\hook.mp3), which is
not uploaded. Answer n and the question is only shown, in silence, for HOOK_TIME seconds. A new take: --redo-hook.
A chapter with no "video_hook" is written exactly as before.
"""
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
import grammar_chapter
import lib

REELS = r"G:\My Drive\_VIDEO"   # the same folder as in tools/scene.py
GAP = 0.45                      # seconds of silence between two lines
TAIL = 0.20                     # and after the last line
HOOK_GAP = 0.90                 # after the opening question, before scene 1
HOOK_TIME = 5.0                 # the opening question when it has no take: seconds it is shown, in silence


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def hook(L, redo=False):
    """The chapter's opening question: (the words, its take or None), or None when the lesson has no "video_hook".
    The take is made here the first time, after asking; with redo, a new one is made and the old one moved aside."""
    shown = " ".join(str(L.get("video_hook") or "").split())
    text = lib.spoken(shown)
    if not text:
        return None
    raw = audio.paths(L)[1]
    rawf, take = os.path.join(raw, "hook_raw.mp3"), os.path.join(raw, "hook.mp3")
    if os.path.exists(take) and not redo:
        return shown, take
    voice = (L.get("video_voice") or {}).get("question") or audio.narrator(L)[0]
    print(f"  {L['id']}: the opening question has no take yet ({len(text)} characters, voice {voice}):\n      {text}")
    try:
        yes = input("      Record it? (y/n; n = the question is only shown) ").strip().lower() in ("y", "yes", "o", "oui")
    except EOFError:
        yes = False
    if not yes:
        return shown, take if os.path.exists(take) else None
    os.makedirs(raw, exist_ok=True)
    if os.path.exists(take):   # a new take: the old one is kept
        os.replace(take, os.path.join(raw, "hook_replaced_" + datetime.datetime.now().strftime("%y%m%d-%H%M%S") + ".mp3"))
    audio.tts(text, voice, audio.narrator(L)[1], rawf)
    audio.level(rawf, take, audio.VOICES[L["course"]]["lufs"], stereo=False)
    return shown, take


def hook_cues(text, d, take=None):
    """the question's captions: one per sentence. Each lasts as long as the voice takes to say it, read from the times
    ElevenLabs sent with the take (hook_raw.json beside it); without them, each gets its share of the d seconds by its
    length, which runs ahead of the voice when a sentence has pauses in it ("Look", "watch" and "see": ...)."""
    parts = [p for p in re.split(r"(?<=[.?!])\s+", text) if p] or [text]
    ends = hook_ends(parts, take, d)
    if not ends:
        size, t, ends = sum(len(p) for p in parts), 0.0, []
        for p in parts:
            t += d * len(p) / size
            ends.append(t)
    return [(a, b, p) for a, b, p in zip([0.0] + ends[:-1], ends, parts)]


def hook_ends(parts, take, d):
    """when each sentence of the question ends in the take, or None when the take's times cannot be used"""
    try:
        al = json.load(open(os.path.join(os.path.dirname(take), "hook_raw.json"), encoding="utf-8"))
        chars, start, end = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
        said = [p for p in re.split(r"(?<=[.?!])\s+", "".join(chars).strip()) if p]
        if len(said) != len(parts) or not end or end[-1] <= 0:
            return None
        k = d / max(end[-1], seconds(os.path.join(os.path.dirname(take), "hook_raw.mp3")))   # the levelled take is as long as the raw one, or nearly
        ends, i, whole = [], 0, "".join(chars)
        for n, s in enumerate(said):
            i = whole.index(s, i) + len(s)   # the place just after this sentence's last character
            if n == len(said) - 1:
                ends.append(d)
            else:
                j = next((x for x in range(i, len(chars)) if not chars[x].isspace()), i)   # where the next sentence starts
                ends.append(k * (end[i - 1] + start[j]) / 2)   # half way through the silence between the two
        return ends if all(a < b for a, b in zip([0.0] + ends[:-1], ends)) else None
    except Exception:
        return None


def one(L, home_root, redo_hook=False):
    ch = L["chapter"]
    number = {(w, t): n for n, (w, t) in enumerate(zip(L.get("clip_who", []), L.get("clips", [])), 1)}
    scenes, missing = [], []
    for s in ch["scenes"]:
        lines = []
        for l in s["lines"]:
            text = grammar_chapter.plain(l["text"])   # the caption and the script: the line as the page shows it (romaji for Japanese)
            n = number.get((grammar_chapter.SPEAKER.get(l["who"], "E"), grammar_chapter.said(l)))   # the clip: what the voice read
            f = lib.clip_file(L, n) if n else None
            if not f or not os.path.exists(f):
                missing.append(text)
            lines.append((text, f))
        scenes.append((s["title"], lines))
    if missing:
        print(f"  {L['id']}: {len(missing)} line(s) not recorded yet, nothing written (first: {missing[0]})")
        return False

    opening = hook(L, redo_hook)   # asked only once every line is known to be recorded

    home = os.path.join(home_root, f"{L['course']}-{L['slug']}")
    os.makedirs(os.path.join(home, L["slug"]), exist_ok=True)   # the pictures folder
    md = [f"# {L['title']}", ""] + ([f"Code: {str(L['code']).strip().upper()}", ""] if L.get("code") else [])
    total = 0.0
    for k, (title, lines) in enumerate(scenes, 1):
        name = os.path.join(home, f"{L['slug']}{k}")
        cmd, parts, t, cues = ["ffmpeg", "-v", "error", "-y"], [], 0.0, []
        head = []   # the opening question, in front of scene 1
        if k == 1 and opening:
            shown, take = opening
            d = seconds(take) if take else HOOK_TIME
            cues += hook_cues(shown, d, take)
            t += d + HOOK_GAP
            cmd += ["-i", take] if take else ["-f", "lavfi", "-t", str(HOOK_TIME), "-i", "anullsrc=r=48000:cl=stereo"]
            parts.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=pad_dur={HOOK_GAP}[a0]")
            head = [c[2] for c in cues]
        first = len(parts)
        for i, (text, f) in enumerate(lines, first):
            d = seconds(f)
            cues.append((t, t + d, text))
            pause = TAIL if i == first + len(lines) - 1 else GAP
            t += d + pause
            cmd += ["-i", f]
            parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad=pad_dur={pause}[a{i}]")
        graph = ";".join(parts) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[out]"
        subprocess.run(cmd + ["-filter_complex", graph, "-map", "[out]", "-b:a", "192k", name + ".mp3"], check=True)
        with open(name + ".srt", "w", encoding="utf-8", newline="\r\n") as f:
            for i, (a, b, text) in enumerate(cues, 1):
                f.write(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n")
        md += [f"## Slide {k}", ""] + head + [text for text, _ in lines] + [""]
        total += t
    open(os.path.join(home, L["slug"] + ".md"), "w", encoding="utf-8", newline="\n").write("\n".join(md))
    have = [p for p in os.listdir(os.path.join(home, L["slug"])) if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    said = "" if not opening else ", opens with its question (said)" if opening[1] else ", opens with its question (shown only)"
    print(f"  {L['id']:<44} {len(scenes)} scenes, {total:4.0f} s{said}  ->  {home}" + ("" if len(have) >= len(scenes) else f"\n      pictures still to add: {L['slug']}\\1.png ... {len(scenes)}.png, tall (9:16)"))
    return True


def number(L):
    """12 for the chapter with "code": "G12"; None when it has no number."""
    digits = re.sub(r"\D", "", str(L.get("code") or ""))
    return int(digits) if digits else None


def choose(chapters):
    """Asked when no chapter is named: Enter = those with no video yet, numbers = those chapters, all = every one."""
    fresh = [L for L in chapters if not L.get("video")]
    print("Grammar chapters:")
    for L in chapters:
        print(f"  {str(L.get('code') or ''):<5}{L['id']:<46}{'video made' if L.get('video') else 'no video yet'}")
    hint = ", ".join(str(L.get("code") or L["slug"]) for L in fresh) or "none"
    try:
        said = input(f"\nWhich chapters? Enter = those with no video yet ({hint}), or numbers such as 12 14 (c1 c2 for the French ones), or all: ").strip().lower()
    except EOFError:
        said = ""
    if said == "all":
        return chapters
    wanted = [(letter, int(n)) for letter, n in re.findall(r"([a-z]?)\s*0*(\d+)", said)]   # "12" is G12 and C12; "c1" is the French chapter alone
    if wanted:
        letter_of = lambda L: str(L.get("code") or "").strip()[:1].lower()
        return [L for L in chapters if any(n == number(L) and letter in ("", letter_of(L)) for letter, n in wanted)]
    return fresh


if __name__ == "__main__":
    args = sys.argv[1:]
    root = REELS
    if "--to" in args:   # another folder than _VIDEO
        root = args[args.index("--to") + 1]
        del args[args.index("--to"):args.index("--to") + 2]
    everything, redo_hook = "--all" in args, "--redo-hook" in args
    picks = [a.replace("\\", "/").removesuffix(".json") for a in args if a not in ("--all", "--redo-hook")]
    if not os.path.isdir(root):
        sys.exit(f"{root} is not there: the video folder is expected at {REELS} (or give one with --to)")
    chapters = [L for L in lib.lessons() if L.get("chapter")]
    chosen = [L for L in chapters if L["id"] in picks] if picks else chapters if everything else choose(chapters)
    n = sum(one(L, root, redo_hook) for L in chosen)
    print(f"{n} chapter(s). Next: put the tall pictures in each folder, then make_video.bat, tick the parts, Stitch.")
