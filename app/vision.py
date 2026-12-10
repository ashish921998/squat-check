"""Per-frame tracking: body landmarks from two pose models, the bar from the near plate.

Output is the *track*: everything the expensive pass produces, cached so that a skill
change can be re-assessed without re-running the video.
"""
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision as mpv

MODELS = Path(__file__).resolve().parent.parent / "models"
JOINTS = {"shoulder": (11, 12), "hip": (23, 24), "knee": (25, 26), "ankle": (27, 28), "heel": (29, 30), "toe": (31, 32)}
LOWER = ("hip", "knee", "ankle", "heel", "toe")
SMALL = 480          # long side of the grey frames kept in memory for bar tracking
MIN_VIS = 0.5        # MediaPipe visibility below this -> point is an estimate
BAR_GOOD, BAR_WEAK = 0.91, 0.75  # rim-support bands of the snapped plate centre: tracked / uncertain / lost
# (measured: common and angled-B plates >= 0.917, 0.908 on 3 re-encoded frames; rear-view C lifter's back, which the gate passes, <= 0.875; cuts <= 0.63)


def _landmarker(name):
    opts = mpv.PoseLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=str(MODELS / f"pose_landmarker_{name}.task")),
        running_mode=mpv.RunningMode.VIDEO, num_poses=1)
    return mpv.PoseLandmarker.create_from_options(opts)


