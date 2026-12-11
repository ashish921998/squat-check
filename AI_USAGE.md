# AI usage

## Who did what

The app was built in one Claude Code session. The main agent (Claude Opus 5.5) did the following:

- read the brief and the reference chapter
- made the decisions in [decisions.md](decisions.md)
- wrote most of the code
- checked every result

The user answered four questions when asked: Claude as the AI coach, local git commits, a difficult clip found on YouTube, and local launch only. The user did not write or review code during the build. After the build, the user installed the Anthropic CLI and signed in, so the AI coach could be run live.

## What was delegated

| Work | Delegated to | Result |
|---|---|---|
| Rewrite the plate tracker after it lost the plate on the common sample | A background agent on Claude Opus | A rim-support snap keeps the template match centred on the plate. Usable bar frames on the common sample went from 57% to 100%. Thresholds were set from rim support measured on four clips (D24). |
| Build the web page from a written spec | A background agent on Claude Sonnet | `app/static/index.html`, `app.js` and `app.css` |
| Review the approach and the finished work | The advisor tool, a stronger reviewer model that sees the whole session | Nine reviews: after reading the brief (18:55), while choosing the measurements (19:22), after the first commit (20:48), after the docs commit (21:16), after the second round of coach fixes (23:00), on the plan for fixing the second live run's faults (09:16 the next day), on the commit with those fixes (09:29), on the plan after the third live run's review (10:10), and on the finished work (10:22). One more, at 22:25, could not run because the advisor was overloaded, so two reviewers ran instead. |
| Check the live AI coach's wording against the evidence and the book | A workflow of three read-only reviewers on Claude Opus, each paired with a skeptic that tried to refute its reports | 25 reports, 6 refuted. Three faults and three smaller points stood and were fixed at the source. The reviewers split on one more, which was left as is (D32). |
| Review the commit that fixed the coach: every doc number against its source, and the code and coach rules for bugs | A workflow of two read-only reviewers on Claude Opus, run because the advisor was overloaded | 15 findings, each checked against the files and fixed (D33, D34) |
| Check the second live run's wording (job `3e676477b28d`) | A workflow of four read-only reviewers on Claude Opus (numbers, pages, a lifter's reading, the coach's rules), each paired with a skeptic | 24 reports, 3 refuted. The 21 that stood came down to four faults and three smaller points, fixed at the source (D35). Three nits were left, one of them split between reviewers. |
| Check the third live run's wording (job `0d5d8823e2ca`) | The same workflow of four reviewers and four skeptics | 18 reports, 7 refuted. The 11 that stood were all nits, fixed at the source or left (D36). |

Codex was not used during the build. Before submission, the user ran one read-only review of the whole repository in the Codex app, with a prompt the main agent wrote. Each of its 15 findings was checked against the code, and reproduced where possible, before anything changed. 14 were fixed and 1 was left, with the reason (D40).

## What was checked, and how

The main agent checked each delegated result before keeping it.

- **Tracker.** Read the diff, re-ran all four clips, and checked the plate track on video frames. Two bugs in the delegated change were found and fixed (see the table below).
- **Page.** Drove it in a browser:
  - upload progress and the stage list
  - the failure screens for a non-video file and an unreadable video
  - the timestamp buttons that seek the video to the measured frame
  - re-assess after a skill edit
  - the warning for a view that is not side-on
- **Citations.** `scripts/verify_skill_citations.py` checks that each criterion's key phrase appears on its cited page of the reference. 0 citations fail.
- **Measurements.** Checked on video frames, not only as numbers: a bar drift strip and a depth close-up are in [EVIDENCE.md](EVIDENCE.md).
- **AI coach.** Four live uploads and one re-assess on the common sample. Each of the first three uploads was followed by a wording review. Every number, range and threshold source held every time. Run 1's three faults in meaning were fixed at the source, and so were the draft texts and rule a second review found (D33, D34). Run 2's review found the coach crediting a hip drive the app does not measure, a claim the check's own question also made (D35). Run 3's review found only small wording points, fixed in D36. Run 4 and its re-assess used those fixes; their text was not reviewed card by card (D39).
- **Setup.** A fresh clone was installed from `requirements.txt`. The fetch scripts, the tests and an upload of all four clips through the API were then run in it.

## One meaningful mistake caught

**Phantom reps with confident verdicts (D21).** The first full run on clip A reported 14 reps for a 5-rep set. Several were marked "does not meet depth" at moments when the lifter was standing. Behind the rack upright, the hip point jumped by hundreds of pixels, and the rep finder read each jump as a squat. The app was producing invented precision, which is the failure the brief warns about.

The numbers looked plausible. The mistake was caught by viewing the video frames at the reported bottoms.

The fix has three parts:

1. A frame is not trusted when the hip is missing, or when the two pose models disagree about it by more than a quarter of the thigh's length.
2. A rep needs a real hip drop and a minimum gap from the previous rep.
3. A rep with too few trusted frames is marked untrackable and gets no verdicts.

Clip A now gets no verdicts. It still reports 7 possible reps instead of 5, which is listed as a limitation in [BUILD_NOTE.md](BUILD_NOTE.md).

## Other mistakes caught

