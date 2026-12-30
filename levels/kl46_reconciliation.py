"""Reuse the product-owned read-only audit, with independent generation and output gates."""
import tempfile,sys
from pathlib import Path
from ._kl_common import layout
from ._app_common import scratch_directory, run as run_cmd, target, read_json, sha256

def run(cfg,report):
    loc=layout(cfg); root=target(cfg); profile=cfg["klinik"]
    missing=[str(loc[k]) for k in ("medical_root","index","projection","bridge","pathos_medical","pathos_staging") if not loc[k].exists()]
    if missing:
        report.add("klinik.sources.reconciliation","BLOCKED","evidence","Local source releases are unavailable.",evidence={"missing":missing});return
    if sha256(root/"tools/reconciliation.json")!=profile["pinned_reconciliation_sha256"]:
        report.add("klinik.sources.reconciliation","FAIL","evidence","Source inventory differs from pinned generation.");return
    with scratch_directory(root,"levelupdiag-klinik-sources-") as td:
        out=Path(td)/"audit.json"
        argv=[sys.executable,str(root/"tools/audit_reconciliation.py"),"--output",str(out)]
        for arg,key in (("index","index"),("projection","projection"),("medical-root","medical_root"),("klinik-root","pathos_root"),("pathos-staging","pathos_staging"),("pathos-medical","pathos_medical")):
            argv.extend(["--"+arg,str(loc[key])])
        argv.extend(["--bridge-status",str(loc["bridge"]/"status.json")])
        res=run_cmd(root,argv,timeout=1100)
        data=read_json(out) if out.is_file() else {}
    checks=data.get("checks",{})
    required={"index_sha256","projection_sha256","pathos_medical_sha256","pathos_layered_sha256","pathos_identity_sha256",
              "same_legacy_index","bridge_generation","index_manifest_match","projection_index_match","pathos_catalog_match",
              "six_shared_sources","projection_count","annotation_counts","orphanet_bilingual_pairs","all_56_original_files_verified"}
    files=data.get("files",[])
    ok=(res["exit_code"]==0 and data.get("verdict")=="PASS" and required<=set(checks)
        and all(v is True for v in checks.values()) and len(files)==profile["expected_sources"]
        and len({f.get("sha256") for f in files})==len(files)
        and all(f.get("status")=="verified" for f in files)
        and data.get("catalogue_reconciliation",{}).get("shared_exact_source_count")==profile["expected_shared_sources"]
        and sum(data.get("projection_occurrences_by_predicate",{}).values())==profile["expected_projection_occurrences"])
    verdict="PASS" if ok else "INFRA_ERROR" if res["timed_out"] else "BLOCKED" if not data or any(f.get("status")=="missing" for f in files) else "FAIL"
    report.add("klinik.sources.reconciliation",verdict,"evidence","Fresh 56-source, Pathos and projection reconciliation; reference-only.",
               evidence={"checks":checks,"raw_sources":len(files),"shared_exact_sources":data.get("catalogue_reconciliation",{}).get("shared_exact_source_count"),
                         "occurrences":sum(data.get("projection_occurrences_by_predicate",{}).values()),"failed_files":[f for f in files if f.get("status")!="verified"][:80],"exit_code":res["exit_code"],"clinical_admission":False})
