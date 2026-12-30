import json,re,sys,shutil
from ._app_common import target,tool,run as run_cmd

def run(cfg,report):
    root=target(cfg)
    try:
        outcome=run_cmd(root,[sys.executable,str(tool(cfg)/"probes/konstellation.py"),str(root)],timeout=75)
        raw=(outcome.get("stdout_tail") or "").strip().splitlines()
        evidence=json.loads(raw[-1]) if raw else {}
        ok=outcome["exit_code"]==0 and set(evidence.get("checks",[]))=={"pruning_monotone","correction_reopens","unknown_abstains","synthetic_probabilities_only","resource_independence"}
        verdict="PASS" if ok else "BLOCKED" if evidence.get("missing_module") else "INFRA_ERROR" if outcome["timed_out"] else "FAIL"
        report.add("klinik.konstellation.behavior",verdict,"runtime","Independent synthetic Konstellation projection checks.",evidence=evidence if ok else outcome)
    except (OSError,ValueError,TypeError) as exc:
        report.add("klinik.konstellation.behavior","BLOCKED","runtime","Cannot execute independent projection probe.",evidence=str(exc))
    if not shutil.which("node"):
        report.add("klinik.konstellation.visual","BLOCKED","runtime","Node.js unavailable.");return
    x=run_cmd(root,["node","--test",str(root/"tests/test_pathos_visual_projection.mjs")],timeout=75)
    output=x["stdout_tail"]+"\n"+x["stderr_tail"]
    def count(label): 
        m=re.search(r"\b"+label+r"\s+(\d+)\s*$",output,re.M)
        return int(m.group(1)) if m else None
    ok=(x["exit_code"]==0 and not x["timed_out"] and count("tests")==6 and count("pass")==6 and count("fail")==0 and count("skipped")==0)
    report.add("klinik.konstellation.visual","PASS" if ok else "FAIL","runtime","Native visual projection JavaScript tests (six required).",evidence=x)
