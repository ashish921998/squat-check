# Decisions

Running log for the squat analysis build. Each entry says what was decided, what else was considered, why, and which principle drove it. New entries go at the bottom. Entries are amended in place only to record a reversal, and the reversal says why.

## Time log

| Time (IST; 2026-12-10 unless marked) | Event |
|---|---|
| ~18:45 | Session start. Read the assignment and the 35-page reference. |
| 18:50 | First timestamp measured in the session. |
| 18:58 | Common sample downloaded. Python 3.12 venv with MediaPipe 1.3.0 ready. |
| 19:00–19:19 | Spikes: pose, bar tracking, occlusion, depth zoom, model speed. |
| 19:20–19:40 | Reference passages read for each criterion. Measurement decisions D7–D15 logged. |
| 19:42–19:51 | Clips A, B, C run through tracking. View check, bar gate, rep gate and heel artifact found and fixed (D17–D23). |
| 19:51–19:58 | Skill file, citation checker, verdict engine, renderer, agent, job pipeline and API written. Full job runs on all four clips. Tracker fix and UI handed to two background agents. |
| 19:58–20:33 | Background agents rewrite the plate tracker (D24) and build the page (D30). In parallel: edge-case clips, framing gates (D27), NaN fix (D26). |
| 20:33–20:48 | Page checked in the browser. Cleanup pass. First commit. |
| 20:48–20:57 | Advisor review. Plate-distance correction (D25), AI coach fallback (D26), unknown-view handling (D29). Second commit. |
| 20:57–21:02 | Fresh clone: install, downloads, tests, four uploads through the API (D28). |
| 21:02–21:16 | Evidence images, README, BUILD_NOTE, AI_USAGE, EVIDENCE. Third commit. |
| 21:16–21:25 | Advisor review. Skill-edit validation and a phone-style upload (D31). Last commit of the build. |
| 21:25–21:45 | You installed the Anthropic CLI and signed in. |
| 21:45–21:49 | Sign-in checked with a free call. One live AI coach call on the common sample. Cache-read price fixed (D32). |
| 21:49–22:19 | Wording review in the background: three reviewers and three skeptics. Meanwhile: output cap, sign-in messages, cost in the docs. |
| 22:19–22:25 | Coach rules and the evidence sent to the coach fixed (D32). Commit. |
| 22:25–22:46 | The advisor was overloaded, so two read-only reviewers checked that commit in the background: one on the docs, one on the code and the coach rules. |
| 22:46–22:54 | Each finding checked against the files. Coach rules, draft texts and sign-in errors fixed (D33). Docs corrected. Commit. |
| 22:55–23:00 | App restarted on the new code. Advisor review of that commit: four gaps (D34). |
| 23:00–23:01 | General drafts made cause-neutral, a page test, doc fixes (D34). Commit. |
| 11 Dec 08:37–08:40 | You approved one more live run. Free checks: the app now runs on the API key in the shell profile, which bills the same organization as the sign-in. App restarted. |
| 11 Dec 08:40–08:41 | Live run 2 on the common sample: $0.1465, the same verdicts (D35). |
| 11 Dec 08:43–09:11 | Wording review in the background: four reviewers and four skeptics. Meanwhile: the cost table and a setup note. |
| 11 Dec 09:11–09:19 | 21 of 24 reports stood. Triage, then an advisor review. |
| 11 Dec 09:19–09:28 | Check questions, drafts and coach rules fixed, with one test for every too-close draft (D35). Docs. Commit. |
| 11 Dec 09:28–09:30 | Advisor review of that commit: a grep that never ran, one report left out of the tally, and this review unlogged. Fixed. Commit. |
| 11 Dec 09:34–09:35 | You approved a third live run. Run 3 on the common sample: $0.1700, the same verdicts (D36). |
| 11 Dec 09:36–10:05 | Wording review in the background: four reviewers, four skeptics. Meanwhile: run 3's cost and comparison in the docs. |
| 11 Dec 10:05–10:19 | 11 of 18 reports stood, all nits. Advisor review of the plan. Skill wording, a two-phrase check, tests and docs (D36). Commit. |
| 11 Dec 10:19–10:24 | Restarted the app with the new code. Final advisor review: section 6 of EVIDENCE.md now gives the stored values, so its 0.30 row adds up. Commit. |
| 11 Dec 10:47–10:51 | You asked for a link to hand in. There is no remote yet. A fresh clone was checked first: one test needed the pose models, and the README did not say why the app runs locally. Both fixed (D37). Commit. |
| 11 Dec 10:52–10:54 | You chose a public repository. Created it, pushed, and checked that GitHub has the same commit and all 36 files (D37). |
| 11 Dec 11:17–11:36 | You asked about hosting. Vercel ruled out, Railway chosen after your sign-in. Dockerfile, build with the tests inside, live test with two clips (D38). Docs, commit, push. |
| 11 Dec 16:12–16:35 | You asked to see a result. Run 4 on the common sample with the coach on: $0.1855, then a Re-assess at $0.1643. One page label fixed, cost figures updated (D39). |
| 11 Dec 16:33–16:49 | You brought back a Codex review of the whole repository. Each finding checked and reproduced, code and skill fixes with tests, docs corrected (D40). Two commits, push, redeploy, and a check of the hosted app with two uploads. |

## Brief checklist

Taken from assignment pages 2 and 3. Each item is ticked only with a pointer to the evidence.

