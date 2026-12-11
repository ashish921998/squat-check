import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from app import agent, analysis, pipeline, rules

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
    assert agent.check_text("The book only says depth matters (p.15).", allowed, pages)
    assert agent.check_text("Keep sinking this deep, as you did on both reps.", allowed, pages)


def test_coach_text_that_claims_more_than_the_evidence_falls_back_to_the_skill_text(tmp_path, monkeypatch):
    (tmp_path / "track.json").write_text(FIXTURE.read_text())
    fake_claude(monkeypatch, {
        "summary": "We found 2 reps. Your bar moved forward of mid-foot (pp.8, 11).",
        "next_steps": ["Keep driving your hips straight up out of the bottom, as you did on both reps (p.32)."],
        "findings": [
            {"rep": 1, "criterion_id": "back_angle_drive", "feedback": "Drive your hips straight up, not forward (p.32).",
             "explanation": "The book only says this back angle is critical (p.32)."},
            {"rep": 2, "criterion_id": "back_angle_drive", "feedback": "Drive your hips straight up, not forward (p.32).",
             "explanation": "The app does not track which way your hips moved."},
        ]})
    pipeline.assess(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text())

    assert finding(r, 1, "back_angle_drive")["text_source"] == "skill"
    assert finding(r, 2, "back_angle_drive")["text_source"] == "agent"
    assert r["summary"]["text_source"] == "skill"
    problems = {(x["rep"], x["criterion_id"]): " ".join(x["problems"]) for x in r["agent"]["rejected"]}
    assert "only says" in problems[(1, "back_angle_drive")] and "as you did" in problems[(None, "summary")]


def test_the_skills_drafts_give_a_pass_as_a_cue_not_as_credit():
    for c in rules.load_skill()["criteria"]:
        if c["rule"]["basis"] == "app_tolerance":
            assert not re.search(r"(?:^|[.;]\s+)keep\b", c["feedback"]["meets"], re.I), c["id"]
        for text in c["feedback"].values():
            assert not agent.OVERCLAIM.search(text), c["id"]


def fake_claude(monkeypatch, reply):
    """Stands in for anthropic.Anthropic: records the request, returns `reply` as the model's JSON text."""
    calls = []
    msg = SimpleNamespace(
        stop_reason="end_turn",
        usage=SimpleNamespace(input_tokens=1000, output_tokens=500, cache_read_input_tokens=2000, cache_creation_input_tokens=800),
        content=[SimpleNamespace(type="thinking", thinking="..."), SimpleNamespace(type="text", text=json.dumps(reply))])

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def get_final_message(self):
            return msg

    def stream(**kw):
        calls.append(kw)
        return Stream()
    monkeypatch.setattr(agent.anthropic, "Anthropic", lambda: SimpleNamespace(messages=SimpleNamespace(stream=stream)))
    return calls


def test_agent_words_replace_the_skill_text_only_where_they_pass_the_evidence_check(tmp_path, monkeypatch):
    (tmp_path / "track.json").write_text(FIXTURE.read_text())
    calls = fake_claude(monkeypatch, {
        "summary": "We found 2 reps. Your bar moved forward of mid-foot (pp.8, 11).",
        "next_steps": ["Keep the bar over the middle of your foot (p.11)."],
        "findings": [
            {"rep": 1, "criterion_id": "depth", "feedback": "Sink a little deeper (p.15).",
             "explanation": "Your hip ended +6.8° ± 13.1° from the kneecap line, too close to call."},
            {"rep": 1, "criterion_id": "bar_over_midfoot", "feedback": "Keep it over mid-foot (p.11).",
             "explanation": "The bar moved 9.9 cm forward."},          # a number that is not in the evidence
        ]})
    pipeline.assess(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text())

    assert finding(r, 1, "depth")["text_source"] == "agent"
    assert finding(r, 1, "bar_over_midfoot")["text_source"] == "skill"
    assert r["summary"]["text_source"] == "agent"
    rejected = {(x["rep"], x["criterion_id"]) for x in r["agent"]["rejected"]}
    assert (1, "bar_over_midfoot") in rejected and (2, "depth") in rejected    # invented number; left out
    assert r["agent"]["cost_usd"] == 0.0184   # published Opus 5.5 prices: $4 in, $20 out, $5 cache write, $0.20 cache read per MTok
    req = calls[0]
    assert req["model"] == "claude-opus-5-5" and req["output_config"]["format"]["type"] == "json_schema"
    assert req["system"][0]["cache_control"] == {"type": "ephemeral"}
    content = req["messages"][0]["content"]
    sent = {(f["rep"], f["criterion_id"]): f for f in json.loads(content[content.index("{"):])["findings"]}
    assert sent[(1, "back_angle_bottom")]["measurement"]["points_used"]["shoulder"] == "estimated"   # the plate hides it
    assert sent[(1, "bar_over_midfoot")]["measurement"]["direction"] == "forward"


def test_an_agent_crash_keeps_the_analysis_with_the_skill_text(tmp_path, monkeypatch):
    (tmp_path / "track.json").write_text(FIXTURE.read_text())

    def boom(result, skill):
        raise RuntimeError("unexpected SDK change")
    monkeypatch.setattr(agent, "explain", boom)
    pipeline.assess(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text())
    assert r["summary"]["text_source"] == "skill" and r["agent"]["error"] and len(r["findings"]) == 12


