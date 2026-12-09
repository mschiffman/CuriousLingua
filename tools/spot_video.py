"""The reel files of a hotspot picture, made from its lesson file: no editing by hand, no new takes, no ElevenLabs
characters. What vocab_video.bat runs.

    python -E tools/spot_video.py eng/vocabulary/kitchen_hotspots                    the whole picture
    python -E tools/spot_video.py eng/vocabulary/kitchen_hotspots --words fridge,toaster,oven,sink --name kitchen_a
                                                                                     some of its words, as another video
    python -E tools/spot_video.py eng/vocabulary/kitchen_hotspots --tall             a tall (9:16) video for a reel; wide (16:9) if not said

The boxes that make the page's hotspots are the highlights of the video: each thing is shown close up, the rest of the
picture dimmed, for as long as its word's clip lasts. It writes, in G:\\My Drive\\_VIDEO\\<course>-<name>\\ :

    <name>1                 the opening: the whole picture, with the question (HOOK)
    <name>2 ...             teach: one part per word. The thing lit up, the word said and shown
    <name>N                 left empty for the Emma and Lucas scene: you add <name>N.mp3, <name>N.srt and <name>\\N.png
    <name>N+1 ...           recall: the same things in another order. Lit up with the question, a silence, then the word
    then, two by two        use it (the spots with a "sentence" and its clip, in another order again): the whole picture and the
                            sentence with its word missing; then the thing lit up, the sentence said and shown whole, its word in capitals
    <name>\\1.png ...        the pictures, one per part, in the shape of the video
    <name>.md               the scene's wording as "Slide N", when a script (<slug>.md) sits beside the lesson file

Each part is an .mp3 and an .srt, so make_video.bat takes them as they are: tick the parts, "Stitch for ...".
The recall question is the lesson's "video_ask": { "text": "What is this?", "audio": "28.mp3" } (a clip in "glossary_dir");
with no "audio" the question is only shown. "video_hook" is the opening's question and "video_use" what is said over a
sentence with its word missing, both in the same form (a "video_use" with no "text" shows only the sentence).
A lesson with "code" gets "Code: ..." in the .md, which puts its address on the video.
Run it again after a new take of a word or a moved box: everything it wrote is written again; the scene's files are yours
and are left alone. A bigger copy of the picture, under the same name in master in the video folder
(G:\\My Drive\\_VIDEO\\master\\house_cutout.jpeg), is used in place of the site's: the close-ups stay sharp.
The captions show each word with its article ("full") when the lesson gives one. Needs Pillow and ffmpeg.
"""
import os
import random
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

REELS = r"G:\My Drive\_VIDEO"   # the same folder as in tools/scene.py
# The shape of the video: width, height, and the heights between which the picture sits.
#   wide  the captions go under the picture (make_video: "Make for YouTube" puts them at the bottom)
#   tall  a reel: under the bar Facebook and Shorts put at the top, above the captions (about a third of the way up) and the page name
SHAPES = {"wide": (1920, 1080, (28, 896)), "tall": (1080, 1920, (236, 1090))}
W, H, PANEL = SHAPES["wide"]
HOOK = "Can you name these {n} things?"
ASK = "What is this?"
HOOK_TIME = 2.0                 # seconds of the opening
THINK = 2.0                     # recall: seconds of silence between the question and the word
READ = 3.5                      # use it: seconds the sentence with its word missing stays up before the answer
BLANK = "_____"                 # what stands for the missing word
ROOM = 1.7                      # how much of the picture around a thing is shown: 1 = the thing fills the panel
MAX_ZOOM = 2.2                  # never enlarge the picture more than this (a small thing would turn to mush)
DIM = 0.38                      # brightness of the picture outside the lit box
DOT = 12                        # a spot with no "w" and "h" (a dot): the side of its box, in percent of the picture's width


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(path, cues):
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        for i, (a, b, text) in enumerate(cues, 1):
            f.write(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n")


def sound(dest, clip=None, delay=0.0, length=0.0, before=None):
    """clip, after `delay` seconds of silence; or `length` seconds of silence when there is no clip.
    before: another clip said first (the question); the silence then comes between the two.
    clip and length: the clip, then silence until `length` seconds have passed."""
    fmt = "aresample=48000,aformat=channel_layouts=stereo"
    if clip and length:
        cmd = ["-i", clip, "-af", f"{fmt},apad=whole_dur={length}"]
    elif clip and before:
        cmd = ["-i", before, "-i", clip, "-filter_complex", f"[0:a]{fmt},apad=pad_dur={delay}[q];[1:a]{fmt}[w];[q][w]concat=n=2:v=0:a=1"]
    elif clip:
        cmd = ["-i", clip, "-af", f"{fmt},adelay={round(delay * 1000)}:all=1"]
    else:
        cmd = ["-f", "lavfi", "-t", f"{length}", "-i", "anullsrc=r=48000:cl=stereo"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *cmd, "-b:a", "192k", dest], check=True)


