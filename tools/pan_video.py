"""A moving video of one wide picture: the camera travels over it, stops at each thing and its word is said and shown.
What pan_video.bat runs. Uses no ElevenLabs characters.

    python -E tools/pan_video.py fr/vocabulary/montagne_hotspots              wide (16:9), captions placed for YouTube
    python -E tools/pan_video.py fr/vocabulary/montagne_hotspots --tall       tall (9:16), captions placed for Facebook
    python -E tools/pan_video.py fr/vocabulary/montagne_hotspots --tall --for youtube_shorts
    python -E tools/pan_video.py fr/vocabulary/montagne_hotspots --draft      half size, quick: to look at the camera
    python -E tools/pan_video.py fr/vocabulary/montagne_hotspots --stills     one picture per stop, no video: to check the boxes

The lesson is a hotspot page with one picture. Its boxes, in the order of the lesson file, are the camera's stops.
The video, written whole (nothing to stitch) to G:\\My Drive\\_VIDEO\\<course>-<slug>\\<slug>_<platform>.mp4 :

    1  the question   the whole picture, with "video_hook" (said too, when it has a take: slow\\hook.mp3)
    2  the tour       stop by stop: the word said, a pause to repeat it, the word again. The word is written on the
                      thing itself, not at the bottom: at the middle of its box, or at "lx", "ly" (percent of the
                      picture) when the spot gives them
    3  the story      the scenes of the speaking lesson named in "video_scene" (fr/speaking/<lesson>), line by line.
                      The camera goes to a thing when a line names it. Left out when that lesson has no clips yet,
                      or when the lesson says "video_story": false (the address at the end is still that lesson's)
    4  find it        when the lesson has "video_find" ("Où est {the} ?"): the whole picture and the question, a
                      silence to look, then a dot on the thing, its word written beside the dot and said. The
                      camera stays on the whole picture. Every thing once, in another order. {the} is le, la or l' from the spot's gender ("the": "l'" on
                      a spot when that is wrong, or "find": the whole question)
    5  think          when the lesson has "video_quiz": [{ "q": "Qu'est-ce qu'il y a derrière le plateau ?",
                      "answer": "montagne" }]: the whole picture and the question, a silence, then the dot and
                      the word of the answer, as in find it
    6  recall         when the lesson has "video_ask": the stops from last to first, the question at the bottom,
                      a silence, then the word on the thing
    7  the address    the whole picture and the end card, as make_video does (the code of the "video_scene" lesson; with none, the lesson's own
                      "code", or no address)

Which recordings: a slow take made by record_slow_clear.bat, in the video's folder (slow\\montagne.mp3, said slowly;
slow\\montagne_n.mp3, at the usual pace; slow\\line01.mp3 ...; hook.mp3, find_montagne.mp3, quiz01.mp3 and ask.mp3 for the
questions), is used when it is there. Without them the tour says the
site's clip twice and the story plays the speaking lesson's own clips.
The picture: a bigger copy under the same name in master in the video folder (G:\\My Drive\\_VIDEO\\master\\) is used in
place of the site's, so close views stay sharp. The captions, the corner label and the end card are make_video's own.
Run it again after a new take or a moved box: the video is written again. Needs Pillow and ffmpeg.
"""
import math
import os
import datetime
import random
import shutil
import subprocess
import sys
import tempfile
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

REELS = r"G:\My Drive\_VIDEO"   # the same folder as in tools/spot_video.py
FPS = 30
HOOK = "Can you name these {n} things?"
ASK = "What is this?"
HOOK_TIME = 3.0     # seconds the question stays up when it is not said
LEAD = 0.4          # the tour: silence after the camera stops, before the word
REPEAT = 1.6        # ... silence between the two takes of the word: time to say it aloud
TAIL = 0.9          # ... and after the second take, before the camera leaves
THINK = 2.5         # recall and think: silence between the question and the word
LOOK = 2.0          # find it: silence over the whole picture after the question, before the camera goes
LINE_GAP = 0.7      # the story: silence between two lines (longer when the camera has to travel)
TITLE_TIME = 2.0    # the story: seconds its title stays up over the whole picture
ROOM = 1.5          # how much of the picture around a box a stop shows: 1 = the box fills the frame
MAX_ZOOM = 1.25     # never enlarge the picture's own pixels more than this
MOVE = (1.6, 1.3, 4.5)   # a camera move: shortest, seconds added per screen travelled, longest
DOT = 0.013         # find it and think: the dot on the thing, its radius as a part of the video's shorter side
BETWEEN = 0.8       # ... and the silence between an answer and the next question
LABEL = 1.25        # a word written on its thing: its size, against the captions' (1 = the same)
EDGE = (0.16, 0.84, 0.16, 0.80)   # ... and how near the sides of the video its middle may come: left, right, top, bottom
SOUND = 48000       # the video's sound: samples per second, stereo


