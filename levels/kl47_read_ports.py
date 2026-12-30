import json,sys,tempfile
from pathlib import Path
from ._kl_common import layout,test_env
from ._app_common import scratch_directory, target,tool,run as run_cmd

CHECKS={"native_read","projection_read","bridge_read","pathos_candidate_only","pathos_requires_auth","pathos_rejects_patient_fields","studio_and_pathos_pages"}

def run(cfg,report):
    loc=layout(cfg)
    pin=cfg["klinik"].get("pinned_fixture_receipt_sha256")
    if not pin:
        report.add("klinik.read_ports","BLOCKED","runtime","An independently verified native receipt digest is required.");return
    if any(not loc[k].exists() for k in ("fixture","index","projection","bridge","pathos_medical","pathos_staging")):
        report.add("klinik.read_ports","BLOCKED","runtime","Pinned external reference files absent.");return
    with scratch_directory(target(cfg),"levelupdiag-klinik-ports-") as td:
        env=test_env(cfg,Path(td))
        env.update({"KLINIK_AUTO_CREATE_SCHEMA":"1","KLINIK_LOCAL_EPISODE_DEMO":"1","KLINIK_PATHOS_WORKSHOP":"1",
            "KLINIK_PUBLIC_INDEX":str(loc["index"]),"KLINIK_REFERENCE_PROJECTION":str(loc["projection"]),
            "KLINIK_CORPUS_BRIDGE_ROOT":str(loc["bridge"]),"KLINIK_KRISTAL_WORKSPACE":str(loc["fixture"]),
            "KLINIK_KRISTAL_RECEIPT_SHA256":pin})
        res=run_cmd(target(cfg),[sys.executable,str(tool(cfg)/"probes/read_ports.py"),str(target(cfg))],timeout=540,env=env)
    try:data=json.loads(res["stdout_tail"].strip().splitlines()[-1])
    except (ValueError,IndexError):data={}
    if not isinstance(data,dict):data={}
    ok=(res["exit_code"]==0 and set(data.get("checks",[]))==CHECKS and data.get("clinical_admission") is False)
    verdict="PASS" if ok else "BLOCKED" if data.get("missing_module") else "INFRA_ERROR" if res["timed_out"] else "FAIL"
    report.add("klinik.read_ports",verdict,"runtime","Fresh local TestClient checks, no clinical decision or reference mutation.",evidence=data if ok else res)
