# The same app as the local launch, packaged for a host such as Railway.
FROM python:3.12-slim-bookworm

# ffmpeg and ffprobe read and write the videos; libgl1 and libglib2.0-0 for OpenCV; libegl1 and libgles2 for MediaPipe; curl for the models.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg curl libgl1 libglib2.0-0 libegl1 libgles2 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# The tests run here so a build only succeeds if ffmpeg, OpenCV and MediaPipe work on Linux. They never call the paid API.
RUN bash scripts/fetch_models.sh && python -m pytest -q tests

ENV PYTHONUNBUFFERED=1
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