| Mistake | How it was caught | Fix |
|---|---|---|
| The depth rule was cited on p.14. It is on p.15. | Text extracted from the PDF pages | A citation checker that fails on a wrong page (D14) |
| The heel point "rose" 0.08 foot lengths on a lifter whose heels stayed flat. The pose model tilts its foot points as the shin leans. | Video frames, compared with the toe point | Measure the foot's midpoint instead (D22) |
| Depth from the heavy model alone looked precise. The full model disagreed by 11–13° at the same frames. | Both models run on the same frames | The disagreement became an uncertainty term (D18) |
| The plate tracker lost the plate in 43% of the common sample's frames. | Tracking confidence for each frame | Delegated rewrite (D24) |
| The delegated tracker wrote NaN values. On clips A and C the server returned an error and the page hung at "Loading… 0%". | Browser check | Null at the source, and NaN to null for every served file (D26) |
| The delegated tracker said a plate "does not move with the lifter" when it had only failed to follow it. | Reading the result next to the video | A specific reason for each way the gate fails |
| Bar drift was overstated by about 30%, always towards "does not meet". The plate is nearer the camera than the feet, so its movement looks bigger. | Advisor review, then confirmed from the clip's own plate and thigh sizes | A correction for each clip, plus an uncertainty term (D25) |
| A clip with no person failed with a generic error, and a clip with the legs cut off was called "not a side view". | Edge-case clips made for testing | Missing points and framing gates (D27) |
| A skill edit that deleted or mistyped a measurement parameter gave "Unexpected server error" instead of naming the field. | Advisor review, then a live re-assess with the parameter deleted | The skill loader checks every parameter, the error model and the view limits (D31) |
| The cost formula priced cache reads at $0.40 per million tokens. Opus 5.5 charges $0.20. | Checked against the Claude API reference and the live pricing page before writing down the measured cost | Fixed. The test now pins the published prices (D32) |
| The AI coach's first live text promised that filming again would let the app find the shoulder, which the plate hides. It also said "your heels stayed down", and gave a correction for a back angle it could not assess. | The wording review above | New coach rules in `skill/SKILL.md`, and the coach now gets each point's status (D32) |
| Coach rule 6, added in D32, told the coach to keep the cause in the draft text. Each check had one draft cause for every reason, so on an angled clip it asked for heels in frame that were observed. | The second review | Drafts for "too close to call", and rule 6 takes the cause from the evidence (D33) |
| The "meets" texts for bar drift and the back angle on the way up, and the built-in summary, said the book's standard was met when the rule is the app's tolerance. | The second review | Reworded (D33) |
| A run-out `ant auth login` sign-in showed "The AI coach failed unexpectedly". | The second review, then the SDK's error classes | Caught and named, with a test (D33) |
| The build note said 6 of 12 checks were too close to call on the common sample; 4 were. The README said the app rejects coach text that changes a verdict; no such check exists. | The second review | Corrected (D33) |
| The general "cannot assess" drafts each named one cause. On clip C, the rear view, "What to do next" said the plate usually hides the shoulder. | Advisor review (23:00), then the rules rerun offline on clip C | The general drafts name no cause, and the explanation gives it (D34) |
| The D33 doc fixes missed one line in this file ("three smaller points") and gave a time with no source in the log (19:55). | Advisor review (23:00) | Corrected (D34) |
| The hip-drive check asked "Did the hips drive straight up...?" and its "meets" draft said "Keep driving your hips straight up". It measures only the back angle turning more horizontal, so the page and the coach credited a hip path nobody measured. | The second live run's wording review, then a copy of the tracking with the hip pushed forward | Questions and drafts reworded; coach rules 3 and 7 (D35) |
| Depth had no "too close to call" draft, so a too-close depth finding got filming advice and "so there is no doubt". The test for too-close drafts covered only the bar. | The second live run's wording review | A depth draft, and one test over every check with a threshold (D35) |
| Rule 3's example and the drive check's pass draft (D35) said the back angle "became more horizontal by less than the app's tolerance", though noise alone gives that reading a small positive value. The depth drafts attached pages to "clearly below" and "hip crease", and cited p.22 for "knees out", which p.22 does not say. | Run 3's wording review, and a search of the chapter | Drafts and rules reworded (D36) |
| EVIDENCE.md gave rep 2's bar drift as 0.25 where the page prints 0.24. | Run 3's wording review, then every documented value compared with the page | Corrected (D36) |
| After run 3, the status message said none of run 2's mistakes came back, including the hip credit. One skeptic of three upheld "Keep driving ... hips straight up" as a softer form. | Advisor review | Corrected in EVIDENCE.md and in the final message (D36) |

## What to understand before the demo

- **How a verdict is made.** The value ± its uncertainty is compared with the rule. "Too close to call" means the range crosses the threshold (D10).
- **How to trace a number.** Follow the steps under "Investigate a result" in [README.md](README.md): the finding, then its uncertainty terms and input points, then the frame in the video and in `track.json`.
- **How to change a rule.** Edit `skill/criteria.yaml` and re-assess. The README has a worked example.
- **What the app refuses to judge, and why.** Wrong camera angle, untrackable reps, no bar track, and criteria with no measurable standard.
- **The known weak spots.** They are listed under Limitations in [BUILD_NOTE.md](BUILD_NOTE.md).
