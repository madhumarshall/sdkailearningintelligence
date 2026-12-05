#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$root"

case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
        venv=".venv-windows"
        venv_python="$venv/Scripts/python.exe"
        windows=1
        ;;
    *)
        venv=".venv-unix"
        venv_python="$venv/bin/python"
        windows=0
        ;;
esac

if [ ! -f pyproject.toml ] || [ ! -d src/sdkaiintelligence ]; then
    echo "Academy project files are missing beside run.sh." >&2
    exit 1
fi

if [ ! -d "$venv" ]; then
    python_cmd=()
    if [ "$windows" = 1 ] && command -v py >/dev/null 2>&1; then
        if py -3.12 -c 'import sys; assert sys.version_info >= (3, 12)' >/dev/null 2>&1; then
            python_cmd=(py -3.12)
        elif py -3 -c 'import sys; assert sys.version_info >= (3, 12)' >/dev/null 2>&1; then
            python_cmd=(py -3)
        fi
    fi
    if [ "${#python_cmd[@]}" -eq 0 ]; then
        for candidate in python3 python; do
            if command -v "$candidate" >/dev/null 2>&1 &&
                "$candidate" -c 'import sys; assert sys.version_info >= (3, 12)' >/dev/null 2>&1; then
                python_cmd=("$candidate")
                break
            fi
        done
    fi
    if [ "${#python_cmd[@]}" -eq 0 ]; then
        echo "Python 3.12 or newer is required to create the virtual environment." >&2
        echo "Install Python first, then run bash run.sh again." >&2
        exit 1
    fi
    echo "Creating project virtual environment: $venv"
    if ! "${python_cmd[@]}" -m venv --without-pip "$venv"; then
        echo "Could not create $venv. On Ubuntu, install the matching Python venv package." >&2
        exit 1
    fi
fi

if [ ! -f "$venv_python" ] ||
    ! "$venv_python" -c 'import sys; assert sys.version_info >= (3, 12)' >/dev/null 2>&1; then
    echo "The existing $venv is not usable. Recreate it for this machine and run again." >&2
    exit 1
fi

export PYTHONPATH=src
if [ "$#" -eq 1 ] && [ "$1" = test ]; then
    exec "$venv_python" -m unittest discover -s tests -v
fi
if [ "$#" -eq 0 ]; then
    set -- interactive
fi
if [ "$windows" = 1 ] && [ -t 0 ] && [ -t 1 ] &&
    command -v winpty >/dev/null 2>&1; then
    exec winpty "$venv_python" -m sdkaiintelligence.cli "$@"
fi
exec "$venv_python" -m sdkaiintelligence.cli "$@"
