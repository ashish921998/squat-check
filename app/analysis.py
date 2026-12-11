"""Reps and per-rep measurements, computed from the cached track plus the skill's assumptions.

Cheap to re-run: a skill edit (error model, kneecap assumption, thresholds) takes effect on
"Re-assess" without touching the video again.
"""
import math

import numpy as np
from scipy.signal import find_peaks, savgol_filter

STATUS = {"o": "observed", "e": "estimated", "m": "missing"}


class Track:
    def __init__(self, t):
        self.raw = t
        self.n, self.fps, self.facing = t["n"], t["fps"], t["facing"]
        self.P = {j: np.array(v, float) for j, v in t["points"].items()}
        self.A = {j: np.array(v, float) for j, v in t["points_alt"].items()}
        self.S = {j: np.array(v, object) for j, v in t["status"].items()}
        for j, st in self.S.items():   # a point out of the frame or not found has no usable position
            self.P[j][st == "m"] = np.nan
            self.A[j][st == "m"] = np.nan
        self.bar = np.array(t["bar"], float)
        self.bar_st = np.array(t["bar_status"], object)
        sc = t["scale"]
        self.thigh, self.foot, self.torso = sc["thigh_px"], sc["foot_px"], sc["torso_px"]


def _nan_median_filter(y, w):
    pad = np.pad(y, w // 2, mode="edge")
    win = np.lib.stride_tricks.sliding_window_view(pad, w)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return np.nanmedian(win, axis=1)


def _fill(y, max_gap):
    """Linear-fill NaN gaps; report which samples sat in gaps longer than max_gap."""
    idx = np.arange(len(y))
    ok = np.isfinite(y)
    if ok.sum() < 2:
        return y, np.ones(len(y), bool)
    filled = np.interp(idx, idx[ok], y[ok])
    long_gap = np.zeros(len(y), bool)
    run = 0
    for i in range(len(y) + 1):
        if i < len(y) and not ok[i]:
            run += 1
        else:
            if run > max_gap:
                long_gap[i - run:i] = True
            run = 0
    return filled, long_gap


def view_check(track, skill):
    v = skill["video_requirements"]["view"]
    ratio = track.raw["checks"]["hip_sep_ratio"]
    yaw = math.degrees(math.asin(min(1.0, ratio / v["hip_width_to_thigh"]))) if np.isfinite(ratio) else float("nan")
    if not np.isfinite(yaw):
        cls = "unknown"
    elif yaw > v["reject_above_deg"]:
        cls = "not_side"
    elif yaw > v["warn_above_deg"]:
        cls = "angled"
    else:
        cls = "side"
    return {"yaw_deg": yaw if np.isfinite(yaw) else None, "class": cls}


REP_MIN_DROP = 0.4        # hips must drop at least this many thigh lengths (a quarter squat still counts)
REP_MIN_SECONDS = 0.8
REP_MIN_GAP_SECONDS = 1.0
HIP_MODEL_AGREE = 0.25    # thigh lengths: beyond this the two pose models disagree about the hip
REP_MIN_USABLE = 0.8      # share of a rep's frames with a hip position both models agree on


def find_reps(track):
    """Reps from the hip's height. Frames where the hip is missing or the two pose models disagree are
    not trusted; a rep built mostly from untrusted frames is kept but marked untrackable."""
    fps, thigh = track.fps, track.thigh
    y = track.P["hip"][:, 1].copy()
    usable = (track.S["hip"] != "m") & (np.abs(track.P["hip"][:, 1] - track.A["hip"][:, 1]) <= HIP_MODEL_AGREE * thigh)
    y[~usable] = np.nan
    y = _nan_median_filter(y, max(3, int(0.2 * fps) | 1))
    y, _ = _fill(y, int(0.5 * fps))
    if np.all(np.isnan(y)) or track.n < 10:
        return [], y
    win = max(5, int(0.3 * fps) | 1)
    ys = savgol_filter(y, min(win, (len(y) // 2) * 2 - 1), 2) if len(y) > 5 else y
    peaks, _ = find_peaks(ys, prominence=REP_MIN_DROP * thigh, distance=max(1, int(REP_MIN_GAP_SECONDS * fps)))
    reps = []
    for i, b in enumerate(peaks):
        lo = peaks[i - 1] if i else 0
        hi = peaks[i + 1] if i + 1 < len(peaks) else track.n - 1
        left = lo + int(np.argmin(ys[lo:b + 1]))
        right = b + int(np.argmin(ys[b:hi + 1]))
        drop_l, drop_r = ys[b] - ys[left], ys[b] - ys[right]
        start = max(k for k in range(left, b + 1) if ys[k] <= ys[left] + 0.1 * drop_l)
        end = min(k for k in range(b, right + 1) if ys[k] <= ys[right] + 0.1 * drop_r)
        issues = []
        if (end - start) / fps < REP_MIN_SECONDS:
            issues.append("it was too quick to be a squat rep, which usually means a tracking glitch")
        if usable[start:end + 1].mean() < REP_MIN_USABLE:
            issues.append("the hips could not be located reliably through it (hidden, or the two pose models disagree)")
        if track.S["knee"][b] == "m" or track.S["hip"][b] == "m":
            issues.append("the hip or knee was not found at the bottom")
        reps.append({
            "index": len(reps) + 1, "start": int(start), "bottom": int(b), "end": int(end),
            "t_start": start / fps, "t_bottom": b / fps, "t_end": end / fps,
            # complete: the hips came most of the way back up before the clip or the next rep
            "complete": bool(drop_r >= 0.6 * drop_l),
            "usable_frac": round(float(usable[start:end + 1].mean()), 3),
            "trackable": not issues, "issues": issues,
        })
    return reps, ys


# ---------------------------------------------------------------- measurements

def _sigma(track, em, joint, k):
    st = track.S[joint][k]
    return em["observed_point"] * track.thigh if st == "o" else em["estimated_point"] * track.thigh


def _ang_unc(s1, s2, length):
    return math.degrees(math.atan(math.hypot(s1, s2) / max(length, 1.0)))


def _window(rep, n, half=2):
    b = rep["bottom"]
    return range(max(0, b - half), min(n, b + half + 1))


def _missing(track, joints, frames):
    return [j for j in joints if all(track.S[j][k] == "m" for k in frames)]


def _inputs(track, joints, k):
    return [{"point": j, "status": STATUS[track.S[j][k]]} for j in joints]


def _yaw_err(theta_deg, psi):
    """How far an angled camera (psi, radians) tilts a sagittal-plane line that reads theta_deg from the floor."""
    if not np.isfinite(theta_deg):
        return 0.0
    return theta_deg - math.degrees(math.atan(math.tan(math.radians(theta_deg)) * math.cos(psi)))


def _result(value, unit, frame, components, inputs, extra=None):
    if not (np.isfinite(value) and all(np.isfinite(v) for v in components.values())):
        return _unavailable("missing_input", "This measurement needs body parts that were out of the frame or not found, "
                                             "so it was not taken.", frame)
    comps = {k: round(float(v), 3) for k, v in components.items() if v}
    return {"value": round(float(value), 3), "unit": unit, "frame": int(frame),
            "u": round(math.sqrt(sum(v * v for v in comps.values())), 3), "components": comps,
            "inputs": inputs, "extra": extra or {}, "reason": None}


def _unavailable(reason_code, message, frame=None):
    return {"value": None, "frame": frame, "reason": reason_code, "message": message}


def _median(vals):
    vals = [v for v in vals if np.isfinite(v)]
    return float(np.median(vals)) if vals else float("nan")


def m_hip_below_kneecap(track, rep, em, params, psi):
    frames = list(_window(rep, track.n))
    miss = _missing(track, ("hip", "knee"), frames)
    if miss:
        return _unavailable("missing_input", f"The {' and '.join(miss)} could not be found at the bottom of this rep.", rep["bottom"])
    c, spread = params["kneecap_above_knee"], params["kneecap_spread"]

    def slope(P, k, c_=c):
        hip, knee = P["hip"][k], P["knee"][k]
        top_y = knee[1] - c_ * track.thigh
        return math.degrees(math.atan2(hip[1] - top_y, abs(hip[0] - knee[0])))

    v = _median([slope(track.P, k) for k in frames])
    v_alt = _median([slope(track.A, k) for k in frames])
    b = rep["bottom"]
    L = float(np.hypot(*(track.P["hip"][b] - track.P["knee"][b])))
    proxy = abs(_median([slope(track.P, k, c + spread) for k in frames]) - v)
    comps = {"landmarks": _ang_unc(_sigma(track, em, "hip", b), _sigma(track, em, "knee", b), L),
             "pose_models": abs(v - v_alt) if np.isfinite(v_alt) else 0, "camera_tilt": em["camera_roll_deg"],
             "kneecap_estimate": proxy, "camera_angle": abs(_yaw_err(v, psi))}
    return _result(v, "deg", b, comps, _inputs(track, ("hip", "knee"), b), {"second_model_value": round(v_alt, 2)})


def m_back_angle_bottom(track, rep, em, params, psi):
    frames = list(_window(rep, track.n))
    miss = _missing(track, ("hip", "shoulder"), frames)
    if miss:
        return _unavailable("missing_input", f"The {' and '.join(miss)} could not be found at the bottom of this rep.", rep["bottom"])

    def ang(P, k):
        hip, sh = P["hip"][k], P["shoulder"][k]
        return math.degrees(math.atan2(hip[1] - sh[1], abs(sh[0] - hip[0])))

    v, v_alt = _median([ang(track.P, k) for k in frames]), _median([ang(track.A, k) for k in frames])
    b = rep["bottom"]
    L = float(np.hypot(*(track.P["hip"][b] - track.P["shoulder"][b])))
    comps = {"landmarks": _ang_unc(_sigma(track, em, "hip", b), _sigma(track, em, "shoulder", b), L),
             "pose_models": abs(v - v_alt) if np.isfinite(v_alt) else 0, "camera_tilt": em["camera_roll_deg"],
             "camera_angle": abs(_yaw_err(v, psi))}
    return _result(v, "deg", b, comps, _inputs(track, ("hip", "shoulder"), b), {"second_model_value": round(v_alt, 2)})


def _bar_ok(track, k):
    return track.bar_st[k] in ("o", "e")


def m_bar_drift(track, rep, em, params, psi):
    if not track.raw["bar_info"].get("found"):
        return _unavailable("bar_not_tracked", track.raw["bar_info"].get("reason") or "The bar was not tracked.", rep["bottom"])
    s, e, b = rep["start"], rep["end"], rep["bottom"]
    head = [k for k in range(s, min(e, s + max(3, int(0.2 * track.fps))) + 1) if _bar_ok(track, k)]
    if not head:
        return _unavailable("bar_not_visible", "The bar was not visible at the start of this rep (often because it is above the frame), so its drift cannot be measured.", b)
    frames = [k for k in range(s, e + 1) if _bar_ok(track, k)]
    if len(frames) < 0.6 * (e - s + 1):
        return _unavailable("bar_not_visible", "The bar was out of view or tracked poorly for most of this rep.", b)
    x0 = float(np.median(track.bar[head, 0]))
    dx = track.bar[frames, 0] - x0
    i = int(np.argmax(np.abs(dx)))
    direction = "forward" if track.facing * dx[i] > 0 else "backward"
    travel = float(np.ptp(track.bar[frames, 1]))
    r = float(np.nanmedian(track.bar[:, 2]))
    # The plate is nearer the camera than the feet, so its movement looks bigger than the same movement
    # at the feet (by about 1.28x on the common sample). The plate's size against the thigh's gives that
    # factor, given a standard plate and a thigh-length range; the range becomes an uncertainty term.
    mag = 2 * r / track.thigh / params["plate_diameter_mm"]
    lo = max(1.0, mag * (params["thigh_mm"] - params["thigh_mm_spread"]))
    hi = max(1.0, mag * (params["thigh_mm"] + params["thigh_mm_spread"]))
    m = (lo + hi) / 2
    seen = abs(dx[i]) / track.foot
    drift = seen / m
    comps = {"bar_tracking": math.sqrt(2) * em["bar_centre"] * r / track.foot / m,
             "camera_tilt": travel * math.tan(math.radians(em["camera_roll_deg"])) / track.foot / m,
             "plate_nearer": seen * (1 / lo - 1 / hi) / 2}
    # horizontal distances in foot lengths need no camera-angle term: an angled camera shortens both equally
    extra = {"direction": direction, "bar_frames_used": len(frames), "plate_magnification": round(m, 2)}
    if track.S["heel"][b] != "m" and track.S["toe"][b] != "m" and _bar_ok(track, b):
        mid = (track.P["heel"][b, 0] + track.P["toe"][b, 0]) / 2
        extra["offset_from_midfoot_at_bottom"] = round(track.facing * (track.bar[b, 0] - mid) / track.foot / m, 3)
    res = _result(drift, "foot", frames[i], comps, [{"point": "bar", "status": STATUS[track.bar_st[frames[i]]]}], extra)
    return res


def m_back_angle_loss(track, rep, em, params, psi):
    if not track.raw["bar_info"].get("found"):
        return _unavailable("bar_not_tracked", track.raw["bar_info"].get("reason") or "The bar was not tracked.", rep["bottom"])
    if not rep["complete"]:
        return _unavailable("rep_incomplete", "The clip or the tracking ends before this rep finishes, so the drive up can't be measured.", rep["bottom"])
    b, e = rep["bottom"], rep["end"]

    def ang(P, k):
        hip, bar = P["hip"][k], track.bar[k]
        return math.degrees(math.atan2(hip[1] - bar[1], abs(bar[0] - hip[0])))

    bottom = [k for k in _window(rep, track.n) if _bar_ok(track, k) and track.S["hip"][k] != "m"]
    span = range(b, b + (e - b) // 2 + 1)
    up = [k for k in span if _bar_ok(track, k) and track.S["hip"][k] != "m"]
    if not bottom or len(up) < max(3, 0.6 * len(span)):
        return _unavailable("missing_input", "The hips or the bar could not be followed for most of the way up.", b)
    a0, a0_alt = _median([ang(track.P, k) for k in bottom]), _median([ang(track.A, k) for k in bottom])
    angles = np.array([ang(track.P, k) for k in up])
    alt = np.array([ang(track.A, k) for k in up])
    i = int(np.argmin(angles))
    loss, loss_alt = a0 - angles[i], a0_alt - float(np.nanmin(alt))
    k = up[i]
    L = float(np.hypot(*(track.P["hip"][k] - track.bar[k, :2])))
    r = float(np.nanmedian(track.bar[:, 2]))
    comps = {"landmarks": math.sqrt(2) * _ang_unc(_sigma(track, em, "hip", k), em["bar_centre"] * r, L),
             "pose_models": abs(loss - loss_alt) if np.isfinite(loss_alt) else 0,
             "camera_angle": abs(_yaw_err(a0, psi) - _yaw_err(float(angles[i]), psi))}
    return _result(loss, "deg", k, comps, _inputs(track, ("hip",), k) + [{"point": "bar", "status": STATUS[track.bar_st[k]]}],
                   {"back_angle_at_bottom_hip_bar": round(a0, 2)})


def m_heel_rise(track, rep, em, params, psi):
    # The pose model's foot points tilt as the shin leans forward (heel point up, toe point down into the
    # floor) even with the foot flat. A real heel rise pivots about the toes. Twice the rise of the foot's
    # midpoint cancels the tilt and equals the heel's rise when the foot pivots about the toes.
    frames = list(_window(rep, track.n))
    miss = _missing(track, ("heel", "toe"), frames)
    if miss:
        return _unavailable("missing_input", f"The {' and '.join(miss)} could not be found at the bottom of this rep.", rep["bottom"])
    s, b = rep["start"], rep["bottom"]
    head = list(range(s, min(rep["end"], s + max(3, int(0.3 * track.fps))) + 1))

    def rise(P):
        mid = (P["heel"][:, 1] + P["toe"][:, 1]) / 2
        return 2 * (_median(mid[head]) - _median(mid[frames])) / track.foot

    v, v_alt = rise(track.P), rise(track.A)
    comps = {"landmarks": math.sqrt(2) * math.hypot(_sigma(track, em, "heel", b), _sigma(track, em, "toe", b)) / track.foot,
             "pose_models": abs(v - v_alt) if np.isfinite(v_alt) else 0,
             "camera_angle": max(v, 0.0) * (1 - math.cos(psi))}   # heel height is vertical, foot length is not
    return _result(max(v, 0.0), "foot", b, comps, _inputs(track, ("heel", "toe"), b), {"heel_point_only": round(
        (_median(track.P["heel"][head, 1]) - _median(track.P["heel"][frames, 1])) / track.foot, 3)})


def m_knee_ahead_of_toe(track, rep, em, params, psi):
    frames = list(_window(rep, track.n))
    miss = _missing(track, ("knee", "toe"), frames)
    if miss:
        return _unavailable("missing_input", f"The {' and '.join(miss)} could not be found at the bottom of this rep.", rep["bottom"])
    f = track.facing
    v = _median([f * (track.P["knee"][k, 0] - track.P["toe"][k, 0]) / track.foot for k in frames])
    v_alt = _median([f * (track.A["knee"][k, 0] - track.A["toe"][k, 0]) / track.foot for k in frames])
    b = rep["bottom"]
    comps = {"landmarks": math.hypot(_sigma(track, em, "knee", b), _sigma(track, em, "toe", b)) / track.foot,
             "pose_models": abs(v - v_alt) if np.isfinite(v_alt) else 0}
    return _result(v, "foot", b, comps, _inputs(track, ("knee", "toe"), b))


METRICS = {
    "hip_below_kneecap": m_hip_below_kneecap,
    "bar_drift": m_bar_drift,
    "back_angle_bottom": m_back_angle_bottom,
    "back_angle_loss": m_back_angle_loss,
    "heel_rise": m_heel_rise,
    "knee_ahead_of_toe": m_knee_ahead_of_toe,
}
# measure.params each metric reads from the skill, with the smallest value that makes sense
METRIC_PARAMS = {
    "hip_below_kneecap": {"kneecap_above_knee": 0, "kneecap_spread": 0},
    "bar_drift": {"plate_diameter_mm": 1, "thigh_mm": 1, "thigh_mm_spread": 0},
}


def measure(track_json, skill):
    """Everything downstream of the expensive pass: video checks, reps, per-rep measurements."""
    tr = Track(track_json)
    em = skill["error_model"]
    view = view_check(tr, skill)
    psi = math.radians(view["yaw_deg"] or 0.0)
    reps, _ = find_reps(tr)
    out = {"view": view, "reps": reps, "measurements": {}}
    for rep in reps:
        per = {}
        for c in skill["criteria"]:
            if not rep["trackable"]:
                per[c["id"]] = _unavailable("untrackable_rep", "This rep could not be tracked reliably: " + "; ".join(rep["issues"]) + ".", rep["bottom"])
                continue
            if not c["side_view"]["assessable"]:
                per[c["id"]] = _unavailable("wrong_view", "The skill marks this check as not measurable from a side view, so it was not taken.", rep["bottom"])
                continue
            if view["class"] in ("not_side", "unknown"):
                why = ("The video does not look like a side view" if view["class"] == "not_side"
                       else "The camera angle could not be checked, because both hips were never in the frame together")
                per[c["id"]] = _unavailable("wrong_view", why + ", so this side-view measurement was not taken.", rep["bottom"])
                continue
            fn = METRICS[c["measure"]["metric"]]
            per[c["id"]] = fn(tr, rep, em, c["measure"].get("params", {}), psi)
        out["measurements"][str(rep["index"])] = per
    return out
