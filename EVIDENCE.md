# Evidence

## How this evidence was made

- **Code.** Commit `e9b491f`, installed in a fresh clone from `requirements.txt`.
- **AI coach.** Off for these runs, so the page shows the skill's own text. Section 1 ends with three reviewed live runs of the coach on the common sample. A fourth, on the D36 skill, is recorded in BUILD_NOTE.md and D39.
- **Clips.** Downloaded with `scripts/fetch_samples.sh`, then uploaded through the app's API (`POST /api/jobs`), the same call the page makes.
- **Images.** Made from each job's files with `scripts/evidence_frames.py`.
- **Reproducing it.** YouTube can serve a different encode later. The SHA-256 hashes below let you check that you have the same files. Section 3 shows what a different encode changes.

Video frames come from the YouTube clips named below and are included only as review evidence. The videos themselves are not in the repository.

| Clip | Source | Role | SHA-256 (first 12) |
|---|---|---|---|
| Common sample | https://youtube.com/shorts/TRvg083BrXY | Required run | `3d7ea7f33e2d` |
| A | https://www.youtube.com/watch?v=pIyS47fA8yk | Difficult: a real gym set, with the body partly hidden | `af73f5eeecc6` |
| B | https://www.youtube.com/watch?v=-bJIpOq-LWk | Angled camera | `612b412d094e` |
| C | https://www.youtube.com/watch?v=rrJIyZGlK8c | Unsuitable: rear view with cuts | `f80ff1397af3` |

## Results at a glance

| Clip | Camera angle | Reps found | Meets | Does not meet | Cannot assess | Time |
|---|---|---|---|---|---|---|
| Common sample | Side, 7° | 2 | 4 | 2 | 6 | 8 s |
| A | Angled, 27° | 7 possible (true count 5), all untrackable | 0 | 0 | 42 | 35 s |
| B | Angled, 34° | 3 | 5 | 3 | 10 | 10 s |
| C | Not a side view, 90° | 4 (1 untrackable) | 0 | 0 | 24 | 17 s |

## 1. Common sample

### Landmarks and reps

![Annotated bottom frame of each rep](evidence/common_bottoms.jpg)

- **Reps.** The app found 2 reps, with bottoms at 2.13 s and 6.27 s. Both are trackable.
- **Observed points** are filled: hip, knee, ankle, heel and toe.
- **Estimated points** are hollow. The shoulder sits behind the plate, so the app marks it estimated even though the pose model reports it as visible (D9).
- **Mid-foot.** The dashed line marks mid-foot, halfway between heel and toe.
- **Camera angle.** The hips overlap, so the view check gives 7° from side-on, which is a side view.

### Bar path

![Bar position through rep 1 against its starting position](evidence/common_bar.jpg)

- **Tracking.** The plate centre was tracked in 100% of frames. The blue trail is the bar path, and the red line is the bar's position at the start of the rep.
- **Movement.** Facing the lifter's direction, the bar moves 18 px forward by mid-descent and 26 px by the bottom, then returns. The feet stay put, so the camera is still.
- **Converting to foot lengths.** 26 px is 0.29 of the lifter's foot length (90 px). The plate is nearer the camera than the feet, and this clip's plate and thigh sizes put that factor at 1.32 (D25). So the drift at the feet is 0.22 foot lengths.
- **Verdict.** With its uncertainty, rep 1 drifts 0.22 ± 0.06 and rep 2 drifts 0.24 ± 0.06 foot lengths. Both are over the app's 0.15 tolerance, so both are "does not meet".
- **Basis of the threshold.** The document gives no number for this, so the 0.15 tolerance is labelled as the app's own. The feedback cites the document's note that light weights may sit a little forward of mid-foot (p.8).

### Depth

![Hip, knee and estimated kneecap top at the bottom of rep 1, from both pose models](evidence/common_depth.jpg)

The document's standard is the hip crease below the top of the kneecap (p.15). The pose models give joint centres, so the app places the top of the kneecap 10% of thigh length above the knee's centre (the + markers).

At this frame the two models disagree:

- The heavy model (yellow) puts the hip 6.8° below the kneecap line.
- The full model (magenta) puts it 5.9° above.

