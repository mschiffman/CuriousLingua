# Commands for the Languages site

Everything is run from the site folder, `C:\LANGSITE`. The `.bat` files are in that folder: double-click them. The Python tools are in `tools\`: run them from a terminal opened in the site folder, always as `python -E tools\<name>.py`.

`README.md` explains the lesson files and their formats. This file is only about what to run.

## Where things are

| Path | What it is |
|---|---|
| `*.bat` (site folder) | The double-click tools, numbered in the order you normally use them |
| `tools\*.py` | The Python tools the `.bat` files call |
| `content\<course>\<strand>\<slug>.json` | The lessons. **This is what you edit.** |
| `<course>\<strand>\<slug>.html` | The pages. Generated: never edit them (game pages are the one exception, see below) |
| `site.json` | Courses, strands, level names |
| `assets\data\voices.json` | The ElevenLabs voice, model and loudness of each course |
| `media\` | Local copy of the audio that is on R2 |
| `media\elevenlabs-raw\` | Raw takes and their timings (`NN.mp3`, `NN.json`) |
| `img\` | Pictures |
| `_reports\status.md` | The last status report |
| `_archive\` | Things taken off the site but kept |

## The .bat files

| File | Use it to | Runs |
|---|---|---|
| `preview.bat` | Rebuild the pages and open the site at http://localhost:8000. Close the window to stop. | `tools\build.py`, then a local web server |
| `lesson_app.bat` | Take a `.md` file all the way to a lesson, in one window: lesson file, pictures, audio, upload, offline copy. Steps already done are skipped | `tools\from_md.py`, `convert.py`, `audio.py`, `offline.py` |
| `1_images.bat` | Move the numbered PNGs from Downloads to `G:\My Drive\_YOUTUBE\<folder>` and convert them to JPG in `img\ytstory` | `tools\convert.py` |
| `2_audio.bat` | Open the audio menu: lessons needing clips, make clips, new takes, Whisper check, upload | `tools\audio.py` |
| `record_pending.bat` | Record, check and upload every card page, dialogue and grammar chapter whose audio is still pending, line by line. It lists them and asks before using any characters. Not for a speaking lesson: use `record_scenes.bat` | `tools\pending.py` |
| `record_scenes.bat` | **For a speaking lesson.** Record a dialogue scene by scene (one ElevenLabs dialogue request per section), level each scene, cut it into the lesson's clips in the real pauses between the lines, check, offer to upload. Also saves each whole scene with an `.srt` for the video, in `G:\My Drive\_VIDEO\<course>-<slug>\`, copies the lesson's script (`<slug>.md`) there for `make_video`, and makes an empty `<slug>` folder there for the pictures. It asks before using any characters | `tools\scene.py` |
| `recut_scenes.bat` | Cut a dialogue's scene recordings into its clips again, from the takes already on this computer: nothing is recorded, no characters are used. For lessons recorded before the cuts were moved into the real pauses (clips that lost their first sound, or ended on a snippet of the next line). Then upload. Writes no video files for a lesson that has its video already; `recut_scenes.bat --video` writes them anyway | `tools\scene.py --recut` |
| `pitch.bat` | Check the pitch of a Japanese lesson's clips: draws each clip's pitch curve beside the same line read by AivisSpeech (open it first), marks the lines to listen to, and opens the report | `tools\pitch.py` |
| `vowel.bat` | Check your own English vowels: places the vowel of each word you recorded on a vowel chart beside the reference recordings of that sound (the private practice pages of `LANGUAGES\eng\enunciation`), marks the words to listen to, and opens the report. Your recordings go in `media\my_voice\<sound>\` | `tools\vowel.py` |
| `aivis.bat` | Have AivisSpeech (open it first) read a Japanese lesson line by line before anything is recorded: the report shows the accent, the pitch curve and one recording per line, plus `all.wav`, every line with a pause between, for the voice changer. Works for dialogues, expression pages, grammar patterns and word lists; the lesson needs no clips | `tools\aivis.py` |
| `split_words.bat` | Cut one long recording of a word list (Fundamentals, Sounds) into its word clips, at the pauses: for a recording made outside the audio tool, such as AivisSpeech passed through the ElevenLabs voice changer. Asks for the word list, the recording and which words it holds; `--dry` only shows the cuts | `tools\split_words.py` |
| `kor_check.bat` | Check a Korean lesson's clips by ear: reads each line with Supertonic, a Korean-made voice on this computer, puts it beside the lesson's clip, and opens the report. Or type a Korean sentence to hear it | `tools\kor_check.py` |
| `my_single.bat` | Build an offline copy for yourself, of any course, without uploading it: type a lesson, a strand or a course (`fr/vocabulary/marche`). The copy lands in `G:\My Drive\SINGLES\<LANGUAGE>\` | `tools\offline.py` |
| `3_offline.bat` | Build single-file offline lessons in `<course>\single\`: English by default, and it offers to upload them so each English page gets its Download button. For grammar chapters, run it before `5_publish.bat`: their copies are published | `tools\offline.py` |
| `4_check.bat` | Write and open the status report, with the site-wide checks at the top | `tools\check.py`, `tools\site_check.py` |
| `vocab_video.bat` | Write a hotspot picture's reel files (a lit close-up, sound and caption per word, then a recall round) into `G:\My Drive\_VIDEO`, ready for `make_video.bat`. It asks for the lesson, or: `vocab_video.bat eng/vocabulary/kitchen_hotspots` | `tools\spot_video.py` |
| `pan_video.bat` | Make the moving video of a wide hotspot picture, whole (nothing to stitch): the camera travels over the picture and stops at each box for its word, then the Emma and Lucas scene named in the lesson's `video_scene`, then a recall round and the address. `--tall` for a reel, `--draft` for a quick half-size look, `--stills` for one picture per stop | `tools\pan_video.py` |
| `record_slow_clear.bat` | Record slow, clear takes for a panning video, into the video's own folder (`slow\`): each word with its article slowly and at the usual pace, the recall question, every line of the scene. The site's clips are not touched. `--test` makes one take, to hear the pace first. It lists the takes and asks before using any characters | `tools\slow_clear.py` |
| `slow_takes.bat` | **For a slow video.** Record a speaking lesson line by line, each line in its speaker's voice. The pace is set afterwards, for all the takes at once and without recording again: `--stretch 0.8` makes every clip again from its raw take at 0.8 of its pace, pitch kept (`eleven_v4` ignores ElevenLabs' own speed setting). The takes are the lesson's own clips: upload them with `2_audio.bat`. `--test` makes one take, to hear the pace first; `--redo 3 17` makes lines 3 and 17 again. It lists the takes and asks before using any characters. For lessons written for a slow video (`fr/speaking/f039_getting_around`), in place of `record_scenes.bat` | `tools\slow_video.py --record` |
| `slow_video.bat` | Make the long, slow, wide (16:9) video of such a lesson, whole: each scene's picture and title, then its lines with a pause after each (`--pause`, 1.8 s), in `G:\My Drive\_VIDEO\<course>-<slug>\<slug>_slow.mp4`, with `_slow_fr.srt`, `_slow_en.srt` (the English subtitles to upload to YouTube) and `_slow_chapters.txt` (for the description). One picture per scene, named `1`, `2`, `3` …, in the lesson's picture folder there. With no pictures in that folder yet, it makes no video and writes the sound, `<slug>_slow.mp3`, with the subtitle files and the chapter times: to hear the pace first. No characters are used | `tools\slow_video.py` |
| `grammar_video.bat` | Write a grammar chapter's reel files (scene audio joined from its clips, captions, script) into `G:\My Drive\_VIDEO`, ready for `make_video.bat`. It lists the chapters and asks which ones: Enter = those with no video yet, numbers such as `12 14`, or `all` | `tools\chapter_video.py` |
| `7_grammar.bat` | Write the page of each grammar chapter (`eng\grammar\g001_present_simple.html` …) from its lesson file, and its page in each other explanation language (`eng\grammar\vi\g001_present_simple.html` …). Run it after editing a chapter (an audio upload rewrites the page itself) | `tools\grammar_chapter.py` |
| `6_transcripts.bat` | Make the printable transcripts (PDF) of the speaking lessons and grammar chapters that are missing or out of date, then rebuild the pages | `tools\transcript.py` |
| `5_publish.bat` | Rebuild every page; commit and push when the folder is a git repository | `tools\build.py`, then git |
| `SETUP.bat` | Run once on a new computer: unpack the site and copy `img\` and `media\` from the old LANGUAGES folder | `tools\build.py`, `tools\check.py` |
| `tools\rebuild_css.bat` | Rebuild `assets\css\site.css` after changing page classes (needs Node) | Tailwind |

## Everyday tasks

### Look at the site

Double-click `preview.bat`, or:

```
python -E tools\build.py
```

`build.py` regenerates every page from `content\`. Run it after any change to a lesson file.

### Add, change or remove a lesson

- **Add:** copy a lesson file in the same strand, rename it (underscores, no dashes), edit it, rebuild.
- **Change:** edit the `.json`, rebuild.
- **Rename:** save it under the new name, and replace the old file's content with `{"retired": true}`. The next build deletes the old file and its pages.
- **Remove:** replace the file's content with `{"retired": true}` and rebuild. Copy it to `_archive\` first if you may want it back.
- **Game pages** (`"type": "game"`, such as `eng\grammar\wheres_the_ball.html`): the build lists them but never writes them. You keep the `.html` yourself, with anything it loads (`three.min.js`) beside it. If the game has recorded sentences (the `clips` list in its lesson file), record and upload them like any lesson, then copy the new `aud_ext` from the lesson file into the page's `CLIPS` line.

### Make a lesson from a .md file

Double-click `lesson_app.bat`. It lists the `.md` files in `Desktop\story-md` and, for each, how far its lesson is. **Run the remaining steps** makes the lesson file, moves and converts the numbered PNGs from Downloads (picture stories), makes the missing clips, uploads them and builds the offline copy; whatever is already done is skipped, and it shows the plan and the ElevenLabs cost before it starts. The numbered rows run one step at a time. Publishing the pages is still `5_publish.bat`.

```
python -E tools\from_md.py status
python -E tools\from_md.py check chien_sans_maison
python -E tools\from_md.py make chien_sans_maison
python -E tools\from_md.py make chien_sans_maison --force
```

`--force` replaces the text of a lesson that exists and keeps its level, topic and audio tag. A `.md` can be a story, a reading text, a conversation (speaking or listening), a word list (vocabulary or fundamentals), expression flashcards or a shadowing lesson; `strand: grammar` in its header puts any of them in Grammar. The formats are described at the top of `tools\from_md.py` (button **The .md formats** in the app).

### Write or check the quiz of an expression page

```
python -E tools\expression_quiz.py make eng/expressions/apology C:\Users\mschi\Downloads\apology_quiz.py
python -E tools\expression_quiz.py check eng
```

`make` writes the quiz ("Test yourself") into the lesson file from a draft in which each text is written once with all its languages side by side; `--replace` writes over a quiz the page already has. It checks the quiz first and writes nothing if anything is wrong. Keep the draft outside this folder and throw it away afterwards: the lesson file is the quiz from then on. How to write a draft is at the top of `tools\expression_quiz.py`. `check` lists what would go wrong on the page in each language of its menu: a phrase that is not a card, an unknown tag, a note with no translation, Burmese left in the English view. No audio is needed: the quiz plays the cards' clips. Then rebuild (`preview.bat`) and try the page at `#quiz`.

