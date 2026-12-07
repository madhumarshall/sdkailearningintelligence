#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$root"

python_cmd=""
if [ -x ".venv-windows/Scripts/python.exe" ]; then
    python_cmd=".venv-windows/Scripts/python.exe"
elif [ -x ".venv-unix/bin/python" ]; then
    python_cmd=".venv-unix/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    python_cmd="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
    python_cmd="$(command -v python)"
else
    echo "Python 3.12 or newer is required." >&2
    exit 1
fi

"$python_cmd" -c 'import sys; assert sys.version_info >= (3, 12)'
exec "$python_cmd" runManuallyUi.py "$@"
