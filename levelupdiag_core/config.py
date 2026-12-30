from __future__ import annotations

import copy
import re
from pathlib import Path
from .util import read_json

class ConfigError(RuntimeError):
    pass


def _merge(base, overlay):
    out = copy.deepcopy(base)
    for k, v in overlay.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(tool_root: Path, target_override=None):
    base_path = tool_root / "levelupdiag.config.json"
    if not base_path.exists():
        raise ConfigError(f"Missing configuration: {base_path}")
    cfg = read_json(base_path)
    local = tool_root / "levelupdiag.config.local.json"
    if local.exists():
        overlay=read_json(local)
        if cfg.get("klinik"):
            allowed={"schema","target_repo_root","klinik","execution","application"}
            locators={"reference_root","pathos_root","framework_root","pack_root","medical_relative","fixture_relative","index_relative","source_snapshot_roots","pinned_fixture_receipt_sha256"}
            if not set(overlay)<=allowed or not set(overlay.get("klinik",{}))<=locators or not set(overlay.get("execution",{}))<={"max_parallel"}:
                raise ConfigError("Local Klinik config may change only locators, unconfigured native pins and max_parallel")
            if set(overlay.get("application",{}))-{"expected_bridge_receipts"}:
                raise ConfigError("Application thresholds and source pins are immutable")
            pin=overlay.get("klinik",{}).get("pinned_fixture_receipt_sha256")
            if "pinned_fixture_receipt_sha256" in overlay.get("klinik",{}):
                existing=cfg["klinik"].get("pinned_fixture_receipt_sha256")
                if (existing is not None and pin!=existing) or (pin is not None and not (isinstance(pin,str) and re.fullmatch(r"[0-9a-f]{64}",pin))):
                    raise ConfigError("Invalid or changed native fixture receipt pin")
            if "expected_bridge_receipts" in overlay.get("application",{}):
                pins=overlay["application"]["expected_bridge_receipts"]
                existing=cfg["application"].get("expected_bridge_receipts")
                if existing is not None and pins!=existing:
                    raise ConfigError("Bridge pins cannot change")
                sources=set(cfg["application"]["expected_bridge_counts"])
                if not isinstance(pins,dict) or set(pins)!=sources or any(not isinstance(v,dict) or set(v)!={"commitment","snapshot_sha256"} or not isinstance(v["commitment"],str) or not re.fullmatch(r"sha256:[0-9a-f]{64}",v["commitment"]) or not isinstance(v["snapshot_sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",v["snapshot_sha256"]) for v in pins.values()):
                    raise ConfigError("Exact commitment and snapshot SHA-256 pins for all five bridges are required")
        cfg = _merge(cfg,overlay)
    if cfg.get("schema") != "levelupdiag.config.v2":
        raise ConfigError("Unsupported config schema")

    target_value = target_override or cfg.get("target_repo_root", "auto")
    if str(target_value).lower() == "auto":
        target = tool_root.parent
    else:
        p = Path(target_value).expanduser()
        target = p if p.is_absolute() else (tool_root / p)
    target = target.resolve(strict=False)
    if not target.exists() or not target.is_dir():
        raise ConfigError(f"Target repository root is not a directory: {target}")
    cfg["_tool_root"] = str(tool_root.resolve())
    cfg["_target_root"] = str(target)
    control = Path(cfg.get("control_dir", ".levelupdiag"))
    if control.is_absolute():
        raise ConfigError("control_dir must be relative to target_repo_root")
    cfg["_control_root"] = str((target / control).resolve(strict=False))
    if not Path(cfg["_control_root"]).is_relative_to(target):
        raise ConfigError("control_dir escapes target_repo_root")
    return cfg
