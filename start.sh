#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if ! python3 -c 'import PySide6' >/dev/null 2>&1; then
    echo 'PySide6 is required. On Fedora run: sudo dnf install python3-pyside6' >&2
    exit 1
fi
exec python3 manager.py "$@"