The app reports +6.8° ± 13.1°. The pose models' disagreement contributes 12.6° of that, and the page names it as the main source of doubt. The range crosses 0°, so the verdict is "cannot assess: too close to call". The image shows why: the hip crease is close to the top of the knee, and the two models place the hip 27 px apart.

### Source grounding

Every criterion cites the reference by page and section, with a key phrase that `scripts/verify_skill_citations.py` finds on that page (0 failures). The `basis` column says whose threshold it is.

| Criterion | Rule | Basis | Sources |
|---|---|---|---|
| Depth | at least 0° | Document | p.15 The full squat; p.2 Figure 2-1; p.22 Figure 2-13 |
| Bar over mid-foot | at most 0.15 foot lengths of drift | App tolerance | p.11 Balance and the bar path; p.8 Balance over the midfoot; p.8 Light weights; p.22 Figure 2-13 |
| Back angle at the bottom | 35° to 55° | App tolerance around the document's "about 45°" | p.22 The bottom position |
| Back angle on the way up | changes by at most 10° | App tolerance | p.32 Figure 2-22; p.32 Squatting the empty bar; p.23 Hip drive; p.24 Gaze and hip drive |
| Heels down | at most 0.15 foot lengths of rise | App tolerance | p.22 Figure 2-13; p.24 Gaze experiment; p.32 Squatting the empty bar |
| Knees at the bottom | none: measured, not judged | No number in the document | p.22 Figure 2-13 |

Five more points cannot be judged from the side, and the page lists them with their pages: stance width and toe angle (p.32), knees out (p.22), bar placement on the back (p.32), gaze (p.24), and breath and back tightness (p.32).

### Final feedback

The summary on the page, labelled "Built-in text from the skill file" because the AI coach was off:

> We found 2 reps. Across all reps, 4 checks met the standard, 2 did not, and 6 could not be assessed from this video.

This is the text as recorded. Since D33 the built-in summary says "checks passed", because these four checks use the app's own tolerances, not a number from the book. The verdicts and measurements are unchanged.

"What to do next" lists bar over mid-foot first, then depth, then the back angle at the bottom, each with its pages.

| Criterion | Rep 1 (bottom 2.13 s) | Rep 2 (bottom 6.27 s) |
|---|---|---|
| Depth | Cannot assess: too close to call. +6.8° ± 13.1° | Cannot assess: too close to call. +5.2° ± 11.8° |
| Bar over mid-foot | Does not meet. 0.22 ± 0.06 | Does not meet. 0.24 ± 0.06 |
| Back angle at the bottom | Cannot assess: too close to call. 56.0° ± 9.6° | Cannot assess: too close to call. 57.8° ± 9.4° |
| Back angle on the way up | Meets. 1.1° ± 1.6° | Meets. 2.6° ± 2.9° |
| Heels down | Meets. 0.01 ± 0.10 | Meets. 0.00 ± 0.08 |
| Knees at the bottom | Cannot assess: no standard. 0.25 ± 0.09 | Cannot assess: no standard. 0.24 ± 0.06 |

Bar, heel and knee values are in foot lengths.

### AI coach wording, live run 1

After the build, the common sample was uploaded again with the AI coach on (job `747f01883f91`, commit 2db05b4, signed in with `ant auth login`). The verdicts and measurements were identical to the run above, with the same skill hash. The coach wrote the summary, the next steps and all 12 explanations, and the evidence check passed every one, so none was replaced by the skill's text. The call cost $0.133 and took 32 s ([BUILD_NOTE.md](BUILD_NOTE.md)).

The summary, shown on the page under "Written by the AI coach from your measurements":

> Both reps were filmed from a good side view, so all side-view checks could run. In both reps you held your back angle on the way up and your heels stayed down, but the bar drifted away from mid-foot by more than the app's tolerance. Depth and back angle at the bottom were too close to call. Knee position is shown for reference only.

Rep 1, bar over mid-foot, which does not meet the app's tolerance:

> The bar moved 0.22 foot lengths ± 0.06 forward or back from where it started. Even at the low end of the range, 0.16 foot lengths, that is more than 0.15 foot lengths. The 0.15 limit is the app's tolerance; the book gives no number, but says less drift is tolerable as the weight rises (p.11).

