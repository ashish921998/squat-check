import importlib
import json
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "common_sample.mp4"
MODELS = Path(__file__).resolve().parent.parent / "models"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQUAT_DATA_DIR", str(tmp_path))
    from app import agent, pipeline, main
    # tests never call the paid API, even when the machine has credentials (.env, ant auth login)
    monkeypatch.setattr(agent, "explain", lambda result, skill: (None, {}, {"used": False, "error": "AI coach off in tests.", "rejected": []}))
    importlib.reload(pipeline)
    importlib.reload(main)
    return TestClient(main.app)


def test_config_states_the_limits(client):
    cfg = client.get("/api/config").json()
    assert cfg["max_seconds"] == 60 and ".mp4" in cfg["formats"]


def test_non_video_upload_is_refused_with_a_message(client):
    r = client.post("/api/jobs", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400 and "video" in r.json()["detail"]


def test_an_oversized_upload_is_refused_before_it_is_saved(client, tmp_path, monkeypatch):
    from app import main
    monkeypatch.setattr(main, "MAX_UPLOAD_MB", 0)
    r = client.post("/api/jobs", files={"file": ("big.mp4", b"x" * 200_000, "video/mp4")})
    assert r.status_code == 413 and "larger than" in r.json()["detail"]
    assert not list(tmp_path.glob("jobs/*"))


def test_unknown_job_is_404(client):
    assert client.get("/api/jobs/doesnotexist").status_code == 404
    assert client.get("/api/jobs/..%2F..%2Fetc").status_code == 404


def finish(client, data, name="clip.mp4", polls=600):
    job = client.post("/api/jobs", files={"file": (name, data, "video/mp4")}).json()
    for _ in range(polls):
        j = client.get(f"/api/jobs/{job['id']}").json()
        if j["status"] in ("done", "failed"):
            return j
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def test_a_file_that_is_not_really_a_video_fails_cleanly(client):
    j = finish(client, b"not a video")
    assert j["status"] == "failed" and "video" in j["error"]


@pytest.mark.skipif(not all((MODELS / f"pose_landmarker_{n}.task").exists() for n in ("full", "heavy")),
                    reason="run scripts/fetch_models.sh first")
def test_a_video_without_a_person_fails_with_the_reason(client, tmp_path):
    clip = tmp_path / "empty.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30", "-t", "3",
                    "-pix_fmt", "yuv420p", str(clip)], check=True)
    j = finish(client, clip.read_bytes())
    assert j["status"] == "failed" and "person" in j["error"]


@pytest.mark.skipif(not SAMPLE.exists(), reason="run scripts/fetch_samples.sh first")
def test_common_sample_end_to_end_then_reassess(client):
    j = finish(client, SAMPLE.read_bytes(), "common_sample.mp4")
    assert j["status"] == "done", j.get("error")
    r = j["result"]
    assert len(r["reps"]) == 2 and r["view"]["class"] == "side"
    assert r["summary"]["text_source"] == "skill" and r["agent"]["error"]      # no key: labelled fallback
    v = client.get(f"/api/jobs/{j['id']}/video", headers={"Range": "bytes=0-99"})
    assert v.status_code == 206 and v.headers["content-type"] == "video/mp4"
    again = client.post(f"/api/jobs/{j['id']}/reassess").json()["result"]
    assert json.dumps(again["counts"]) == json.dumps(r["counts"])
