# Build note

Squat check takes a side-view squat video, tracks the body and the bar, and checks each rep against rules taken from the reference chapter. Code computes every verdict. An optional AI coach only rewrites the words. Decision numbers (D1 to D40) refer to [decisions.md](decisions.md).

## Architecture

```text
Page (app/static)  ── upload with progress ──►  FastAPI (app/main.py)
      ▲                                              │ one worker thread
      │ polls /api/jobs/<id>                         ▼
      │                                  pipeline (app/pipeline.py)
      │                                  1. check   ffmpeg: limits, 30 fps cap, 1280 px cap, H.264
      │                                  2. track   MediaPipe heavy + full, plate tracker  ──► track.json
      │                                  3. draw    annotated.mp4 (tracking only, no verdicts)
      │                                  4. assess  analysis.py measures, rules.py decides  ◄── skill/criteria.yaml
      │                                  5. explain agent.py: Claude rewrites the words     ◄── skill/SKILL.md
      └──────────────────────────────────  result.json
```

- **Data.** Each job is a folder, `data/jobs/<id>/`, with `job.json` (status), the upload, `norm.mp4`, `track.json`, `annotated.mp4` and `result.json`.
- **track.json** holds, for every frame, both pose models' points with a status for each point (observed, estimated or missing), the bar's centre, radius and confidence, and the body scale (thigh, foot and torso lengths in pixels).
- **result.json** holds the reps, one finding per rep and criterion, the summary, tracking notes, and the skill version and hash.
- **Re-assess** runs steps 4 and 5 again from `track.json`, with the skill as it is on disk. A skill change therefore never re-runs tracking (D23).
- **Verdict rule.** Each measurement is a value *v* with an uncertainty *u*. The verdict is "meets" when all of [v−u, v+u] passes the rule. It is "does not meet" when all of it fails. Otherwise it is "cannot assess: too close to call" (D10). *u* combines each source of doubt as a root sum of squares: landmark noise, the two pose models' disagreement, camera tilt, camera angle, the kneecap estimate, bar tracking, and the plate's distance from the camera.

## Models and tools

| Part | Choice | Why |
|---|---|---|
| Body points | MediaPipe Pose Landmarker, heavy model, with the full model as a second opinion (D4, D7, D18) | Heel and toe points give mid-foot. The two models' disagreement shows where a point is unreliable. |
| Bar | Centre of the near plate: found with a circle search, followed with masked template matching, kept centred by a rim-support snap (D8, D24) | From the side, the plate is the only part of the bar that stays visible. |
| Verdicts | Code, from rules in `skill/criteria.yaml` (D3, D10) | Repeatable, and each verdict traces to one rule and one number. |
| Words | Claude Opus 5.5 (`claude-opus-5-5`), effort medium, structured JSON output, streamed, with the skill cached as the system prompt (D15) | Plain-language feedback, checked before use. |
| Video | ffmpeg | Normalises uploads and writes H.264 that every browser can seek. |
| Server and page | FastAPI, uvicorn, and plain HTML, CSS and JavaScript (D1) | One process, one command, no build step. |

## Time

The time box was 4 to 6 hours. Measured from the session clock (see the time log in [decisions.md](decisions.md)), the build took **about 2 h 40 min**: from about 18:45 to 21:25 IST. After you signed in, the live AI coach run, two reviews and the fixes took about 1 h 16 min more, from 21:45 to 23:01. The next morning, a second live run, its review and the fixes took about 53 min, from 08:37 to 09:30. A third live run, to test those fixes, and its review took about 50 min, from 09:34 to 10:24. After that came a fresh-clone check and the public repository (7 min), hosting on Railway (19 min), a fourth live run (23 min), and a fix pass after a Codex review of the repository (about 10 min, D40). In all, the logged work is **about 6 h 40 min**, over the 4 to 6 hour box. Everything after the first 2 h 40 min was review, live runs, hosting and fixes. Between 19:58 and 20:33, two background agents worked alongside the main session (see [AI_USAGE.md](AI_USAGE.md)), so the agent time is longer than the clock time.