**An independent check of the wording.** Three read-only reviewers checked this text against the evidence, the metric code and the cited book pages. Each used one lens: the numbers, the pages, and a lifter's reading. A skeptic for each lens tried to refute every report, and 6 of the 25 reports were refuted. The numbers, ranges, verdicts and threshold sources all held, and no sentence gave an app tolerance as a number from the book. Three faults in meaning stood:

| Coach text | Fault | Fix (D32) |
|---|---|---|
| "your heels stayed down" (summary) | The app saw no rise beyond its own 0.15 tolerance at the bottom. It cannot rule out smaller rises. | Coach rule 3: say what was measured |
| "Keep your whole upper body in frame and well lit so the app can locate your shoulder" (rep 1), and the same promise in the next steps | The shoulder was in the frame in all 236 frames. The plate hides it, and filming from the side again cannot change that. The draft text gave this cause, and the coach dropped it. | Coach rule 6, and the coach now gets each point's status |
| "At the bottom, push your hips back so your back inclines at about 45 degrees" (next steps) | A correction for the back angle at the bottom, which the app could not assess in either rep | Coach rule 5: "cannot assess" is never written as a fault |

Smaller points also stood. "(p.32)" was attached to "feet flat" and "heels down", which are on p.22 and p.24. "Your shoulder and hip" was named as the doubt, when nearly all of it is the shoulder. The bar's direction (forward) was left out, because the coach was not sent it. The reviewers split on one more, calling the depth angle "how far your hip sat below the top of your kneecap", and it is left as is.

A second review, of these fixes, found that the draft texts still gave each check one cause for every reason a check fails, and the new coach rule told the coach to keep it. On an angled clip that meant asking for heels in frame that were observed. Both are fixed (D33). The general drafts now name no cause, and the explanation gives it (D34). Live run 2, below, used the fixed rules and texts.

### AI coach wording, live run 2, on the fixed skill

On 11 December the common sample was uploaded again with the coach on (job `3e676477b28d`, commit 91b2c3a, skill hash `220126737689`). It was a fresh upload, so the files of the runs above are unchanged. The verdicts and measurements were identical to those runs. The coach wrote every text, and all of them passed the evidence check. The call cost $0.1465 and took 32.6 s. It used the API key from the shell profile, which the SDK prefers to the `ant` sign-in. Both belong to the same organization.

None of the three faults from run 1 came back:

| Run 1 (job `747f01883f91`) | Run 2 (job `3e676477b28d`) |
|---|---|
| "your heels stayed down" (summary) | "no heel rise was detected beyond the app's tolerance; the app cannot rule out a smaller rise" (summary) |
| "Keep your whole upper body in frame and well lit so the app can locate your shoulder" (rep 1) | "Because the plate usually hides the shoulder from the side, filming from the side again may not make this measurable." (rep 1) |
| "At the bottom, push your hips back so your back inclines at about 45 degrees" (next steps) | No step for the back angle at the bottom. The steps cover the bar path, the hip drive, depth and the feet. |

The summary from run 2:

> The app checked two reps filmed from the side. On both reps the bar moved forward of where it started by more than the app's own tolerance, so bar path is the main thing to work on. Your back angle held on the way up, and no heel rise was detected beyond the app's tolerance; the app cannot rule out a smaller rise. The app could not tell whether you reached depth or what your back angle was at the bottom. The knee position is shown for reference only, because the book gives no measurable limit for it.

**Review of run 2.** Four read-only reviewers checked the text, each on one lens: the numbers and the metric code, the cited book pages, a lifter's reading, and the coach's own rules. A skeptic for each lens tried to refute every report. 21 of 24 reports stood. Several were one fault seen through different lenses.

