# Squat check

**Live demo:** https://web-production-2b6d15b5.up.railway.app

The demo runs on Railway with the AI coach off, so every card shows the skill's own text and nothing is billed per video. It handles one video at a time, so a second upload waits. The sample video took about 28 s there, against 10 s on an Apple M4. Results are lost when the server restarts. Anyone with the link can upload. To change a rule, or to turn the coach on, run the app locally as described below.

Squat check is a local web app that checks a side-view video of barbell back squats against the squat chapter of *Starting Strength* supplied with the assignment. It marks the hips, knees, ankles, back and bar on the video. It finds each rep and its bottom position. Each criterion gets a verdict of meets, does not meet, or cannot assess, together with the measurement, its uncertainty, the page it comes from, and what to do next.

The rules live in [`skill/`](skill/), apart from the code. You can edit them and re-assess a video without processing it again.

Other documents:

- [BUILD_NOTE.md](BUILD_NOTE.md): architecture, models, time, cost, trade-offs and limitations.
- [EVIDENCE.md](EVIDENCE.md): results on the common sample and three harder clips.
- [AI_USAGE.md](AI_USAGE.md): what was delegated to AI, what was checked, and the mistakes caught.
- [decisions.md](decisions.md): every design decision, with the options rejected and why.

## Requirements

- Python 3.12. Tested on macOS on an Apple M4.
- `ffmpeg` and `ffprobe` on the `PATH`.
- `yt-dlp`, only to download the sample clips.
- Optional: Anthropic credentials for the AI coach.

## Set up

1. Create a virtual environment and install the pinned packages:

   ```bash
   uv venv --python 3.12 .venv
   ```

   ```bash
   uv pip install --python .venv/bin/python -r requirements.txt
   ```

   Without uv, run `python3.12 -m venv .venv` and then `.venv/bin/pip install -r requirements.txt`.

2. Download the two MediaPipe pose models (40 MB) into `models/`:

   ```bash
   ./scripts/fetch_models.sh
   ```

3. Optional: download the four clips used in [EVIDENCE.md](EVIDENCE.md) into `samples/`:

   ```bash
   ./scripts/fetch_samples.sh
   ```

4. Optional: turn on the AI coach. Sign in with the Anthropic CLI, or set an API key:

   ```bash
   ant auth login   # or set ANTHROPIC_API_KEY
   ```

   To use a key, copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` in it. A variable set in the shell takes priority over `.env`. A key, from either place, is used instead of an `ant` sign-in.

## Run

```bash
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and drop a video on the page.

## Hosting

The [`Dockerfile`](Dockerfile) builds the demo above. It installs ffmpeg and the libraries OpenCV and MediaPipe need, downloads the pose models, and runs the tests during the build. The demo leaves out `ANTHROPIC_API_KEY` on purpose: with a key, anyone with the link could run up the key owner's bill, and the app has no accounts or limits. Results on Linux can differ slightly from macOS. On clip A, the demo finds 5 possible reps where a Mac finds 7, and marks all of them untrackable either way.

## Environment variables

| Name | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | No | Turns on the AI coach. The app reads it from the shell or from `.env`. Not needed after `ant auth login`. |
| `SQUAT_DATA_DIR` | No | Folder for uploads and results. The default is `data/`. The tests set it to a temporary folder. |

## The AI coach, and what happens without it

The verdicts never come from the AI coach. Code computes them from the measurements and the rules in the skill ([decisions.md](decisions.md), D3). The AI coach (Claude Opus 5.5) rewrites the summary, the explanations and the feedback in plain words. The coach returns only text, so it cannot change a verdict. The app rejects any text that cites a number or page that is not in that finding's inputs, or that answers a finding the app did not make. It does not check what the words mean, so a sentence built from correct numbers can still mislead ([decisions.md](decisions.md), D32).

Without credentials, or when the AI coach fails, the page shows the skill's own text and labels it "Built-in text from the skill file". The verdicts and measurements are the same either way.

## Change a rule

1. Edit [`skill/criteria.yaml`](skill/criteria.yaml). Each criterion lists its source pages and key phrases, whether a side view can assess it, how it is measured, its rule, and its feedback text for each verdict. A feedback text can also be keyed by a reason, such as `too_close_to_call`, and is then used in place of the verdict's. A rule's `basis` says whether its value comes from the document or is the app's own tolerance.
2. On a result page, select **Re-assess with the current skill**. The app reuses the cached tracking, so the video is not processed again. The page shows the skill version and hash that it used.

For example, on the common sample, change the `rule.value` of `bar_over_midfoot` from `0.15` to `0.25`. Both reps change from "does not meet" to "cannot assess: too close to call". At `0.30`, rep 1 meets and rep 2 stays too close to call.

If the edited file is not valid, re-assess shows the problem and keeps the previous result.

To check that each key phrase appears on its cited page, pass the path of the assignment PDF:

```bash
.venv/bin/python scripts/verify_skill_citations.py path/to/AI_Engineer_Hiring_Assignment.pdf
```

## Investigate a result

Each upload is a folder in `data/jobs/<id>/`. The page URL ends in `#job=<id>`.

1. In `result.json`, find the finding by `rep` and `criterion_id`.
2. Read its `measurement`: the value, the uncertainty `u`, each uncertainty term in `components`, and whether each body point used was observed or estimated in `inputs`.
3. Open the page at that finding and select its timestamp button. The annotated video jumps to the frame that was measured.
4. For raw positions, read that frame in `track.json`. It holds both pose models' points, each point's status, and the bar's centre, radius and confidence.
5. To test how sensitive a verdict is, edit the rule or an assumption in `skill/criteria.yaml` and re-assess.

## Test

```bash
.venv/bin/python -m pytest -q tests
```

The tests never call the Anthropic API. They replace the client with a fake.

## Mocks and manual steps

- Nothing in the analysis is mocked. Every result comes from the uploaded video.
- Manual steps: download the models once, and optionally sign in or set a key for the AI coach.
- The AI coach was run against the live API on four uploads and one re-assess, all on the common sample. Runs 1 to 3 were reviewed card by card ([EVIDENCE.md](EVIDENCE.md)). Run 4 was recorded for its cost and verdicts only (D39). Tests use a fake client and never call the API.

## Files

| Path | Contents |
|---|---|
| `app/main.py` | HTTP API and the page |
| `app/pipeline.py` | Job stages: check the video, track, draw, assess, explain |
| `app/video.py` | ffmpeg helpers |
| `app/vision.py` | Pose from two MediaPipe models, plate tracking, observed or estimated status for each point |
| `app/analysis.py` | Camera-angle check, rep finding, measurements and their uncertainty |
| `app/rules.py` | Loads the skill, applies its rules, writes the built-in text |
| `app/agent.py` | The AI coach call and its checks |
| `app/render.py` | The annotated video |
| `app/static/` | The page |
| `skill/` | The rules (`criteria.yaml`) and the AI coach's instructions (`SKILL.md`) |
| `scripts/` | Model and sample downloads, the citation check, the evidence images |
| `tests/` | Tests |
