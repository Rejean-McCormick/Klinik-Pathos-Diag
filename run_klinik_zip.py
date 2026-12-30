#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import stat
from pathlib import PurePosixPath
import tempfile
import zipfile
from pathlib import Path

from levelupdiag_core.runner import run_campaign
from levels._app_common import scratch_directory


def safe_extract(archive: Path, destination: Path) -> None:
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        seen=set()
        if len(zf.infolist())>20000 or sum(m.file_size for m in zf.infolist())>1024**3:
            raise SystemExit("Archive exceeds the source-only bound")
        for member in zf.infolist():
            rel=PurePosixPath(member.filename)
            candidate=(destination/member.filename).resolve(strict=False)
            key=member.filename.rstrip("/").casefold()
            if (not candidate.is_relative_to(root) or rel.is_absolute() or ".." in rel.parts or "\\" in member.filename
                or any(":" in part for part in rel.parts) or key in seen or stat.S_ISLNK(member.external_attr>>16)):
                raise SystemExit(f"Unsafe ZIP path: {member.filename}")
            seen.add(key)
        zf.extractall(destination)


def find_target(extracted: Path) -> Path:
    candidates = []
    for path in [extracted, *[p for p in extracted.rglob('*') if p.is_dir()]]:
        if (path / 'backend/pyproject.toml').is_file() and (path / 'contracts/openapi.json').is_file():
            from levels._app_common import parse_project
            try:
                if parse_project(path).get("name")=="klinik":
                    candidates.append(path)
            except (ValueError, KeyError, OSError):
                continue
    if len(candidates) != 1:
        raise SystemExit(f"Expected one Klinik repository in ZIP; found {len(candidates)}")
    return candidates[0]


def main() -> int:
    parser = argparse.ArgumentParser(description='Run LevelUpDiag-Klinik against a delivery ZIP without modifying the archive.')
    parser.add_argument('archive', type=Path)
    parser.add_argument('campaign', nargs='?', default='release', choices=['baseline','software','delivery','corpus','release','deep'])
    parser.add_argument('--output', type=Path, default=Path('levelupdiag_zip_runs'))
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--fail-fast', action='store_true')
    args = parser.parse_args()
    archive = args.archive.resolve()
    if not archive.is_file():
        raise SystemExit(f"Archive not found: {archive}")
    tool_root = Path(__file__).resolve().parent
    with scratch_directory(tool_root,'levelupdiag-klinik-zip-') as td:
        extracted = Path(td) / 'extracted'; extracted.mkdir()
        safe_extract(archive, extracted)
        target = find_target(extracted)
        summary, code, run_root = run_campaign(tool_root, args.campaign, target_override=str(target), jobs=args.jobs, fail_fast=args.fail_fast)
        out = args.output.resolve() / f"{archive.stem}-{summary['run_id']}"
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(run_root, out)
        print(f"LevelUpDiag-Klinik {args.campaign}: {summary['verdict']}")
        print(f"Evidence: {out / 'summary.json'}")
        return code


if __name__ == '__main__':
    raise SystemExit(main())