- **A claim the measurement cannot support.** The second next step read "Keep driving your hips straight up out of the bottom, as you did on both reps (pp.23, 32)." The check measures how much more horizontal the hip-to-bar line becomes in the first half of the way up. It does not see which way the hips move. In a copy of this run's tracking with the hip pushed forward by up to half a thigh length during the drive, both reps still meet. All four reviewers reported this. The claim started upstream of the coach. The check's question on the page read "Did the hips drive straight up while the back angle held, without the chest falling forward?", and its "meets" draft said "Keep driving your hips straight up".
- **A pass stated as fact.** The summary said "Your back angle held on the way up". That has the same shape as "your heels stayed down", and it drops the app-tolerance label. The heel clause in the same sentence left out "at the bottom", the only part of the rep the heel check compares with the start.
- **A promise about depth.** The depth feedback ended "so the result is not in doubt", and a next step began "To get a clear depth call next time". The largest part of the doubt was the two pose models disagreeing about the hip (12.6°, of a total ± 13.1° on rep 1). Squatting deeper makes a clear call more likely, not certain. The skill's own depth draft ended "so there is no doubt".
- **A measured angle called unknown.** The summary said the app could not tell "what your back angle was at the bottom". The app measured 56.0° ± 9.6° and 57.8° ± 9.4°. It could not tell whether those are inside its range.
- **Smaller points.** The depth text said the pose models disagreed "about where your hip and knee were"; they agreed on the knee. The text did not say the top of the kneecap is estimated. Two pages were attached to "not a number from the book", a claim no page makes.
- **Left as they are.** Rep 2's bar drift prints as 0.24 where the unrounded value is 0.245012: it is stored to three places, then shown to two. The verdict does not change, because the low end, 0.189, is above 0.15. "Pose models" is engineer vocabulary, but it is also the page's own label for that uncertainty part. One report was split: "the book only says this angle is critical on the way up (p.32)" stood with the pages reviewer and was refuted with the rules reviewer. Its point, that the book gives no number, is true, so it was left.

These are fixed at the source in D35. The questions of the bar, hip-drive and heel checks ask only what each measures. The "meets" drafts on the app's tolerances credit nothing beyond what was measured. Depth has its own "too close to call" draft. Coach rules 3 to 7 cover each fault above. Live run 3, below, tested them. Each stored job keeps the text it was made with; a new upload or Re-assess uses the current skill, and calls the coach if credentials are set.

### AI coach wording, live run 3, on the D35 skill

Later that morning the common sample was uploaded a third time with the coach on (job `0d5d8823e2ca`, commit cce3a62, skill hash `8df6281ad171`), to test the D35 fixes. The verdicts and measurements were identical to the earlier runs. The coach wrote every text, and all of them passed the evidence check. The call cost $0.1700 and took 40.0 s, with the same API key as run 2.

Run 2's faults did not come back as found, but a softer form of the first remained (see the review below):

| Run 2 (job `3e676477b28d`) | Run 3 (job `0d5d8823e2ca`) |
|---|---|
| "Keep driving your hips straight up out of the bottom, as you did on both reps (pp.23, 32)." (next steps) | No next step on the hip drive. Each rep's explanation ends "The app does not track which way your hips moved." The feedback still begins "Keep driving out of the bottom with the cue from the book: hips straight up, not forward (p.32)." |
| "Your back angle held on the way up" (summary) | "In the first half of the way up, your back angle became more horizontal by less than the app's tolerance." (summary) |
| "so the result is not in doubt" (rep 1, depth); "To get a clear depth call next time" (next steps) | "This gives the app a better chance of a clear depth call, though it may not settle it." (next steps) |
| The app could not tell "what your back angle was at the bottom" (summary) | The app could not tell "whether your back angle at the bottom was inside its range, because the measured ranges crossed the limit" (summary) |
| The pose models disagreed "about where your hip and knee were" (rep 1, depth) | "Most of this doubt came from the app's two pose models disagreeing." The slope is measured to "an estimated top of your kneecap". (rep 1, depth) |

The summary and next steps from run 3:

> In both reps the bar moved forward from where it started by more than the app's tolerance, so the mid-foot check did not meet. The app could not tell whether you reached depth, or whether your back angle at the bottom was inside its range, because the measured ranges crossed the limit. In the first half of the way up, your back angle became more horizontal by less than the app's tolerance. No heel rise beyond the app's tolerance was detected at the bottom, though the app cannot rule out a smaller rise. Knee position is shown for reference only, because the book gives no number for it.
>
> 1. Keep the bar over the middle of your foot all the way down and up (pp.8, 11). In both reps it moved forward from where it started.
> 2. Pay most attention to the bar path as the weight goes up. The book says heavier weights tolerate less drift (p.11).
> 3. At the bottom, set the bar over the middle of your foot with your hips back (p.22).
> 4. Sink until your hip crease is clearly below the top of your kneecap (p.15). This gives the app a better chance of a clear depth call, though it may not settle it.

