import json
import shutil
from pathlib import Path

import numpy as np
import pytest
import yaml

from app import agent, analysis, rules

FIXTURE = Path(__file__).parent / "fixtures" / "common_track.json"   # tracking cached from the common sample


def finding(result, rep, cid):
    return next(f for f in result["findings"] if f["rep"] == rep and f["criterion_id"] == cid)


# ---------------------------------------------------------------- verdict rule

@pytest.mark.parametrize("rule,value,u,expected", [
    ({"type": "at_least", "value": 0}, 5, 2, ("meets", None)),
    ({"type": "at_least", "value": 0}, -5, 2, ("does_not_meet", None)),
    ({"type": "at_least", "value": 0}, 1, 2, ("cannot_assess", "too_close_to_call")),
    ({"type": "at_most", "value": 10}, 4, 3, ("meets", None)),
    ({"type": "at_most", "value": 10}, 14, 3, ("does_not_meet", None)),
    ({"type": "between", "value": [35, 55]}, 45, 5, ("meets", None)),
    ({"type": "between", "value": [35, 55]}, 70, 5, ("does_not_meet", None)),
    ({"type": "between", "value": [35, 55]}, 53, 5, ("cannot_assess", "too_close_to_call")),
    ({"type": "none"}, 0.2, 0.05, ("cannot_assess", "no_standard")),
])
def test_verdict_needs_the_whole_uncertainty_range_on_one_side(rule, value, u, expected):
    assert rules.decide({"value": value, "u": u}, rule) == expected


def test_missing_measurement_keeps_its_reason():
    assert rules.decide({"value": None, "reason": "bar_not_tracked"}, {"type": "at_most", "value": 1}) == ("cannot_assess", "bar_not_tracked")


# ---------------------------------------------------------------- the skill drives the verdicts

def edited_skill(tmp_path, edit):
    src = rules.SKILL_DIR
    shutil.copy(src / "SKILL.md", tmp_path / "SKILL.md")
    data = yaml.safe_load((src / "criteria.yaml").read_text())
    edit({c["id"]: c for c in data["criteria"]})
    (tmp_path / "criteria.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    return rules.load_skill(tmp_path)


def test_editing_a_threshold_in_the_skill_changes_the_verdict_on_the_cached_track(tmp_path):
    track = json.loads(FIXTURE.read_text())
    before = rules.assess(track, rules.load_skill())
    assert finding(before, 1, "back_angle_drive")["verdict"] == "meets"

    def stricter(c):
        c["back_angle_drive"]["rule"]["value"] = -5      # impossible to meet: the angle loss must be <= -5 degrees
    after = rules.assess(track, edited_skill(tmp_path, stricter))
    f = finding(after, 1, "back_angle_drive")
    assert f["verdict"] == "does_not_meet"
    assert f["measurement"]["value"] == finding(before, 1, "back_angle_drive")["measurement"]["value"]   # same evidence


def test_editing_the_error_model_changes_the_uncertainty():
    track = json.loads(FIXTURE.read_text())
    base = finding(rules.assess(track, rules.load_skill()), 1, "depth")["measurement"]
    skill = rules.load_skill()
    skill["error_model"]["camera_roll_deg"] = 0.0
    edited = finding(rules.assess(track, skill), 1, "depth")["measurement"]
    assert "camera_tilt" in base["components"] and "camera_tilt" not in edited["components"]
    assert edited["u"] < base["u"]


def test_a_broken_skill_file_fails_with_a_readable_message(tmp_path):
    def typo(c):
        c["depth"]["rule"]["type"] = "atleast"
    with pytest.raises(rules.SkillError, match="rule type"):
        edited_skill(tmp_path, typo)


def test_every_finding_carries_rep_criterion_source_time_and_verdict():
    result = rules.assess(json.loads(FIXTURE.read_text()), rules.load_skill())
    assert len(result["reps"]) == 2
    for f in result["findings"]:
        assert f["verdict"] in ("meets", "does_not_meet", "cannot_assess")
        assert f["sources"] and all("page" in s for s in f["sources"])
        assert f["t"] >= 0 and f["explanation"] and f["feedback"]
        if f["verdict"] == "cannot_assess":
            assert f["reason"]["group"] in ("view", "tracking", "document", "too_close")


# ---------------------------------------------------------------- rep detection

def synthetic_track(hip_y, hip_y_alt=None, fps=30.0, thigh=100.0):
    n = len(hip_y)
    pts = {j: np.zeros((n, 2)) for j in ("shoulder", "hip", "knee", "ankle", "heel", "toe")}
    pts["hip"][:, 1] = hip_y
    pts["knee"][:, 1] = 500.0
    alt = {j: p.copy() for j, p in pts.items()}
    if hip_y_alt is not None:
        alt["hip"][:, 1] = hip_y_alt
    return analysis.Track({
        "n": n, "fps": fps, "facing": -1, "width": 640, "height": 640,
        "points": {j: p.tolist() for j, p in pts.items()}, "points_alt": {j: p.tolist() for j, p in alt.items()},
        "status": {j: ["o"] * n for j in pts}, "bar": [[np.nan] * 4] * n, "bar_status": ["m"] * n,
        "bar_info": {"found": False}, "checks": {"hip_sep_ratio": 0.05},
        "scale": {"thigh_px": thigh, "foot_px": 60.0, "torso_px": 150.0},
    })


def squats(reps=3, fps=30.0):
    t = np.arange(int(fps * (1 + 3 * reps))) / fps
    y = np.full_like(t, 300.0)
    for k in range(reps):
        m = (t >= 1 + 3 * k) & (t < 3 + 3 * k)
        y[m] = 300 + 100 * np.sin(np.pi * (t[m] - 1 - 3 * k) / 2)   # 2 s rep, hips drop one thigh length
    return y


def test_clean_reps_are_found_with_their_bottoms():
    reps, _ = analysis.find_reps(synthetic_track(squats(3)))
    assert [r["trackable"] for r in reps] == [True, True, True]
    assert [round(r["t_bottom"], 1) for r in reps] == [2.0, 5.0, 8.0]


def test_landmark_glitches_do_not_become_reps():
    y = squats(2)
    glitch = y.copy()
    glitch[200:206] += 250          # a hip jump only one model sees (as behind a rack upright)
    reps, _ = analysis.find_reps(synthetic_track(glitch, hip_y_alt=y))
    assert len(reps) == 2


def test_a_rep_seen_mostly_through_disagreeing_models_is_untrackable():
    y = squats(1)
    alt = y + np.where((np.arange(len(y)) >= 40) & (np.arange(len(y)) <= 56), 60.0, 0.0)   # models disagree for ~30% of the rep
    reps, _ = analysis.find_reps(synthetic_track(y, hip_y_alt=alt))
    assert len(reps) == 1 and not reps[0]["trackable"]


# ---------------------------------------------------------------- the agent's words are checked against the evidence

def test_agent_text_may_only_use_numbers_and_pages_from_its_finding():
    allowed, pages = {6.815, 13.089, 0.0}, {15, 2}
    assert agent.check_text("Your hip was about 6.8° below the kneecap line, give or take 13°, see p.15.", allowed, pages) == []
    assert agent.check_text("Your hip was 9.5° low.", allowed, pages)
    assert agent.check_text("See p.32 for hip drive.", allowed, pages)
    assert agent.check_text("Pages pp.2, 15 explain depth.", allowed, pages) == []