## Cost

**Build.** The build ran in a Claude Code session on a flat-rate plan, so there was no metered charge. The API-equivalent cost could not be measured from inside the session. A guess is $20 to $60, most of it cached context that is read again at each step.

**Per video, compute.** Locally, everything runs on your own CPU, so there is no cloud cost. The hosted demo bills Railway usage for an always-on server, which was not measured. On it, the common sample took about 28 s and clip A about 120 s from upload to result. Measured on an Apple M4, from the end of the upload to the finished result:

| Clip | Length | Frames | Total | Tracking alone |
|---|---|---|---|---|
| Common sample | 7.9 s | 236 | 8 s | 6.8 s |
| A | 45.0 s | 1166 | 35 s | 30.7 s |
| B | 11.8 s | 352 | 10 s | 8.4 s |
| C | 23.4 s | 586 | 17 s | 14.2 s |

**Per video, AI coach (measured four times).** The common sample was run through the coach four times against the live API. Run 1 was after the build, with an `ant auth login` sign-in (job `747f01883f91`, commit 2db05b4). Run 2 was after the coach's rules were fixed, with the API key from the shell profile (job `3e676477b28d`, commit 91b2c3a). Run 3 tested the next round of fixes, with the same key (job `0d5d8823e2ca`, commit cce3a62). All three bill the same organization.

| Part of the call | Price per million | Run 1 tokens | Run 1 cost | Run 2 tokens | Run 2 cost | Run 3 tokens | Run 3 cost |
|---|---|---|---|---|---|---|---|
| Input: the evidence and the request | $4.00 | 6,532 | $0.0261 | 6,984 | $0.0279 | 7,092 | $0.0284 |
| Cache write: the skill, sent as the system prompt | $5.00 | 7,071 | $0.0354 | 7,786 | $0.0389 | 8,251 | $0.0413 |
| Output, including the model's thinking | $20.00 | 3,566 | $0.0713 | 3,981 | $0.0796 | 5,017 | $0.1003 |
| **Total** | | | **$0.1328** | | **$0.1465** | | **$0.1700** |

Parts are rounded to $0.0001, so run 2's parts add to $0.1464. Run 2 cost 10% more than run 1. Its evidence grew (each point's status and the bar's direction, D32), the skill grew by 715 tokens (new coach rules and drafts, D32 to D34), and the coach wrote 415 more output tokens. The estimate made before run 2 was about $0.14 (D34).