### Check what is missing

```
python -E tools\check.py
```

Counts per level and strand, audio still to record, clips not on this computer, missing pictures, lessons flagged for review. Same as `4_check.bat`. The report is `_reports\status.md`.

The report opens with the **site-wide checks** (`tools\site_check.py`; alone: `python -E tools\site_check.py`): grammar chapters with fewer pictures than scenes; chapter pages written before their pictures were in the folder (run `7_grammar.bat`); lessons with no page or no short address page; `related` lines that name no lesson; and every link and picture in every page that points to a file that is not there, or is there with different capitals (fine on this computer, broken on the website). It reads the pages as they are on this computer, so run it after `preview.bat` or `7_grammar.bat`, before `5_publish.bat`. The one-file copies in `single\` are not read.

```
python -E tools\images.py
```

Lists the lessons that are missing pictures and the folder each one expects.

## Audio

A lesson is written `course/strand/slug`, for example `fr/listening/home_pantry_shelves`.

| Command | What it does | Uses ElevenLabs characters |
|---|---|---|
| `python -E tools\audio.py` | The menu (same as `2_audio.bat`) | |
| `python -E tools\audio.py status` | Every lesson with clips still to make | no |
| `python -E tools\audio.py make <lesson>` | Make the missing clips, level them, run Whisper on them | **yes** |
| `python -E tools\audio.py make <lesson> --only 3 4` | Make only clips 3 and 4 | **yes** |
| `python -E tools\audio.py make <lesson> --redo 6 12` | New takes of clips 6 and 12. The old clips are moved aside, not deleted | **yes** |
| `python -E tools\audio.py pages <lesson>` | A picture story: record each page read in one go (`p01.mp3` …) for **Play page**, and find every chunk inside it, so the page still lights up as it reads. `make` does this by itself after a story's chunks. `--redo 3` for a new take of page 3 | **yes** |
| `python -E tools\audio.py check <lesson>` | Whisper on every clip, compared with the text | no |
| `python -E tools\audio.py trim <lesson>` | Cut the silence after the speech from clips made before the tool did it itself (`trim all` for every lesson, `--dry` only lists). New clips are trimmed when they are made. Old clips are moved to the raw-takes folder (`_untrimmed_…`). Then `upload` | no |
| `python -E tools\audio.py upload <lesson>` | Send new or changed clips to R2, set the `?v=` tag, rebuild | no |
| `python -E tools\audio.py balance` | Characters left. Fails with "401" if the API key cannot read the subscription | no |
| `python -E tools\pending.py` | All pending card pages, dialogues and grammar chapters in one go: list, ask, make the missing clips, wait for Enter, upload (same as `record_pending.bat`) | **yes**, after asking |
| `python -E tools\pending.py --list` | Only list them | no |
| `python -E tools\scene.py <lesson>` | Every scene of a dialogue, recorded as scenes and cut into clips. Replaces the clips of those scenes; the old ones go to `_replaced_<date>` beside the raw takes | **yes** |
| `python -E tools\scene.py <lesson> --only 1 3` | Only scenes 1 and 3 | **yes** |
| `python -E tools\scene.py <lesson> --list` | Only show the scenes and their sizes | no |
| `python -E tools\scene.py <lesson> --recut` | Cut the scenes again from the takes already recorded (add `--only 1 3` for some scenes). Each cut goes in the real pause between two lines, found in the sound; a change of speaker with no pause is listed under `LISTEN`. Replaces the clips; the old ones go to `_replaced_<date>`. No video files for a lesson with a `"video"` line unless `--video` is added | no |

The usual order for a new lesson: `make`, listen to the clips Whisper marks `<<< check`, `--redo` the bad ones, then `upload`.

The usual order for a new speaking lesson (Emma and Lucas): `record_scenes.bat` and the lesson's name, listen to what Whisper marks and to any clip listed under `LISTEN`, upload when it offers, then `6_transcripts.bat`, `preview.bat` and `5_publish.bat`. The scene recordings and their `.srt` files are then waiting in `G:\My Drive\_VIDEO\<course>-<slug>\` for `make_video.bat`.

Things to know:

- **Picture stories have two sets of clips:** the chunks (`01.mp3` …, played when a chunk is tapped) and one clip per page (`p01.mp3` …, played by Play page). French stories are read by Fr-Sophie with `eleven_v4` (`story_voice` in `assets\data\voices.json`). A story can name another reader with `"voice": {"narrator": "<voice id>"}`.
- **Upload is what makes sound appear on the site.** Until then the Play buttons are grey (`"aud_ext": "mp3?v=pending"`).
- **The menu lists lessons that are pending, have clips missing, or have clips made here and not uploaded yet.** A card added to a page that already has sound, a new take (`--redo`), `trim`, `pages`, `record_scenes.bat` and `recut_scenes.bat` all note the clips they write in `media\not_uploaded.json`, and the menu shows the lesson as "2 to upload" until an upload of it succeeds. Leave the `?v=` tag in the lesson file alone: set to `pending`, it would grey out the lesson's sound on the site if the page were published before the upload. A clip you replace by hand (copied into `media\`) is not noted: upload that lesson by name.
- **A speaking lesson is recorded by scene, not by line.** `record_pending.bat` and `audio.py make` would record each line on its own: the conversation sounds stitched together and no scene audio or `.srt` is made for the video. If a speaking lesson shows up in the pending list, leave it there and run `record_scenes.bat`.
- **Clips cut from a scene:** each cut is made in the real pause between two lines, found in the sound. `LISTEN` after a scene names clips where no pause was found. Lessons recorded before 30 November 2026 were cut at the moments ElevenLabs gave (clips ending on a sliver of the next line, or missing their first sound): `recut_scenes.bat` cuts them again for free, then `upload`. Details in `README.md`, "Dialogues recorded by scene".
- **A pause on purpose:** `[pause]` or `[long pause]` at the start of a line's `"say"` (`"say": "[pause] Deux heures quarante."`). Not between every line: only where `LISTEN` says so, or before a punchline.
- **Two voices in a dialogue:** add `"voice": {"E": "<voice id>"}` to the lesson file, one entry per speaker who should not use the course voice. The course voice is in `assets\data\voices.json`.
- **A reading text's narration** (one recording, `audio_file`) is uploaded with the same `upload` command. It stamps `"audio_ver"` in the lesson file, so a re-recorded `audio.mp3` keeps its name and is still fetched fresh. No cache purging, no `audio2.mp3`.
- **Japanese** uses the Jap-Soku voice with `eleven_v4`; male speakers get Jap-yuyu (`"voice": {"A": "r4qMc0xxpfgMQciUmPHW"}` in the lesson file). Whisper does not compare Japanese automatically: read its "heard" column.

### Check Japanese pitch

```
python -E tools\pitch.py jap/speaking/j006_greet_goodbye
python -E tools\pitch.py jap/speaking/j006_greet_goodbye --only 4 12
python -E tools\pitch.py jap/speaking/j006_greet_goodbye --ref "コハク/ノーマル"
```

Same as `pitch.bat`. For every line it draws the pitch of the lesson's clip and of the same text read by AivisSpeech, which takes its accents from a pronunciation dictionary, prints the accent AivisSpeech expects (`ア＼メ` falls after ア, `アメ￣` stays up) and a `match` figure for the two shapes. A low figure means: listen to that line. It does not say which of the two is right. The report, with both recordings to play, is `_reports\pitch\<course>-<slug>\index.html`. It uses no ElevenLabs characters and changes no lesson file.

- It works for every kind of Japanese lesson that has clips: speaking and listening dialogues, expression pages, grammar patterns, and the word lists of Fundamentals and Sounds (`python -E tools\pitch.py jap/fundamentals/numbers_0_10`). In a word list the words are numbered in page order, so `--only 4 12` takes the fourth and twelfth words; the group's name is shown beside each.
- AivisSpeech must be open for the reference; without it the report shows the clips' curves alone.
- The reference voice is 阿井田 茂 (Calm) when installed, else the first voice; `--ref "name/style"` picks another.
- Needs `pip install praat-parselmouth matplotlib`.

### Check Korean pronunciation

```
python -E tools\kor_check.py kor/speaking/k016_first_meeting
python -E tools\kor_check.py kor/speaking/k016_first_meeting --only 4 12
python -E tools\kor_check.py kor/speaking/k016_first_meeting --voice M1
python -E tools\kor_check.py --say "만나서 반가워요"
```

Same as `kor_check.bat`. For every line it puts the lesson's clip beside the same Hangul read by Supertonic, a voice made in Korea by Supertone that runs on this computer; "Both" plays one after the other. It is a check by ear: where the two differ (a linked or tensed consonant, a number, a name), look the word up. It does not say which of the two is right, and Korean has no pitch accent, so no curves are drawn. Supertonic's reading is brought to the loudness of the Korean clips (`lufs` in `assets\data\voices.json`), so the two play at the same volume. It works for dialogues, card pages and the word lists of the sounds strand. The report is `_reports\kor_check\<course>-<slug>\index.html`. It uses no ElevenLabs characters and changes no lesson file.

- The reference voice is `F1`; `--voice` picks another (`M1` to `M5`, `F1` to `F5`).
- Needs `pip install supertonic`; `kor_check.bat` installs it on the first run. Needs ffmpeg for the leveling; without it the reading keeps Supertonic's own, lower volume. The first run also downloads the voice model, about 400 MB, into the user folder (`.cache\supertonic3`), not into this one.
- Supertonic is free, but its maker stopped updating it in September 2026, and its voices come under a licence (OpenRAIL-M) with conditions on use. It is here as a reference to listen to, not as a voice for the lessons.

### Check your own English vowels

```
python -E tools\vowel.py ae
python -E tools\vowel.py ae --only 4 12
python -E tools\vowel.py ae --ref-only
```

Same as `vowel.bat`. The sound is the folder name of a practice page in `LANGUAGES\eng\enunciation` (the plain vowels `ae`, `i`, `ii`, `u`, `aa`, `o`, `aw`, `uh`, `uu`, `er`, `e`). The words are read from that page; the reference recordings are that page's clips in `LANGUAGES\media\eng\enunciation\<sound>\`, read where they are. For every word it finds the vowel in your recording and in the reference and places both on a vowel chart (front on the left, close at the top). `off by` is how far your vowel is from the centre of the reference recordings of that sound, in semitones, judged against the reference's own spread: "listen" means further out than nine in ten of the reference words. One word proves little; the whole page says more, and the ear decides. The report, with both recordings to play, is `_reports\vowel\<sound>\index.html`. Nothing is recorded with ElevenLabs, nothing is uploaded and no lesson file is changed.

- Your recordings go in `media\my_voice\<sound>\`: either `take.wav`, one recording of all the page's words in page order with a clear pause between them (it is cut at the pauses), or one file per word (`01.wav`, `02.wav` … or `bad.wav`, `bag.wav` …). A word's own file wins over the take. Any format ffmpeg reads will do.
- The reference clips are dictionary recordings: they stay private. The report copies them into `_reports\vowel\<sound>\` so the page can play them; `_reports` and `media` are not in git and are never published.
- Two voices are not compared in Hz. Each vowel is placed by the intervals between its own formants (F1 up to F3, F2 up to F3), which a bigger or smaller mouth leaves alone. A high voice can still measure a little more open than it is: trust "Over all the words" and a word marked "unlike your other words" more than any single figure.
- Measured on the reference clips themselves: the centres of /æ/ and /e/ are about 4.5 semitones apart, /e/ and /ɪ/ 8, /ɪ/ and /iː/ 6, and a single reference word is typically 2 to 3 from its own centre. So /ɪ/ said as /iː/ shows clearly; /æ/ said as /e/ shows on the page as a whole more than on each word.
- It measures a word's stressed vowel, so schwa, the consonant pages and the word-ending pages are not for this tool.
- The diphthong pages (`ei`, `ai`, `oi`, `ou`, `au`, `ea`, `ia`, `ua`) are refused for now: measured on the reference clips, where a diphthong starts and ends came out too unsteady to judge anyone by (`DIPH_READY` in `tools\vowel.py`).
- `--ref-only` draws the reference alone: a map of the sound before you record.
- The practice pages are looked for in `C:\Users\mschi\OneDrive\Desktop\LANGUAGES`; set `LANGUAGES_DIR` if that folder moves.
- Needs `pip install praat-parselmouth matplotlib`, as `pitch.bat` does.

### Word lists and hotspot pictures

```
python -E tools\audio.py words fr/vocabulary/house
python -E tools\audio.py words fr/vocabulary/house_hotspots
```

Records every word that has no clip yet, as a named file in the lesson's `glossary_dir` (`maison.mp3`), and writes the file names into the lesson. A word list and its hotspot page share the folder, so a word is recorded once: run the list first, then the hotspots. Single words are made with the course's `word_model` in `assets\data\voices.json`: `eleven_v3` for English, which reads short sounds better, and `eleven_v4` for the other courses (the default when none is set). A lesson's `"voices": ["<voice id>"]` picks the voice (the English fundamentals use `KImSbfszwPjEhg77C2Td`). For a new take: `--redo pelouse.mp3`. Then `python -E tools\audio.py upload <lesson>` for each of the two, as for any lesson. A hotspot with a `sentence` gets a second clip, the sentence (`fridge_s.mp3`), in the same run; sentences are read with the course's usual `model`, not the `word_model`. New take of a sentence: `--redo fridge_s.mp3`.

Japanese: the voice must be given Japanese script, never romaji (it spells romaji out as English letters). A word list's `say` is what it reads. Japanese transcripts are listed for you to read, not judged automatically.

Whisper is a poor judge of single words (it hears "toit" as "Toi."), so treat its list as words to listen to, not as errors.

### Shadowing chunks without new recordings

Record the dialogue once, one clip per speaker turn. The shadowing chunks are then played as parts of those clips.

```
python -E tools\audio.py shadow fr/listening/home_pantry_shelves
```

Drafts `content\fr\pronunciation\shadow_home_pantry_shelves.json`: one chunk per sentence, each with the `clip` number of its line.

```
python -E tools\audio.py chunks fr/pronunciation/shadow_home_pantry_shelves
```

Finds every chunk inside its clip and writes its `"t": [start, end]`, then rebuilds. Uses no characters.

- Split or join chunks in the drafted file if you like, keeping each chunk's `clip` number and the line's own words, then run `chunks` again.
- A chunk it cannot find is listed as `NO TIME` and plays its whole clip.
- New takes are saved with their timings. Clips recorded before November 2026 are timed by Whisper the first time, which is a little less exact.
- After a `--redo` of a dialogue clip, run `chunks` again for its shadowing lesson: the timings of the new take are different.

### Slow, clear takes for a five-step shadowing page

For a shadowing lesson with `"ladder": true` and a `"slow_dir"` (model: `content\eng\pronunciation\shadow_asteroid.json`). The voice reads each sentence again, twice: in one flow (step 4), and phrase by phrase with a pause after each phrase (step 3, Echo, and the phrase buttons). The phrases are the lesson's chunks; the tool cuts only in the silences, never inside running speech.

```
python -E tools\audio.py slow eng/pronunciation/shadow_asteroid --test       one phrase-by-phrase take: is the pace right, does it stop after every phrase?
python -E tools\audio.py slow eng/pronunciation/shadow_asteroid              all of them; lists them and asks before using characters
python -E tools\audio.py slow eng/pronunciation/shadow_asteroid --redo 5     new takes of clip 5
python -E tools\audio.py slow eng/pronunciation/shadow_asteroid --upload     to R2; sets "slow_ext" and rebuilds
```

- `--pause "[long pause]"` asks for longer pauses.
- **The pace.** The tool asks the voice to read slowly (`--speed`, 0.8 if not said; 0.7 to 1.2), but the model decides, and `eleven_v4` ignored it (December 2026: the takes came out at the usual pace). So after recording, the tool times the one-flow takes against the usual clips and says whether the voice slowed down. When it did not, `"slow_rate": 0.8` in the lesson file makes step 4 play those takes at that speed; Echo always plays as recorded, since its slowness is the pauses.
- For each echo take it prints the shortest pause between two phrases and the longest pause inside one. A take where the voice ran two phrases together is named, with the `--redo` to run.
- After changing the lesson's chunks, record again (`--redo` the clips you changed): the phrases of a take are the chunks it was made from.
- Until the upload, steps 3 and 4 of the page play the usual clips slowed down, and say so.
- **Two speakers** (`content\fr\pronunciation\shadow_irony.json`): when the chunks carry `"who"`, each take is read in that speaker's voice from the lesson's `"voice"` line; the list before recording names the speaker of each take.
- **Echo takes only**: `"echo_only": true` in the lesson file. No one-flow takes; only `echo\NN.mp3`, for the lines of more than one phrase. A line of one phrase keeps its usual clip in every step (natural speed in step 3), and step 4 plays the usual clips at `"slow_rate"`. `--upload` and the offline copy expect only the Echo takes.
- **Where the phrases end matters**: the voice pauses at every boundary, and the learner copies the pause. Do not end a phrase inside a link (`connais‿un`, `est‿un`, `met‿à`): keep such words in one phrase.

### Link a lesson to its YouTube video

The videos are not shown on the site; each lesson page links to its own. After posting a video, add its address to the lesson file, under `"code"`:

```
 "video": "https://www.youtube.com/shorts/alMgbZ4bXyA",
