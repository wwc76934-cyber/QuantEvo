#!/bin/bash
# RD-Agent's get_data_folder_intro() builds its factor source data with QTDockerEnv
# (docker-in-docker) when the folders are missing. There is no Docker inside this
# container, so we run the same upstream generate.py with the image's Qlib first and
# place its outputs where FACTOR_CoSTEER expects them. Then start the native loop.
set -euo pipefail
LOOPS="${1:-2}"
TPL=/opt/RD-Agent/rdagent/scenarios/qlib/experiment/factor_data_template
mkdir -p /work/prep && cd /work/prep
cp "$TPL/generate.py" "$TPL/README.md" .
python /opt/qe/generate_qe.py
D=/work/git_ignore_folder
mkdir -p "$D/factor_implementation_source_data" "$D/factor_implementation_source_data_debug"
cp daily_pv_all.h5 "$D/factor_implementation_source_data/daily_pv.h5"
cp README.md "$D/factor_implementation_source_data/README.md"
cp daily_pv_debug.h5 "$D/factor_implementation_source_data_debug/daily_pv.h5"
cp README.md "$D/factor_implementation_source_data_debug/README.md"
sha256sum daily_pv_all.h5 daily_pv_debug.h5 > /work/prep/sha256.txt
cd /work
exec python -m rdagent.app.qlib_rd_loop.factor --loop_n "$LOOPS"
