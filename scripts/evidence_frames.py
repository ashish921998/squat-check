"""Evidence images for one finished job.

    python scripts/evidence_frames.py data/jobs/<id> evidence/<name>

Writes <name>_bottoms.jpg (annotated frame at each rep's bottom), and for rep 1, when measured,
<name>_bar.jpg (bar position through the rep against a red line at its start) and <name>_depth.jpg
(close-up of the hip and knee from both pose models, with the estimated top of the kneecap).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

SKILL = Path(__file__).resolve().parent.parent / "skill" / "criteria.yaml"
RED, AMBER, MAGENTA, WHITE = (40, 40, 230), (60, 220, 255), (220, 80, 230), (255, 255, 255)


def frame(path, k):
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, k)
    ok, img = cap.read()
    cap.release()
    return img if ok else None


def label(img, text, y=34, scale=0.9, colour=WHITE):
    cv2.putText(img, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(img, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, scale, colour, 2, cv2.LINE_AA)


def strip(tiles, height=540):
    return np.hstack([cv2.resize(t, (int(t.shape[1] * height / t.shape[0]), height)) for t in tiles])


def main(job, out):
    job, out = Path(job), Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    track = json.loads((job / "track.json").read_text())
    result = json.loads((job / "result.json").read_text())
    reps, fps = result["reps"], track["fps"]

    tiles = []
    for rep in reps:
        img = frame(job / "annotated.mp4", rep["bottom"])
        label(img, f"rep {rep['index']} bottom, {rep['bottom'] / fps:.2f} s" + ("" if rep["trackable"] else " (untrackable)"), y=img.shape[0] - 20)
        tiles.append(img)
    if tiles:
        cv2.imwrite(str(out) + "_bottoms.jpg", strip(tiles[:7], 480), [cv2.IMWRITE_JPEG_QUALITY, 82])

    first = {f["criterion_id"]: f for f in result["findings"] if f["rep"] == 1}
    rep = reps[0] if reps else None
    bar = np.array(track["bar"], float)
    if rep and first.get("bar_over_midfoot", {}).get("measurement", {}).get("value") is not None:
        s, b, e = rep["start"], rep["bottom"], rep["end"]
        x0 = float(np.nanmedian(bar[s:s + max(3, int(0.2 * fps)) + 1, 0]))
        tiles = []
        for k in (s, (s + b) // 2, b, (b + e) // 2, e):
            img = frame(job / "annotated.mp4", k)
            cv2.line(img, (round(x0), 0), (round(x0), img.shape[0]), RED, 2)
            img = cv2.copyMakeBorder(img, 56, 0, 0, 0, cv2.BORDER_CONSTANT)   # caption band above the video's own labels
            label(img, f"{k / fps:.2f} s: bar {track['facing'] * (bar[k, 0] - x0):+.0f} px fwd", y=40, scale=1.0)
            tiles.append(img)
        cv2.imwrite(str(out) + "_bar.jpg", strip(tiles), [cv2.IMWRITE_JPEG_QUALITY, 82])

    if rep and first.get("depth", {}).get("measurement", {}).get("value") is not None:
        b, thigh = rep["bottom"], track["scale"]["thigh_px"]
        img = frame(job / "norm.mp4", b)
        depth = next(c for c in yaml.safe_load(SKILL.read_text())["criteria"] if c["id"] == "depth")
        rise = depth["measure"]["params"]["kneecap_above_knee"] * thigh
        pts, notes = [], []
        for name, src, colour, fill in (("heavy", "points", AMBER, -1), ("full", "points_alt", MAGENTA, 3)):
            hip, knee = (np.array(track[src][j][b], float) for j in ("hip", "knee"))
            cap = knee - (0, rise)
            slope = np.degrees(np.arctan2(hip[1] - cap[1], abs(hip[0] - cap[0])))
            cv2.line(img, tuple(map(round, cap)), tuple(map(round, hip)), colour, 2, cv2.LINE_AA)
            for p in (hip, knee):
                cv2.circle(img, tuple(map(round, p)), 7, colour, fill, cv2.LINE_AA)
            cv2.drawMarker(img, tuple(map(round, cap)), colour, cv2.MARKER_CROSS, 18, 2)
            pts += [hip, knee, cap]
            notes.append((f"{name} model (dots: hip, knee; +: kneecap top): hip {slope:+.1f} deg below, this frame", colour))
        lo, hi = np.min(pts, 0) - thigh * 0.6, np.max(pts, 0) + thigh * 0.6
        crop = cv2.resize(img[max(0, int(lo[1])):int(hi[1]), max(0, int(lo[0])):int(hi[0])], None, fx=2, fy=2)
        band = np.zeros((90, max(crop.shape[1], 760), 3), np.uint8)
        for i, (text, colour) in enumerate(notes):
            label(band, text, y=32 + 38 * i, scale=0.6, colour=colour)
        crop = cv2.copyMakeBorder(crop, 0, 0, 0, band.shape[1] - crop.shape[1], cv2.BORDER_CONSTANT)
        cv2.imwrite(str(out) + "_depth.jpg", np.vstack([band, crop]), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main(*sys.argv[1:3])
