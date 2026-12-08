# English grammar audit · G031–G032

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

**Eight findings across two chapters.** G032 quiz question 3 and the first two sentence corrections penalize natural English. These are the two critical findings. G031’s first comparison table extends 63 pixels beyond a 390-pixel phone screen in every language.

| Chapter | Critical | Major | Minor | Advisory |
|---|---:|---:|---:|---:|
| G031 · Should after suggest, insist, important | 0 | 3 | 1 | 0 |
| G032 · In, on, at for time and place | 2 | 0 | 2 | 0 |
| **Total** | **2** | **3** | **3** | **0** |

Seven findings affect each of the English, Burmese, Spanish and Hindi editions. Eight affect Vietnamese. Shared English questions and layout issues count once across the batch.

## Findings

| ID | What the learner encounters | Proposed change |
|---|---|---|
| G32-01 | The quiz rejects “Let’s meet in the coffee shop.” Both *in* and *at* are natural answers. | Accept both, or specify that meeting just outside is also fine to elicit *at*. |
| G32-02 | Two open corrections reject “See you Monday” and “I’m home.” Both preserve the intended meaning. | Add the equivalent answers, including “I am home.” |
| G31-01 | Lucas’s Vietnamese reply reads as a promise to bring the washing in. His next reply calls it advice. | Keep both suggested actions inside the “if I were you” construction. |
| G31-02 | The first rule table pushes part of its right column off the phone screen. | Let highlighted phrases wrap inside table cells. An in-browser test brought the page width down from 453 to 390 pixels. |
| G31-03 | Fix 1 accepts “She suggested seeing a doctor,” which leaves the patient unspecified. | Keep the four corrections that retain *I* as the person who should see the doctor. |
| G31-04 | The rule about using the base form after *insist* omits the distinction between demanding an action and asserting a fact. | Qualify the rule and contrast a demand with “Ben insisted that he had paid.” |
| G32-03 | Sort 6 rejects *on my bag*. *In* is the expected choice, but a surface reading is possible. | Name an object and give a clue that it is inside the bag. |
| G32-04 | Quiz 7 rejects *in work*. The lesson asks about location, but the isolated sentence also admits the less likely British employment reading. | Ask explicitly where the mother is. |

The CSV contains the source locations, affected editions, evidence and proposed wording. All eight findings were confirmed. The same intended answers were obtained independently for all 52 practice items and 16 quiz questions.

## Verification and remaining work

- Reviewed 48 dialogue lines, eight Notice questions and answers, seven tables, 15 mistakes-panel entries and eight speaking prompts across both chapters. Compared all five language versions with the sources and inspected all eight scene illustrations.
- Tested the live lessons and offline downloads in Chromium at 390 and 1280 CSS pixels. Checked language selection, translated content, audio controls, correct and incorrect submissions, retry, scores, reset and chapter navigation. Chromium reported an aborted view transition when opening each chapter from the index. Both destinations opened and displayed the correct lesson.
- Checked published lesson links and assets. All 61 public MP3s matched the local originals. Decoded embedded audio matched the source waveforms, and the actual downloads carried the same chapter, image and audio payloads as the local standalone copies. Whisper medium found no mismatch in the grammar being taught.
- Pronunciation, stress, intonation and recording quality still require a human listening review. Browser testing covered Chromium at the two stated viewport widths. Physical devices and other browser engines were outside this run.
- **19 inventoried grammar files remain unstarted.** G026–G030 also changed after their earlier audit. Their previous findings have been preserved and their tracker entries marked for re-verification. The G031–G032 sources and generated files retained their initial hashes through the final check.

## Earlier audit reports

# English grammar audit · G026–G030

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

**26 distinct findings affect these chapters**, including 25 new issue IDs and the recurring download issue SH-08. **Correct G030 quiz question 8 first.** The live grader awards a point for “Should I I tell him the truth?” All three choices produce malformed questions. Removing the extra *I* from the stem preserves the answer choices and yields *Should I tell him the truth?*

## Findings by chapter

| Chapter | What learners encounter | Proposed correction |
|---|---|---|
| G026 · May and might | “Why didn’t she come?” accepts *might not have known* but rejects *might not know*, even though she could still be unaware of the party. A second question treats sitting at a desk as proof that a note was seen. | Specify whether learners should describe a past state, continuing uncertainty or a firm deduction. G26-01. |
| G027 · Future possibility | A forecast and a plan both receive the label *sure*. A second explanation says Lucas’s hypothetical situation is unreal, even as Emma points out that he owns the guitar. | Describe how the speaker presents the plan or prediction. Keep *might* as the model in the hypothetical and distinguish the speaker’s assumption from an established fact. G27-01 and G27-02. |
| G028 · Have to and must | Fix 3 rejects *I didn’t need to queue*, an equivalent correction taught in G029. In the pancake scene, the Spanish translation leaves *No tienes que* without its required completion. | Accept the equivalent answer or explicitly request *have to*. Complete the Spanish reply with *No hace falta que te levantes*. G28-03 and G28-04. |
| G029 · Mustn’t and needn’t | The rule says *didn’t need to* means the person knew at the time that the action was unnecessary. The phrase establishes only the absence of necessity. Fix 2 also penalises a grammatical prohibition when the intended message is that leaving is optional. | Use the story to establish what Emma knew and what she did. State the intended meaning in the rewrite prompt. G29-01 and G29-02. |
| G030 · Should and should have | Alongside the broken final question, the chapter defines *should have* only as a missed opportunity or duty. Its own exercise uses *They should have arrived an hour ago* as an expectation. Two grading prompts omit the time cue needed to choose present advice or past regret. | Repair quiz 8, teach both meanings of *should have*, and add a time cue to each disputed stem. G30-01 to G30-03. |

