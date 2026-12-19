"""Independent behavioral probe; fictitious exercise package only."""
import json,sys
from pathlib import Path

def main():
    root=Path(sys.argv[1]);sys.path.insert(0,str(root/"backend"))
    try:
        from medikristal.episode_rules import combined_package, assessment
        from medikristal.episode_constellation import project_constellation
        from medikristal.pathology_overlay import project_compiled
        from medikristal.pathology_reference import load_reference
    except ModuleNotFoundError as exc:
        print(json.dumps({"missing_module":exc.name}));return 3
    if not __debug__:return 1
    package=combined_package(["abdpain","cough"])
    def model(obs,results=None,choices=()):
        results=results or {}
        a=assessment(obs,results,package)
        return a,project_constellation({"package":package,"observations":obs,"results":results,
                         "assessment":a,"status":"open"},list(choices))
    def live(m):return {r["id"] for r in m["outcomes"] if r["status"]=="remaining"}
    a0,m0=model({})
    a1,m1=model({"alarm":"absent"})
    assert len(live(m0))==5 and live(m1)<live(m0)
    obs={"alarm":"absent","belly_cue":"present","belly_repeat":"absent","cough_cue":"absent"}
    a2,m2=model(obs)
    assert a2["phase"]=="investigate" and live(m2)<=live(m1)
    assert live(model(obs,{"direct":"positive"})[1])=={"confirmed"}
    assert live(model(obs,{"direct":"negative"})[1])=={"excluded"}
    assert live(model({"alarm":"unknown"})[1])=={"unresolved"}
    assert model({"alarm":"unknown"})[0].get("estimate") is None
    assert live(model(obs,choices=[{"test":"direct","available":False,"reason":"fixture"}])[1])==live(m2)
    ref,_=load_reference(root/"examples/pathology-synthetic.json")
    synthetic=project_compiled(ref,{"a":"present","b":"present"},.01)
    assert synthetic["clinical_use"] is False
    rows={r["id"]:r for r in synthetic["conditions"]}
    assert rows["E"]["probability"] is None and abs(rows["D"]["probability"]-4/7)<1e-9
    print(json.dumps({"checks":["pruning_monotone","correction_reopens","unknown_abstains","synthetic_probabilities_only","resource_independence"],"clinical_admission":False}))
    return 0
if __name__=="__main__":raise SystemExit(main())