- [x] Skill: standards extracted into an inspectable rules file that the agent actually uses. *`skill/criteria.yaml` drives every verdict (`app/rules.py`), and `SKILL.md` + `criteria.yaml` are the AI coach's system prompt (`app/agent.py`). D3, D15.*
- [x] Skill: every criterion cites its source page and section. *`source` on each criterion; `scripts/verify_skill_citations.py` reports 0 failing. D14.*
- [x] Skill: lives apart from app code and can change without rewriting the app. *Re-assess reads the skill from disk; EVIDENCE.md section 6; skill-edit test in `tests/test_assessment.py`.*
- [x] Skill: says which criteria a side view can assess and which it cannot. *`side_view` on each criterion and `not_assessable_from_side` (5 items), listed on the home page. D13.*
- [x] Upload: side-view upload with visible upload progress. *XHR upload with a progress bar, checked in the browser.*
- [x] Upload: processing status and failure states shown. *Five-step stage list; failed view with the reason. EVIDENCE.md section 5.*
- [x] Upload: several reps in one video supported. *Common 2 reps, B 3, C 4; one tab per rep. D21.*
- [x] Upload: supported formats, duration limit and recording requirements stated in the UI. *Home page: "How to film it" and "File limits".*
- [x] Annotate: hips, knees, ankles and the torso points for back angle tracked. *Two MediaPipe models on every frame. D4, D7, D18; EVIDENCE.md section 1.*
- [x] Annotate: barbell tracked and its path drawn. *Near-plate tracker, blue bar path. D8, D24; EVIDENCE.md bar path images.*
- [x] Annotate: reps and their bottom positions identified. *Rep counter and BOTTOM marker in the video; "Show the bottom" button. D21.*
- [x] Annotate: playable annotated video whose markings follow the movement. *`annotated.mp4`, H.264, served with range requests so it seeks. D23.*
- [x] Annotate: observed points distinguished from estimates. *Filled = observed, hollow = estimated, absent = missing; status per point in `track.json`. D9, D27.*
- [x] Annotate: occlusion, poor framing and uncertain tracking handled explicitly. *Behind-plate points estimated, out-of-frame points missing, untrackable reps, view check, person gate, bar gate. D9, D19–D21, D27, D29.*
- [x] Assess: each finding names the rep, the criterion and its source section. *`rep`, `criterion_id`, `sources` on every finding; shown on each card.*
- [x] Assess: each finding is meets / does not meet / cannot assess. *D10.*
- [x] Assess: each finding has a timestamp or frame, the measurement where relevant, and a short explanation. *`frame` and timestamp button, `measurement`, `explanation`.*
- [x] Assess: each finding has actionable feedback grounded in the standard, plus the uncertainty. *Feedback cites pages; each card has an uncertainty table naming each term.*
- [x] Assess: no threshold of ours is presented as a document requirement. *`basis: app_tolerance`, shown as "App's own tolerance", with a note on what the book does say. D12, D22, D39.*
- [x] Assess: behaviour is explained when the document or the video lacks the information. *Reason codes no_standard, missing_input, wrong_view, untrackable_rep, bar_not_tracked, bar_not_visible, rep_incomplete, too_close_to_call, each with a message.*
- [x] UX: clear overall summary; a non-technical user sees what happened, where the evidence is and what to do next. *Summary, "What to do next", timestamp buttons into the video.*
- [x] UX: upload, analysis, annotation and feedback run on a newly uploaded video. *Browser uploads, and four uploads through the API on a fresh clone. D28.*
- [x] UX: mocked components and manual steps disclosed. *Page footer; README "Mocks and manual steps".*
- [x] Submit: setup instructions with required services and env var names, no secrets. *README.md; `.env.example`; `.env` is gitignored.*
- [x] Submit: build note covering architecture, model and tool choices, actual time, build and per-video cost, trade-offs, limitations. *BUILD_NOTE.md.*
- [x] Submit: AI-usage account covering what was delegated, what was inspected, and one mistake caught. *AI_USAGE.md.*
- [x] Submit: evidence from the common sample and one difficult or unsuitable video, covering landmarks, bar path, source grounding and final feedback. *EVIDENCE.md.*

## Decisions

### D1. Web app, Python backend, local launch
- **Chose:** FastAPI backend that serves a plain HTML/CSS/JS page with no frontend build step. It launches locally with one command.
- **Considered:** a React/Vite frontend, a mobile app, hosting on Railway.
- **Why:** MediaPipe and OpenCV need a Python process anyway. One process and one command is the smallest thing that proves the whole flow. You chose local launch over hosting; the README will say so.
- **Principle:** Laziness Protocol (fewest moving parts), Experience First (polish goes into one page, not a framework).

### D2. Claude as the embedded agent's model
- **Chose:** the Anthropic SDK, with the key read from `ANTHROPIC_API_KEY` in `.env`. You picked this provider.
- **Fallback:** with no key, or with agent output that fails validation, the app still finishes. It then shows feedback text taken straight from the skill file and labels it as such.
- **Why:** the analysis must never depend on a network call to produce its verdicts. See D3.
- **Amended (D32, D35):** the SDK also reads an `ant auth login` sign-in, and uses `ANTHROPIC_API_KEY` instead when both are set. Live run 1 used the sign-in. Live run 2 used a key from the shell profile. Both bill the same organization (D35).

