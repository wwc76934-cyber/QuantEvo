#!/bin/bash
# RD-Agent's QlibCondaEnv calls `conda env list`, `conda run -n rdagent4qlib ... env` and
# `conda run -n rdagent4qlib <cmd>`. This image already has Qlib in its single Python,
# so the shim answers the first two and runs the command directly for the third.
# No RD-Agent algorithm code is changed by this.
set -e
if [ "$1" = "env" ] && [ "$2" = "list" ]; then
  echo "# conda environments:"; echo "rdagent4qlib   /usr/local"; exit 0
fi
if [ "$1" = "run" ]; then
  shift
  while [ $# -gt 0 ]; do
    case "$1" in
      -n) shift 2 ;;
      --no-capture-output|--live-stream) shift ;;
      *) break ;;
    esac
  done
  exec "$@"
fi
echo "conda shim: unsupported: $*" >&2
exit 1
