"""Check the independently installed application interpreter; never install dependencies."""
import importlib.metadata as md
import sys
from pathlib import Path
from ._mk_common import parse_pinned_requirements,target,run as run_cmd

def run(cfg,report):
    wrong=[]; absent=[]
    for name,expected in parse_pinned_requirements(target(cfg)/"backend/requirements.lock"):
        try:
            actual=md.version(name)
        except md.PackageNotFoundError:
            absent.append(name);continue
        if actual!=expected:wrong.append({"name":name,"expected":expected,"actual":actual})
        if name=="psycopg":
            try:
                b=md.version("psycopg-binary")
                if b!=expected:wrong.append({"name":"psycopg-binary","expected":expected,"actual":b})
            except md.PackageNotFoundError:absent.append("psycopg-binary")
    for name in ("pytest","httpx"):
        try:md.version(name)
        except md.PackageNotFoundError:absent.append(name)
    report.add("klinik.runtime.lock","FAIL" if wrong else "BLOCKED" if absent else "PASS","environment",
        "Installed direct lock and required application test dependencies.",
        evidence={"different_versions":wrong,"missing":absent})
    path=str(Path(sys.executable).resolve())
    old=any("medikristal" in str(x).lower() for x in (sys.executable,sys.prefix,sys.base_prefix))
    ver=sys.version_info >= (3,12)
    standalone=sys.prefix!=sys.base_prefix and not old and ver
    report.add("klinik.runtime.independent","PASS" if standalone else "BLOCKED","environment",
        "Use the independent Klinik Python 3.12+ virtual environment; do not reuse the old MediKristal venv.",
        evidence={"executable":path,"prefix":sys.prefix,"base_prefix":sys.base_prefix,"python":sys.version.split()[0]})

    result=run_cmd(target(cfg),[sys.executable,"-m","pip","check"],timeout=60)
    report.add("klinik.runtime.dependency_consistency","PASS" if result["exit_code"]==0 and not result["timed_out"] else "BLOCKED" if "No module named pip" in result["stderr_tail"] else "FAIL","environment","Installed package dependency consistency (pip check; no network).",evidence=result)