### D3. Verdicts are computed in code; the agent writes the words
- **Chose:** a small rules engine reads each criterion's rule from the skill file and applies it to the measured numbers, producing meets / does not meet / cannot assess. The agent receives the same skill file plus the evidence and writes the summary, explanations and feedback. Its output is rejected if it cites a criterion, page or number that is not in its inputs, or if it changes a verdict.
- **Considered:** letting the LLM read the measurements and decide the verdicts itself.
- **Why:** verdicts that come from code are repeatable. They can be traced to one rule and one number, which is what "investigate an incorrect result" needs during the review. An LLM comparing numbers can drift between runs and can invent a threshold, which the brief forbids.
- **Principle:** Boundary Discipline (the model's output is untrusted input and is validated at the boundary), Prove It Works.
- **Amended (D32, D33):** the coach returns only text, so it cannot change a verdict. Nothing checks that its words agree with the verdict. The live run had one sentence that did not: a correction for a check the app could not assess.

### D4. MediaPipe Pose Landmarker (heavy) for body landmarks
- **Chose:** MediaPipe Tasks `PoseLandmarker` with the heavy model, in video mode. Version 1.3.0 no longer ships the old `solutions.pose` API; I confirmed this by importing it.
- **Considered:** YOLO-pose, RTMPose.
- **Why:** MediaPipe gives heel and toe landmarks. The reference defines midfoot as halfway between the ends of the sole (reference p.8), so those two points are needed. COCO-17 models such as YOLO-pose have no foot points. MediaPipe also gives a per-landmark visibility score, which lets the app flag occluded points instead of trusting them.

### D5. Common sample
- **Source:** https://youtube.com/shorts/TRvg083BrXY ("Back Squat (side view)", FostaFit). This link was extracted from the assignment PDF's link annotation.
- **File:** 608x1080, 30 fps, 236 frames, 7.9 s, H.264. Fetched with yt-dlp.
- **Why gitignored:** the clip is third-party content, so videos stay out of git. `scripts/fetch_samples.sh` re-downloads them.

### D6. Difficult and unsuitable clips (named before download)
- **Candidate A, difficult:** https://www.youtube.com/watch?v=pIyS47fA8yk ("Intake - Squat High Bar - 280x5 - side view"). It is a real gym set: heavier load, five reps, and a high-bar position, which the reference contrasts with its low-bar standard.
- **Candidate B, unsuitable:** https://www.youtube.com/watch?v=-bJIpOq-LWk ("How to do a Barbell Back Squat", NASM). It is expected to be a non-side camera angle. If it turns out to be a side view, I'll swap it for a front-view clip and log the swap here.
- **Why:** A tests whether measurement holds up on realistic footage. B tests whether the app refuses to invent results when the view is wrong.

### D7. Keep the heavy pose model; 60 s duration limit
- **Measured:** heavy runs at 13 ms per frame on this M4 (3.2 s for the 236-frame sample); full runs at 6 ms. On the sample their lower-body landmarks differ by a median of 6–8 px. The shoulder hidden behind the plate differs by 21 px.
- **Chose:** heavy. A 60 s clip at 30 fps costs about 25 s of pose time, which is acceptable. Uploads above 30 fps are resampled to 30.
- **Why:** the speed difference does not matter at this size, and the heavy model is the more accurate one. The 21 px disagreement on the hidden shoulder feeds the error model in D10.
- **Principle:** Explain the Number. The earlier 67 s timing included a full-frame circle search on every frame, so it was not the pose cost.
- **Reversed (19:45):** both models now run on every frame. Heavy stays the primary; full is the second opinion whose disagreement becomes uncertainty (D18). Cost: 236 frames in 5.2 s, 1166 frames in 26 s.

### D8. Bar = centre of the near plate, found once and then template-tracked
- **Chose:** look for the plate with a circle search in a box around the shoulder over the first 15 frames. Score each candidate on rim edge support, dark interior, uniform interior, and whether it contains the shoulder. Then follow that plate frame by frame with masked template matching (normalised cross-correlation over the inner 80% of the disk). The position always updates, and the match score is recorded as a per-frame confidence.
- **Rejected:** a full-frame circle search on every frame (it locked onto background circles and picked a radius of 137 px where the true radius was 93 px). Also rejected: a correlation template that only moved when the score passed 0.9. It froze and lost the plate in 112 of 236 frames.
- **Why the plate centre:** on a side view it lies on the bar axis. It is the only part of the bar that stays visible, and the plate is large enough to track reliably.
- **Limits:** no plate, or a plate cut off at the frame edge, means no bar track. The bar criteria then say cannot assess.
- **Reversed (19:50):** the "dark interior" score fails on coloured bumper plates (clip A's are red), and the first 15 frames may not show the plate. Init now searches frames sampled across the whole clip and scores each circle on rim edge support plus a bonus when it contains the shoulder. A false-lock gate was added (D19).

### D9. Occlusion rule: behind the plate means estimated
- **Chose:** a landmark inside the tracked plate disk is marked *estimated (behind the plate)* whatever visibility MediaPipe reports. A landmark with visibility below 0.5 is also *estimated*. Points are drawn solid when observed and hollow when estimated.
- **Why:** MediaPipe reported visibility 1.0 for shoulders that were fully hidden by the plate on the sample. Its visibility score cannot be trusted under the plate.
- **Near side:** the side with the higher mean visibility over the clip (left on the sample). Facing direction comes from the sign of toe x minus heel x.

### D10. Verdicts compare an uncertainty interval with the threshold
- **Chose:** each measurement carries a value *v* and an uncertainty *u*. A criterion *meets* when the whole interval [v−u, v+u] passes its threshold. It *does not meet* when the whole interval fails. Otherwise it is *cannot assess (too close to call)*. Missing inputs also give cannot assess, with a separate reason.
- **Error model (app assumption, editable in the skill file):** an observed landmark is uncertain by 4% of thigh length (about 5.5 px on the sample, in line with the 6–8 px gap between pose models). An estimated landmark is uncertain by 15% of thigh length (about 21 px, matching the hidden-shoulder gap). Angle and distance uncertainties are derived from these values.
- **Why:** one rule applied the same way everywhere is easy to explain and to audit. The rule makes the app say "can't tell" exactly when the evidence cannot separate pass from fail, which is what the brief means by "unassessable beats invented precision".
- **Reversed (19:45):** the observed-point noise is now 2% of thigh length, not 4%. 4% was too pessimistic for the heel, where the two models differ by a median 2.4 px. The gap between the two pose models is added as its own term instead (D18). The final terms are landmark noise, pose-model disagreement, camera tilt (D17), camera angle (D20) and, for depth, the kneecap estimate. They combine as a root sum of squares.
- **Principle:** Model the Domain (the verdict is a function of the interval and the threshold, not ad-hoc branches per criterion), Explain the Number.

### D11. Depth: the hip joint centre against an estimated top of the kneecap
- **Document:** "hips dropping below level with the top of the patellas" (ref p.15). Figure 2-1 (ref p.2) defines the two landmarks: the top of the patella (A) and the hip joint, identified by the apex of the shorts crease (B).
- **What the model sees:** hip and knee joint centres. B is the hip joint, so it matches. A, the top of the kneecap, sits above the knee joint centre and the model does not output it.
- **App assumption:** the top of the kneecap sits 5–15% of thigh length above the knee joint centre. In joint-centre terms the document threshold becomes a thigh angle of −5.7° ± 2.9°, where a positive angle means the hip centre is below the knee centre. That band is combined with landmark noise (3.2°) as a root sum of squares, giving ±4.3°.
- **Resulting cut points:** meets at a thigh angle of −1.4° or more. Does not meet below −10.0°. Anything between is too close to call.
- **Rejected:** finding the shorts crease and the kneecap on the body silhouette using the segmentation mask. It costs hours, is fragile wherever hands or plates overlap, and cannot be checked without ground truth.
- **Caveat logged before the final run:** the spike put the sample's bottoms at +1.6° and −0.7°, close to the cut point. Those verdicts depend on the 5–15% assumption, and the evidence will say so.
- **Reversed (19:45):** the fixed cut points are gone. The metric is now the slope of the line from the estimated top of the kneecap (knee centre raised by 10% of thigh length) to the hip, and the rule is the document's own: at least 0°. The 5–15% band enters as a "kneecap estimate" uncertainty term (about 3°). Expected and measured result on the sample: too close to call, because the two pose models disagree by 11–13° at the bottom (D18). I did not move the kneecap band to rescue a verdict.

### D12. Bar path: drift from the bar's own standing position
- **Document:** good technique is keeping the bar "vertically aligned with the balance point" (ref p.11). The midfoot is halfway along the sole (ref p.8). At the bottom the back angle should "place the bar over the middle of the foot" (ref p.22). At light weights the bar "may be forward of the midfoot" (ref p.8).
- **Chose:** the verdict uses the largest horizontal drift of the plate centre from its position at the start of the rep, measured in foot lengths. The absolute offset from the midfoot at the bottom is shown as an estimate only.
- **Why:** when the camera is not square to the bar, the near plate's centre sits off the bar's midpoint by a near-constant amount. On the sample, the sleeve tip sat about (−15, −38) px from the plate centre. Drift cancels that constant offset; the absolute offset does not.
- **Threshold:** the document gives no number. It says tolerance shrinks as load rises, with essentially zero deviation tolerable at 1RM loads (ref p.11). The app tolerance is 15% of foot length, about 4 cm, and it is labelled as the app's tolerance, not the document's. Feedback cites the light-weight caveat.
- **Amended (D25):** drift is now divided by how much nearer the camera the plate is than the feet.

### D13. Criteria in scope
- **Assessed from the side:** depth (p.15, Fig 2-1 p.2); bar over midfoot through the rep (pp.8, 11, 22); back angle about 45° at the bottom (p.22, Fig 2-13); back angle held during the drive up (p.32, Fig 2-22); heels flat (p.22, Fig 2-13; p.24).
- **Measured but not judged:** knees "just a little forward of the toes" (p.22). The document gives no limit, so the verdict is cannot assess with the reason *no measurable standard*, and the measurement is still shown.
- **Not assessable from a side view:** stance width and toe angle (p.32), knees out in line with the feet (pp.22, 32), bar placement below the spine of the scapula (p.32; the plate hides it), eye gaze (pp.24, 32), breath and back tightness (p.32).
- **Back angle at the bottom** uses the hip→shoulder line. The shoulder is usually behind the plate, so it carries the estimated-point uncertainty and is often too close to call. **Back angle held on the way up** uses the change in the hip→bar line from the bottom, because the bar sits at a fixed spot on the back and the constant offset cancels.
- **Why this set:** each criterion is in the document, can be seen from the side, and can be measured with points the app actually tracks. Everything else is listed with its reason instead of being guessed.

### D14. Citation numbering and a checker
- **Rule:** reference page = PDF page − 3. Reference pages 1–35 are PDF pages 4–38.
- **Mistake caught:** my working notes placed the depth rule on reference p.14. Page extraction shows it on p.15 (PDF p.18). From now on every criterion in the skill carries a short key phrase. `scripts/verify_skill_citations.py` checks that each phrase appears on the cited page, so a wrong page fails the check.
- **Principle:** Encode Lessons in Structure.

### D15. Agent call
- **Chose:** one call to `claude-opus-5-5` per analysis, with the skill file as the system prompt and the evidence JSON (measurements and verdicts) as the user message, using structured JSON output. Model id and pricing come from the claude-api skill reference ($4 in / $20 out per million tokens).
- **Validation:** the reply must cover exactly the (rep, criterion) pairs it was given. Every number it writes must appear in its inputs, and every page it cites must belong to that criterion. Anything that fails falls back to the skill's own text, labelled as fallback.
- **Amended (19:55):** the call streams (`messages.stream` + `get_final_message`), because 40+ findings can produce several thousand output tokens and the SDK guidance is to stream long outputs. Effort is set explicitly to `medium` (Opus 5.5 thinking cannot be turned off). The system prompt (SKILL.md + criteria.yaml) carries `cache_control`, so a re-assess within five minutes reads it from cache. A `stop_reason` other than `end_turn` (refusal, max_tokens) falls back. With no credentials the SDK raises `TypeError` at request time; that path also falls back with a visible note.

### D16. A third clip for the refusal path (named before download)
- **Finding:** candidate B (https://www.youtube.com/watch?v=-bJIpOq-LWk) turned out to be an angled view of about 25–35°, not a front view. It is a rendered tutorial with a text overlay, and both plates are visible. It stays in the evidence as the *angled* case.
- **Candidate C, unsuitable:** https://www.youtube.com/watch?v=rrJIyZGlK8c ("How To Do A Barbell Back Squat", 24 s). I'll check its thumbnail first. It is kept only if it shows a front or near-front view, which the app should refuse to judge. If it doesn't, the refusal evidence falls back to a crop of the common sample with the feet cut off. That crop makes a framing failure.
- **Result:** C is mostly a rear view, with cuts to close-ups of shoes and plates. A rear view is as unusable as a front view for side-view criteria, so C is kept as the unsuitable clip. Its estimated camera angle is 90° and every side-view criterion comes back "cannot assess: wrong view".

### D17. Camera roll: an uncertainty term, not a correction
- **Measured:** on the common sample the background rack uprights lean −0.84°, −0.99° and 0.0° (ropes gave +1.3° and +6.0° and were ignored). Roll is about −0.5° to −1°. The bar's 37 px drift on the sample would need about 6° of roll, so roll does not explain it. On clip A the wide-angle lens bends background lines, so measuring roll from the background is unreliable.
- **Chose:** no automatic roll correction. Every angle carries a 1.0° camera-tilt term, and bar drift carries the same tilt over the bar's vertical travel. The UI asks the user to keep the phone level using the camera grid.
- **Why:** a correction that only works on some backgrounds would add error on the others. A stated tolerance is honest everywhere.
- **Principle:** Laziness Protocol, Explain the Number.

### D18. Two pose models; their disagreement is uncertainty
- **Measured:** at the sample's deepest frames the heavy and full models disagree about the thigh angle by 7–10° (heavy +0.5 to +1.6°, full −6 to −14°), and about depth by 11–13° once the kneecap offset is applied.
- **Chose:** run both. Heavy gives the value; |heavy − full| is added to the uncertainty of every body measurement. The UI names it ("our two pose models disagree here").
- **Why:** a single model's landmark looks precise when it is not. Model disagreement is direct evidence of how well the frame pins down a joint, and it is largest exactly where the joint is hardest to see.
- **Consequence:** depth on the sample is "too close to call" for both reps. That is the honest answer for this footage.

### D19. False-lock gate for the bar
- **Chose:** the plate track is used only if the plate's height correlates with the hip's height at r ≥ 0.8 over confidently tracked frames, and its median distance from the shoulder is at most one torso length. Otherwise the bar criteria say "cannot assess" with the reason.
- **Measured:** common r = 0.996, 0.38 torso; B 0.994, 0.44; C 0.996, 0.45; A 0.53, 1.29, rejected. A's plate track is correct during the reps, but A's hip track is not (D21), so the gate cannot confirm it. Rejecting a correct track is the safe error.
- **Rejected:** correlating with the shoulder. The shoulder sits behind the plate in every side view, so it is the worst reference (common gave r = 0.62).
- **Reversed (D24):** C's accepted track above was the lifter's back, not a plate. The back moves with the hip, so it passed this gate. The gate now counts only frames with good rim support (D24), and A and C are rejected because no frame reaches it. The hole that remains: anything on the torso passes the hip check, and only the rim-support threshold (0.91, against at most 0.875 for C's back) stops it. That margin was measured on four clips.

### D20. View check from hip overlap; camera angle as an uncertainty term
- **Chose:** in a true side view the two hips overlap. Their horizontal spacing divided by thigh length, with an assumed hip-joint spacing of 0.45 thigh lengths, gives the camera's angle away from side-on. Above 20° the result is flagged "angled"; above 45° side-view criteria are not assessed.
- **Measured:** common 7°, A 27°, B 34°, C 90°. B's two plates are both visible; their separation gives about 21°, so the hip estimate runs high, which errs toward caution.
- **Camera-angle term:** an angled camera makes sagittal lines look steeper: true angle = atan(tan(seen) × cos(camera angle)). The difference is added to every angle's uncertainty. Horizontal distances are in foot lengths, and the foot shortens by the same factor, so they need no term. Heel height is vertical and gets the factor.
- **Rejected:** MediaPipe world-landmark yaw (common 9°, A 28°, B 26°: it cannot separate A from B either, and it is noisier under occlusion). Fixed "angled" penalties were tried first and replaced because they were arbitrary.

### D21. Rep detection must not invent reps
- **Mistake caught:** clip A first produced 14 reps (it has 5), several with confident "does not meet depth" verdicts at moments where the lifter was standing. The hip landmark jumps by hundreds of pixels behind the rack upright.
- **Chose:** frames where the hip is missing or the two models disagree about it by more than 0.25 thigh lengths are not trusted. Reps need a hip drop of at least 0.4 thigh lengths and 1 s between bottoms. A rep is marked untrackable, and every criterion "cannot assess", if it lasts under 0.8 s, if fewer than 80% of its frames have a trusted hip, or if the hip or knee is missing at the bottom.
- **Result:** A gives 7 candidate reps, all untrackable, and no verdicts. Common (2 reps) and B (3 reps) are unchanged.

### D22. Heel rise: cancel the model's foot tilt
- **Mistake caught:** with the foot flat, the heel point rose about 5 px at the bottom of every rep while the toe point sank about 5 px into the floor. The pose model tilts its foot points as the shin leans forward. A heel-only measure read 0.08 foot lengths of "rise" on a lifter whose heels stay down.
- **Chose:** twice the rise of the foot's midpoint (heel + toe) at the bottom, against the start of the rep. A real heel rise pivots the foot about the toes, and this measure then equals the heel's rise; the model's tilt about the middle cancels.
- **Threshold:** measured resolution on clean clips is ±0.08 to ±0.11 foot lengths, so a 0.08 tolerance could never pass. The app tolerance is now 0.15 foot lengths (about 4 cm), labelled as the app's, and the rule note says smaller rises cannot be ruled out.

### D23. The annotated video shows tracking only
- **Chose:** the video draws observed points filled, estimated points hollow, missing points not at all; the bar path coloured by confidence; a mid-foot line; the rep counter and a BOTTOM marker. Verdicts appear only on the page.
- **Why:** re-assess after a skill edit then needs no re-render, and the video stays a neutral record of what was tracked.

### D24. Plate tracker: snap each match to the plate's rim (delegated)
- **Problem:** on the common sample the template match slid off the plate. The bar was located in only 57% of frames (121 observed, 14 estimated, 101 missing of 236).
- **Chose:** after each template match, and at the start, move the centre to the nearby point with the strongest rim support. The search covers ±0.25 radius on a 2 px grid and then a 1 px grid, and averages the near-best centres. Rim support is the per-frame confidence: 0.91 or more is good, 0.75 to 0.91 weak, below 0.75 lost. The gate (D19) uses good frames only.
- **Measured:** common 100% of frames, gate r = 0.997 at 0.33 torso lengths; B 100%, 0.994 at 0.46. On A and C no frame reaches good support, so the bar is rejected with the reason "could not be followed reliably". Rim support is at least 0.917 on the common and B plates, at most 0.875 on C's lifter's back, and at most 0.63 at cuts.
- **Who:** a background agent (Claude Opus) wrote it. The main session read the diff, re-ran all clips, and fixed two bugs in it (D26, and a rejection reason that blamed the plate for not moving when it had only been lost).
- **Principle:** Fix Root Causes. The template drifted, so the fix keeps it on the rim instead of adding a re-detection loop.

### D25. Bar drift: correct for the plate's distance from the camera
- **Problem (found in the advisor review):** drift is measured at the plate but expressed in foot lengths, and the near plate is about half a metre nearer the camera than the near leg. Its movement therefore looks bigger. Check on the common sample: the plate's diameter is 1.38 thigh lengths in the image (192 px against 139 px). For a 450 mm plate and a 430 mm thigh it would be 1.05 at the same distance.
- **Chose:** divide drift by the clip's magnification m = (plate diameter px ÷ thigh px) × (thigh mm ÷ 450), with the thigh at 430 ± 30 mm, and m at least 1. The ±30 mm range becomes an uncertainty term, labelled "How much nearer the camera the plate is than your feet". The plate and thigh sizes are `params` in `criteria.yaml`, so a reviewer can change them.
- **Measured:** common m = 1.32. Drift went from 0.29 to 0.22 and from 0.32 to 0.25 foot lengths, still "does not meet". B m = 1.13.
- **Not covered:** a twist of the bar about the vertical axis moves the near plate by about 3 cm per 2.5° and looks like drift.
- **Principle:** Explain the Number.

### D26. Served files never hold NaN; an AI coach failure never fails the job
- **Problem:** the tracker change wrote NaN gate values when the plate was never tracked with confidence. JSON has no NaN, so the server could not send the result: clips A and C showed an error and the page hung at "Loading… 0%".
- **Chose:** the tracker writes null for values it could not compute. Every served file also passes through one converter that turns NaN and infinity into null before a strict write. Only `track.json`, which is internal, keeps NaN. Any exception from the AI coach step is logged, and the job finishes with the skill's text and a visible note.
- **Why:** one conversion at the write boundary covers every field, including fields added later.
- **Principle:** Boundary Discipline.

### D27. Missing means missing
- **Problem:** with the legs cropped out of the frame, the pose model still returned points outside the frame. The app marked them "estimated" and called the clip "not a side view, 90°", which was the wrong reason. A crop that left the feet in 3% of frames produced a 9.6 px foot length.
- **Chose:** a point outside the frame is missing. Body scales come only from frames that show both ends, and only when at least half the frames do. Otherwise criteria that need that scale say "cannot assess: missing input". A job fails with a reason when a person is found in under half the frames, or when the hip and knee are never in the frame together.
- **Measured:** the no-person clip fails with "We could only find a person in 0% of this video", the top crop with "43%". The knee-height crop finishes with untrackable reps and no verdicts.

### D28. Evidence from a fresh clone and the fetch script
- **Chose:** the evidence comes from a clean clone. A fresh venv was built from `requirements.txt`, both fetch scripts and the tests were run, and the clips were uploaded through the API.
- **Finding:** the fetch script downloaded a different encode of clip B than the first download (1.95 MB against 0.70 MB, at the same size and frame rate). On the same code, rep 2's depth moved from "does not meet" (−4.5° ± 4.5°) to "too close to call" (−1.8° ± 3.9°). The lower-bitrate copy's two "does not meet" depth verdicts had cleared the line by 0.09° and 0.04°.
- **Consequence:** EVIDENCE.md records file hashes and presents B's depth verdicts as edge cases. The local `samples/` folder now holds the files the fetch script gives.

### D29. A camera angle that cannot be checked is not assumed side-on
- **Problem:** when both hips are never in the frame together, the view check had no value, and the measurements then treated the camera as side-on.
- **Chose:** the view is "unknown" and side-view criteria are not assessed. The message says the camera angle could not be checked. A test covers it.
- **Also:** when no rep can be tracked, the summary says so and lists three filming tips. Before, it pointed to tips that were not on the page.

### D30. The page, the .env file, and what is committed
- **Page:** plain HTML, CSS and JavaScript, built by a background agent (Claude Sonnet) from a written spec. It covers upload progress, a five-step stage list, the failure view, the annotated video with timestamp buttons, per-rep findings with an uncertainty table, the list of criteria a side view cannot judge, re-assess, and a footer that discloses what is and is not mocked. Checked in a browser.
- **.env:** read with a few lines of standard-library code. A variable already set in the shell wins, and empty values are skipped. `.env` is gitignored, and `.env.example` names the variable.
- **Committed:** code, skill, tests, scripts, docs and the evidence stills. **Not committed:** the videos (third-party), the models (downloaded by script), `data/` (uploads and results) and `reference/` (the PDF).
- **Tests and the API:** tests never call the Anthropic API. The API tests stub the AI coach, and one test runs the real parsing, validation and cost code against a fake client.

### D31. Skill edits that cannot work are refused by name; phone uploads checked
- **Problem (found in the advisor review):** the loader checked rule types and values but not `measure.params`, the error model or the view limits. Deleting the bar's `params` line made re-assess fail with "Unexpected server error", in the middle of the demo task "change a rule".
- **Chose:** each metric declares the parameters it reads, with the smallest sensible value (`analysis.METRIC_PARAMS`). The loader checks those, every error-model value and every view limit. A bad edit now returns 422 with the field named, for example "measure.params.plate_diameter_mm must be a number of at least 1", and the previous result stays. Seven reviewer-style edits are covered by a test, and the deleted-params case was confirmed against the running server.
- **Phone upload:** every clip so far was an H.264 MP4 from YouTube. A phone-style copy of the common sample (HEVC `.mov`, 60 fps, stored sideways with a rotation flag) was turned upright, resampled to 30 fps, and gave the same 2 reps and the same verdict counts.
- **Principle:** Boundary Discipline. The skill file is input the reviewer controls, so it is checked where it is read.

### D32. The AI coach run live: its cost, a price fix, and three wording faults fixed at the source
- **Run:** after the build you installed the Anthropic CLI and signed in with `ant auth login`. The Python SDK used the sign-in with no code change. The common sample was uploaded once with the coach on (job `747f01883f91`): one call, $0.133, 32 s. Every text passed the evidence check, and the verdicts and measurements matched the run without the coach.
- **Price fix:** the cost formula charged $0.40 per million cache-read tokens. Opus 5.5 charges $0.20, which is 0.05 times its input price, per the Claude API reference and Anthropic's pricing page. This run read nothing from the cache, so its cost stands. A re-assess within five minutes would have been overstated. The test now pins the published prices.
- **Output cap:** raised from 16,000 to 32,000 tokens. This call used 3,566 output tokens for 12 findings, thinking included, so a set of 10 or more reps could reach 16,000 and fall back to the skill's text. A higher cap costs nothing unless it is used.
- **Wording review:** three read-only reviewers checked the coach's text, each on one lens: the numbers and the metric code, the cited book pages, and a lifter's reading. A skeptic for each lens tried to refute every report, and 6 of 25 were refuted. The numbers, ranges, verdicts and threshold sources held, and no sentence gave an app tolerance as a number from the book. Three faults stood:
  1. The summary said "your heels stayed down". The app saw no rise beyond its own 0.15 foot-length tolerance at the bottom, and it says it cannot rule out smaller rises.
  2. The filming advice promised that filming again would let the app find the shoulder. The shoulder was in the frame in all 236 frames. The plate hides it, and a side view cannot avoid that. The draft text gave this cause, and the coach dropped it.
  3. A next step gave a correction, "push your hips back", for the back angle at the bottom, which the app could not assess in either rep.
- **Smaller points that stood:** "(p.32)" attached to "feet flat" and "heels down", which are on p.22 and p.24; "your shoulder and hip" named as the doubt, when nearly all of it is the shoulder; and the bar's direction left out, because the coach was not sent it. The reviewers split on calling the depth angle "how far your hip sat below the top of your kneecap", so it is left as is.
- **Chose:** fix the source, not the text. Coach rules 2, 3, 5 and 6 in `skill/SKILL.md` now cover these cases. The evidence sent to the coach now includes each point's status (observed or estimated) and the bar's direction, and a test checks both. The automatic check could not have caught any of these faults, because it checks numbers and pages, not meaning.
- **Not done:** the fixed rules have not been run live. That takes one more call, about $0.13.
- **Principle:** Fix Root Causes (the coach was not told which points were estimated, and its rules let "cannot assess" read as a fault). Prove It Works (a live call and an independent check of its words, beyond tests with a fake client). Explain the Number (the cost was checked against the published price before it went into the build note).

### D33. A second review: the drafts and the new rule still pushed false causes
- **Review:** the advisor was overloaded, so two read-only reviewers checked commit 6622ea7. One compared every number in the docs with its source. One read the code, the tests and the coach's rules against the criteria. Each of the 15 findings was checked against the files before it was fixed.
- **Rules:** rule 6 (D32) told the coach to keep the cause the draft text gives. But each check had one "cannot assess" draft, written for its usual cause, and the coach got it whatever the reason. On angled clip B, heels too close to call came with "We could not see your heels clearly. Keep both feet in frame", though both heels were observed. That also broke the rule's own last sentence. Rule 5 still asked for a fix for every "cannot assess", so the coach had to invent one for a shoulder the plate hides.
- **Drafts:** the "meets" texts for bar drift and the back angle on the way up said "The bar stayed over your mid-foot" and "You held your back angle", the same overclaim as "your heels stayed down". The built-in summary said "4 checks met the standard" on the common sample, and all 4 were app tolerances.
- **Code:** an `ant auth login` sign-in that has run out raises an SDK error that is not an API error. The page said "The AI coach failed unexpectedly" instead of how to fix it.
- **Chose:** a check's feedback can now have a draft for one reason, used before the draft for the verdict. Bar drift, the back angle on the way up and heels have one for "too close to call", which names the doubt and the target instead of a tracking failure. Rule 6 takes the cause from the evidence and treats the draft's cause as the usual one only. Rule 5 says to name no fix when none exists. The "meets" texts name the app's tolerance, and the summary says "checks passed". Both sign-in errors are caught and named. The skill loader refuses a feedback key that is neither a verdict nor a reason, naming it. Three tests cover the new draft, the sign-in message and the key check, and the rules were rerun offline on all 13 stored tracks.
- **Docs:** 10 corrections. The two that predate D32: the build note said 6 of 12 checks were too close to call on the common sample (4 were; 2 have no number in the book), and the README and D3 said the app rejects coach text that changes a verdict (no such check exists; see the D3 amendment).
- **Not done:** the coach has not run live on the fixed skill (one call, about $0.13). Drafts for the other reasons (wrong view, untrackable rep) still named the usual cause. D34 fixes that.
- **Principle:** Fix Root Causes (the drafts were chosen by verdict, when the cause depends on the reason). Prove It Works (each finding checked against the files, and the new texts against the stored tracks).

### D34. General "cannot assess" drafts name no cause
- **Found:** the advisor reviewed f460ae9 and found D33 incomplete. On clip C, the required unsuitable video filmed from behind, "What to do next" still said "We could not measure your back angle reliably, usually because the plate hides your shoulder". The heel and bar drafts blamed tracking on a wrong view. D33 had left those drafts as they were. The advisor also found a doc line D33 missed, a time with no source in this log, and that the coach could put a check with no standard in the next steps.
- **Considered:** a draft per reason for every check, using the D33 mechanism. That is five near-identical texts per reason, each naming a cause the explanation already gives.
- **Chose:** the general draft of each check names no cause ("We could not measure ... from this video"), and keeps the fix and the book's target. The explanation, built in code from the reason, says why. The shoulder cause moves to a "too close to call" draft for the back angle at the bottom, where it is usually true. Coach rule 5 now leaves checks with no standard out of the next steps. A test checks that every page the skill's own texts cite is a source of that check, as the evidence check does for the coach.
- **Checked:** 38 tests pass, the citation check passes, and the rules run offline on all 13 stored tracks. Clip C's next steps now name no false cause. The running app reads the skill from disk, so it serves the new drafts without a restart.
- **Not done:** the coach has not run live on the fixed skill. Estimated from the measured call: about $0.14 for the common sample and about $0.19 for angled clip B, where the D33 drafts apply.
- **Principle:** Fix Root Causes (the drafts named one reason's cause, so neutral drafts fix every reason at once, where a draft per reason would patch each). Encode Lessons in Structure (the page test).

### D35. Live run 2: the coach credited a hip drive the app does not measure
- **Run:** you approved one more live call. The common sample was uploaded fresh (job `3e676477b28d`, commit 91b2c3a, skill `220126737689`): $0.1465, 32.6 s, and the same verdicts and measurements as before. None of run 1's three faults came back.
- **Credentials:** the app now runs on the API key in your shell profile, which the SDK uses instead of the `ant` sign-in. A free call showed both answer as the same organization. Run 1 used the sign-in. The app process that ran it had recorded "No Anthropic credentials are configured" on two jobs 27 minutes earlier, it was not restarted in between, and a running process cannot gain an environment variable.
- **Review:** four read-only reviewers (numbers, pages, a lifter's reading, the coach's rules), each with a skeptic. 21 of 24 reports stood. The main fault: a next step said "Keep driving your hips straight up out of the bottom, as you did on both reps". The drive check sees only the hip-to-bar line turning more horizontal. With the hip pushed forward by up to half a thigh length during the drive, in a copy of the tracking, both reps still meet. The check's question and its "meets" draft made the same claim, so the page made it too. The other faults: a pass stated as fact ("your back angle held"), a promise that squatting deeper would settle depth, and a measured angle called unknown. EVIDENCE.md lists them with the smaller points.
- **Chose:** fix the source, not the text.
  - The questions of the bar, drive and heel checks now ask only what each measures. The drive measure says it does not track which way the hips move.
  - The "meets" drafts on the app's tolerances say what was measured and credit nothing more.
  - Depth gets its own "too close to call" draft, on the book's line, with no promise.
  - Coach rule 3 states "say what was measured, where in the rep" in general, with two examples, and bans credit for a part of a standard the measure does not cover. Rule 4 attaches pages only to what the book says. Rule 5 separates "too close to call" from "not measured" and bans promises. Rule 6 covers the pose-model point and points the app places by assumption. Rule 7 spends next steps only on checks that did not meet, or where something would help.
- **Mistake caught:** D34 made each check's general draft cause-neutral but missed that depth had no "too close to call" draft. A too-close depth finding fell back to filming advice and "so there is no doubt". The D33 test covered the bar only. It now covers every check with a threshold, and it caught one more draft that never said "too close to call" (back angle at the bottom).
- **Checked:** 38 tests pass, the citation check passes, and the rules run offline on all 14 stored tracks. Two sentences the new rules may draw out pass the evidence check. The skill hash is now `8df6281ad171`.
- **Not done:** the fixes have not run live. One more call on the common sample costs about $0.15. Three nits stay: a value stored to three places and shown to two prints 0.24 for 0.245012 (the verdict is the same), "pose models" stays as the page's label, and "the book only says this angle is critical" was upheld by one reviewer and refuted by another.
- **Principle:** Fix Root Causes (the coach repeated a claim the check's own question and draft made). Encode Lessons in Structure (one test over every check, where D33 tested one).

### D36. Live run 3: only small wording points, so stop here
- **Run:** you approved one more live call. Job `0d5d8823e2ca` (commit cce3a62, skill `8df6281ad171`): $0.1700 against an estimate of about $0.15, 40.0 s, the same verdicts. Output grew by 1,036 tokens while the visible text grew by 2%.
- **Review:** the same four lenses and skeptics. 18 reports: 11 stood, all nits, and 7 were refuted. Run 2's faults did not come back as found. A softer form of the hip credit remained ("Keep driving ... hips straight up", upheld by one skeptic of three).
- **Chose:** fix the skill's own wording.
  - The drive draft and rule 3's example no longer state a direction. The reading has no negative values in practice, and the rule note now says so.
  - The bar's pass draft drops "Keep this path as the weight goes up".
  - The depth drafts attach pages only to the book's words. The crease is in Figure 2-1 on p.2, "clearly" is the app's margin, and p.22 does not say "knees out".
  - Rule 3 asks for a pass to be given as the book's cue, not as something to keep doing. Rule 4 bans "only says".
  - The evidence check rejects "only says" and "as you did". Replayed on all three runs, it catches only reviewed faults.
  - EVIDENCE.md prints rep 2's bar drift as the page does (0.24). Section 6, where a limit sits at the edge of the range, gives the stored values.
- **Rejected:** a check on "Keep" for passing cards. Replayed, it would have replaced 4 of 12 cards in every run, including cards two skeptics cleared.
- **Not done:** no fourth live run. The D36 fixes are untested live, and on a new run some cards may show the built-in text. The rounding in code and the "pose models" label stay.
- **Checked:** 40 tests pass, and the two new ones fail with the check switched off. The citation check passes. All 15 stored tracks run offline with no verdict changes. Skill hash `57a45be944a7`.
- **Principle:** Fix Root Causes (most points came from the skill's own drafts). Encode Lessons in Structure, sized by a replay. Laziness Protocol: stop at nits.

### D37. Check a fresh copy before sharing it
- **Asked:** a link the reviewers can check out. The brief asks for the source repository, and accepts a local launch if the README explains why hosting is impractical.
- **Found:** no remote, so no link yet. A fresh clone has 36 files and no broken links in the docs. One test failed there, because it needs the pose models that setup step 2 downloads. The README called the app local but did not say why, which D1 had promised.
- **Chose:** that test now skips with "run scripts/fetch_models.sh first", the way the sample test already skips without the samples. The README has a short "Why it runs locally" section.
- **Shared:** you chose a public repository. It is https://github.com/ashish921998/squat-check, first pushed at commit c07ffc6.
- **Checked:** all tests pass here. In a fresh clone they pass or skip, with each skip naming its setup step.
- **Principle:** Prove It Works (a fresh clone, not this folder). Laziness Protocol (the existing skip pattern, not a new mechanism).

### D38. Host a demo on Railway with the AI coach off (replaces D1's local-only choice)
- **Asked:** whether the app can be hosted, on Vercel or elsewhere.
- **Rejected:** Vercel. Its Python functions are capped at 500 MB, and this app's packages and models come to about 500 MB on a Mac, before ffmpeg. Its functions take only small uploads and do not keep files or run long background work, and this app needs all three.
- **Chose:** Railway, which runs the same server in a container. A `Dockerfile` installs ffmpeg and the libraries OpenCV and MediaPipe need, downloads the models and runs the tests, so a build passes only if the video stack works on Linux. The demo is deployed from a clean export of the commit, not the working folder. `ANTHROPIC_API_KEY` is left out, so the coach is off and a public link cannot run up a bill.
- **Checked:** the build passed with 39 tests on Linux. On the live link, the common sample gave the same verdict on every check as locally, with rep bottoms at 2.13 s and 6.30 s (6.27 s locally), in about 28 s. Clip A finished in about 120 s with 5 possible reps, all untrackable, where a Mac finds 7. No coach call was made.
- **Not done:** uploads larger than clip A's 12 MB were not tried on the live link. Results there are lost on restart. The server is always on and bills Railway usage until the project is removed.
- **Principle:** Laziness Protocol (package the existing server rather than rebuild it for serverless). Prove It Works (the tests run in the Linux build, and the live link was checked against local results).

### D39. Fix one page label, and record the fourth live run
- **Asked:** you uploaded the common sample with the coach on to see the result, and asked to fix two things it showed.
- **Run:** job `6d5eeda445b5` on skill `57a45be944a7`, the first live run of the D36 fixes. $0.1855, the same verdicts (4, 2, 6), and no coach text rejected. A Re-assess five minutes later cost $0.1643.
- **Fixed:** the page labelled every `app_tolerance` rule "App's own tolerance, the book gives no number". For the back angle at the bottom that is wrong: the book says "about 45 degrees" (p.22), and only the band of ±10° is the app's. The label is now "App's own tolerance". The rule note under it already says what the book gives for each check.
- **Updated:** the cost figures, from $0.13 to $0.17 per call to about $0.19 for the common sample with the current skill.
- **Not done:** the live run was not reviewed card by card as runs 1 to 3 were.
- **Principle:** Fix Root Causes (one label shared by five rules, fixed once). Prove It Works (a live run, then the page re-checked).

### D40. Fix what a read-only Codex review of the whole repository found
- **Asked:** you had the Codex app review the repository before submitting, and brought back 15 findings. Each was checked against the code, and reproduced where it could be, before anything changed.
- **Fixed, code:**
  - An oversized upload was written to disk in full before the size check ran. The upload route now uses FastAPI's own body limit, which refuses a declared length over the limit at once and stops counting bytes at the limit, so a chunked upload with no declared length is cut off too. Checked on the running app: a declared 400 MB and a real 310 MB chunked upload both got 413, and no job folder was made. A test covers it. A first version that refused uploads with no declared length was replaced before deploy, because a proxy may forward a browser's upload without one.
  - ffmpeg trusted the file's header and had no time limit. It now decodes at most 60.5 s, times out, and reads only MP4/MOV, Matroska/WebM and AVI from the local file. A playlist or concat file renamed `.mp4` was already refused before this change, so this is a second guard.
  - A video narrower than 1280 px with an odd width (321 × 239) failed to convert. Output sides are now rounded to even numbers.
  - Missing evidence could earn "meets". A point out of the frame kept its last position, so the heel check used off-screen feet at the start of a rep, and the drive check passed on 3 frames of bar. Positions of missing points are now blank, and the drive check needs the bar and hips for most of the way up. A test reproduces both cases; it failed before the fix.
  - A check marked `side_view.assessable: false` was still measured. It now says "cannot assess" with the reason.
  - Deleting a required `error_model` or view key, or misspelling a unit, passed validation and failed later with a generic error. The skill is now refused with the field named, like other bad edits.
  - Two re-assessments of one job at once shared one temporary file, so one could fail. Each write now uses its own temporary file. 40 at once ran without an error.
  - The timestamp buttons jumped to the frame before the measured one, because times are rounded to 0.01 s. They now land on the measured frame (checked in the browser: frame 64).
- **Fixed, skill text:** the drift feedback said the bar "drifted away from mid-foot", but the app measures movement from where the rep started. Three rule notes repeated their own numbers (0.15, 10 degrees), so editing the rule left a stale note on the card, as the README's own rule-change example would show. The notes now describe the rule without the number.
- **Fixed, docs:** the live-run counts now agree everywhere (four uploads and one re-assess, three reviewed). The mid-foot offset is described as recorded, not shown, since the page never showed it. Clip C's 24 checks are 18 wrong-view and 6 untrackable. The citation check takes the PDF path directly. The time account now gives the full total.
- **Checked:** 46 tests pass. Re-assessing all 16 cached tracks gives the same verdicts and values as before. 0 citations fail. On Railway, after the redeploy, the common sample gave 4, 2 and 6 with rep bottoms at 2.13 s and 6.30 s, as on the first deploy, and a phone-style `.mov` (60 fps, rotated) was converted and assessed with its annotated video served. On that `.mov`, rep 1's heel check is "meets" on the Mac (0.009 ± 0.105) and "too close to call" on Railway (0.024 ± 0.13). Both points were observed in both, so the gap is the Mac and Linux trackers disagreeing, not this change. Old and new code give the same verdict on the same track.
- **Not changed:** depth uses "at least 0" and Codex asked for "above 0". A measured range whose low end is exactly 0.000 is possible only at the rounding limit, so this was left. Also, when a skill edit marks a check as not measurable from the side, the card's explanation says so, but its feedback line falls back to the check's general "could not measure" text, which mentions filming. Only an edited skill reaches it.
- **Not done:** the coach has not run live on the reworded skill. Run 4's text, on the previous wording, is the latest live evidence.
- **Principle:** Fix Root Causes (blank the positions of missing points once in the track, rather than a guard in each check). Prove It Works (each code fix has a reproduction or a test, and the cached tracks were re-run to show no verdict moved).
