"""The skill as the app applies it: load skill/, turn each measurement into a verdict.

Verdict rule (app rule, stated in skill/criteria.yaml): a measurement is a value v with an
uncertainty u. "meets" / "does_not_meet" only when the whole range v-u..v+u is on one side of
the rule; otherwise, or when an input is missing, "cannot_assess" with a reason.
"""
import hashlib
from pathlib import Path

import yaml

from app import analysis

SKILL_DIR = Path(__file__).resolve().parent.parent / "skill"
RULE_TYPES = {"at_least", "at_most", "between", "none"}
ERROR_MODEL_KEYS = ("observed_point", "estimated_point", "bar_centre", "camera_roll_deg")   # read by app/analysis.py
VIEW_KEYS = ("hip_width_to_thigh", "warn_above_deg", "reject_above_deg")

# why a finding could not be assessed, grouped the way the UI explains it
REASON_GROUP = {
    "wrong_view": "view",
    "missing_input": "tracking", "untrackable_rep": "tracking", "bar_not_tracked": "tracking", "bar_not_visible": "tracking", "rep_incomplete": "tracking",
    "no_standard": "document",
    "too_close_to_call": "too_close",
}
UNCERTAINTY_LABEL = {
    "landmarks": "how precisely the body points are located",
    "pose_models": "our two pose models disagree here",
    "camera_tilt": "the phone may not be perfectly level",
    "kneecap_estimate": "the top of the kneecap is estimated from the knee joint",
    "camera_angle": "the camera is not exactly side-on",
    "bar_tracking": "how precisely the bar is located",
    "plate_nearer": "how much nearer the camera the plate is than your feet",
}
UNIT = {"deg": "°", "foot": " foot lengths"}


class SkillError(Exception):
    """The skill files are missing or malformed."""


def load_skill(skill_dir=SKILL_DIR):
    skill_dir = Path(skill_dir)
    try:
        text = (skill_dir / "criteria.yaml").read_text()
        instructions = (skill_dir / "SKILL.md").read_text()
        skill = yaml.safe_load(text)
    except (OSError, yaml.YAMLError) as e:
        raise SkillError(f"Could not read the skill: {e}") from e
    _validate(skill)
    skill["_text"] = text
    skill["_instructions"] = instructions
    skill["_hash"] = hashlib.sha256((text + instructions).encode()).hexdigest()[:12]
    return skill


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validate(skill):
    try:
        for key in ("error_model", "video_requirements", "criteria", "not_assessable_from_side"):
            assert key in skill, f"missing top-level key '{key}'"
        for c in skill["criteria"]:
            cid = c.get("id", "?")
            for key in ("id", "title", "question", "standard", "source", "side_view", "measure", "rule", "feedback"):
                assert key in c, f"criterion '{cid}' has no '{key}'"
            assert c["source"] and all("page" in s and "key_phrase" in s for s in c["source"]), f"criterion '{cid}' needs sources with page and key_phrase"
            assert c["measure"]["metric"] in analysis.METRICS, f"criterion '{cid}': unknown metric '{c['measure']['metric']}'"
            assert c["measure"].get("unit") in UNIT, f"criterion '{cid}': measure.unit must be one of {sorted(UNIT)}"
            assert isinstance(c["side_view"].get("assessable"), bool), f"criterion '{cid}': side_view.assessable must be true or false"
            r = c["rule"]
            assert r.get("type") in RULE_TYPES, f"criterion '{cid}': rule type must be one of {sorted(RULE_TYPES)}"
            if r["type"] == "between":
                assert isinstance(r.get("value"), list) and len(r["value"]) == 2 and r["value"][0] < r["value"][1], f"criterion '{cid}': 'between' needs [low, high]"
            elif r["type"] != "none":
                assert isinstance(r.get("value"), (int, float)), f"criterion '{cid}': rule value must be a number"
            assert r.get("basis") in ("document", "app_tolerance", "none"), f"criterion '{cid}': rule basis must be document, app_tolerance or none"
            unknown = sorted(set(c["feedback"]) - {"meets", "does_not_meet", "cannot_assess", *REASON_GROUP})
            assert not unknown, f"criterion '{cid}': feedback.{unknown[0]} is not a verdict or a reason the app gives"
            params = c["measure"].get("params") or {}
            for name, low in analysis.METRIC_PARAMS.get(c["measure"]["metric"], {}).items():
                assert _number(params.get(name)) and params[name] >= low, f"criterion '{cid}': measure.params.{name} must be a number of at least {low}"
        for name in ERROR_MODEL_KEYS:
            assert name in skill["error_model"], f"error_model.{name} is missing"
        for name in VIEW_KEYS:
            assert name in skill["video_requirements"]["view"], f"video_requirements.view.{name} is missing"
        for name, v in skill["error_model"].items():
            assert _number(v) and v >= 0, f"error_model.{name} must be a number of at least 0"
        for name, v in skill["video_requirements"]["view"].items():
            assert _number(v) and v > 0, f"video_requirements.view.{name} must be a number above 0"
    except (AssertionError, AttributeError, KeyError, TypeError) as e:
        raise SkillError(f"skill/criteria.yaml is invalid: {e}") from e


def decide(m, rule):
    """(verdict, reason_code) for one measurement under one rule."""
    if m.get("value") is None:
        return "cannot_assess", m["reason"]
    if rule["type"] == "none":
        return "cannot_assess", "no_standard"
    lo, hi = m["value"] - m["u"], m["value"] + m["u"]
    if rule["type"] == "at_least":
        meets, fails = lo >= rule["value"], hi < rule["value"]
    elif rule["type"] == "at_most":
        meets, fails = hi <= rule["value"], lo > rule["value"]
    else:
        a, b = rule["value"]
        meets, fails = lo >= a and hi <= b, hi < a or lo > b
    if meets:
        return "meets", None
    if fails:
        return "does_not_meet", None
    return "cannot_assess", "too_close_to_call"


