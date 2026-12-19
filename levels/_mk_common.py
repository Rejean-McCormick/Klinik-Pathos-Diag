from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 compatibility
    import tomli as tomllib

from levelupdiag_core.commands import run_command


def target(cfg) -> Path:
    return Path(cfg["_target_root"])


def tool(cfg) -> Path:
    return Path(cfg["_tool_root"])


def mkcfg(cfg) -> dict:
    return cfg.get("medikristal", {})


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def python_env(root: Path, extra: dict | None = None) -> dict:
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("MEDIKRISTAL_", "KLINIK_", "PATHOS_", "PYTEST_", "GIT_")) and k.upper() not in {"PYTHONHOME","PYTHONOPTIMIZE","PYTHONPATH","VIRTUAL_ENV","COVERAGE_FILE","COVERAGE_PROCESS_START"}}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    # Isolate MediKristal campaigns from unrelated globally installed pytest
    # plugins; pytest-cov is loaded explicitly in the coverage campaign.
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONPATH"] = str(root / "backend") + os.pathsep + str(root)
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    return env


def frontend_assets(expected: dict) -> tuple[str, ...]:
    base = ("index.html", "app.js", "styles.css")
    if expected.get("require_studio"):
        base += ("studio.html", "studio.js", "studio.css")
    if not expected.get("require_unified_episode"):
        return base
    return (*base, "episode.html", "episodes.js", "episodes.css",
            "intake.html", "intake.js", "intake-catalog.json", *expected.get("additional_frontend_assets", []))


def isolated_app_env(root: Path, scratch: Path) -> dict:
    blobs = scratch / "blobs"
    blobs.mkdir(exist_ok=True)
    return python_env(root, {
        "MEDIKRISTAL_DATABASE_URL": f"sqlite+pysqlite:///{(scratch / 'isolated.db').as_posix()}",
        "MEDIKRISTAL_BLOB_DIR": str(blobs),
        "MEDIKRISTAL_ENV": "test",
        "MEDIKRISTAL_ALLOW_TEST_TOKEN": "1",
        "MEDIKRISTAL_AUTH_SECRET": "x" * 64,
        "MEDIKRISTAL_LOCAL_EPISODE_DEMO": "0",
        "MEDIKRISTAL_AUTO_CREATE_SCHEMA": "0",
        "KLINIK_PATHOS_WORKSHOP": "0",
        "PYTHONNOUSERSITE": "1",
        "MEDIKRISTAL_PUBLIC_INDEX": "",
        "MEDIKRISTAL_REFERENCE_PROJECTION": "",
        "MEDIKRISTAL_CORPUS_BRIDGE_ROOT": "",
        "MEDIKRISTAL_KRISTAL_WORKSPACE": "",
        "MEDIKRISTAL_KRISTAL_RECEIPT_SHA256": "",
        "MEDIKRISTAL_CONTRACT_DIR": str(root / "contracts"),
        "MEDIKRISTAL_FRONTEND_DIR": str(root / "frontend"),
        "TMPDIR": str(scratch), "TEMP": str(scratch), "TMP": str(scratch),
    })


def operation_map(openapi: dict) -> dict[str, tuple[str, str, dict]]:
    out = {}
    for path, methods in openapi.get("paths", {}).items():
        for method, op in methods.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            op_id = op.get("operationId")
            if op_id:
                out[op_id] = (method.upper(), path, op)
    return out


def scratch_directory(root: Path, prefix: str):
    """Do not create scratch under the target, even with inherited TEMP/TMP paths."""
    root=root.resolve()
    base=Path(tempfile.gettempdir()).resolve()
    if base==root or base.is_relative_to(root):
        base=root.parent
    return tempfile.TemporaryDirectory(prefix=prefix,dir=str(base))


def copy_target_to_temp(root: Path):
    # KL12 has already checked the complete source manifest. Copy only declared
    # source files (including pinned native observations), never .local databases.
    holder=scratch_directory(root,"levelupdiag-klinik-copy-")
    dst=Path(holder.name)/"Klinik"
    dst.mkdir()
    try:
        manifest=read_json(root/"manifest.json")
        for row in manifest["files"]:
            rel=Path(row["path"])
            src=root/rel
            if rel.is_absolute() or ".." in rel.parts or not src.resolve().is_relative_to(root.resolve()) or src.is_symlink():
                raise ValueError("Unsafe manifest member")
            out=dst/rel
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,out)
        shutil.copy2(root/"manifest.json",dst/"manifest.json")
    except Exception:
        holder.cleanup()
        raise
    return holder,dst


def run(root: Path, argv: list[str], *, cwd: Path | None = None, timeout: int = 180, env: dict | None = None):
    return run_command(
        argv,
        cwd=cwd or root,
        timeout_seconds=timeout,
        capture_limit_kb=256,
        env=env or python_env(root),
        redact_output=True,
    )


def parse_project(root: Path) -> dict:
    return tomllib.loads((root / "backend" / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def parse_pinned_requirements(path: Path) -> list[tuple[str, str]]:
    items = []
    rx = re.compile(r"^([A-Za-z0-9_.-]+)(?:\[[^]]+\])?==([^\s;]+)$")
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = rx.fullmatch(line)
        if not m:
            raise ValueError(f"un-pinned or unsupported requirement: {line}")
        items.append((re.sub(r"[-_.]+", "-", m.group(1)).lower(), m.group(2)))
    return items


def text_claims(text: str, pattern: str) -> list[int]:
    return [int(x) for x in re.findall(pattern, text, flags=re.IGNORECASE)]