def frame(picture, box=None):
    """A tall picture for one part. box = (left, top, right, bottom) in pixels of `picture`: that thing close up and lit,
    the rest dimmed. No box: the whole picture."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    pw, ph = picture.size
    top, bottom = PANEL
    zone = bottom - top
    back = picture.resize((round(pw * H / ph), H)).crop(((round(pw * H / ph) - W) // 2, 0, (round(pw * H / ph) - W) // 2 + W, H))   # the picture itself, out of focus, behind everything
    out = ImageEnhance.Brightness(back.filter(ImageFilter.GaussianBlur(40))).enhance(0.45)
    if box is None:
        view = (0, 0, pw, ph)
    else:
        bw, bh = box[2] - box[0], box[3] - box[1]
        vw = max(bw * ROOM, bh * ROOM * W / zone, W / MAX_ZOOM)
        vw = min(vw, pw, ph * W / zone)
        vh = vw * zone / W
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        left = min(max(cx - vw / 2, 0), pw - vw)
        up = min(max(cy - vh / 2, 0), ph - vh)
        view = (left, up, left + vw, up + vh)
    scale = min(W / (view[2] - view[0]), zone / (view[3] - view[1]))
    size = (round((view[2] - view[0]) * scale), round((view[3] - view[1]) * scale))
    shot = picture.resize(size, Image.LANCZOS, box=view)
    if box is not None:
        lit = [round((box[0] - view[0]) * scale), round((box[1] - view[1]) * scale), round((box[2] - view[0]) * scale), round((box[3] - view[1]) * scale)]
        lit = [max(lit[0], 6), max(lit[1], 6), min(lit[2], size[0] - 6), min(lit[3], size[1] - 6)]
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(lit, radius=26, fill=255)
        shot = Image.composite(shot, ImageEnhance.Brightness(shot).enhance(DIM), mask.filter(ImageFilter.GaussianBlur(3)))
        ImageDraw.Draw(shot).rounded_rectangle(lit, radius=26, outline=(255, 255, 255), width=7)
    corner = Image.new("L", size, 0)
    ImageDraw.Draw(corner).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=36, fill=255)
    out.paste(shot, ((W - size[0]) // 2, top + (zone - size[1]) // 2), corner)
    return out


def cut(p):
    """a spot's sentence in three parts: before the word, the word, after it (as the page does)"""
    s, w = p["sentence"], p.get("gap") or p["fr"]
    k = s.lower().find(w.lower())
    return (s, "", "") if k < 0 else (s[:k], s[k:k + len(w)], s[k + len(w):])


def said(L, key):
    """a lesson's "video_hook", "video_ask" or "video_use": (text, clip). A plain string is the text alone."""
    v = L.get(key) or {}
    v = {"text": v} if isinstance(v, str) else v
    gd = L.get("glossary_dir", "")
    clip = lib.find("media/" + gd + v["audio"]) if gd and v.get("audio") else None
    if v.get("audio") and not clip:
        sys.exit(f'"{key}": {gd}{v["audio"]} is not in media/')
    return v.get("text"), clip


def scene_lines(md):
    """the spoken lines of a script (**Emma:** ...), without the names"""
    out = []
    for line in open(md, encoding="utf-8-sig").read().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(re.sub(r"^\*\*[^*]+\*\*\s*", "", line))
    return out


def shown(p):
    """a word as the captions show it: with its article ("full": une chambre) when the lesson gives one, as its clip says it"""
    return p.get("full") or p["fr"]