Run 3 cost 16% more than run 2, above the estimate of about $0.15 made before it. The skill grew by 465 tokens (D35's rules and drafts) and the output by 1,036 tokens. The visible text grew by only 151 characters (2%), so most of the rise was probably the model's thinking (inferred: the app keeps only the text).

Run 4 was the first live run of the D36 skill (job `6d5eeda445b5`, skill `57a45be944a7`, commit 330db45): **$0.1855** for the upload, with 7,124 input tokens and 8,381 written to the cache. It kept the same verdicts and no coach text was rejected. A Re-assess five minutes later, with the skill unchanged, read the skill from the cache and cost **$0.1643**, most of it the 6,708 output tokens. So budget about $0.19 per upload of the common sample with the current skill (D39).

The coach step took 32.1 s, 32.6 s and 40.0 s in runs 1 to 3 (47 s and 52 s in run 4 and its re-assess), so the video took 40 to 47 s from upload to result instead of 8 s. Each call records its tokens and cost in `result.json` (`agent.usage` and `agent.cost_usd`).

- **Re-assess within five minutes, with the skill unchanged (estimate).** The skill is then read from the cache at $0.20 per million tokens, which saves about $0.03. A re-assess after a rule edit pays the cache write again, because the cached text changed.
- **Longer clips (estimate).** Input grows with the evidence and output with the number of findings. Scaled from run 1, clip A would cost about $0.37: its evidence is 3.2 times larger and it has 42 findings, not 12.
- **The estimate made before run 1 was close.** It was $0.10 to $0.20. The skill turned out to be 7,071 tokens, not the 5,500 guessed from its length.

## Trade-offs

- **Verdicts in code, words from the model.** Each verdict traces to one rule and one number, and an LLM cannot invent a threshold. The cost is that the feedback reads less personal when the AI coach is off (D3).
- **Three verdicts from an uncertainty interval.** The app says "too close to call" more often than a single-threshold app would: 4 of 12 checks on the common sample, and 2 more have no number in the book. The page names the biggest source of doubt for each one (D10).
- **Two pose models.** The pose step takes about 60% longer (5.2 s against 3.2 s on the common sample), in exchange for a direct measure of where the points are unreliable (D7, D18).
- **Bar drift from the bar's own start, not from mid-foot.** This cancels the constant offset that an angled camera adds. It cannot tell whether the lifter started over mid-foot, and the skill states that assumption (D12).
- **App tolerances where the document gives no number.** Bar drift and heel rise use 0.15 foot lengths, about 4 cm. The page and the skill label both as the app's own tolerance, not the document's.
- **No automatic camera-roll correction.** A fixed 1° tilt term is added to every measurement instead, because the correction worked on some backgrounds and failed on others (D17).
- **Single process.** One job runs at a time and results are files on disk. There are no accounts, queue or database. That is why the hosted demo runs with the AI coach off.

## Limitations

- **Side view only.** At 20° to 45° from side-on, the app widens the uncertainty. Beyond 45° it assesses nothing.
- **Depth is often too close to call.** The model gives the knee's joint centre, not the top of the kneecap, so the app places the kneecap 10% ± 5% of thigh length above it. On the common sample's bottoms, the two pose models disagree by about 12° about the hip, so depth is "too close to call" on both reps (D11, D18).
- **The back angle at the bottom is often too close to call.** It needs the shoulder, which the plate usually hides.
- **The bar needs a visible round plate.** With no plate in view, the bar checks say "cannot assess". Plate magnification assumes a standard 450 mm plate and a thigh of 400 to 460 mm (D25). A twist of the bar about the vertical axis moves the near plate by about 3 cm per 2.5° and looks like drift.
- **Thin margin against a false bar.** Anything on the torso moves with the hip, so it passes the hip-correlation check. Only the rim-support threshold of 0.91 separates real plates (0.917 or more) from the lifter's back (0.875 or less), and that margin was measured on four clips (D19, D24).
- **Rep counts on poor footage.** On clip A, a 5-rep set where the hip disappears behind the rack, the app reports 7 possible reps. All 7 are marked untrackable and get no verdicts, but the count is wrong (D21).
- **Verdicts near a threshold can change with the encode.** A higher-bitrate copy of clip B moved rep 2's depth from "does not meet" to "too close to call" (D28).
- **On angled views, the bar's offset from mid-foot is unreliable.** On clip B it reads as behind mid-foot while the drift reads as forward. The offset is kept in `result.json` as an estimate only. The page does not show it, and no verdict uses it.
- **Small heel rises cannot be ruled out.** The measurement resolves about ±0.1 foot lengths, so rises under 0.15 foot lengths pass (D22).
- **Knee position is measured but not judged.** The document gives no limit for it.
- **The AI coach has run live on four uploads and one re-assess, all on the common sample.** Runs 1 to 3 are reviewed in [EVIDENCE.md](EVIDENCE.md), and each review's faults were fixed at the source (D32 to D36). Run 3's review found only small wording points. Run 4 used the D36 fixes and gave the same verdicts, but its text was not reviewed card by card (D39). The cost on longer clips is scaled from run 1, not measured.
- **The evidence check catches invented numbers and pages, and two phrasings the reviews flagged ("only says" and "as you did").** It does not check meaning otherwise: a wrong claim built from correct numbers passes it. That is why the live text was also reviewed.
- **One lifter.** The pose model tracks one person. A second person in the frame can take the track.