**Review of run 3.** The same four reviewers and skeptics as for run 2. 18 reports: 11 stood, all graded as nits, and 7 were refuted. None stood as wrong or misleading.

- **A pass given as something to keep doing.** In all three runs, the coach began the feedback on every passing card with "Keep". "Keep your weight balanced over the middle of your feet (p.32)" credits a balance the heel check does not measure (upheld twice). "Keep driving out of the bottom with the cue from the book" was upheld by one skeptic of three; the other two noted the card's explanation says the hips are not tracked.
- **"The book only says this back angle is critical (p.32)."** Page 32 says more than that. The same phrase was in run 2.
- **Wording from the skill itself.** The summary's "your back angle became more horizontal by less than the app's tolerance" copies coach rule 3's example, but noise alone gives this reading a small positive value. A next step attached p.15 to "clearly below", the app's margin, as the depth drafts did.
- **Left as they are.** The rounding of 0.245012 to 0.24 (this file now prints what the page prints) and the "pose models" label.

These are fixed at the source in D36. Run 4 used those fixes (D39), but its text was not reviewed card by card. The drafts and rule 3 now say what was measured without a direction, give a pass as the book's cue rather than "keep", and attach pages only to the book's words. The evidence check now also rejects "only says" and "as you did". Replayed on all three runs, that would have replaced only reviewed faults: one card in each of runs 2 and 3, and run 2's summary. A check on "Keep" was not added, because it would have replaced 4 of the 12 cards in every run so far.

## 2. Clip A: a difficult real-world set