def read_and_pose(path, progress=None):
    """One pass over the video: both pose models on every frame, plus small grey frames for the bar."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n_est = max(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 1)
    s = SMALL / max(W, H)
    models = {"heavy": _landmarker("heavy"), "full": _landmarker("full")}
    poses = {k: [] for k in models}
    grey = []
    i = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        for name, lm in models.items():
            r = lm.detect_for_video(img, int(round(i * 1000 / fps)))
            poses[name].append(np.array([[l.x * W, l.y * H, l.visibility or 0.0] for l in r.pose_landmarks[0]])
                               if r.pose_landmarks else np.full((33, 3), np.nan))
        grey.append(cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
        i += 1
        if progress and i % 10 == 0:
            progress(min(i / n_est, 1.0))
    for lm in models.values():
        lm.close()
    if i == 0:
        raise ValueError("no frames decoded")
    return {"fps": fps, "width": W, "height": H, "n": i, "scale_small": s,
            "heavy": np.stack(poses["heavy"]), "full": np.stack(poses["full"]), "grey": grey}


def _side_and_facing(P):
    vis = {side: np.nanmean([P[:, JOINTS[j][k], 2] for j in LOWER]) for k, side in enumerate(("left", "right"))}
    side = "left" if vis["left"] >= vis["right"] else "right"
    k = 0 if side == "left" else 1
    dx = P[:, JOINTS["toe"][k], 0] - P[:, JOINTS["heel"][k], 0]
    facing = 1 if np.nanmedian(dx) >= 0 else -1   # +1: toes point to the right of the image
    return side, k, facing, vis


def _dist(a, b):
    return np.hypot(a[..., 0] - b[..., 0], a[..., 1] - b[..., 1])


# ---------------------------------------------------------------- bar

def _rim_support(g, mag, gx, gy, cx, cy, r):
    """Fraction of the circle's rim with a strong, radially-oriented edge; and fraction of the rim inside the frame.
    cx, cy may be arrays of centres; both results then have their shape."""
    t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    cx, cy = np.asarray(cx, float)[..., None], np.asarray(cy, float)[..., None]
    hit = False
    for dr in (-2, -1, 0, 1, 2):
        xs, ys = cx + (r + dr) * np.cos(t), cy + (r + dr) * np.sin(t)
        inside = (xs >= 1) & (xs < g.shape[1] - 1) & (ys >= 1) & (ys < g.shape[0] - 1)
        if dr == 0:
            frac_in = inside.mean(-1)
        xi, yi = np.where(inside, xs, 1).astype(int), np.where(inside, ys, 1).astype(int)
        m = mag[yi, xi]
        radial = np.abs(gx[yi, xi] * np.cos(t) + gy[yi, xi] * np.sin(t)) / (m + 1e-6)
        hit = hit | (inside & (m > 25) & (radial > 0.8))
    return hit.mean(-1), frac_in


def find_plate(grey, shoulder_small, thigh_small):
    """Search sampled frames for the plate around the shoulder. Returns the best candidate or None."""
    n = len(grey)
    step = max(1, n // 40)
    rmin, rmax = int(0.25 * thigh_small), int(0.95 * thigh_small)
    best = None
    for k in range(0, n, step):
        sh = shoulder_small[k]
        if np.isnan(sh).any():
            continue
        g = cv2.GaussianBlur(grey[k], (5, 5), 1.2)
        gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
        mag = np.hypot(gx, gy)
        half = int(1.3 * thigh_small)
        x0, y0 = max(0, int(sh[0]) - half), max(0, int(sh[1]) - half)
        roi = g[y0:int(sh[1]) + half, x0:int(sh[0]) + half]
        if roi.size == 0 or min(roi.shape) <= 2 * rmin:
            continue
        circles = cv2.HoughCircles(roi, cv2.HOUGH_GRADIENT, dp=1.2, minDist=max(rmin, 8), param1=100, param2=22,
                                   minRadius=rmin, maxRadius=rmax)
        if circles is None:
            continue
        for cx, cy, r in circles.reshape(-1, 3)[:10]:
            cx, cy = cx + x0, cy + y0
            support, frac_in = _rim_support(g, mag, gx, gy, cx, cy, r)
            if frac_in < 0.9:
                continue
            contains = np.hypot(cx - sh[0], cy - sh[1]) < r
            score = support + (0.3 if contains else 0.0)
            if best is None or score > best["score"]:
                best = {"frame": k, "cx": float(cx), "cy": float(cy), "r": float(r), "score": float(score),
                        "support": float(support), "contains_shoulder": bool(contains)}
    return best


def track_plate(grey, init):
    """Masked template matching from the init frame, forwards and backwards, each match (and the init centre)
    snapped to the nearby centre with the most rim support. Rim support = confidence."""
    n = len(grey)
    r = init["r"]
    R, h = int(round(0.8 * r)), int(0.25 * r)
    cx, cy, k0 = int(round(init["cx"])), int(round(init["cy"])), init["frame"]
    tpl = grey[k0][cy - R:cy + R + 1, cx - R:cx + R + 1].copy()
    mask = np.zeros_like(tpl)
    cv2.circle(mask, (R, R), R, 255, -1)

    def snap(g, p):
        # the template's look changes with height (common: 0.23 at the top on the plate), so its match
        # drifts; snap to the rim instead: a 2 px pass within 0.25 r, then 1 px, averaging centres within
        # two 1/120 steps of the best (support is flat along some rims; the argmax alone jittered 6 px)
        gb = cv2.GaussianBlur(g, (5, 5), 1.2)
        gx, gy = cv2.Sobel(gb, cv2.CV_32F, 1, 0), cv2.Sobel(gb, cv2.CV_32F, 0, 1)
        mag, q = np.hypot(gx, gy), p
        for half, st in ((h, 2), (2, 1)):
            o = np.arange(-half, half + 1, st)
            X, Y = np.meshgrid(np.round(q[0]) + o, np.round(q[1]) + o)
            sup = _rim_support(gb, mag, gx, gy, X, Y, r)[0]
            top = sup >= sup.max() - 2.5 / 120
            q = np.array([X[top].mean(), Y[top].mean()])
        # a centre whose disk leaves the frame is not a reliable plate position, matched or snapped
        lo, hi = np.minimum(p, q) - r, np.maximum(p, q) + r
        edge = (lo < -0.15 * r).any() or (hi > np.array(g.shape[::-1]) + 0.15 * r).any()
        return q[0], q[1], 0.0 if edge else _rim_support(gb, mag, gx, gy, q[0], q[1], r)[0]

    out = np.full((n, 3), np.nan)   # x, y, rim support   (small-frame pixels)
    out[k0] = snap(grey[k0], np.array([init["cx"], init["cy"]], float))   # unsnapped, it jumped 0.1 r off its neighbours
    for step in (1, -1):
        pos, weak = np.array([cx, cy], float), 0
        k = k0 + step
        while 0 <= k < n:
            g = grey[k]
            sw = int(0.5 * r) if weak == 0 else int(1.5 * r)
            x0, y0 = int(pos[0]) - R - sw, int(pos[1]) - R - sw
            xa, ya = max(0, x0), max(0, y0)
            win = g[ya:y0 + 2 * R + 1 + 2 * sw, xa:x0 + 2 * R + 1 + 2 * sw]
            if win.shape[0] <= tpl.shape[0] or win.shape[1] <= tpl.shape[1]:
                weak += 1
            else:
                res = cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED, mask=mask)
                res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
                _, _, _, loc = cv2.minMaxLoc(res)
                out[k] = snap(g, np.array([xa + loc[0] + R, ya + loc[1] + R], float))
                if out[k, 2] >= BAR_WEAK:
                    pos, weak = out[k, :2], 0
                else:
                    weak += 1
            k += step
    return out


def build_track(raw):
    P, A = raw["heavy"], raw["full"]
    n, W, H, s = raw["n"], raw["width"], raw["height"], raw["scale_small"]
    side, k, facing, vis = _side_and_facing(P)
    pts = {j: P[:, JOINTS[j][k], :] for j in JOINTS}            # x, y, visibility
    alt = {j: A[:, JOINTS[j][k], :2] for j in JOINTS}
    far = {j: P[:, JOINTS[j][1 - k], :2] for j in JOINTS}

    # outside the frame MediaPipe still returns a position, but it is a guess, not evidence
    def in_frame(p):
        return np.isfinite(p[:, 0]) & (p[:, 0] >= 0) & (p[:, 0] < W) & (p[:, 1] >= 0) & (p[:, 1] < H)
    inside = {j: in_frame(p) for j, p in pts.items()}

    def scale(a, b):   # needs both points in frame for most of the clip: a few edge frames gave a 9.6 px "foot"
        both = inside[a] & inside[b]
        return float(np.median(_dist(pts[a][both], pts[b][both]))) if both.mean() >= 0.5 else float("nan")
    thigh, foot, torso = scale("hip", "knee"), scale("heel", "toe"), scale("hip", "shoulder")

    # ---- bar
    bar = np.full((n, 4), np.nan)        # x, y, r, score   (full-frame pixels)
    bar_info = {"found": False, "reason": None}
    if np.isfinite(thigh):
        init = find_plate(raw["grey"], pts["shoulder"][:, :2] * s, thigh * s)
        if init is None or init["score"] < 0.55:
            bar_info["reason"] = "No barbell plate was found near the shoulders."
            bar_info["init"] = init
        else:
            t = track_plate(raw["grey"], init)
            bar[:, :2], bar[:, 2], bar[:, 3] = t[:, :2] / s, init["r"] / s, t[:, 2]
            good = bar[:, 3] >= BAR_GOOD
            hip_y = pts["hip"][:, 1]
            ok = good & np.isfinite(hip_y)
            # false-lock guards: the bar rides on the lifter, so it must rise and fall with the hips
            # and stay within about a torso length of the shoulders
            corr = float(np.corrcoef(bar[ok, 1], hip_y[ok])[0, 1]) if ok.sum() > 10 and np.std(bar[ok, 1]) > 1 else float("nan")
            near = float(np.nanmedian(_dist(bar[ok, :2], pts["shoulder"][ok, :2]))) / torso if ok.any() else float("nan")
            bar_info = {"found": True, "init": init, "radius_px": init["r"] / s,
                        "hip_corr": corr if np.isfinite(corr) else None,
                        "shoulder_dist_torso": near if np.isfinite(near) else None,
                        "good_frac": float(good.mean()), "reason": None}
            if not (corr >= 0.8 and near <= 1.0):
                why = ("it could not be followed reliably through the video" if not np.isfinite(corr)
                       else "it does not move up and down with the lifter" if corr < 0.8
                       else "it sits too far from the lifter's shoulders")
                bar_info.update(found=False, reason=f"A round object was found, but {why}, so it was not used as the bar.")
                bar[:] = np.nan
    bar_status = np.where(np.isnan(bar[:, 3]), "m", np.where(bar[:, 3] >= BAR_GOOD, "o", np.where(bar[:, 3] >= BAR_WEAK, "e", "m")))

    # ---- point status: o observed, e estimated, m missing
    status = {}
    for j, p in pts.items():
        st = np.where(np.isnan(p[:, 0]), "m", np.where(p[:, 2] >= MIN_VIS, "o", "e")).astype(object)
        st[~inside[j]] = "m"
        behind = (bar_status != "m") & (np.hypot(p[:, 0] - bar[:, 0], p[:, 1] - bar[:, 1]) < 0.95 * bar[:, 2])
        st[behind & (st != "m")] = "e"
        status[j] = st

    # ---- view: in profile the left and right hips (and shoulders) overlap horizontally
    def sep(j):
        both = inside[j] & in_frame(far[j])
        return float(np.median(np.abs(pts[j][both, 0] - far[j][both, 0]))) / thigh if both.any() else float("nan")
    hip_sep, sh_sep = sep("hip"), sep("shoulder")
    detected = float(np.mean(~np.isnan(P[:, 23, 0])))
    lower_vis = {j: float(np.mean(status[j] == "o")) for j in LOWER}

    return {
        "fps": raw["fps"], "width": W, "height": H, "n": n,
        "side": side, "facing": facing, "side_visibility": vis,
        "scale": {"thigh_px": thigh, "foot_px": foot, "torso_px": torso},
        "points": {j: np.round(pts[j][:, :2], 2).tolist() for j in JOINTS},
        "points_alt": {j: np.round(alt[j], 2).tolist() for j in JOINTS},
        "status": {j: status[j].tolist() for j in JOINTS},
        "bar": np.round(bar, 3).tolist(), "bar_status": bar_status.tolist(), "bar_info": bar_info,
        "checks": {"pose_detected_frac": detected, "hip_sep_ratio": hip_sep, "shoulder_sep_ratio": sh_sep,
                   "observed_frac": lower_vis},
    }
