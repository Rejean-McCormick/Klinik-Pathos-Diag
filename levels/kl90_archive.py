"""Non-destructive verification of the copied checkout ledger and every nested Git repo."""
from pathlib import Path
import json,shutil
from ._kl_common import layout
from ._mk_common import target,read_json,sha256,run as run_cmd

def run(cfg,report):
    root=target(cfg); loc=layout(cfg); archive=loc["archive"]
    reports=root.parent/"Rapports"
    observed=[]
    for p in sorted(reports.glob("*/consolidation-status.json"),reverse=True):
        d=read_json(p)
        if d.get("steps",{}).get("verified_copies")=="PASS" and (p.parent/"verified-copy.jsonl").is_file():
            observed.append(p)
    if not archive.is_dir() or not observed:
        report.add("klinik.archive.ledger","BLOCKED","evidence","Copied checkout or verification ledger is missing.");return
    ledger=observed[0].parent/"verified-copy.jsonl"; files={};issues=[]
    try:
        with ledger.open(encoding="utf-8-sig") as stream:
            for line in stream:
                x=json.loads(line);p=Path(x["copy"])
                if not p.is_absolute():raise ValueError("Relative ledger path")
                if not p.resolve().is_relative_to(archive.resolve()):continue
                if p in files:raise ValueError("Duplicate archive entry")
                files[p]=x
        actual={p for p in archive.rglob("*") if p.is_file()}
        issues.extend({"path":str(p.relative_to(archive)),"reason":"not_in_copy_ledger"} for p in actual-set(files))
        for p,x in files.items():
            if not p.is_file() or p.is_symlink() or p.stat().st_size!=x["bytes"] or sha256(p)!=x["sha256"]:
                issues.append({"path":str(p.relative_to(archive)),"reason":"missing_or_drift"})
    except (ValueError,OSError,KeyError) as exc:
        issues.append({"reason":str(exc)})
    report.add("klinik.archive.ledger","FAIL" if issues or not files else "PASS","evidence","Archive files match the existing copy ledger; not an authorization to delete.",
               evidence={"file_count":len(files),"issues":issues[:100],"source_report":str(observed[0])})
    git=shutil.which("git")
    gitdirs=[p for p in archive.rglob(".git")]
    if not git or not gitdirs:
        report.add("klinik.archive.git","BLOCKED","evidence","Git executable or archived repository history unavailable.");return
    checked=[];problems=[]
    for p in gitdirs:
        if not p.is_dir() or p.is_symlink() or (p/"objects/info/alternates").exists() or (p/"commondir").exists():
            problems.append({"repo":str(p.parent.relative_to(archive)),"reason":"linked_or_external_git_history"});continue
        x=run_cmd(root,[git,"--no-optional-locks","-C",str(p.parent),"fsck","--full","--no-dangling"],timeout=240)
        item={"repo":str(p.parent.relative_to(archive)),"exit_code":x["exit_code"]}
        if x["exit_code"]!=0 or x["timed_out"]:problems.append(item)
        else:checked.append(item)
    report.add("klinik.archive.git","FAIL" if problems else "PASS","evidence","Nested Git object history checked, no commits or remote changes.",evidence={"checked":checked,"problems":problems})
    report.add("klinik.archive.retirement_boundary","WARN","evidence","Private historical data outside this archive, remaining external locators, UI/owner review and remote retirement remain separate gates.")

    hospital_paths=[
        loc["reference"]/"HospitalOps-Donnees",
        loc["archive"]/"HospitalOps-Donnees",
        loc["archive"]/"MediKristal"/"HospitalOps-Donnees",
        Path("C:/mycode/Kristal/MediKristal/HospitalOps-Donnees"),
        Path("C:/mycode/Kristal/Kristal-Hospital-Ops"),
        Path("C:/mycode/Kristal/Kristal-HospitalOps"),
        Path("C:/mycode/Klinik/HospitalOps-Donnees"),
    ]
    # Also recognize top-level names under the two known workspaces.
    for parent in (Path("C:/mycode/Kristal"),Path("C:/mycode/Klinik"),loc["archive"]):
        if parent.is_dir():
            hospital_paths.extend(p for p in parent.iterdir() if p.is_dir() and
                                  "hospital" in p.name.casefold().replace("-","").replace("_",""))
    found=[]
    for path in sorted(set(hospital_paths)):
        if path.is_dir() and not path.is_symlink():
            found.append({"path":str(path),"child_directory_count":sum(p.is_dir() for p in path.iterdir()),"child_file_count":sum(p.is_file() for p in path.iterdir()),
                          "migrated":path.resolve().is_relative_to(loc["reference"].resolve())})
    report.add("klinik.archive.hospital_ops","WARN","evidence",
               "Hospital Ops candidate locations identified; owner must reconcile data ownership and dependency locators before legacy retirement." if found else
               "Hospital Ops not found in known locations. Establish ownership/location separately before retirement.",
               evidence={"locations":found,"searched":[str(x) for x in hospital_paths],"clinical_admission":False})
