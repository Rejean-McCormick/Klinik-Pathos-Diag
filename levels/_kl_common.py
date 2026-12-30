"""Klinik data locators, separate from the product checkout ."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from ._app_common import target, isolated_app_env, appcfg


def layout(cfg):
    root=target(cfg).resolve()
    profile=cfg.get("klinik",{})
    def locate(name, default):
        p=Path(profile.get(name,default))
        return (p if p.is_absolute() else root/p).resolve()
    ref=locate("reference_root","../Data/ReferenceData")
    pathos=locate("pathos_root","../Data")
    idx=Path(profile.get("index_relative",""))
    if idx.is_absolute() or ".." in idx.parts or not idx.parts:
        raise ValueError("Invalid relative index locator")
    bridges=Path(appcfg(cfg).get("corpus_bridge_root","corpus-bridges"))
    if bridges.is_absolute() or ".." in bridges.parts:
        raise ValueError("Invalid bridge locator")
    def under(rel):
        rel=Path(rel)
        if rel.is_absolute() or ".." in rel.parts or not rel.parts:
            raise ValueError("Invalid reference locator")
        p=(ref/rel).resolve()
        if not p.is_relative_to(ref):
            raise ValueError("Reference locator escapes configured root")
        return p
    return {
        "reference":ref,"medical_root":under(profile.get("medical_relative","Klinik-Donnees")),
        "index":under(idx),"projection":under("reference-projection.sqlite"),
        "bridge":under(bridges),"fixture":under(profile.get("fixture_relative","Kristal-Klinik-Synthetic")),
        "pathos_root":pathos,"pathos_medical":pathos/"Pathos-Medical-02",
        "pathos_staging":pathos/"Pathos-Staging-01",
        "framework":locate("framework_root","../../Kristal/Kristal-Framework"),
        "pack":locate("pack_root","../../Kristal/Kristal-Integration-Pack")
    }


def test_env(cfg,scratch):
    env=isolated_app_env(target(cfg),scratch)
    loc=layout(cfg)
    env.update({key:str(loc[name]) for key,name in (
        ("PATHOS_MEDICAL_ROOT","pathos_medical"),("PATHOS_STAGING_ROOT","pathos_staging"),
        ("PATHOS_FRAMEWORK_ROOT","framework"),("PATHOS_PACK_ROOT","pack")
    )})
    pin=cfg.get("klinik",{}).get("pinned_fixture_receipt_sha256")
    receipt=loc["fixture"]/"derived/klinik/receipt.json"
    if pin and receipt.is_file():
        from ._app_common import sha256
        if sha256(receipt)==pin:
            env.update(KLINIK_TEST_NATIVE_WORKSPACE=str(loc["fixture"]), KLINIK_TEST_NATIVE_RECEIPT_SHA256=pin)
    return env


def junit_counts(path):
    root=ET.parse(path).getroot()
    suites=[root] if root.tag=="testsuite" else list(root.iter("testsuite"))
    if not suites:
        raise ValueError("Missing JUnit suites")
    return {key:sum(int(s.get(key,"0")) for s in suites) for key in ("tests","failures","errors","skipped")}


def pytest_success_summary(output):
    """Read the pytest terminal result, without interpreting warnings or test output as counts.

    Pytest 9 emits one final summary with parent tests and, separately, subtests.
    A malformed or ambiguous summary cannot justify a larger JUnit count.
    """
    if not output:
        return None
    clean=re.sub(r"\x1b\[[0-9;]*m","",output)
    for line in reversed(clean.splitlines()):
        line=line.strip().strip("=").strip()
        match=re.fullmatch(r"(.+?) in \d+(?:\.\d+)?s(?: \([^)]*\))?",line)
        if not match:
            continue
        parts=match.group(1).split(", ")
        counts={}
        for part in parts:
            term=re.fullmatch(r"(\d+) (passed|subtests? passed|warnings?)",part)
            if not term:
                return None
            key=term.group(2)
            if key.startswith("subtest"): key="subtests_passed"
            elif key.startswith("warning"): key="warnings"
            if key in counts:
                return None
            counts[key]=int(term.group(1))
        if "passed" not in counts:
            return None
        return {"passed":counts["passed"],"subtests_passed":counts.get("subtests_passed",0),
                "warnings":counts.get("warnings",0)}
    return None


def test_outcome(counts,expected,output=None):
    if counts["failures"] or counts["errors"]:
        return "FAIL"
    if counts["skipped"]:
        return "BLOCKED"
    summary=pytest_success_summary(output)
    if summary is None:
        # Earlier pytest versions, or no parsed summary: retain original strict gate.
        return "PASS" if counts["tests"]==expected else "FAIL"
    if summary["passed"]!=expected:
        return "FAIL"
    # Old JUnit producers may serialize only parents; pytest 9 can include
    # every successful subtest in the total. Never silently subtract an
    # unexplained discrepancy or change the pinned parent test inventory.
    return "PASS" if counts["tests"] in {expected,expected+summary["subtests_passed"]} else "FAIL"