def master(img, root, home):
    """A bigger copy of a lesson picture, kept for the videos: the site's own is made small for phones, and a close-up of a
    small thing enlarges it. A file with the picture's name (house_cutout.png, .jpg, .jpeg or .webp) in the video's own
    folder, or in master in the video folder (G:\\My Drive\\_VIDEO\\master), is used in place of the site's picture."""
    stem = os.path.splitext(os.path.basename(img))[0]
    for folder in (home, os.path.join(root, "master")):
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            f = os.path.join(folder, stem + ext)
            if os.path.exists(f) and not os.path.samefile(f, img):
                return f
    return None


def one(L, root, name=None, words=None, shape="wide"):
    from PIL import Image
    global W, H, PANEL
    W, H, PANEL = SHAPES[shape]
    name = name or L["slug"]
    gd = L.get("glossary_dir", "")
    things, missing = [], []
    for s in L.get("slides", []):
        img = lib.find(s["img"])
        if not img:
            sys.exit(f'{s["img"]} is not on disk')
        for p in s.get("spots", []):
            if words and p["fr"].lower() not in words:
                continue
            clip = lib.find("media/" + gd + p["audio"]) if gd and p.get("audio") else None
            if not clip:
                missing.append(p["fr"])
            things.append((img, p, clip))
    if words and len(things) != len(words):
        sys.exit(f'--words: not in the lesson: {", ".join(sorted(set(words) - {p["fr"].lower() for _, p, _ in things}))}')
    if missing:
        print(f"  {L['id']}: {len(missing)} word(s) with no clip yet, nothing written (first: {missing[0]})")
        return False
    if not things:
        return False

    home = os.path.join(root, f"{L['course']}-{name}")
    pics = os.path.join(home, name)
    os.makedirs(pics, exist_ok=True)
    opened = {}

    def picture(img):
        if img not in opened:
            pic = Image.open(img).convert("RGB")
            big = master(img, root, home)
            if big:   # the boxes are in percent of the picture, so a bigger copy of the same picture takes them as they are
                m = Image.open(big).convert("RGB")
                if abs(m.size[0] / m.size[1] - pic.size[0] / pic.size[1]) < 0.01 and m.size[0] > pic.size[0]:
                    print(f"      picture: {big} ({m.size[0]} x {m.size[1]}), in place of the site's ({pic.size[0]} x {pic.size[1]})")
                    pic = m
                else:
                    print(f"      {big} is not a bigger copy of {os.path.basename(img)}: the site's picture is used")
            opened[img] = pic
        return opened[img]

    def lit(img, p):
        pw, ph = picture(img).size
        w = p.get("w", DOT) / 100 * pw
        h = p["h"] / 100 * ph if p.get("h") else w
        cx, cy = p["x"] / 100 * pw, p["y"] / 100 * ph
        return frame(picture(img), (max(cx - w / 2, 0), max(cy - h / 2, 0), min(cx + w / 2, pw), min(cy + h / 2, ph)))

    part = lambda k: os.path.join(home, f"{name}{k}")
    total = 0.0
    # 1: the opening
    whole = {}   # the whole picture, nothing lit

    def wide_shot(img):
        if img not in whole:
            whole[img] = frame(picture(img))
        return whole[img]

    text, clip = said(L, "video_hook")
    wide_shot(things[0][0]).save(os.path.join(pics, "1.png"))
    sound(part(1) + ".mp3", clip) if clip else sound(part(1) + ".mp3", length=HOOK_TIME)
    d = seconds(part(1) + ".mp3")
    srt(part(1) + ".srt", [(0, d, text or HOOK.format(n=len(things)))])
    total += d + 1.5
    # teach: in the order of the lesson file
    k = 1
    shots = {}
    for img, p, clip in things:
        k += 1
        shots[id(p)] = lit(img, p)
        shots[id(p)].save(os.path.join(pics, f"{k}.png"))
        sound(part(k) + ".mp3", clip)
        d = seconds(part(k) + ".mp3")
        srt(part(k) + ".srt", [(0, d, shown(p))])
        total += d + 1.5
    scene = k = k + 1   # this number is the scene's
    # recall: another order, the same every time the tool is run
    again = things[:]
    random.Random(name).shuffle(again)
    if len(again) > 1 and again[0][1] is things[-1][1]:   # not the thing that was shown last
        again.append(again.pop(0))
    question, asked = said(L, "video_ask")
    wait = (seconds(asked) if asked else 0.0) + THINK   # when the word comes
    for img, p, clip in again:
        k += 1
        shots[id(p)].save(os.path.join(pics, f"{k}.png"))
        sound(part(k) + ".mp3", clip, delay=THINK, before=asked)
        d = seconds(part(k) + ".mp3")
        srt(part(k) + ".srt", [(0, wait, question or ASK), (wait, d, shown(p)[:1].upper() + shown(p)[1:] + ".")])
        total += d + 1.5
    # use it: the sentence with its word missing over the whole picture, then the thing lit up and the sentence said
    use = [(img, p, lib.find("media/" + gd + p["sentence_audio"])) for img, p, _ in things if p.get("sentence") and p.get("sentence_audio") and cut(p)[1]]
    use = [t for t in use if t[2]]
    random.Random(name + " use").shuffle(use)
    if len(use) > 1 and use[0][1] is again[-1][1]:
        use.append(use.pop(0))
    prompt, prompted = said(L, "video_use")
    for img, p, clip in use:
        a, w, b = cut(p)
        k += 1
        wide_shot(img).save(os.path.join(pics, f"{k}.png"))
        sound(part(k) + ".mp3", prompted, length=max(READ, seconds(prompted) + 2.0)) if prompted else sound(part(k) + ".mp3", length=READ)
        d = seconds(part(k) + ".mp3")
        srt(part(k) + ".srt", [(0, d, (prompt + " " if prompt else "") + a + BLANK + b)])
        total += d + 1.5
        k += 1
        shots[id(p)].save(os.path.join(pics, f"{k}.png"))
        sound(part(k) + ".mp3", clip)
        d = seconds(part(k) + ".mp3")
        srt(part(k) + ".srt", [(0, d, a + w.upper() + b)])
        total += d + 1.5
    for old in range(k + 1, k + 60):   # parts left from a longer run
        for f in (part(old) + ".mp3", part(old) + ".srt", os.path.join(pics, f"{old}.png")):
            if os.path.exists(f):
                os.remove(f)

    script = os.path.splitext(L["file"])[0] + ".md"
    md = [f"# {L.get('title', name)}", ""] + ([f"Code: {str(L['code']).strip().upper()}", ""] if L.get("code") else [])
    if os.path.exists(script):
        md += [f"## Slide {scene}", ""] + scene_lines(script) + [""]
    if len(md) > 2:
        open(os.path.join(home, name + ".md"), "w", encoding="utf-8", newline="\n").write("\n".join(md))
    have = all(os.path.exists(f) for f in (part(scene) + ".mp3", part(scene) + ".srt")) and any(
        os.path.exists(os.path.join(pics, f"{scene}{e}")) for e in (".png", ".jpg", ".jpeg", ".webp"))
    print(f"  {L['id']:<44} {len(things)} words, parts 1 to {k}, about {total:.0f} s without the scene  ->  {home}")
    print(f"      part {scene} is the scene: " + ("its files are there" if have else f"add {name}{scene}.mp3, {name}{scene}.srt and {name}\\{scene}.png ({shape}), or stitch without it"))
    return True


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = {}
    shape = "tall" if "--tall" in args else "wide"
    args = [a for a in args if a not in ("--tall", "--wide")]
    for key in ("--to", "--name", "--words"):
        if key in args:
            opt[key] = args[args.index(key) + 1]
            del args[args.index(key):args.index(key) + 2]
    root = opt.get("--to", REELS)
    picks = [a.replace("\\", "/").removesuffix(".json") for a in args]
    if not picks:
        sys.exit(__doc__)
    if not os.path.isdir(root):
        sys.exit(f"{root} is not there: the video folder is expected at {REELS} (or give one with --to)")
    words = [w.strip().lower() for w in opt["--words"].split(",") if w.strip()] if opt.get("--words") else None
    found = [L for L in lib.lessons() if L.get("type") == "hotspots" and L["id"] in picks]
    if not found:
        sys.exit(f"no hotspot lesson named {', '.join(picks)}")
    n = sum(one(L, root, opt.get("--name"), words, shape) for L in found)
    print(f"{n} picture(s). Next: make_video.bat, tick the parts, Stitch.")
