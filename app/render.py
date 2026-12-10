"""Draw the track onto the video: body points, bar path, mid-foot line, rep counter.

The video shows tracking only, never verdicts, so a skill change never needs a re-render.
Observed points are filled; estimated points are hollow; missing points are not drawn.
"""
import cv2
import numpy as np

from app.analysis import Track, find_reps
from app.video import H264Writer

CHAIN = ("shoulder", "hip", "knee", "ankle", "heel", "toe")
BODY = (60, 220, 255)       # BGR amber
BAR_SEEN = (255, 200, 0)    # cyan-blue
BAR_EST = (200, 150, 90)
MIDFOOT = (120, 255, 120)
WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def _text(img, s, org, scale, color=WHITE):
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, BLACK, max(2, int(scale * 5)), cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, max(1, int(scale * 2)), cv2.LINE_AA)


def _point(img, p, status, r, color):
    if status == "m" or not np.isfinite(p).all():
        return
    c = (int(p[0]), int(p[1]))
    if status == "o":
        cv2.circle(img, c, r, color, -1, cv2.LINE_AA)
        cv2.circle(img, c, r, BLACK, 1, cv2.LINE_AA)
    else:
        cv2.circle(img, c, r, color, max(2, r // 3), cv2.LINE_AA)


def render(norm_path, track_json, out_path, progress=None):
    t = Track(track_json)
    reps, _ = find_reps(t)
    cap = cv2.VideoCapture(str(norm_path))
    W, H = track_json["width"], track_json["height"]
    u = max(W, H) / 1000            # drawing unit
    r_pt, lw, fs = max(4, int(6 * u)), max(2, int(3 * u)), 0.55 * u
    writer = H264Writer(out_path, W, H, t.fps)
    trail = []                      # (x, y, status) of the bar so far
    try:
        for k in range(t.n):
            ok, img = cap.read()
            if not ok:
                break
            # bar path so far
            bx, by, br, _ = t.bar[k]
            trail.append((bx, by, t.bar_st[k]))
            for (x0, y0, s0), (x1, y1, s1) in zip(trail, trail[1:]):
                if "m" in (s0, s1) or not np.isfinite([x0, y0, x1, y1]).all():
                    continue
                cv2.line(img, (int(x0), int(y0)), (int(x1), int(y1)), BAR_SEEN if s1 == "o" else BAR_EST, lw, cv2.LINE_AA)
            if t.bar_st[k] != "m" and np.isfinite([bx, by, br]).all():
                cv2.circle(img, (int(bx), int(by)), int(br), BAR_SEEN if t.bar_st[k] == "o" else BAR_EST, max(1, lw // 2), cv2.LINE_AA)
                _point(img, np.array([bx, by]), t.bar_st[k], r_pt + 2, BAR_SEEN)
            # mid-foot reference line
            if t.S["heel"][k] != "m" and t.S["toe"][k] != "m":
                mx = int((t.P["heel"][k, 0] + t.P["toe"][k, 0]) / 2)
                fy = int(max(t.P["heel"][k, 1], t.P["toe"][k, 1]))
                for y in range(fy, max(0, fy - int(0.9 * H)), -int(24 * u)):
                    cv2.line(img, (mx, y), (mx, max(0, y - int(12 * u))), MIDFOOT, max(1, lw // 2), cv2.LINE_AA)
            # body chain (near side)
            for a, b in zip(CHAIN, CHAIN[1:]):
                pa, pb = t.P[a][k], t.P[b][k]
                if "m" in (t.S[a][k], t.S[b][k]) or not np.isfinite([*pa, *pb]).all():
                    continue
                dashed = "e" in (t.S[a][k], t.S[b][k])
                cv2.line(img, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), BODY, max(1, lw // 2) if dashed else lw, cv2.LINE_AA)
            for j in CHAIN:
                _point(img, t.P[j][k], t.S[j][k], r_pt, BODY)
            # rep counter and bottom marker
            cur = next((r for r in reps if r["start"] <= k <= r["end"]), None)
            y0 = int(40 * u)
            if cur:
                _text(img, f"Rep {cur['index']} of {len(reps)}" + ("" if cur["trackable"] else " (tracking unreliable)"), (int(20 * u), y0), fs * 1.3)
                if abs(k - cur["bottom"]) <= int(0.25 * t.fps):
                    _text(img, "BOTTOM", (int(20 * u), y0 + int(45 * u)), fs * 1.3, (80, 80, 255))
            _text(img, f"{k / t.fps:5.2f} s", (int(20 * u), H - int(20 * u)), fs)
            # legend
            lx, ly = W - int(170 * u), int(35 * u)
            _point(img, np.array([lx, ly]), "o", r_pt, BODY); _text(img, "observed", (lx + int(15 * u), ly + int(6 * u)), fs)
            _point(img, np.array([lx, ly + int(28 * u)]), "e", r_pt, BODY); _text(img, "estimated", (lx + int(15 * u), ly + int(34 * u)), fs)
            cv2.line(img, (lx - int(8 * u), ly + int(56 * u)), (lx + int(8 * u), ly + int(56 * u)), BAR_SEEN, lw)
            _text(img, "bar path", (lx + int(15 * u), ly + int(62 * u)), fs)
            writer.write(img)
            if progress and k % 15 == 0:
                progress(k / t.n)
    finally:
        cap.release()
        writer.close()
