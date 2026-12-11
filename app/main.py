"""HTTP API and the single-page app. Run: uvicorn app.main:app --port 8000"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import pipeline, rules, video

STATIC = Path(__file__).resolve().parent / "static"
ENV_FILE = STATIC.parent.parent / ".env"
if ENV_FILE.exists():   # KEY=VALUE lines, e.g. ANTHROPIC_API_KEY; a variable already set in the shell wins
    for line in ENV_FILE.read_text().splitlines():
        key, sep, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        if sep and key and value.strip() and not key.startswith("#"):
            os.environ.setdefault(key, value.strip().strip("\"'"))
MAX_UPLOAD_MB = 300
FORMATS = (".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv")

app = FastAPI(title="Squat check")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
worker = ThreadPoolExecutor(max_workers=1)   # one video at a time: pose tracking already uses the CPU fully
pipeline.DATA.mkdir(parents=True, exist_ok=True)
pipeline.mark_interrupted()


@app.middleware("http")
async def limit_upload(request: Request, call_next):
    """Refuse an oversized upload from its declared length, before any of it is written to disk."""
    if request.method == "POST" and request.url.path == "/api/jobs":
        length = request.headers.get("content-length", "")
        if not length.isdigit():
            return JSONResponse({"detail": "The upload must state its size."}, status_code=411)
        if int(length) > MAX_UPLOAD_MB * 1024 * 1024 + 64 * 1024:   # 64 KB for the form's own fields
            return JSONResponse({"detail": f"The file is larger than {MAX_UPLOAD_MB} MB. Please trim or compress it."}, status_code=413)
    return await call_next(request)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/config")
def config():
    """Limits and recording requirements, from the same constants the pipeline enforces."""
    return {"formats": list(FORMATS), "max_upload_mb": MAX_UPLOAD_MB,
            "min_seconds": video.MIN_SECONDS, "max_seconds": video.MAX_SECONDS}


@app.post("/api/jobs")
async def create_job(file: UploadFile):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in FORMATS:
        raise HTTPException(400, f"Please upload a video file ({', '.join(FORMATS)}).")
    job_id, d = pipeline.create(file.filename)
    size, limit = 0, MAX_UPLOAD_MB * 1024 * 1024
    with open(d / f"input{ext}", "wb") as out:
        while chunk := await file.read(1 << 20):
            size += len(chunk)
            if size > limit:
                out.close()
                (d / f"input{ext}").unlink()
                pipeline.update(d, status="failed", stage="failed", error=f"The file is larger than {MAX_UPLOAD_MB} MB.")
                raise HTTPException(413, f"The file is larger than {MAX_UPLOAD_MB} MB. Please trim or compress it.")
            out.write(chunk)
    worker.submit(pipeline.run, d)
    return {"id": job_id}


def _dir(job_id):
    try:
        return pipeline.job_dir(job_id)
    except FileNotFoundError:
        raise HTTPException(404, "No such analysis.") from None


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    d = _dir(job_id)
    job = pipeline.read_job(d)
    if (d / "result.json").exists():
        job["result"] = json.loads((d / "result.json").read_text())
    return job


@app.get("/api/jobs/{job_id}/video")
def get_video(job_id: str):
    f = _dir(job_id) / "annotated.mp4"
    if not f.exists():
        raise HTTPException(404, "The annotated video is not ready yet.")
    return FileResponse(f, media_type="video/mp4")


@app.post("/api/jobs/{job_id}/reassess")
def reassess(job_id: str):
    """Re-run measurement, verdicts and the agent on the cached track with the skill as it is on disk now."""
    d = _dir(job_id)
    if not (d / "track.json").exists():
        raise HTTPException(409, "This video has not been tracked yet.")
    try:
        pipeline.assess(d)
    except rules.SkillError as e:
        raise HTTPException(422, str(e)) from None
    return get_job(job_id)


@app.get("/api/skill")
def get_skill():
    try:
        s = rules.load_skill()
    except rules.SkillError as e:
        raise HTTPException(422, str(e)) from None
    return {k: v for k, v in s.items() if not k.startswith("_")} | {"hash": s["_hash"]}


@app.exception_handler(Exception)
async def unexpected(request: Request, exc: Exception):
    return JSONResponse({"detail": "Unexpected server error."}, status_code=500)