![Annotated frame at each possible rep's bottom in clip A](evidence/hard_a_bottoms.jpg)

This is a five-rep gym set filmed about 27° off side-on. The near plate hides the torso, and the rack upright hides the hips for much of the set. The hip point jumps behind the upright, so most frames do not have a trusted hip.

- **Reps.** The app reports 7 possible reps and marks all 7 untrackable. It gives no verdicts, and every one of the 42 checks says "cannot assess".
- **The count is wrong.** The true count is 5. This is a known limitation (D21).
- **Bar.** A plate was found but could not be followed with enough confidence, so it was not used as the bar. The reason is shown on the page.
- **Summary on the page:**

  > We saw 7 possible reps, but could not track your hips and knees reliably enough to assess any of them.

  It is followed by three filming tips: film from the side at hip height with nothing between the camera and the legs, keep the whole body and the near plate in frame, and keep the camera still.

## 3. Clip B: an angled camera, and why some verdicts sit on the line

![Bar position through rep 1 of clip B](evidence/angled_b_bar.jpg)

![Depth close-up for rep 1 of clip B](evidence/angled_b_depth.jpg)

B is a rendered tutorial filmed about 34° off side-on. The view check flags it as angled, which adds a camera-angle term to every angle's uncertainty. Both plates are visible, and the near one was tracked in 100% of frames.

| Criterion | Rep 1 | Rep 2 | Rep 3 |
|---|---|---|---|
| Depth | Too close to call. +0.3° ± 5.5° | Too close to call. −1.8° ± 3.9° | Does not meet. −5.2° ± 4.4° |
| Bar over mid-foot | Does not meet. 0.25 ± 0.06 | Too close to call. 0.20 ± 0.06 | Does not meet. 0.25 ± 0.06 |
| Back angle at the bottom | Too close to call. 54.9° ± 9.6° | Too close to call. 50.4° ± 6.7° | Too close to call. 47.2° ± 8.6° |
| Back angle on the way up | Meets. 1.8° ± 2.3° | Meets. 1.2° ± 2.6° | Meets. 1.2° ± 2.4° |
| Heels down | Meets. 0.00 ± 0.10 | Meets. 0.00 ± 0.08 | Too close to call. 0.02 ± 0.15 |
| Knees at the bottom | No standard. 0.32 ± 0.10 | No standard. 0.35 ± 0.13 | No standard. 0.27 ± 0.37 |

**A different encode changes verdicts that sit on the line.** The first download of B was a lower-bitrate copy (about 0.5 Mbit/s against 1.3 Mbit/s) at the same size and frame rate. On the same code it gives:

| Depth | Rep 1 | Rep 2 | Rep 3 |
|---|---|---|---|
| Lower-bitrate copy | Too close to call. +0.1° ± 4.5° | Does not meet. −4.5° ± 4.5° | Does not meet. −4.1° ± 4.1° |
| Copy used above | Too close to call. +0.3° ± 5.5° | Too close to call. −1.8° ± 3.9° | Does not meet. −5.2° ± 4.4° |

On the lower-bitrate copy, reps 2 and 3 cleared the line by only 0.09° and 0.04°. A "does not meet" that close to the line deserves little weight, so treat B's depth verdicts as edge cases.

**On this angled view, the offset from mid-foot is unreliable.** At the bottom it reads as 0.40 to 0.45 foot lengths behind mid-foot, while the drift reads as forward. The offset is kept in `result.json` as an estimate only. The page does not show it, and no verdict uses it (D12).

## 4. Clip C: an unsuitable rear view

![Annotated frame at each rep's bottom in clip C](evidence/rear_c_bottoms.jpg)

C is filmed from behind, with cuts to close-ups.

- **View check.** It gives 90° from side-on, so the 18 checks on reps 1, 2 and 4 say "cannot assess: wrong view". The 6 checks on rep 3 say the rep could not be tracked. The page shows a red banner explaining that the video does not look like a side view.
- **Rep 3** falls on a cut to a different shot and is marked untrackable.
- **Bar.** The only round candidate could not be followed with confidence and was not used. Before the tracker fix, an earlier version accepted the lifter's back as the plate (D19, D24).
- **Summary on the page:**

  > We found 4 reps (1 could not be tracked reliably). Across all reps, 0 checks met the standard, 0 did not, and 24 could not be assessed from this video. The video does not look like a side view, so the side-view checks were not taken.

## 5. Failure states

These clips were made from the common sample and test patterns, then uploaded to the final code.

| Upload | What the user sees |
|---|---|
| A 1 s clip | Failed: "This clip is too short to contain a squat. Please upload at least one full rep." |
| A 65 s clip | Failed: "This clip is 65 s long. Please trim it to 60 s or less." |
| A test pattern with no person | Failed: "We could only find a person in 0% of this video. Film your whole body from the side, from the first rep to the last." |
| The common sample cropped to its top part, so the lifter drops out of the frame on every rep | Failed: "We could only find a person in 43% of this video. …" |
| The common sample cropped at knee height, so the shins and feet are out of the frame | Done. 2 possible reps, both untrackable, with the same summary and tips as clip A, and no verdicts |
| Random bytes named `.mp4` | Failed: "We couldn't read a video stream from this file. Try an MP4 or MOV straight from your phone." |
| A `.txt` file | Refused before upload: "Please upload a video file (.mp4, .mov, .m4v, .webm, .avi, .mkv)." |

A phone-style copy of the common sample was also uploaded: HEVC in a `.mov`, 60 fps, stored sideways with a rotation flag. The app turned it upright and resampled it to 30 fps. It found the same 2 reps (bottoms at 2.10 s and 6.37 s, against 2.13 s and 6.27 s) and gave the same verdict counts: 4 meet, 2 do not meet, 6 cannot assess.

## 6. Changing a rule changes the verdict

The rule value of `bar_over_midfoot` was edited and the common sample re-assessed, using the cached tracking:

| `rule.value` | Rep 1 (0.221 ± 0.057) | Rep 2 (0.245 ± 0.056) | Counts (meets, does not meet, cannot assess) |
|---|---|---|---|
| 0.15 (shipped) | Does not meet | Does not meet | 4, 2, 6 |
| 0.25 | Too close to call | Too close to call | 4, 0, 8 |
| 0.30 | Meets | Too close to call | 5, 0, 7 |

The header gives the values as stored; the page rounds them to 0.22 ± 0.06 and 0.24 ± 0.06. At 0.30, rep 2's range runs from 0.189 to 0.301, just over the limit, so it stays too close to call.

The test suite checks the same behaviour: `test_assessment.py` edits a rule in a copy of the skill and asserts that the verdict on the cached track changes.
