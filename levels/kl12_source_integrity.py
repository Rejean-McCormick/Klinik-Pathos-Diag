"""Pin the exact delivered candidate before permitting execution of its code."""
from ._mk_common import mkcfg,read_json,sha256,target
from .mk50_packaging import verify_delivery_manifest,verify_sbom_lock

def run(cfg,report):
    root=target(cfg); profile=cfg["klinik"]; errors=[]
    try:
        path=root/"manifest.json"
        if sha256(path)!=profile["pinned_manifest_sha256"]:
            errors.append({"reason":"candidate_manifest_does_not_match_pinned_generation"})
        errors.extend(verify_delivery_manifest(root,read_json(path),mkcfg(cfg)["expected_version"]))
        sbom=read_json(root/"sbom.cdx.json")
        errors.extend(verify_sbom_lock(root,sbom))
        component=sbom.get("metadata",{}).get("component",{})
        if component.get("name")!="medikristal" or component.get("version")!=mkcfg(cfg)["expected_version"]:
            errors.append({"reason":"sbom_product_version_mismatch"})
        if sha256(root/"tools/reconciliation.json")!=profile["pinned_reconciliation_sha256"]:
            errors.append({"reason":"source_reconciliation_generation_mismatch"})
        if read_json(root/"contracts/openapi.json")["info"]["title"].split()[0]!="Klinik":
            errors.append({"reason":"wrong_product_contract"})
    except (OSError,ValueError,KeyError,TypeError) as exc:
        errors.append({"reason":str(exc)})
    report.add("klinik.candidate.source_integrity","FAIL" if errors else "PASS","delivery",
        "Pinned candidate, full source manifest, source inventory and SBOM verified before target execution.",
        evidence={"errors":errors[:100],"expected_manifest":profile["pinned_manifest_sha256"]})
