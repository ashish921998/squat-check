#!/usr/bin/env bash
# Download the evidence clips into samples/ with yt-dlp (third-party videos, not committed).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p samples
get() {  # name url
  [ -s "samples/$1.mp4" ] && return
  yt-dlp --no-update -q -f "bv*[vcodec^=avc1][height<=1080]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b" \
    --merge-output-format mp4 -o "samples/$1.%(ext)s" "$2"
}
get common_sample https://youtube.com/shorts/TRvg083BrXY   # the assignment's common sample
get hard_a        https://www.youtube.com/watch?v=pIyS47fA8yk   # difficult: rack upright in front of the legs, plate leaves the frame
get angled_b      https://www.youtube.com/watch?v=-bJIpOq-LWk   # camera about 25-35 degrees off side-on
get rear_c        https://www.youtube.com/watch?v=rrJIyZGlK8c   # unsuitable: mostly rear view, with cuts
ls -l samples