The CSV contains exact locations, live grading evidence, affected outputs and proposed wording in the affected languages. The first row below counts distinct issues. Language rows overlap because learners share the English examples and grading logic. [Cambridge on hypothetical conditions](https://dictionary.cambridge.org/grammar/british-grammar/conditionals-if) · [Cambridge on past necessity](https://dictionary.cambridge.org/grammar/british-grammar/need) · [Cambridge on future obligation](https://dictionary.cambridge.org/grammar/british-grammar/must)

| Affected | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| Distinct findings | 7 | 8 | 11 | 0 | 26 |
| English | 7 | 6 | 9 | 0 | 22 |
| Burmese | 7 | 5 | 8 | 0 | 20 |
| Spanish | 7 | 6 | 7 | 0 | 20 |
| Hindi | 7 | 5 | 9 | 0 | 21 |
| Vietnamese | 7 | 6 | 8 | 0 | 21 |

## Verification

- **Content and answer keys.** Reviewed the five language versions of each chapter, including 120 dialogue lines, 20 Notice exchanges, 15 rule tables, 35 mistake entries and 20 Speak models. Independent solutions matched an intended key for all 120 practice items and 39 of 40 quiz questions. The tracker records the absence of a valid option in G030 quiz 8. On the live pages, G026 rejected two defensible alternatives, G028 rejected the equivalent queue sentence, and G030 accepted its duplicated subject.
- **Public pages and assets.** Checked UTF-8 decoding, duplicate JSON keys, required language fields, companion scripts, embedded fonts, scene images and case-sensitive local references. Inspected all 20 illustrations. The embedded chapter data matched the source on all 25 public language pages and five downloadable single files. The five short links, five video URLs and all 36 distinct links on the rendered English pages returned HTTP 200. The video titles identified the matching chapters.
- **Browser and downloads.** Exercised all five languages at 390 and 1280 pixels in Chromium, including scene selection, translation reveal, audio controls, typed retries, input normalization, Enter submission, quiz locking, wrong/mixed/perfect scores and reset. The pages had no duplicate IDs or horizontal overflow at those widths. Index and language navigation reached the intended chapters despite a Chromium view-transition warning. Fresh downloads worked with the network blocked. Each still attempted an external analytics request. Two downloads of each chapter matched, and removing the injected script restored the local file byte for byte.
- **Audio.** All 144 public MP3s matched their local originals. Clip text, order and assigned speakers matched the chapter. The local and embedded audio decoded with minimum aligned waveform correlation above 0.9995. Pause and restart returned to the interrupted line, and switching languages stopped playback. Whisper small transcribed all clips. G028 clip 20 omitted the possessive in *at the dentist’s* on that pass. Medium and large-v3 both recovered it. The other differences were spelling, punctuation or number formatting.
- **Book comparison.** The project checker returned zero items in its rewrite group. It flagged seven recorded occurrences, including repetitions in the Speak activity. G028 had two for keeping a secret, G029 had two for getting up early, and G030 had three from the motorbike exchange. The shared wording was short and conventional.

## Remaining work

Human listening for pronunciation, pacing, voice identity and recording quality remains open. The review did not include independent native-speaker sign-off, physical devices, other browser engines, spoken screen-reader output or complete video playback.

The audit updated only the three reports. The five lesson sources matched their initial hashes. A separate renderer update changed how long highlighted text wraps during the audit, so the browser, grading and download checks were repeated on the regenerated pages. The tracker preserves both sets of hashes. The preceding batch also changed: G021, G022, G024 and G025 have new source hashes, and G023 has new generated pages. Their affected checks are marked for re-verification. **21 English grammar files remain unstarted**, comprising G031, G032 and 19 other grammar files. G031 is the next numbered chapter.

---

# English grammar audit · G021–G025

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

**29 distinct findings affect this batch.** 28 have chapter-specific IDs, including the five already saved for G021. One earlier finding, SH-08, also affects all five downloads. Review the critical findings before using these activities for assessment. Several award or withhold credit based on a change of meaning that the instructions never ask the learner to make.

## Editorial decisions

| Chapter | What learners encounter | Proposed action |
|---|---|---|
| G021 · Future continuous and future perfect | “By six” is explained as strictly before six. The live quiz rejects “By six, I’ll be cleaning the kitchen,” although the speaker could be describing work in progress at six. | Include the deadline itself. Say what will already be finished when the quiz expects the future perfect. See G21-01 to G21-03. |
| G022 · Future time and condition clauses | The headline rules out *will* after *when* and *if*, including contexts where these words introduce indirect questions. A note about returning Ben’s drill describes asking someone a question on the phone. | Limit the rule to the clauses taught here and replace the mismatched note. Give scene 2, clip 07, a blind listening check for *you’ve finished*. See G22-01, G22-02 and G22-06. |
| G023 · Ability and achievement | The quiz rejects *could open the window* without asking whether the speaker actually opened it. Another exercise awards credit for changing *I haven’t been able to find a job* to the simple past. The list of perception verbs also forces sideways scrolling on a phone. | Specify whether the item tests an available option, an achievement or an ongoing period. Allow the verb list in Notice 4 to wrap. See G23-01 to G23-04. |
| G024 · Could and could have | The chapter says *could have* means the event never happened. That fits the hotel story, but the form can also express uncertainty about what happened. Another explanation says the fishing trip was bad, even as Lucas calls it ideal. | Teach the role of the surrounding evidence. Fix the *sleep/slept* feedback and the Burmese, Hindi and Vietnamese glosses that turn climbing into running. See G24-01 and G24-03 to G24-05. |
| G025 · Must and can’t for deductions | The rule offers *You must not be hungry* as an American deduction. The live Fix activity rejects that very wording. The first Notice exchange also assigns Lucas’s deduction about the car to Emma. | Accept the taught American form or name the target form in the prompt. Identify the speaker of each deduction. See G25-01 and G25-03. |

The CSV gives precise locations, evidence, severity, confidence and replacement wording. Language counts overlap wherever learners see the same English example or use the same scoring logic. The major total includes one recording and two reference-book findings awaiting verification. [Cambridge on *when*](https://dictionary.cambridge.org/grammar/british-grammar/when) · [Cambridge on *could*](https://dictionary.cambridge.org/grammar/british-grammar/could)

| Affected | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| Distinct findings | 12 | 10 | 6 | 1 | 29 |
| English | 12 | 7 | 3 | 1 | 23 |
| Burmese | 12 | 6 | 4 | 1 | 23 |
| Spanish | 12 | 6 | 2 | 1 | 21 |
| Hindi | 12 | 6 | 2 | 1 | 21 |
| Vietnamese | 12 | 7 | 3 | 1 | 23 |

## Scope and checks

- **Content and grading.** Reviewed all five language versions across 20 scenes with 120 dialogue lines, 20 Notice questions, 15 rule tables, 20 Speak models, 120 practice items and 40 quiz items. The progress record preserves independently selected answers. Each matched a supplied key or accepted variant. Tested the scoring of alternative readings separately. In G023, the live grader correctly accepted *am not able to* even though the source list contains only its contraction.
- **Pages and navigation.** Parsed the five UTF-8 source files for duplicate keys and language coverage. Checked the corresponding dialogue scripts, 20 scene illustrations, embedded fonts, local asset paths and generated IDs. The chapter payload matched the source on all 25 public language pages and five public single files. All five short links, video URLs and 36 distinct links from the rendered English pages returned HTTP 200. Each video title identified the correct chapter.
- **Interaction.** Tested public pages and local single files in Chromium at 390 and 1280 pixels. Selected every language, opened scene transcripts and translations, revealed Notice answers, played audio, submitted wrong and correct practice answers, retried, submitted with Enter and tested case, punctuation and contractions. Quiz checks covered wrong, mixed and perfect scores, locking and reset. The G023 list overflowed by 29–33 pixels at 390 pixels in all five languages. Changing that span’s wrapping in browser memory cleared the overflow in every language. Navigation reached the correct chapter despite Chromium logging an aborted view transition.
- **Downloads.** Downloaded two fresh copies of each chapter and tested detached files with network access blocked. Language selection, embedded audio and grading worked. Every download attempted to contact Cloudflare analytics. Removing that injected script restored the local file byte for byte. SH-08 records the affected downloads.
- **Audio.** All 154 public MP3s matched their local files byte for byte. Clip text, numbering and speaker assignments matched the source. Local and embedded recordings decoded with aligned waveform correlations above 0.9996. Pause and restart returned to the interrupted first line. Switching languages stopped playback. Whisper small transcribed all clips. Two larger models resolved wording differences in G022 clip 10 and G025 clips 09 and 15. For G022 clip 07, small and medium transcribed *when you finished*, while large-v3 recovered *when you’ve finished*. The separate Hear and Speak recordings matched their scripts.
- **Book comparison.** The project checker flagged zero items in its rewrite group and 16 recorded occurrences against the local Murphy OCR reference. Two G023 occurrences repeat the same short example. Ten G024 and four G025 occurrences include longer runs of matching wording. G24-07 and G25-05 identify the exchanges for editorial comparison before any decision to revise or record again. These flags establish wording overlap only.

## Open verification and remaining workload

A listener should check G022 clip 07 without the transcript, then compare it with clips 26 and 30. Pronunciation, pacing, voice identity and recording quality still need human sign-off across the batch. Independent native-speaker sign-off, physical devices, other browser engines, spoken screen-reader output and full video playback were outside the completed checks.

The five audited source hashes, generated-page hashes and shared renderer hash matched at close. Only the three audit reports were updated in the project. The tracker now includes G032, which appeared after the previous inventory. **26 English grammar files remain unstarted**: G026–G032 and 19 other grammar files. G016–G020 changed after their audit, and the tracker preserves the earlier results while marking those chapters for re-verification.

---

# English grammar audit · G016–G020

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

**25 distinct findings affect these five lessons.** The audit adds 22 issue IDs and extends three earlier findings to newly verified files. All 120 practice items and 40 quiz questions have defensible intended answers. Several questions also accept another grammatical reading that the grader marks wrong.

## Findings for review

| Lesson | What the learner encounters | Suggested editorial decision |
|---|---|---|
| G016 · Present tenses for the future | The lesson crosses out a grammatical future report about dinner with the speaker’s parents. Quiz 2 rejects *meet* for a scheduled meeting and quiz 5 rejects *comes* for a scheduled visit. | Ask for the form that emphasizes the personal arrangement. Reserve error correction for genuine form errors. G16-01, G16-02 |
| G017 · Going to | The explanation of *was going to* says the plan went unfulfilled. Lucas’s falling asleep establishes that outcome in this scene. The Type prompt also omits the auxiliary that every accepted response requires. | Explain the past intention separately from its outcome. Ask for the whole verb phrase, including *be*. G17-01, G17-02 |
| G018 · Will for decisions, offers and promises | The lesson rules out *will* for advance plans, and says *shall* is possible only with *I* and *we*. In listening item 2 the intended contrast is *we’ll go / we go*. Three transcription passes failed to recover the target unambiguously. | Narrow the *shall* guidance to conversational offers and suggestions. Give the listening item a blind human check before deciding whether to re-record. G18-01 to G18-03 |
| G019 · Will for predictions | The quiz gives zero for *I’ll visit my mother* as the explanation for a Friday conflict. The mistake panel crosses out *I think Ben won’t come*. The free-text grader rejects *I think she is going to win*. | State when the learner must use a particular construction and distinguish usual word order from grammatical necessity. G19-01 to G19-03 |
| G020 · Will or going to? | Quiz 2 treats seeing a missed call as proof of a prior decision to return it. Quiz 3 rejects *will rain* even with thunder in the prompt. The Fix exercise marks *Look! That ladder will fall* wrong. | Teach the speaker’s intended emphasis. Either ask for that emphasis explicitly or accept both forms with an explanation. G20-01, G20-02 |

The Burmese version of G019 leaves the probability in *He’ll probably come* implicit just before asking learners about *probably*. The Burmese and Vietnamese versions of G016 again assign different ages to Emma’s sister. The latter needs an editorial decision on the character’s age. The CSV contains the original wording and proposed replacements. [English Grammar Today on future uses of will](https://dictionary.cambridge.org/grammar/british-grammar/will) · [Going to and past intentions](https://dictionary.cambridge.org/grammar/british-grammar/going-to) · [Negation with think](https://dictionary.cambridge.org/grammar/british-grammar/believe)

## Findings by severity and language

| Affected | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| Distinct findings | 10 | 5 | 9 | 1 | 25 |
| English | 10 | 3 | 4 | 0 | 17 |
| Burmese | 10 | 5 | 5 | 1 | 21 |
| Spanish | 10 | 3 | 3 | 0 | 16 |
| Hindi | 10 | 3 | 3 | 0 | 16 |
| Vietnamese | 10 | 3 | 2 | 1 | 16 |

Each distinct finding counts once in the first row. The language rows overlap because learners in multiple languages encounter the same English models and grading logic. The major count includes the G018 listening item pending verification. The advisory is the recurring sister-age question. G12-06 covers obsolete English editorial notes about missing videos. SH-08 covers analytics requests in public downloads.

## Coverage

| Lesson | Dialogue lines | Notice | Rule tables | Mistakes | Practice | Speak | Quiz | Audio clips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| G16 · Present tenses for the future | 24 | 4 | 3 | 8 | 24 | 4 | 8 | 31 |
| G17 · going to | 24 | 4 | 3 | 10 | 24 | 4 | 8 | 31 |
| G18 · will: decisions, offers, promises | 24 | 4 | 3 | 9 | 24 | 4 | 8 | 31 |
| G19 · will: what you think will happen | 24 | 4 | 3 | 9 | 24 | 4 | 8 | 31 |
| G20 · will or going to? | 24 | 4 | 3 | 7 | 24 | 4 | 8 | 32 |

Reviewed the lesson introductions and notes, every dialogue line and translation, Notice question and answer, rule point, table, mistake and language-specific note, practice prompt and response, Speak model, quiz choice and key. Initial solutions used the prompts, options and listening transcripts before the supplied keys were opened. The tracker records these solutions in source order.

## Technical and functional checks

- **Source and pages.** Parsed all five lesson files for UTF-8, duplicate keys and language coverage. Matched the dialogue scripts to the source, decoded all scene images, inspected the 20 illustrations and checked embedded fonts. Checked case-sensitive local paths, generated IDs, chapter payloads on all 25 public language pages and the five public single files. All 36 distinct links found on the five rendered English pages returned HTTP 200, as did the short links and public audio URLs. The video titles identified the corresponding lessons.
- **Interaction and scoring.** Ran Chromium at widths of 390 and 1280 pixels, using every language on the public pages and local single files. Exercised scene selection, transcript and translation reveal, Notice answers, audio controls, practice retries, input normalization, Enter submission, quiz locking, wrong/mixed/perfect scores and reset. The controls graded the stored keys as configured. Targeted submissions independently reproduced the grading findings above. The test found no duplicate IDs or horizontal document overflow. Visual inspection included Burmese on mobile and Hindi on desktop.
- **Navigation and downloads.** Used the language menus, Burmese footer links, Back links and grammar-index search to open the next batch lesson from each page. Chromium logged an aborted view transition on live navigation. Each expected destination still opened. Saved all five files via their public Download buttons, blocked the network and exercised the detached lessons. Each attempted an external Cloudflare analytics request. Embedded playback, language switching and scoring worked. Removing the injected analytics module from each saved file recovered the local file byte for byte.
- **Audio.** Matched clip text, sequence and assigned speaker against the chapter. All 156 public MP3s matched their local originals byte for byte. All local and embedded clips decoded, with a minimum aligned waveform correlation above 0.9996. Checked scene pause and restart and language switching during playback. Whisper small transcribed all clips. Differences in number formatting, punctuation and *OK/okay* preserved the spoken wording. In G018 clip 26, small returned *Will Go*, and medium and large-v3 both returned *Will gum* for the target *we’ll go*. This warrants listening before changing the audio.
- **Reference-book comparison.** Ran the project’s checker against the local OCR edition of the Murphy reference for G016–G020. It reported zero items in its rewrite group and six recorded occurrences, covering four everyday questions or statements in G016, G017 and G020. Two occurred in both a scene and its Speak activity. Their wording was routine for the grammar point. The overlap alone does not establish copying.

## Open verification and remaining workload

Human verification of pronunciation, pacing, voice identity and recording quality remains open. G18-03 identifies the specific listening contrast to prioritize. G13-06 requires an editorial decision on Emma’s sister. Independent native-speaker sign-off was unavailable. Testing used desktop Chromium on Windows at two viewport widths. Physical-device behavior, other browser engines, spoken screen-reader output and complete YouTube video playback remain unverified.

The five lesson source hashes matched the values recorded before key inspection. The audit changed only the three reports in the project. **30 grammar files remain unstarted** across the inventory, comprising G021–G031 and 19 other grammar files. Earlier summaries describe their dated snapshots. Previously reviewed G011–G015 chapters whose stored source, generated-page or shared-renderer hashes now differ: G11, G12, G13, G14, G15. The tracker marks the affected checks for re-verification and preserves their original results.

---

# English grammar audit · G011–G015

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

**36 distinct findings affect these five lessons.** The CSV adds 35 issue IDs and extends the previously recorded offline analytics finding, SH-08. The critical count includes one potential audio discrepancy awaiting a listener. All 120 practice items and all 40 quiz questions have defensible intended answers. Several prompts also permit an answer the interface rejects.

## Findings for the editor

| Chapter | Priority finding |
|---|---|
| G011 · Present Perfect or Past Simple? | Quiz 2 gives zero for *did break* in “Look! Somebody ___ my vase.” The emphatic past is valid when the speaker has just found evidence. The Vietnamese explanation also says the vase is *đang vỡ* (in the process of breaking), although the scene shows the broken vase afterwards. See G11-01 and G11-04. |
| G012 · Past Perfect | The Burmese Notice question drops “When we got to the airport,” although the model answer depends on the time of arrival. The Hindi mistakes panel crosses out a past perfect with *yesterday* even though a later past reference point can make it appropriate. See G12-05 and G12-01. |
| G013 · Past Perfect Continuous | The illustration suggests the rain stopped, but “It had been raining” does not establish that. For clip 16, the script says *I had been talking*. Two transcription models returned *have* and a third returned *had*. A listener should check the auxiliary before any recording change. See G13-01 and G13-05. |
| G014 · have and have got | “Have you a ladder?” is marked wrong and the typing exercise rejects “I haven't any aspirin.” Both have a place in British English. The two more common question forms already taught can remain the main models. See G14-01. |
| G015 · used to | The quiz treats *did you used to* as unconditionally wrong. Specify exam spelling to make *did you use to* the unique answer. The rule also excludes durations and counts too broadly, even though Lucas says he used to go three times a week. See G15-01 and G15-02. [Cambridge English Grammar Today](https://dictionary.cambridge.org/grammar/british-grammar/used-to) |

Correct feedback in G012 and G014 inserts an extra space inside contractions. Learners see “I 'd seen it” and “We 've got a bucket” alongside a correct result. SH-10 includes all affected items. G012–G015 also retain the editorial note “No video line yet” despite working video links.

## Findings by severity and language

| Affected | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| Distinct findings | 19 | 8 | 8 | 1 | 36 |
| English | 13 | 6 | 7 | 0 | 26 |
| Burmese | 14 | 7 | 7 | 1 | 29 |
| Spanish | 13 | 6 | 6 | 0 | 25 |
| Hindi | 16 | 7 | 6 | 0 | 29 |
| Vietnamese | 15 | 6 | 6 | 1 | 28 |

The first row counts each issue once. Language rows overlap because learners in several languages see the same English exercise. The CSV gives the original wording, location, affected files, language-specific proposals, severity, confidence, evidence and verification status.

## Coverage

| Lesson | Scene lines | Notice | Tables | Mistakes | Practice | Speak | Quiz | Clips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| G11 · Present Perfect or Past Simple? | 23 | 4 | 3 | 7 | 24 | 4 | 8 | 30 |
| G12 · Past Perfect | 24 | 4 | 3 | 7 | 24 | 4 | 8 | 32 |
| G13 · Past Perfect Continuous | 24 | 4 | 3 | 8 | 24 | 4 | 8 | 32 |
| G14 · have and have got | 23 | 4 | 3 | 9 | 24 | 4 | 8 | 31 |
| G15 · used to | 24 | 4 | 3 | 9 | 24 | 4 | 8 | 31 |

Reviewed every scene line and translation, Notice question and model answer, rule point, table, common-mistake entry and language-specific note. The review included all practice instructions, choices, accepted text forms, listening contrasts, Speak lines and quiz keys. Independent solutions were recorded from prompts, options and listening transcripts before the supplied answers were opened. The tracker retains the responses in exercise order.

## Technical and functional evidence

- **Pages and resources.** Checked five source JSON files for valid UTF-8 and duplicate keys, localized fields, companion dialogue scripts, related links, generated page IDs, case-sensitive local targets, embedded images and font resources. The 25 public language pages and five public single files carried matching chapter content. All five short links and video links responded. YouTube returned titles matching the chapters. All 20 scene illustrations were inspected against their scenes.
- **Controls and scoring.** Tested the five language settings on the public pages and offline files in Chromium at 390- and 1280-pixel widths. Checked scene selection and reveal, translation toggles, Notice answers, available audio controls, every practice item, wrong attempts and retries, typed variants, Enter submission, case, whitespace, apostrophes and final punctuation. Quiz trials covered wrong, mixed and perfect scores, first-answer locking and reset. Targeted submissions reproduced the rejections in G11-01, G11-06, G12-04, G13-04, G14-01, G14-05 and G15-01. No horizontal document overflow or duplicate ID appeared. The visual check included a Burmese phone view and Hindi desktop view.
- **Navigation.** The language selector and Burmese footer link worked. The Back link, index search and next chapter opened for each lesson, including G015 back to G011. Chromium reported an aborted view transition during live navigation. The expected destination opened in each run.
- **Downloads and pause.** Saved all five chapters using their public download buttons and exercised the downloaded copies with network access disabled. Each attempted an external Cloudflare analytics request (SH-08). Rendering, language selection, embedded playback and scoring still worked. An initial live pause test skipped to the next line in G011–G014, and the first G011 download retained that behaviour. On the final retest all 25 public language pages, all five local files and all five fresh public downloads restarted the interrupted line. The fresh downloads matched the local files after removing the injected analytics script. The earlier G011 download behaved differently from its replacement. The batch counts therefore exclude the earlier pause defect.
- **Audio.** All 156 remote MP3s matched their local bytes. Checked clip numbers, text and speaker assignments and decoded the local and embedded recordings. Minimum aligned waveform correlation was 0.9996. Whisper small transcribed all 156 clips. Medium and large-v3 also checked G013 clip 16 and G015 clip 21. Both larger models recovered *Now* in G015 where the smaller model wrote *Know*. Differences in number formatting, punctuation, UK/US spelling and the acoustically indistinguishable *didn't use(d) to* spelling were not counted as recording faults.

## Open verification and remaining work

Human listening for pronunciation, voice identity, noise and pacing remains open for all five chapters. G13-05 specifically requires a decision on *had* versus *have*. G13-06 asks whether the sister is older or younger before harmonising Burmese and Vietnamese. G15-05 asks a Burmese editor to confirm Lucas's form of address. No independent native-speaker sign-off was available. Browser testing used Chromium on Windows and two viewport sizes. Physical devices, other engines, spoken screen-reader output and end-to-end video playback were outside the tests.

All five source hashes matched their pre-review values. Changes in this batch were confined to the audit reports and tracker. **35 grammar files remain unstarted**: 16 numbered chapters (G016–G031) and 19 other grammar files. G001–G005 retain earlier re-verification flags. Hash checks flagged the following previously reviewed G006–G010 lessons for re-verification of affected checks: G6, G7, G8, G9, G10. The older summaries below describe their dated snapshots.

---

# English grammar audit · G006–G010

8 December 2026 · English, Burmese, Spanish, Hindi and Vietnamese

The five lessons contain **42 new findings** (22 critical, 10 major, 7 minor, 3 advisory). All **122 practice items** and **40 quiz questions** have a defensible intended answer. Several items also admit an answer the interface marks wrong. The most consequential feedback appears in G009, where a correct click produces “She have been doing (paint).”

## Findings for review

| Lesson | Decision for the editor |
|---|---|
| G006 · Present Perfect | Keep the distinction between *only* and *a moment ago*. “I have washed just the floor” is grammatical and means only the floor was washed. The correction changes its meaning. Fix 3 also rejects the grammatical formal order “Have you yet called your mother?” Document the everyday order and the US simple-past alternative. See G6-01, G6-02 and G6-08. |
| G007 · Ever and Never | The Burmese rule glosses *ever* as တစ်ခါတလေ (“sometimes”). The dialogue itself asks the right question with ဖူး. The Spanish note labels emphatic *never have* incorrect, the Hindi note implies *gone* guarantees arrival, and the Vietnamese note rules out affirmative *ever*, including superlatives. Each has a separate proposed correction. See G7-01 and G7-03 through G7-05. |
| G008 · Present Perfect Continuous | “I am waiting for an hour” can describe a planned wait. Supply an elapsed-time cue when the answer must be “I have been waiting”. The garden scene also gives insufficient evidence for the model answer that Emma has just stopped working. Every correct sorting answer currently inserts a grammatical formula into the sentence. See G8-01 through G8-03. |
| G009 · Done or Been Doing? | The rule assigns *how long* to the continuous, yet the chapter itself asks “How long have you had those boots?” Quiz 7 marks *written* wrong in “He has ___ emails all morning.” Correct category choices in the sort exercise display malformed sentences as correct. See G9-01 through G9-04. |
| G010 · How Long? For and Since | The last meeting was ten years ago, but the friendship started thirty years ago. “When did you last see him?” asks about the meeting. A ten-month interval without visits does not establish the exact last-visit date unless the speaker supplies it. Quiz 1 also admits *for breakfast* when understood as the purpose of a visit. See G10-01, G10-02 and G10-04. |

Two technical findings affect all five chapters. **Pause skips the remainder of the current line** when playback resumes, both online and offline (SH-09). The public download buttons also deliver HTML with a Cloudflare analytics script. Opening each saved file offline attempts one external request. The exercises, score and audio still work with the network disabled (SH-08).

## Findings by severity and language

| Scope | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| New findings | 22 | 10 | 7 | 3 | 42 |
| English | 16 | 10 | 6 | 1 | 33 |
| Burmese | 19 | 10 | 5 | 0 | 34 |
| Spanish | 16 | 10 | 5 | 2 | 33 |
| Hindi | 16 | 10 | 5 | 2 | 33 |
| Vietnamese | 17 | 10 | 6 | 0 | 33 |

Each CSV row counts once in the first row. A finding appears in every language row it affects. G7-10 covers the same incomplete typing instruction in G006, G007 and G010. G9-05 covers a shared grammar explanation in G008 and G009. English target-language corrections apply to every explanation version that displays the item. Localized prose corrections are in the CSV.

## Coverage

| Lesson | Scene lines | Notice | Tables | Mistake entries | Practice | Speak | Quiz | Clips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| G6 · Present Perfect | 21 | 4 | 4 | 8 | 24 | 4 | 8 | 30 |
| G7 · Ever and Never | 22 | 4 | 3 | 9 | 24 | 4 | 8 | 29 |
| G8 · Present Perfect Continuous | 22 | 4 | 4 | 8 | 24 | 4 | 8 | 32 |
| G9 · Done or Been Doing? | 23 | 4 | 4 | 7 | 24 | 4 | 8 | 29 |
| G10 · How Long? For and Since | 22 | 4 | 3 | 8 | 26 | 4 | 8 | 30 |

The review covered the 110 English dialogue lines and every scene translation, all 20 Notice questions and model answers, every rule point, table cell, common-mistake entry and localized note, both pronunciation panels, all 20 Speak lines, exercise instructions, stems, distractors, accepted answers, feedback and quiz keys. English examples and table text are shared intentionally across explanation languages. The independent answers recorded in the tracker were solved from stems, options and listening transcripts before the designated keys were revealed. The review also compared the scene dialogue with each companion script and inspected all 20 illustrations against the scenes.

## Tests and evidence

| Check | Result |
|---|---|
| Source and generated files | Parsed all five source JSON files as UTF-8 with duplicate-key detection. Checked language coverage, localized mistake filters, related links, script lines, five public language pages per chapter and all five single files against the source chapter data. Inspected rendered IDs and checked local link targets with exact filename case. The scene images decoded in all 30 generated files. The expected embedded font resources were present. |
| Language and navigation | Chromium opened each published language route, switched among all five languages, checked the rendered text, and followed the Burmese footer link after choosing Spanish. From each chapter, the Back link opened the index and its search opened the next chapter in this batch, wrapping G010 to G006. All five video links resolved and YouTube returned chapter-matching titles. |
| Practice and scoring | Exercised every item at widths of 390 and 1280 pixels in all five explanation languages. Tried wrong options, correct answers, each accepted text variant, retries, model-answer reveals and Enter submission. Inputs included upper case, repeated spaces, curly apostrophes and final punctuation. Quiz runs covered all-wrong, mixed and perfect scores, first-answer locking and reset. Separate off-key trials reproduced the rejections documented in the CSV. |
| Layout and scene controls | No horizontal document overflow or duplicate rendered ID appeared in the tested states. Inspected Burmese at phone width and Hindi at desktop width. Tested scene changes, dialogue reveal, translation toggles, Notice answers and playback controls. Switching language during offline playback stopped the previous scene. Pausing and resuming a line reproduced SH-09 in ten online/offline trials. |
| Actual downloads | Clicked all five public download buttons. Each browser-saved file differed from its local counterpart by one injected script. Removing the script line for comparison gave identical bytes. With networking disabled, the complete widget suite passed against each downloaded copy and each local single file in all five languages, subject to the content and feedback defects above. No page-script exception surfaced in the downloaded-file suite. |
| Recorded audio | Verified all 150 clip texts, numbered asset associations and speaker keys. All public MP3s returned successfully and matched the local bytes. Decoded all local and embedded recordings. The lowest aligned waveform correlation was 0.9994. Unprompted Whisper small transcribed every local clip, with no lexical differences after allowing for spelling, punctuation, capitalisation and numeral formatting. Playback advanced through the scene, listening and Speak controls, and through the pronunciation controls where present. |
| File integrity | Re-read the reports after writing. The five source hashes matched their initial values. No lesson, template, generated output or production script was edited. |

## Open verification and remaining work

- A listener still needs to assess accent, pronunciation, stress, speaker identity, artefacts and teaching-quality pacing. Automated word agreement does not settle these questions. All five audio checks remain **REQUIRES VERIFICATION**.
- Three editorial choices are explicitly **REQUIRES VERIFICATION** in the CSV. G6-06 asks whether specifying “the lock” would help the English, Hindi and Spanish clue. G10-07 concerns the nuance of *pedir prestado* in the Spanish dialogue. G10-08 concerns a conversational Hindi response. The five language reviews are complete. Independent native-speaker sign-off remains open.
- Browser coverage was Chromium on Windows at two viewport widths. Physical devices, other browser engines and spoken screen-reader output were outside the tests. The linked videos were checked for availability and identity. Their full audiovisual content was not reviewed.
- **40 grammar lesson files have never been audited** in this tracker: 21 numbered chapters, G011–G031, and 19 other grammar JSON files. G011 was outside this five-lesson batch.
- The prior pilot's five source files, its 30 generated files and both recorded renderer dependencies now differ from their 7 December hashes. In accordance with the audit standard, the tracker preserves the dated pilot checks and marks the current G001–G005 checks **REQUIRES VERIFICATION**. Only hashes were compared for those chapters. The historical pilot findings below describe the older versions.

The cumulative CSV contains the full issue records and proposed corrections. The tracker records the per-lesson dates, hashes, independent answers and verification status. The historical pilot is reproduced below for reference.

---

# English grammar pilot audit

7 December 2026 · G1–G5 · English, Burmese, Spanish, Hindi and Vietnamese

The pilot found **12 confirmed critical issues** and **one further potentially critical audio discrepancy**. All 40 designated quiz answers and the intended forms for all 122 practice items are defensible under the intended readings. Some questions also permit an answer the interface marks wrong. A perfect score on the supplied key therefore overstates the reliability of the assessment.

## Decisions for review

| Chapter | Finding with the most immediate learner impact |
|---|---|
| G1 · Present Simple | “You like coffee?” is marked wrong in all five versions. “He runs?” and “You don’t eat sugar?” appear as questions in the same lesson. Keep the dialogue and teach the difference between a neutral question and a spoken check. See G1-01. [Cambridge Grammar](https://dictionary.cambridge.org/uk/grammar/british-grammar/questions-statement-questions-you-re-over-18) |
| G2 · Present Continuous | The negative table pairs “am not working” with “I’m not”. A beginner looking for the contracted full sentence needs “I’m not working”. The Burmese typing instruction also needs to request the auxiliary explicitly. See G2-01 and G2-05. |
| G3 · Simple or Continuous? | The rules treat daily frequency as decisive and exclude all -ing forms of several state verbs. “She is typing every day” can describe a temporary routine. The correction exercise rejects it. In quiz 8, selecting “takes” locks the item at zero even though the prompt does not establish a temporary action. See G3-01 through G3-04. [Cambridge Grammar](https://dictionary.cambridge.org/us/grammar/british-grammar/present-continuous-) |
| G4 · Past Simple | The note says a verb needs -ed with “yesterday”, while this chapter teaches “went” and “saw”. The Hindi-only correction also suggests that “yesterday” rules out the past perfect. Both need a restriction on when the advice applies. See G4-01 and G4-02. |
| G5 · Past Continuous | “What was happening?” is used to illustrate placing was before the subject, although what is the subject. Quiz 4 rejects “was coming”, which can express overlapping actions. The pictures for The Soup and The Glass are exchanged in every version and the download. See G5-01, G5-03 and G5-07. [British Council](https://learnenglish.britishcouncil.org/free-resources/grammar/a1-a2/past-continuous-past-simple) |

Two shared defects affect ordinary lesson use. After choosing Spanish, clicking **မြန်မာ** in the footer reopens the base chapter in Spanish. The language selector itself works. In all five offline files, switching languages during a scene lets the old recording advance while the new controls show **Play** and highlight no line. See SH-01 and SH-05. Other shared findings cover keyboard replay, unnamed answer fields, language identification, per-question feedback and two unfilled sort blanks.

## Findings by severity and language

| Scope | Critical | Major | Minor | Advisory | Total |
|---|---:|---:|---:|---:|---:|
| All findings | 13 | 13 | 13 | 2 | 41 |
| English | 10 | 9 | 6 | 0 | 25 |
| Burmese | 10 | 11 | 4 | 2 | 27 |
| Spanish | 10 | 12 | 9 | 0 | 31 |
| Hindi | 12 | 11 | 3 | 0 | 26 |
| Vietnamese | 11 | 10 | 4 | 0 | 25 |

Each CSV row is one finding. The total counts each shared finding once. Each language row counts a finding if it affects that language, so language rows overlap. The English-only stale review notes concern editorial metadata. The critical total includes G3-08 pending a listening check. All proposed edits are for owner review.

## Coverage

| Chapter | Level | Dialogue lines | Notice questions | Rule tables | Mistake entries¹ | Practice items | Speak lines | Quiz items | Audio clips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| G1 | A1 | 21 | 4 | 3 | 9 | 25 | 4 | 8 | 31 |
| G2 | A1 | 20 | 3 | 3 | 6 | 24 | 4 | 8 | 29 |
| G3 | A2 | 23 | 3 | 2 | 8 | 24 | 4 | 8 | 30 |
| G4 | A2 | 22 | 4 | 5 | 8 | 25 | 4 | 8 | 34 |
| G5 | A2 | 24 | 4 | 4 | 7 | 24 | 4 | 8 | 31 |
| **Total** | | **110** | **18** | **17** | **38** | **122** | **20** | **40** | **155** |

¹ Includes entries shown only for a specific explanation language.

Reviewed every scene and translation, question and model explanation, rule point, table, common-mistake pair and note, pronunciation panel, practice prompt and option, accepted typed form, Speak line and quiz. The review included language-specific material, lesson titles, subtitles, editorial notes and the shared learner interface. English target material is intentionally shared across the five versions. The 110 English scene lines also agree with the companion dialogue scripts. Southern Vietnamese conversational vocabulary and valid regional Spanish were accepted on their merits.

The progress tracker records the independent, ordered solutions for all six exercise and quiz groups per lesson. The initial solution pass used the stems, options and listening transcripts with the supplied keys hidden. Notice questions were checked against their scenes and model explanations. The indexed choices, typed answer lists and distractors were then compared with the solutions. Correction proposals in the CSV include wording in the affected languages where a translation needs to change. JSON array indices are zero-based. Locations described as “item” or “scene” use learner-facing numbering.

## Tests performed

| Check | Result |
|---|---|
| Live content and routing | Fetched all 25 published language pages and five published downloads. Their embedded chapter sections matched the corresponding source JSON. Every live chapter switched through all five languages and back. The separate Burmese footer defect is reproducible. Followed the Back link to the grammar index and opened the next pilot chapter, including G5 back to G1. |
| Practice and quiz | Chromium exercised every practice item and quiz across all five languages, online and from local single files. Tried distractors, retries, every listed typed variant, repeated wrong attempts, the revealed model, Enter submission, capitals, spacing, curly apostrophes and punctuation. Quiz checks covered all-wrong, mixed and all-correct scores, first-answer locking and reset. G3 and G5 also received explicit off-key answers. |
| Rendering and controls | Checked 390- and 1280-pixel viewport widths with no horizontal document overflow. Inspected first-scene screenshots in Burmese on mobile width and Hindi on desktop width. Switched all 20 scenes, revealed dialogue, toggled translations and opened Notice answers. Checked embedded image readability and inspected all 20 illustrations alongside the scene briefs. |
| Files and dependencies | Parsed the five UTF-8 lesson files with duplicate-key detection. Checked expected language entries, applicable localized notes, rendered IDs, image decoding, embedded Myanmar/Devanagari font resources and case-sensitive local link targets across all 30 files. Inline JavaScript ran in Chromium. No lesson-page exception appeared in the direct widget runs. |
| Downloads and offline use | The download control delivered all five named HTML files. Public file bytes matched the local copies. Opened the single files by file URL with network access disabled. Language switching, rendering, images, assessments, scoring and embedded playback worked, subject to the findings. No HTTP request was observed during the offline exercise suite. |
| Audio and external resources | Checked all 155 keyed local clips against the intended text and speaker metadata. All public MP3s returned audio/mpeg and matched the local bytes. Decoded every local and embedded recording. The minimum aligned waveform correlation across the pairs was 0.9996, consistent with the same utterances after offline encoding. Observed playback advancing and responding to controls. The five video URLs resolved and YouTube returned chapter-matching titles. |
| Integrity of the audit | Re-read the three deliverables and checked the CSV, JSON, counts, issue links and source hashes. The five source SHA-256 values matched their pre-review values. No build or publishing command was run. |

## Outstanding verification

- **G3-08, potentially critical.** Whisper small and medium both heard “you **were** drinking my coffee” in clip 16. The authored line says “you **are** drinking my coffee”. A listener needs to decide which auxiliary is actually audible before approving any re-recording.
- **G1-07.** Small transcribed Mr. Tan as “Turn” or “Ten”. Medium recovered “Tan” in clip 05 and heard “Ten” in clip 10. Proper-name recognition is insufficient to establish a pronunciation fault.
- **G3-06 and G5-04.** A Burmese-speaking editor should judge the proposed changes to conversational emphasis and negation. Both are advisory.
- **G4-05 and G4-07.** Confirm which potato product the shopping bag contains. The Spanish term and British/US note depend on that decision.
- Automatic transcription covered all 155 files. After case and punctuation normalization, the first model matched 151 verbatim, including every G2 and G4 clip. One other difference was the spelling “neighbors/neighbours”, which conveys no acoustic difference. Human listening for accent, voice identity, final consonants, noise and prosody remains open for all five lessons. A qualified native-speaker sign-off was outside the evidence available here.
- Browser testing used Chromium on Windows at two viewport widths. Physical devices, Safari/WebKit, Firefox and spoken screen-reader output were not tested. Browser accessibility findings cite the observed controls and markup. During live index navigation Chromium reported an aborted view transition, but every target chapter opened. No broken-navigation finding rests on that diagnostic. The linked videos were checked for availability and identity, not watched end to end.

## Handoff

The CSV contains the locations, evidence, proposed corrections, confidence and verification status. The JSON tracker distinguishes completed checks from open listening work and lists every in-scope-folder lesson file. For a future review, compare the current source SHA-256 with the recorded value before carrying forward a status. Recheck the shared-template findings after any renderer change.

The pilot stops at G5. The remaining inventory is **26 numbered chapters (G6–G31) and 19 other grammar lesson files**, 45 files in total. They are marked **NOT STARTED**. All five pilot chapters retain open audio verification.