def fmt(v, unit, signed=False):
    digits = 1 if unit == "deg" else 2
    return f"{v:+.{digits}f}{UNIT[unit]}" if signed else f"{v:.{digits}f}{UNIT[unit]}"


def rule_text(rule, unit):
    if rule["type"] == "at_least":
        return f"at least {fmt(rule['value'], unit)}"
    if rule["type"] == "at_most":
        return f"at most {fmt(rule['value'], unit)}"
    if rule["type"] == "between":
        return f"between {fmt(rule['value'][0], unit)} and {fmt(rule['value'][1], unit)}"
    return "no measurable limit"


def _explain(c, m, verdict, reason):
    """Plain-language explanation built only from the measurement and the skill (no model involved)."""
    if m.get("value") is None:
        return m["message"]
    unit = c["measure"]["unit"]
    signed = c["rule"]["type"] == "at_least" and c["rule"].get("value") == 0
    what = f"Measured {fmt(m['value'], unit, signed)} ± {fmt(m['u'], unit)}"
    span = f"{fmt(m['value'] - m['u'], unit, signed)} to {fmt(m['value'] + m['u'], unit, signed)}"
    if reason == "no_standard":
        return f"{what}. {c['rule']['note'].strip()}"
    rt = rule_text(c["rule"], unit)
    if verdict == "meets":
        return f"{what}. Allowing for measurement error ({span}), it is {rt}, so it meets the rule."
    if verdict == "does_not_meet":
        return f"{what}. Even allowing for measurement error ({span}), it is not {rt}."
    top = max(m["components"], key=m["components"].get)
    return (f"{what}. The rule needs {rt}, and the likely range ({span}) crosses that line, so we can't call it "
            f"either way. The biggest source of doubt: {UNCERTAINTY_LABEL.get(top, top)}.")


def assess(track, skill):
    """Measurements -> findings for every rep and criterion, with skill-text explanations."""
    m = analysis.measure(track, skill)
    fps = track["fps"]
    findings = []
    for rep in m["reps"]:
        per = m["measurements"][str(rep["index"])]
        for c in skill["criteria"]:
            meas = per[c["id"]]
            verdict, reason = decide(meas, c["rule"])
            frame = meas.get("frame") if meas.get("frame") is not None else rep["bottom"]
            fb = c["feedback"].get(reason) or c["feedback"].get(verdict) or c["feedback"].get("cannot_assess", "")
            findings.append({
                "rep": rep["index"], "criterion_id": c["id"], "title": c["title"], "question": c["question"],
                "verdict": verdict,
                "reason": None if reason is None else {"code": reason, "group": REASON_GROUP[reason]},
                "frame": int(frame), "t": round(frame / fps, 2),
                "measurement": meas, "unit": c["measure"]["unit"], "metric": c["measure"]["metric"],
                "rule": {k: c["rule"].get(k) for k in ("type", "value", "basis", "note")},
                "sources": c["source"],
                "explanation": _explain(c, meas, verdict, reason),
                "feedback": " ".join(fb.split()),
                "text_source": "skill",
            })
    counts = {v: sum(f["verdict"] == v for f in findings) for v in ("meets", "does_not_meet", "cannot_assess")}
    return {"view": m["view"], "reps": m["reps"], "findings": findings, "counts": counts}


def fallback_summary(result, skill):
    """Summary and next steps from the skill text alone, used when the agent is unavailable."""
    reps, counts, view = result["reps"], result["counts"], result["view"]
    if not reps:
        return {"text": "We could not find a full squat rep in this video, so nothing was assessed. "
                        "Check the recording requirements and try again.", "next_steps": [], "text_source": "skill"}
    bad = sum(not r["trackable"] for r in reps)
    if bad == len(reps):
        text = (f"We saw {len(reps)} possible rep{'s' if len(reps) != 1 else ''}, but could not track your hips and knees "
                f"reliably enough to assess any of them.")
        return {"text": text, "text_source": "skill", "next_steps": [
            "Film again from the side with the camera at hip height, and nothing (rack uprights, plates, people) between the camera and your legs.",
            "Keep your whole body and the near weight plate in the frame for the whole set.",
            "Keep the camera still, use good light, and don't cut or edit the clip."]}
    else:
        text = (f"We found {len(reps)} rep{'s' if len(reps) != 1 else ''}"
                + (f" ({bad} could not be tracked reliably)" if bad else "")
                + f". Across all reps, {counts['meets']} checks passed, {counts['does_not_meet']} did not, "
                f"and {counts['cannot_assess']} could not be assessed from this video.")
    if view["class"] == "not_side":
        text += " The video does not look like a side view, so the side-view checks were not taken."
    elif view["class"] == "unknown":
        text += " We could not check the camera angle, so the side-view checks were not taken."
    elif view["class"] == "angled":
        text += f" The camera looks about {view['yaw_deg']:.0f}° away from side-on, so angle readings carry extra doubt."
    steps, seen = [], set()
    for verdict in ("does_not_meet", "cannot_assess"):
        for f in result["findings"]:
            if f["verdict"] == verdict and f["criterion_id"] not in seen and (f["reason"] or {}).get("code") != "no_standard":
                seen.add(f["criterion_id"])
                steps.append(f"{f['title']}: {f['feedback']}")
    return {"text": text, "next_steps": steps[:4], "text_source": "skill"}
