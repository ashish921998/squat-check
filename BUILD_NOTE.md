# Build note

Squat check takes a side-view squat video, tracks the body and the bar, and checks each rep against rules taken from the reference chapter. Code computes every verdict. An optional AI coach only rewrites the words. Decision numbers (D1 to D31) refer to [decisions.md](decisions.md).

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

The time box was 4 to 6 hours. Measured from the session clock (see the time log in [decisions.md](decisions.md)), the build took **about 2 h 40 min**: from about 18:45 to 21:25 IST. Between 19:45 and 20:33, two background agents worked alongside the main session (see [AI_USAGE.md](AI_USAGE.md)), so the agent time is longer than the clock time.

## Cost

**Build.** The build ran in a Claude Code session on a flat-rate plan, so there was no metered charge. The API-equivalent cost could not be measured from inside the session. A guess is $20 to $60, most of it cached context that is read again at each step.

**Per video, compute.** Everything runs on the local CPU, so there is no cloud cost. Measured on an Apple M4, from the end of the upload to the finished result:

| Clip | Length | Frames | Total | Tracking alone |
|---|---|---|---|---|
| Common sample | 7.9 s | 236 | 8 s | 6.8 s |
| A | 45.0 s | 1166 | 35 s | 30.7 s |
| B | 11.8 s | 352 | 10 s | 8.4 s |
| C | 23.4 s | 586 | 17 s | 14.2 s |

**Per video, AI coach (estimate).** No credentials were set during the build, so no live call was made. The request sizes were measured by building each request without sending it:

- The system prompt (the skill) is 19,153 characters, about 5,500 tokens.
- The evidence for the common sample is 14,827 characters, about 4,500 tokens. For clip A, with 42 findings, it is 46,871 characters, about 14,000 tokens.
- Output is capped at 16,000 tokens. The guess is 3,000 to 7,000 tokens, including thinking.

At Opus 5.5 prices per million tokens ($4 input, $5 cache write, $0.40 cache read, $20 output), that is about $0.10 to $0.20 for the common sample and $0.20 to $0.30 for a 7-rep clip such as A. A re-assess within five minutes reads the skill from the cache. Each live call records its token use and cost in `result.json` (`agent.usage` and `agent.cost_usd`).

## Trade-offs

- **Verdicts in code, words from the model.** Each verdict traces to one rule and one number, and an LLM cannot invent a threshold. The cost is that the feedback reads less personal when the AI coach is off (D3).
- **Three verdicts from an uncertainty interval.** The app says "too close to call" more often than a single-threshold app would: 6 of 12 checks on the common sample. The page names the biggest source of doubt for each one (D10).
- **Two pose models.** The pose step takes about 60% longer (5.2 s against 3.2 s on the common sample), in exchange for a direct measure of where the points are unreliable (D7, D18).
- **Bar drift from the bar's own start, not from mid-foot.** This cancels the constant offset that an angled camera adds. It cannot tell whether the lifter started over mid-foot, and the skill states that assumption (D12).
- **App tolerances where the document gives no number.** Bar drift and heel rise use 0.15 foot lengths, about 4 cm. The page and the skill label both as the app's own tolerance, not the document's.
- **No automatic camera-roll correction.** A fixed 1° tilt term is added to every measurement instead, because the correction worked on some backgrounds and failed on others (D17).
- **Local, single process.** One job runs at a time and results are files on disk. There are no accounts, queue or database.

## Limitations

- **Side view only.** At 20° to 45° from side-on, the app widens the uncertainty. Beyond 45° it assesses nothing.
- **Depth is often too close to call.** The model gives the knee's joint centre, not the top of the kneecap, so the app places the kneecap 10% ± 5% of thigh length above it. On the common sample's bottoms, the two pose models disagree by about 12° about the hip, so depth is "too close to call" on both reps (D11, D18).
- **The back angle at the bottom is often too close to call.** It needs the shoulder, which the plate usually hides.
- **The bar needs a visible round plate.** With no plate in view, the bar checks say "cannot assess". Plate magnification assumes a standard 450 mm plate and a thigh of 400 to 460 mm (D25). A twist of the bar about the vertical axis moves the near plate by about 3 cm per 2.5° and looks like drift.
- **Thin margin against a false bar.** Anything on the torso moves with the hip, so it passes the hip-correlation check. Only the rim-support threshold of 0.91 separates real plates (0.917 or more) from the lifter's back (0.875 or less), and that margin was measured on four clips (D19, D24).
- **Rep counts on poor footage.** On clip A, a 5-rep set where the hip disappears behind the rack, the app reports 7 possible reps. All 7 are marked untrackable and get no verdicts, but the count is wrong (D21).
- **Verdicts near a threshold can change with the encode.** A higher-bitrate copy of clip B moved rep 2's depth from "does not meet" to "too close to call" (D28).
- **On angled views, the bar's offset from mid-foot is unreliable.** On clip B it reads as behind mid-foot while the drift reads as forward. The page labels the offset as an estimate, and no verdict uses it.
- **Small heel rises cannot be ruled out.** The measurement resolves about ±0.1 foot lengths, so rises under 0.15 foot lengths pass (D22).
- **Knee position is measured but not judged.** The document gives no limit for it.
- **The AI coach has not run against the live API.** Tests cover it with a fake client. Its cost above is an estimate.
- **One lifter.** The pose model tracks one person. A second person in the frame can take the track.