def pcm(path):
    """a clip as raw sound: 16 bits, stereo, SOUND samples per second"""
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "2", "-ar", str(SOUND), "-"], capture_output=True, check=True)
    return out.stdout


class Track:
    """the video's sound and captions, laid down as the plan is written"""

    def __init__(self):
        self.t, self.sound, self.cues, self.labels = 0.0, bytearray(), [], []

    def say(self, clip):
        """the clip, at this moment; returns its length in seconds"""
        if not clip:
            return 0.0
        data = pcm(clip)
        at = round(self.t * SOUND) * 4
        self.sound.extend(bytes(max(0, at - len(self.sound))))
        self.sound[at:at + len(data)] = data
        return len(data) / 4 / SOUND

    def caption(self, a, b, text):
        if text and b > a:
            self.cues.append((a, b, text, None))

    def label(self, a, b, text, xy, dot=None, size=LABEL):
        """a word written on the picture, its middle at xy (pixels of the video); dot: a dot drawn at that point too"""
        if text and b > a:
            self.labels.append((a, b, text, xy, dot, size))


class Camera:
    """A view is (centre x, centre y, width) in pixels of the picture; its height follows from the shape of the video.
    A view wider or taller than the picture shows all of it, over the picture itself out of focus."""

    def __init__(self, picture, size):
        from PIL import ImageEnhance, ImageFilter
        self.W, self.H = size
        self.pic = [picture]
        while min(self.pic[-1].size) > 2 * max(size):   # smaller copies, so that no frame shrinks the picture by more than two
            self.pic.append(self.pic[-1].reduce(2))
        pw, ph = picture.size
        small = picture.resize((max(1, round(pw * self.H / ph / 8)), max(1, self.H // 8)))
        back = small.resize((round(pw * self.H / ph), self.H)).crop(((round(pw * self.H / ph) - self.W) // 2, 0, (round(pw * self.H / ph) - self.W) // 2 + self.W, self.H))
        self.back = ImageEnhance.Brightness(back.filter(ImageFilter.GaussianBlur(40))).enhance(0.45)
        self.whole = (pw / 2, ph / 2, max(pw, ph * self.W / self.H))

    def stop(self, box):
        """the view for a box (left, top, right, bottom): the box and some room around it, never outside the picture"""
        pw, ph = self.pic[0].size
        bw, bh = box[2] - box[0], box[3] - box[1]
        vw = max(bw * ROOM, bh * ROOM * self.W / self.H, self.W / MAX_ZOOM)
        vw = min(vw, pw, ph * self.W / self.H)
        vh = vw * self.H / self.W
        cx = min(max((box[0] + box[2]) / 2, vw / 2), pw - vw / 2)
        cy = min(max((box[1] + box[3]) / 2, vh / 2), ph - vh / 2)
        return (cx, cy, vw)

    def shot(self, view):
        from PIL import Image
        cx, cy, vw = view
        vh = vw * self.H / self.W
        left, top, scale = cx - vw / 2, cy - vh / 2, self.W / vw
        pw, ph = self.pic[0].size
        k = min(len(self.pic) - 1, max(0, int(math.log2(max(1.0, 1 / scale)))))
        src, f = self.pic[k], 2 ** k
        a = (max(left, 0.0), max(top, 0.0), min(left + vw, pw), min(top + vh, ph))   # the part of the picture in view
        if a == (left, top, left + vw, top + vh):
            return src.resize((self.W, self.H), Image.BICUBIC, box=tuple(v / f for v in a))
        x0, y0 = round((a[0] - left) * scale), round((a[1] - top) * scale)
        x1, y1 = round((a[2] - left) * scale), round((a[3] - top) * scale)
        out = self.back.copy()
        if x1 > x0 and y1 > y0:
            out.paste(src.resize((x1 - x0, y1 - y0), Image.BICUBIC, box=tuple(v / f for v in a)), (x0, y0))
        return out

    def path(self, a, b, pace=MOVE):
        """(seconds, the views of a move from a to b): slow at both ends"""
        mid = math.sqrt(a[2] * b[2])
        far = math.hypot(b[0] - a[0], b[1] - a[1]) / mid + abs(math.log(b[2] / a[2]))
        if far < 0.02:
            return 0.0, []
        t = min(max(pace[0] + pace[1] * far, pace[0]), pace[2])
        n = max(2, round(t * FPS))
        views = []
        for i in range(1, n + 1):
            u = 0.5 - 0.5 * math.cos(math.pi * i / n)
            views.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] * (b[2] / a[2]) ** u))
        return n / FPS, views


def master(img, root, home):
    """a bigger copy of the lesson's picture, kept for the videos (as tools/spot_video.py finds it)"""
    stem = os.path.splitext(os.path.basename(img))[0]
    for folder in (home, os.path.join(root, "master")):
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            f = os.path.join(folder, stem + ext)
            if os.path.exists(f) and not os.path.samefile(f, img):
                return f
    return None


def said(L, key, slow):
    """a lesson's "video_hook" or "video_ask": (text, clip). A plain string is the text alone.
    A take in the video's slow folder (hook.mp3, ask.mp3) comes first."""
    v = L.get(key) or {}
    v = {"text": v} if isinstance(v, str) else v
    take = os.path.join(slow, key.removeprefix("video_") + ".mp3")
    if os.path.exists(take):
        return v.get("text"), take
    gd = L.get("glossary_dir", "")
    clip = lib.find("media/" + gd + v["audio"]) if gd and v.get("audio") else None
    if v.get("audio") and not clip:
        sys.exit(f'"{key}": {gd}{v["audio"]} is not in media/')
    return v.get("text"), clip


def shown(p):
    return p.get("full") or p["fr"]


def find_question(L, p):
    """the question that sends the learner looking for a thing: the spot's own "find", or the lesson's "video_find"
    with {the} filled in (le, la or l' from the gender, unless the spot gives "the")"""
    if p.get("find"):
        return p["find"]
    v = L.get("video_find")
    v = v.get("text") if isinstance(v, dict) else v
    if not v:
        return None
    the = p.get("the")
    if the is None:
        the = "l'" if p["fr"][:1].lower() in "aeiouyàâéèêëîïôöûüœ" else {"m": "le ", "f": "la "}.get(p.get("g"), "")
    return v.replace("{the}", the + p["fr"]).replace("{word}", p["fr"])


def clip_stem(p):
    return os.path.splitext(p["audio"])[0] if p.get("audio") else p["fr"]


def named(text, things, now):
    """the stop a line of the story sends the camera to: the last thing it names that the camera is not already on"""
    low, best = text.lower(), None
    for k, p in enumerate(things):
        at = low.rfind(p["fr"].lower())
        if at >= 0 and k != now and (best is None or at > best[0]):
            best = (at, k)
    return None if best is None else best[1]


def one(L, root, shape="wide", platform=None, draft=False, stills=False):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    sys.path.insert(0, root)
    try:
        import make_video as mv   # the captions, the corner label and the end card are its own
    except ImportError:
        sys.exit(f"make_video.py is not in {root}: the captions are made by it")
    platform = platform or ("YouTube" if shape == "wide" else "Facebook")
    W, H = (1920, 1080) if shape == "wide" else (1080, 1920)
    if draft:
        W, H = W // 2, H // 2
    name, gd = L["slug"], L.get("glossary_dir", "")
    slides = L.get("slides", [])
    if len(slides) != 1:
        sys.exit(f"{L['id']}: a panning video is for a hotspot page with one picture (this one has {len(slides)})")
    things = slides[0].get("spots", [])
    img = lib.find(slides[0]["img"])
    if not img:
        sys.exit(f'{slides[0]["img"]} is not on disk')
    home = os.path.join(root, f"{L['course']}-{name}")
    slow = os.path.join(home, "slow")
    os.makedirs(home, exist_ok=True)

    pic = Image.open(img).convert("RGB")
    big = master(img, root, home)
    if big:
        m = Image.open(big).convert("RGB")
        if abs(m.size[0] / m.size[1] - pic.size[0] / pic.size[1]) < 0.01 and m.size[0] > pic.size[0]:
            print(f"      picture: {big} ({m.size[0]} x {m.size[1]}), in place of the site's ({pic.size[0]} x {pic.size[1]})")
            pic = m
        else:
            print(f"      {big} is not a bigger copy of {os.path.basename(img)}: the site's picture is used")
    cam = Camera(pic, (W, H))
    pw, ph = pic.size

    def view(p):
        w = p.get("w", 12) / 100 * pw
        h = p["h"] / 100 * ph if p.get("h") else w
        cx, cy = p["x"] / 100 * pw, p["y"] / 100 * ph
        return cam.stop((max(cx - w / 2, 0), max(cy - h / 2, 0), min(cx + w / 2, pw), min(cy + h / 2, ph)))

    views = [view(p) for p in things]

    def on(p, v):
        """where a thing's word is written, in pixels of the video, while the camera is at v"""
        x, y = p.get("lx", p["x"]) / 100 * pw, p.get("ly", p["y"]) / 100 * ph
        vh = v[2] * H / W
        x, y = (x - (v[0] - v[2] / 2)) * W / v[2], (y - (v[1] - vh / 2)) * H / vh
        return (round(min(max(x, EDGE[0] * W), EDGE[1] * W)), round(min(max(y, EDGE[2] * H), EDGE[3] * H)))
    if stills:
        folder = os.path.join(home, "stops")
        os.makedirs(folder, exist_ok=True)
        cam.shot(cam.whole).save(os.path.join(folder, "0_whole.jpg"), quality=90)
        for k, (p, v) in enumerate(zip(things, views), 1):
            cam.shot(v).save(os.path.join(folder, f"{k}_{os.path.splitext(p.get('audio') or p['fr'])[0]}.jpg"), quality=90)
        print(f"  {L['id']}: {len(things)} stops, one picture each  ->  {folder}")
        return True

    # the recordings: a slow take from the video's folder when there is one, else the site's clip
    words, missing, slow_n = [], [], 0
    for p in things:
        site = lib.find("media/" + gd + p["audio"]) if gd and p.get("audio") else None
        stem = os.path.splitext(p["audio"])[0] if p.get("audio") else None
        first = stem and os.path.join(slow, stem + ".mp3")
        second = stem and os.path.join(slow, stem + "_n.mp3")
        first = first if first and os.path.exists(first) else None
        second = second if second and os.path.exists(second) else None
        slow_n += bool(first)
        if not (first or second or site):
            missing.append(p["fr"])
        words.append((first or second or site, second or first or site))
    if missing:
        sys.exit(f"  {L['id']}: {len(missing)} word(s) with no clip, nothing written (first: {missing[0]})")
    S = next((x for x in lib.lessons() if x["id"] == L.get("video_scene")), None) if L.get("video_scene") else None
    if L.get("video_scene") and not S:
        sys.exit(f'"video_scene": no lesson named {L["video_scene"]}')
    story, slow_lines = [], 0
    if S and L.get("video_story", True):
        for sec in S["sections"]:
            for l in sec["lines"]:
                take = os.path.join(slow, f"line{l['n']:02d}.mp3")
                clip = take if os.path.exists(take) else lib.clip_file(S, l["n"])
                slow_lines += clip == take
                story.append((l.get("text") or l.get("romaji") or "", clip if clip and os.path.exists(clip) else None))
        if not all(c for _, c in story):
            print(f"      {S['id']} has no clips yet ({sum(1 for _, c in story if not c)} of {len(story)} lines): the video is made without the story")
            story = []
    code = (S or {}).get("code") or L.get("code")
    link = f"{mv.SITE}/{str(code).strip().lower()}" if code else None

    # the plan: what the camera does, second by second, with the sound and the captions laid down beside it
    tr, plan, at = Track(), [], cam.whole   # plan: ("hold", seconds, view) or ("move", views)

    def hold(seconds):
        if seconds > 0:
            n = max(1, round(seconds * FPS))
            plan.append(("hold", n, at))
            tr.t += n / FPS

    def go(to, least=0.0, pace=MOVE):
        """the camera travels to `to`; when that takes less than `least` seconds it waits where it is first"""
        nonlocal at
        t, views_ = cam.path(at, to, pace)
        hold(least - t)
        if views_:
            plan.append(("move", views_))
            tr.t += t
        at = to

    text, clip = said(L, "video_hook", slow)
    start = tr.t
    hold(max(HOOK_TIME, tr.say(clip) + 0.8))
    tr.caption(start, tr.t, text or HOOK.format(n=len(things)))
    for p, v, (first, second) in zip(things, views, words):   # the tour
        go(v)
        start = tr.t
        hold(LEAD)
        hold(tr.say(first) + REPEAT)
        hold(tr.say(second) + TAIL)
        tr.label(start, tr.t, shown(p), on(p, v))
    if story:
        go(cam.whole)
        start = tr.t
        hold(TITLE_TIME)
        tr.caption(start, tr.t, S.get("title", ""))
        now = None
        for line, clip in story:
            k = named(line, things, now)
            if k is not None:
                go(views[k], LINE_GAP)
                now = k
            else:
                hold(LINE_GAP)
            start = tr.t
            hold(tr.say(clip))
            tr.caption(start, tr.t, line)
        hold(1.2)
    def take(name):
        f = os.path.join(slow, name)
        return f if os.path.exists(f) else None

    def answer(k, question, clip, wait):
        """the whole picture and a question, a silence, then a dot on thing k, its word beside the dot and said"""
        go(cam.whole, BETWEEN)
        start = tr.t
        hold(tr.say(clip) + wait)
        tr.caption(start, tr.t, question)
        p, v = things[k], cam.whole
        vh = v[2] * H / W
        x = round((p.get("lx", p["x"]) / 100 * pw - (v[0] - v[2] / 2)) * W / v[2])
        y = round((p.get("ly", p["y"]) / 100 * ph - (v[1] - vh / 2)) * H / vh)
        size = round(H * (mv.TALL if H > W else mv.WIDE)["font_size"])
        up = y - round(size * 1.35)   # the word sits above the dot, or under it when there is no room above
        word = (min(max(x, round(EDGE[0] * W)), round(EDGE[1] * W)), up if up > size else y + round(size * 1.35))
        start = tr.t
        hold(tr.say(words[k][1]) + TAIL)
        tr.label(start, tr.t, shown(p), word, (x, y), 1.0)

    if any(find_question(L, p) for p in things):   # find it: every thing once, in another order (the same at every run)
        order = [k for k, p in enumerate(things) if find_question(L, p)]
        random.Random(name + " find").shuffle(order)
        if len(order) > 1 and order[0] == len(things) - 1:   # not the thing the tour ended on
            order.append(order.pop(0))
        for k in order:
            answer(k, find_question(L, things[k]), take(f"find_{clip_stem(things[k])}.mp3"), LOOK)
    for n, q in enumerate(L.get("video_quiz") or [], 1):   # think
        k = next((i for i, p in enumerate(things) if p["fr"].lower() == str(q.get("answer", "")).lower()), None)
        if k is None:
            sys.exit(f'"video_quiz" {n}: the answer "{q.get("answer")}" is not a word of the picture')
        answer(k, q["q"], take(f"quiz{n:02d}.mp3"), THINK)
    if L.get("video_ask"):   # recall, from the last stop back to the first
        question, asked = said(L, "video_ask", slow)
        for k in reversed(range(len(things))):
            go(views[k], 0.5)
            start = tr.t
            hold(tr.say(asked) + THINK)
            tr.caption(start, tr.t, question or ASK)
            start = tr.t
            hold(tr.say(words[k][1]) + TAIL)
            tr.label(start, tr.t, shown(things[k]), on(things[k], views[k]))
    go(cam.whole)
    hold(1.0)
    speech = tr.t
    hold(mv.END_CARD if link else 0)
    total = tr.t

    mp4 = os.path.join(home, f"{name}_{mv.slug(platform)}{'_draft' if draft else ''}.mp4")
    look = mv.PLATFORMS[platform]
    frames = sum(s[1] if s[0] == "hold" else len(s[1]) for s in plan)
    print(f"  {L['id']:<44} {len(things)} stops, {total:.0f} s, {W} x {H}, captions for {platform}")
    print(f"      words: {slow_n} of {len(things)} from slow takes" + (f"; story: {len(story)} lines, {slow_lines} from slow takes" if story else "; no story"))
    asked = [("hook.mp3", "the opening question")] if L.get("video_hook") else []
    asked += [(f"find_{clip_stem(p)}.mp3", find_question(L, p)) for p in things if find_question(L, p)]
    asked += [(f"quiz{n:02d}.mp3", q["q"]) for n, q in enumerate(L.get("video_quiz") or [], 1)]
    silent = [q for f, q in asked if not os.path.exists(os.path.join(slow, f))]
    if asked:
        print(f"      questions: {len(asked) - len(silent)} of {len(asked)} said" + (f"; the others are only shown (record_slow_clear.bat makes their takes). First: {silent[0]}" if silent else ""))
    with tempfile.TemporaryDirectory() as tmp:
        from pathlib import Path
        mv.write_captions(Path(tmp) / "captions.ass", tr.cues, W, H, look["bottom"][mv.SLIDES], look["box"][mv.SLIDES], look.get("side"), link, speech, total)
        with open(os.path.join(tmp, "captions.ass"), "a", encoding="utf-8") as f:   # the words on the things: the captions' own style, moved
            size = round(H * (mv.TALL if H > W else mv.WIDE)["font_size"] * LABEL)
            for a, b, text, (x, y), dot, scale in tr.labels:
                f.write(f"Dialogue: 2,{mv.ass_time(a)},{mv.ass_time(b)},Cap,,0,0,0,,{{\\an5\\pos({x},{y})\\fs{round(size * scale / LABEL)}\\b1\\fad(250,200)}}{text}\n")
                if dot:   # a white dot with a dark rim, drawn at the point itself
                    r, c = round(min(W, H) * DOT), round(min(W, H) * DOT * 0.5523)
                    f.write(f"Dialogue: 3,{mv.ass_time(a)},{mv.ass_time(b)},End,,0,0,0,,{{\\an7\\pos({dot[0]},{dot[1]})\\bord{max(2, r // 4)}\\shad0\\1c&HFFFFFF&\\3c&H202020&\\fad(250,200)\\p1}}"
                            f"m 0 {-r} b {c} {-r} {r} {-c} {r} 0 b {r} {c} {c} {r} 0 {r} b {-c} {r} {-r} {c} {-r} 0 b {-r} {-c} {-c} {-r} 0 {-r}{{\\p0}}\n")
        with wave.open(os.path.join(tmp, "sound.wav"), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SOUND)
            tr.sound.extend(bytes(max(0, round(total * SOUND) * 4 - len(tr.sound))))
            w.writeframes(bytes(tr.sound))
        enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-i", "sound.wav", "-vf", "subtitles=captions.ass,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-r", str(FPS),
                                "-ar", "44100", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", "video.mp4"], stdin=subprocess.PIPE, cwd=tmp)
        done = 0
        try:
            for step in plan:
                if step[0] == "hold":
                    data = cam.shot(step[2]).tobytes()
                    for _ in range(step[1]):
                        enc.stdin.write(data)
                    done += step[1]
                else:
                    for v in step[1]:
                        enc.stdin.write(cam.shot(v).tobytes())
                    done += len(step[1])
                print(f"\r      {done * 100 // frames:3d} %", end="", flush=True)
            enc.stdin.close()
        except BrokenPipeError:
            pass
        if enc.wait():
            sys.exit("\n  ffmpeg stopped: nothing usable was written")
        try:   # made on this computer's own disk, then put in the video folder
            shutil.copyfile(os.path.join(tmp, "video.mp4"), mp4)
        except PermissionError:   # the last video is open in a player, or Google Drive is still sending it: it cannot be replaced
            old, mp4 = mp4, mp4[:-4] + datetime.datetime.now().strftime("_%H%M") + ".mp4"
            shutil.copyfile(os.path.join(tmp, "video.mp4"), mp4)
            print(f"\r      {os.path.basename(old)} is open in another program (a player, or Google Drive is still sending it) and could not be replaced:")
            print("      the new video is saved under another name. Close the player, delete the old one and rename this one.")
    print(f"\r      ->  {mp4}")
    return True


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = {}
    shape = "tall" if "--tall" in args else "wide"
    draft, stills = "--draft" in args, "--stills" in args
    args = [a for a in args if a not in ("--tall", "--wide", "--draft", "--stills")]
    for key in ("--to", "--for"):
        if key in args:
            opt[key] = args[args.index(key) + 1]
            del args[args.index(key):args.index(key) + 2]
    root = opt.get("--to", REELS)
    platform = {"facebook": "Facebook", "youtube": "YouTube", "youtube_shorts": "YouTube Shorts", "shorts": "YouTube Shorts"}.get(opt.get("--for", "").lower()) if opt.get("--for") else None
    if opt.get("--for") and not platform:
        sys.exit("--for: facebook, youtube or youtube_shorts")
    picks = [a.replace("\\", "/").removesuffix(".json") for a in args]
    if not picks:
        sys.exit(__doc__)
    if not os.path.isdir(root):
        sys.exit(f"{root} is not there: the video folder is expected at {REELS} (or give one with --to)")
    found = [L for L in lib.lessons() if L.get("type") == "hotspots" and L["id"] in picks]
    if not found:
        sys.exit(f"no hotspot lesson named {', '.join(picks)}")
    for L in found:
        one(L, root, shape, platform, draft, stills)
