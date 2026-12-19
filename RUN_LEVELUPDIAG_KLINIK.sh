#!/usr/bin/env sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "${KLINIK_PYTHON:-python3}" -B "$here/levelupdiag.py" --target "${1:-$here/../Consolidation-2.9/Klinik-2.9.1}" run "${2:-release}"
