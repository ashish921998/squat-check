"""ffmpeg helpers: probe, normalise an upload, and encode annotated frames to browser-safe H.264."""
import json
import subprocess
from fractions import Fraction

MAX_SECONDS = 60
MIN_SECONDS = 1.5
MAX_FPS = 30
MAX_SIDE = 1280


class VideoError(Exception):
    """A problem with the uploaded file that the user can fix."""


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True)
    info = json.loads(out.stdout or "{}")
    if out.returncode or not info.get("streams"):
        raise VideoError("We couldn't read a video stream from this file. Try an MP4 or MOV straight from your phone.")
    s = info["streams"][0]
    fps = float(Fraction(s.get("avg_frame_rate") or "0/1")) if s.get("avg_frame_rate") not in (None, "0/0") else 0.0
    return {"width": s["width"], "height": s["height"], "fps": fps,
            "duration": float(info.get("format", {}).get("duration") or 0)}


def normalise(src, dst):
    """Re-encode to H.264, at most 30 fps and 1280 px on the long side, rotation applied, audio dropped."""
    p = probe(src)
    if p["duration"] > MAX_SECONDS + 0.5:
        raise VideoError(f"This clip is {p['duration']:.0f} s long. Please trim it to {MAX_SECONDS} s or less.")
    if p["duration"] < MIN_SECONDS:
        raise VideoError("This clip is too short to contain a squat. Please upload at least one full rep.")
    filters = []
    if p["fps"] > MAX_FPS + 0.5:
        filters.append(f"fps={MAX_FPS}")
    # applied after ffmpeg's autorotate, so iw/ih are the displayed size
    filters.append(f"scale='if(gte(iw,ih),min({MAX_SIDE},iw),-2)':'if(gte(iw,ih),-2,min({MAX_SIDE},ih))'")
    run = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf", ",".join(filters),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(dst)],
        capture_output=True, text=True)
    if run.returncode:
        raise VideoError("We couldn't decode this video. Try exporting it as MP4 (H.264).")
    return probe(dst)


class H264Writer:
    """Pipe BGR frames into ffmpeg; output plays in every browser and supports seeking."""

    def __init__(self, path, width, height, fps):
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}",
             "-r", f"{fps:.6f}", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, frame):
        self.proc.stdin.write(frame.tobytes())

    def close(self):
        self.proc.stdin.close()
        err = self.proc.stderr.read().decode()
        if self.proc.wait():
            raise RuntimeError(f"ffmpeg failed while writing the annotated video: {err[-400:]}")
