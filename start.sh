#!/bin/sh
set -eu
cd "$(dirname "$0")"
unset PYTHONPATH
export PYTHONUTF8=1
if ! python3 -c 'import sys; sys.exit(sys.version_info[:2] < (3, 10))' 2>/dev/null; then
    echo 'Tela Workspace requires Python 3.10+ and python3-venv.' >&2
    exit 1
fi
exec python3 -X utf8 -B ui/launch.py "$@"
