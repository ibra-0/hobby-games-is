#!/bin/sh
# Launch a fresh rehearsal with the project's existing virtual environment.
set -eu
cd "$(dirname "$0")"
if [ -x .venv/staff/bin/python ]; then
    python_bin=.venv/staff/bin/python
elif [ -x .venv/bin/python ]; then
    python_bin=.venv/bin/python
else
    python_bin=python3
fi
for cmd in initdb pg_ctl npm "$python_bin"; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd. See README.md for setup." >&2; exit 1; }
done
npm run build --prefix frontend
exec "$python_bin" backend/run_demo.py "$@"