def test_a_camera_angle_that_cannot_be_checked_is_not_assumed_side_on(tmp_path, monkeypatch):
    t = json.loads(FIXTURE.read_text())
    t["checks"]["hip_sep_ratio"] = float("nan")
    (tmp_path / "track.json").write_text(json.dumps(t))
    monkeypatch.setattr(agent, "explain", lambda result, skill: (None, {}, {"used": False, "error": None, "rejected": []}))
    pipeline.assess(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text(), parse_constant=lambda c: pytest.fail(f"{c} in served JSON"))
    assert r["view"] == {"yaw_deg": None, "class": "unknown"}
    assert {f["reason"]["code"] for f in r["findings"]} == {"wrong_view"}


@pytest.mark.parametrize("old, new, named", [
    ("      params: {plate_diameter_mm: 450, thigh_mm: 430, thigh_mm_spread: 30}\n", "", "plate_diameter_mm"),
    ("plate_diameter_mm: 450", "plate_diameter_mm: 0", "plate_diameter_mm"),
    ("kneecap_above_knee: 0.10", "kneecap_above_knee: '0.10'", "kneecap_above_knee"),
    ("      value: 10\n", "      value: '10'\n", "back_angle_drive': rule value"),
    ("value: [35, 55]", "value: 45", "'between' needs"),
    ("metric: bar_drift", "metric: bar_drfit", "bar_drfit"),
    ("observed_point: 0.02", "observed_point: two percent", "observed_point"),
    ("      too_close_to_call: >-\n        The bar's", "      too_close_to_cal: >-\n        The bar's", "feedback.too_close_to_cal is not"),
    ("  camera_roll_deg: 1.0", "  camera_rol_deg: 1.0", "error_model.camera_roll_deg is missing"),
    ("    reject_above_deg: 45", "    reject_above: 45", "video_requirements.view.reject_above_deg is missing"),
    ("metric: heel_rise\n      unit: foot", "metric: heel_rise\n      unit: feet", "measure.unit must be one of"),
])
def test_a_skill_edit_that_cannot_work_is_refused_with_the_field_named(tmp_path, old, new, named):
    text = (rules.SKILL_DIR / "criteria.yaml").read_text()
    assert text.count(old) == 1
    shutil.copy(rules.SKILL_DIR / "SKILL.md", tmp_path / "SKILL.md")
    (tmp_path / "criteria.yaml").write_text(text.replace(old, new))
    with pytest.raises(rules.SkillError, match=named):
        rules.load_skill(tmp_path)


def test_evidence_that_is_missing_never_earns_a_pass():
    track = json.loads(FIXTURE.read_text())          # rep 1: start 17, bottom 64, end 103
    for k in range(67, 104):                          # the bar is lost 3 frames into the drive up
        track["bar_status"][k] = "m"
    for k in range(0, 31):                            # both feet are out of the frame as the rep starts
        for j in ("heel", "toe"):
            track["status"][j][k] = "m"
            track["points"][j][k][1] = track["points_alt"][j][k][1] = 5000.0
    r = rules.assess(track, rules.load_skill())
    for cid in ("back_angle_drive", "heels_down"):
        f = finding(r, 1, cid)
        assert (f["verdict"], f["reason"]["code"]) == ("cannot_assess", "missing_input"), cid


def test_a_check_the_skill_marks_unmeasurable_from_the_side_is_not_measured(tmp_path):
    def off(c):
        c["heels_down"]["side_view"]["assessable"] = False
    r = rules.assess(json.loads(FIXTURE.read_text()), edited_skill(tmp_path, off))
    f = finding(r, 1, "heels_down")
    assert (f["verdict"], f["reason"]["code"]) == ("cannot_assess", "wrong_view")
    assert finding(r, 1, "back_angle_drive")["verdict"] == "meets"


def test_a_sign_in_that_ran_out_keeps_the_analysis_and_says_how_to_fix_it(tmp_path, monkeypatch):
    (tmp_path / "track.json").write_text(FIXTURE.read_text())

    def stream(**kw):
        raise agent.anthropic.WorkloadIdentityError("invalid_grant")
    monkeypatch.setattr(agent.anthropic, "Anthropic", lambda: SimpleNamespace(messages=SimpleNamespace(stream=stream)))
    pipeline.assess(tmp_path)
    r = json.loads((tmp_path / "result.json").read_text())
    assert "ant auth login" in r["agent"]["error"] and r["summary"]["text_source"] == "skill"
    assert r["counts"] == {"meets": 4, "does_not_meet": 2, "cannot_assess": 6}


def test_every_check_too_close_to_call_says_so_without_blaming_the_video(tmp_path):
    rep1 = {f["criterion_id"]: f["measurement"]["value"]
            for f in rules.assess(json.loads(FIXTURE.read_text()), rules.load_skill())["findings"] if f["rep"] == 1}

    def threshold_on_the_reading(cs):
        for cid, c in cs.items():
            if c["rule"]["type"] in ("at_least", "at_most"):
                c["rule"]["value"] = rep1[cid]
            elif c["rule"]["type"] == "between":
                c["rule"]["value"] = [rep1[cid], rep1[cid] + 1000]
    result = rules.assess(json.loads(FIXTURE.read_text()), edited_skill(tmp_path, threshold_on_the_reading))
    with_threshold = [c["id"] for c in rules.load_skill()["criteria"] if c["rule"]["type"] != "none"]
    assert len(with_threshold) == 5
    for cid in with_threshold:
        f = finding(result, 1, cid)
        assert f["reason"]["code"] == "too_close_to_call", cid
        assert "too close" in f["feedback"] and "from this video" not in f["feedback"], cid


def test_every_page_the_skills_own_text_cites_is_a_source_of_that_check():
    for c in rules.load_skill()["criteria"]:
        texts = {**c["feedback"], "rule.note": c["rule"].get("note") or ""}
        for key, text in texts.items():
            assert agent._pages(text) <= {s["page"] for s in c["source"]}, (c["id"], key)
