"""One analysis job: upload -> normalised video -> track (cached) -> annotated video -> findings -> words.

Job files live in data/jobs/<id>/: job.json (status), input.*, norm.mp4, track.json, annotated.mp4,
result.json. Re-assess starts from track.json, so a skill edit never re-runs the video.
"""
import json
import logging
import math
import os
import time
import traceback
import uuid
from pathlib import Path

from app import agent, render, rules, video, vision

DATA = Path(os.environ.get("SQUAT_DATA_DIR", Path(__file__).resolve().parent.parent / "data")) / "jobs"
log = logging.getLogger(__name__)
MIN_PERSON_FRAC = 0.5   # share of frames with a pose; below it there is too little to analyse (A: 0.90, rear-view C: 0.81)
STAGES = {"queued": "Waiting to start", "normalising": "Checking the video", "tracking": "Finding body points and the bar",
          "rendering": "Drawing the annotated video", "assessing": "Checking each rep against the standard",
          "explaining": "Writing your feedback", "done": "Done", "failed": "Failed"}


def _json_safe(obj):
    """NaN and infinity become null ("not computed"), so every served file is valid JSON."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def _write_json(path, data, allow_nan=False):
    """Atomic write. Only track.json (internal arrays) keeps NaN."""
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")   # unique, so two writers never share one
    tmp.write_text(json.dumps(data if allow_nan else _json_safe(data), allow_nan=allow_nan))
    tmp.replace(path)


def job_dir(job_id):
    if not job_id.isalnum():
        raise FileNotFoundError(job_id)
    d = DATA / job_id
    if not (d / "job.json").exists():
        raise FileNotFoundError(job_id)
    return d


def read_job(d):
    return json.loads((d / "job.json").read_text())


def update(d, **kw):
    job = read_job(d) if (d / "job.json").exists() else {}
    job.update(kw)
    if "stage" in kw:
        job["stage_label"] = STAGES[kw["stage"]]
    _write_json(d / "job.json", job)
    return job


def create(filename):
    job_id = uuid.uuid4().hex[:12]
    d = DATA / job_id
    d.mkdir(parents=True)
    update(d, id=job_id, filename=filename, status="queued", stage="queued", progress=0.0, error=None,
           created=time.time(), timings={})
    return job_id, d


def assess(d, skill=None, on_explain=None):
    """Findings from the cached track and the current skill, then the agent's words. Writes result.json."""
    skill = skill or rules.load_skill()
    track = json.loads((d / "track.json").read_text())
    t0 = time.time()
    result = rules.assess(track, skill)
    summary = rules.fallback_summary(result, skill)
    t1 = time.time()
    if on_explain:
        on_explain()
    agent_summary, texts, report = None, {}, {"used": False, "error": None, "rejected": []}
    if result["findings"]:
        try:
            agent_summary, texts, report = agent.explain(result, skill)
        except Exception:   # the wording layer is optional: its failure must not lose the analysis
            log.exception("agent.explain failed")
            report["error"] = "The AI coach failed unexpectedly, so the skill's own text is shown."
    for f in result["findings"]:
        t = texts.get((f["rep"], f["criterion_id"]))
        if t:
            f.update(explanation=t["explanation"], feedback=t["feedback"], text_source="agent")
    result.update(
        summary=agent_summary or summary,
        agent=report,
        skill={"version": skill.get("version"), "hash": skill["_hash"], "document": skill["document"]},
        not_assessable=skill["not_assessable_from_side"],
        tracking={"side": track["side"], "facing": track["facing"], "checks": track["checks"],
                  "bar": {k: v for k, v in track["bar_info"].items() if k != "init"},
                  "bar_observed_frac": sum(s != "m" for s in track["bar_status"]) / max(1, track["n"])},
        video={"fps": track["fps"], "width": track["width"], "height": track["height"], "frames": track["n"],
               "duration_s": round(track["n"] / track["fps"], 2)},
        timings={"assess_s": round(t1 - t0, 2), "explain_s": round(time.time() - t1, 2)},
        assessed_at=time.time(),
    )
    _write_json(d / "result.json", result)
    return result


def run(d):
    """The whole job. Any failure lands in job.json with a message the user can act on."""
    timings = {}
    try:
        src = next(d.glob("input.*"))
        t = time.time()
        update(d, status="running", stage="normalising", progress=0.02)
        info = video.normalise(src, d / "norm.mp4")
        timings["normalise_s"] = round(time.time() - t, 1)

        t = time.time()
        update(d, stage="tracking", progress=0.05, video=info)
        raw = vision.read_and_pose(d / "norm.mp4", progress=lambda f: update(d, progress=round(0.05 + 0.75 * f, 3)))
        track = vision.build_track(raw)
        del raw
        seen = track["checks"]["pose_detected_frac"]
        if seen < MIN_PERSON_FRAC:
            raise video.VideoError(f"We could only find a person in {seen:.0%} of this video. "
                                   "Film your whole body from the side, from the first rep to the last.")
        if not math.isfinite(track["scale"]["thigh_px"]):
            raise video.VideoError("Your hip and knee were never in the frame together, so nothing could be measured. "
                                   "Film your whole body from the side.")
        _write_json(d / "track.json", track, allow_nan=True)
        timings["track_s"] = round(time.time() - t, 1)

        t = time.time()
        update(d, stage="rendering", progress=0.8)
        render.render(d / "norm.mp4", track, d / "annotated.mp4", progress=lambda f: update(d, progress=round(0.8 + 0.1 * f, 3)))
        timings["render_s"] = round(time.time() - t, 1)

        t = time.time()
        update(d, stage="assessing", progress=0.9)
        assess(d, on_explain=lambda: update(d, stage="explaining", progress=0.93))
        timings["assess_and_explain_s"] = round(time.time() - t, 1)
        update(d, status="done", stage="done", progress=1.0, timings=timings)
    except video.VideoError as e:
        update(d, status="failed", stage="failed", error=str(e), timings=timings)
    except rules.SkillError as e:
        update(d, status="failed", stage="failed", error=f"The skill files could not be used: {e}", timings=timings)
    except Exception:
        (d / "error.txt").write_text(traceback.format_exc())
        update(d, status="failed", stage="failed", timings=timings,
               error="Something went wrong while analysing this video. The details are saved in the job's error.txt.")


def mark_interrupted():
    """Jobs left running by a previous server process will never finish."""
    for f in DATA.glob("*/job.json"):
        job = json.loads(f.read_text())
        if job.get("status") in ("queued", "running"):
            update(f.parent, status="failed", stage="failed", error="The server restarted before this video finished. Please upload it again.")
