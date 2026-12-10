#!/usr/bin/env bash
# Download the two MediaPipe pose models into models/ (about 40 MB in total).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models
base=https://storage.googleapis.com/mediapipe-models/pose_landmarker
for m in heavy full; do
  f="models/pose_landmarker_${m}.task"
  [ -s "$f" ] || curl -fL --retry 3 -o "$f" "$base/pose_landmarker_${m}/float16/latest/pose_landmarker_${m}.task"
done
ls -l models
