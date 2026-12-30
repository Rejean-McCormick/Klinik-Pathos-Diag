#!/usr/bin/env sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "${KLINIK_PYTHON:-python3}" -B "$here/levelupdiag.py" --target "${1:-$here/../Klinik}" run "${2:-release}"
