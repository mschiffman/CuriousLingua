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
