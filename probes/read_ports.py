"""Read-only reference ports, no patient data. Requests use temporary in-process SQLite."""
import json,os,sys
from pathlib import Path

def main():
    if not __debug__ or not os.environ.get("MEDIKRISTAL_DATABASE_URL","").startswith("sqlite+pysqlite:///"):return 1
    sys.path.insert(0,str(Path(sys.argv[1])/"backend"))
    try:
        from fastapi.testclient import TestClient
        from medikristal.app import app
        from medikristal.db import engine
        from medikristal.pathos_workshop import FEATURES
    except ModuleNotFoundError as exc:
        print(json.dumps({"missing_module":exc.name}));return 3
    headers={"Authorization":"Bearer test-all"}
    checked=[]
    try:
        with TestClient(app) as c:
            for p in ("/studio","/episodes","/pathology-demo","/pathos-workshop"):
                assert c.get(p).status_code==200,p
            checked.append("studio_and_pathos_pages")
            def get(p):
                r=c.get(p,headers=headers);assert r.status_code==200,(p,r.status_code);return r.json()
            native=get("/api/v2/studio/native-read?locale=fr-CA&release=synthetic-release")
            assert native["clinical_admission"] is False and native["matches_selected_release"] is True
            assert native["publication"]=="not_published"
            checked.append("native_read")
            proj=get("/api/v2/studio/projection/status")
            assert sum(proj["counts"].values())==1526958 and proj["clinical_admission"] is False
            checked.append("projection_read")
            bridge=get("/api/v2/studio/corpus-bridges")
            assert bridge["phase"]=="native_builds_complete" and bridge["clinical_admission"] is False
            assert {r["source"] for r in bridge["bridges"] if r["status"]=="native_build_verified"}=={"cim-11","dpd","hpo","orphadata","rxnorm"}
            checked.append("bridge_read")
            url="/api/v2/pathos-workshop/project"
            states={k:"unknown" for k in FEATURES}
            assert c.post(url,json={"states":states}).status_code==401
            checked.append("pathos_requires_auth")
            assert c.post(url,headers=headers,json={"states":states,"patient_id":"synthetic-not-allowed"}).status_code==422
            checked.append("pathos_rejects_patient_fields")
            states["HP:0000246"]="present"
            r=c.post(url,headers=headers,json={"states":states});assert r.status_code==200,r.status_code
            d=r.json();assert d["clinical_use"] is False and d["formal_exclusion_enabled"] is False and d["excluded"]==0
            assert d["conditions"] and all(x["probability"] is None and x["visible"] for x in d["conditions"])
            assert r.headers["Cache-Control"]=="no-store"
            checked.append("pathos_candidate_only")
    finally:
        engine.dispose()
    print(json.dumps({"checks":checked,"clinical_admission":False}));return 0
if __name__=="__main__":raise SystemExit(main())