```

Then `5_publish.bat` (for a grammar chapter, `7_grammar.bat` first). The page shows a "Watch on YouTube" button, and the lesson joins the Videos page (`videos.html`, linked at the foot of every page), which lists every video with its lesson.

### Make or change a grammar chapter

A grammar chapter (`content\eng\grammar\g001_present_simple.json`; `README.md`, "Grammar chapters") has its own page tool. The French chapters (`content\fr\grammar\c001_passe_compose_avoir.json`, codes C1, C2 …) and the Japanese sentence patterns (`content\jap\grammar\p001_wa_desu.json`, codes P1, P2 …) go through the same steps; step 4 is skipped for them, since their offline copies are not published. In this order:

Before step 2, check a new or changed chapter against the book it was planned from: `python -E tools\book_check.py "C:\Users\mschi\Downloads\Raymond Murphy.pdf" eng/grammar/g026_may_and_might` (leave the chapter out to check them all). It lists the sentences that are also in the book; rewrite those in the lesson file. It needs `pdftotext` or `pip install pypdf` to read a PDF. See `README.md`, "Grammar chapters" (Own words).

1. Edit the lesson file (or copy one to start a new chapter). Pictures, if any, go in the chapter's picture folder as `1.jpg` … one per scene.
2. `7_grammar.bat`: writes the page, and adds any new lines to the lesson's list of clips.
3. `record_pending.bat`: records the missing clips (Emma's and Lucas's lines each in their own voice), waits for you to listen, uploads, and rewrites the page so it plays the recordings. One chapter alone: `python -E tools\audio.py make eng/grammar/g001_present_simple`, then `upload`.
4. `3_offline.bat`: the one-file copy, `eng\single\grammar__g001_present_simple.html`, with all five languages, the pictures and the clips inside.
5. `6_transcripts.bat` (Enter): the printable PDF of the chapter, and its "Transcript (PDF)" button on the page. Then `5_publish.bat`: puts the page, its PDF **and** its one-file copy online. The page's "Download for offline use" button appears once the copy is there.

6. For the reel: `grammar_video.bat` joins each scene's recorded clips and writes the scene audio, captions and script into `G:\My Drive\_VIDEO\eng-g001_present_simple\` (no ElevenLabs characters, but for the opening question of a chapter that has a `"video_hook"`: it asks before recording that one take, and puts it in front of scene 1). Put the tall (9:16) pictures in the folder `g001_present_simple` inside it, as `1.png` … `4.png`, then `make_video.bat`: tick the four parts, Stitch. The video shows `curiouslingua.com/g1` in the corner and "Free quiz + offline lesson" on its end card.

A page that reads every line in one voice is still using the device's own voice: its audio has not been uploaded, or the page was not rewritten since (run `7_grammar.bat`), or the browser is showing a saved copy (Ctrl+F5).

## Offline copies

Only English offline copies are online: each English page has a "Download for offline use" button (below). This is on purpose (Marissa, 2026-12-21). French, Japanese, Korean and Spanish copies, the French and Japanese grammar chapters included, are never put online. Burmese learners get them on request through the contact page, sent from the Google Drive shared drive, and members of other nationalities will get them later. `<course>\single\` is not in GitHub, except the English grammar chapters' copies (`eng\single\grammar__g…html`), which are in GitHub and on the website.

Double-click `3_offline.bat`, or:

```
python -E tools\offline.py --changed
python -E tools\offline.py all
python -E tools\offline.py fr/expressions/greetings
python -E tools\offline.py eng/reading
```

Each lesson becomes one `.html` with fonts, pictures and audio inside, in `<course>\single\`.

`--changed` (Enter in the window) and `all` cover the courses that are given away, which is English. When it has built, the tool compares the English copies with the ones in the audio storage and asks before sending the new and changed ones (`--upload` / `--no-upload` answer beforehand; the first time is every English file). Then `5_publish.bat`: each English page offers its own copy, "Download for offline use". Say no and the pages go on offering the copies already online. French, Japanese, Korean and Spanish copies are made only when you name the lesson, strand or course, and are not uploaded.

A game gets a one-file copy too (`eng\single\grammar__wheres_the_ball.html`, about 4 MB, with the 3D library and all its clips inside), and one more thing: Its clips are written, small, into a folder beside the page (`eng\grammar\wheres_the_ball_audio\`), and the page plays those first and the online ones only if the folder is missing. So the game has its voice without internet as long as the page, `three.min.js` and that folder stay together. After a new take of a game clip, run `python -E tools\offline.py eng/grammar/wheres_the_ball` (or `--changed`) to refresh the folder.

## Publishing

Double-click `5_publish.bat`. It rebuilds every page, then commits and pushes to the GitHub repository `mschiffman/CuriousLingua` (public). A minute or so later the Cloudflare Worker `curiouslingua` has rebuilt the live site: https://curiouslingua.mschiffm.workers.dev/

Audio is separate from publishing: clips go online with `audio.py upload`, pages go online with `5_publish.bat`.

## Changing the design

Page shells are in `tools\build.py`, behaviour in `assets\js\site.js`, colours and fonts in `tools\tailwind.config.js` and `tools\site.src.css`. After changing classes, run `tools\rebuild_css.bat`.

## What the tools need

- **Python**, with `boto3` and `truststore` for uploads. `praat-parselmouth` and `matplotlib` for the pitch check and the vowel check. `supertonic` for the Korean check.
- **ffmpeg** and **whisper** on the PATH, for leveling and checking clips.
- **Node**, only for `tools\rebuild_css.bat`.
- **User environment variables:** `ELEVENLABS_API_KEY`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_ACCOUNT_ID`.
