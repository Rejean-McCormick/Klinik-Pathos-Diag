import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from levels._kl_common import layout,junit_counts,test_outcome
from levels._app_common import scratch_directory,isolated_app_env,copy_target_to_temp
from levels.kl45_corpus_bridges import audit
from tests.test_corpus_bridges import fixture,write
from levelupdiag_core.config import load_config,ConfigError
from levelupdiag_core.runner import HARD_DEP_BLOCK
from levelupdiag_core.manifest import load_manifest,resolve_selection

ROOT=Path(__file__).resolve().parents[1]
class KlinikPort(unittest.TestCase):
    def test_reference_sibling_and_no_legacy_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"Klinik"
            root.mkdir(parents=True)
            cfg={"_target_root":str(root),"klinik":{"index_relative":"Klinik-Donnees/index-public/db.sqlite"},"application":{"corpus_bridge_root":"corpus-bridges"}}
            l=layout(cfg)
            self.assertEqual(l["bridge"],root.parent/"Data/ReferenceData/corpus-bridges")
            self.assertEqual(l["pathos_root"],Path(d)/"Data")
            cfg["klinik"]["index_relative"]="../escape"
            with self.assertRaises(ValueError):layout(cfg)
    def test_scratch_never_nested_under_target(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"app";root.mkdir()
            with patch("tempfile.gettempdir",return_value=str(root)):
                with scratch_directory(root,"temp-") as td:
                    self.assertFalse(Path(td).is_relative_to(root))
    def test_copy_only_manifest_not_private_data(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"app";root.mkdir()
            (root/"app.py").write_text("pass")
            (root/"private.sqlite").write_bytes(b"not copied")
            (root/"manifest.json").write_text(json.dumps({"files":[{"path":"app.py"}]}))
            holder,dst=copy_target_to_temp(root)
            try:
                self.assertTrue((dst/"app.py").exists())
                self.assertFalse((dst/"private.sqlite").exists())
            finally:holder.cleanup()
    def test_failed_prerequisite_blocks_executable_target_levels(self):
        self.assertIn("FAIL",HARD_DEP_BLOCK)
        for x in ("SKIP","PARTIAL"):self.assertIn(x,HARD_DEP_BLOCK)
        m=load_manifest(ROOT)
        for x in ("N05","KL30","KL35","KL40","KL60","KL70","KL36","KL46","KL47"):
            ids={y["id"] for y in resolve_selection(m,x)}
            self.assertIn("KL12",ids)
    def test_release_includes_all_new_gates(self):
        m=load_manifest(ROOT)
        self.assertTrue({"KL12","KL15","KL36","KL46","KL47"}<={x["id"] for x in resolve_selection(m,"release")})
    def test_environment_override_does_not_leak_real_configuration(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{"KLINIK_INITIAL_CONFIGURATION":"private","PATHOS_MEDICAL_ROOT":"old","KLINIK_PATHOS_WORKSHOP":"1","PYTHONOPTIMIZE":"1","PYTEST_ADDOPTS":"--ignore=tests"}):
            env=isolated_app_env(Path(td),Path(td))
            for k in ("KLINIK_INITIAL_CONFIGURATION","PATHOS_MEDICAL_ROOT","PYTHONOPTIMIZE","PYTEST_ADDOPTS"):
                self.assertNotIn(k,env)
            self.assertEqual(env["KLINIK_PATHOS_WORKSHOP"],"0")
    def test_junit_required_skips_never_pass(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"junit.xml"
            p.write_text('<testsuites><testsuite tests="180" failures="0" skipped="2" errors="0"/></testsuites>')
            self.assertEqual(test_outcome(junit_counts(p),180),"BLOCKED")
            self.assertEqual(test_outcome({"tests":179,"failures":0,"errors":0,"skipped":0},180),"FAIL")
            self.assertEqual(test_outcome({"tests":180,"failures":0,"errors":0,"skipped":0},180),"PASS")
    def test_pin_rejects_self_consistent_but_different_native_generation(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);e=fixture(r)
            e["expected_bridge_receipts"]={"cim-11":{"commitment":"sha256:"+"d"*64}}
            self.assertEqual(audit(r,e)[0],"FAIL")
            e["expected_bridge_receipts"]={"cim-11":{"commitment":"sha256:"+"c"*64}}
            self.assertEqual(audit(r,e)[0],"PASS")
            e["expected_projection_sha256"]="z"*64
            self.assertEqual(audit(r,e)[0],"FAIL")
    def test_local_override_cannot_weaken_coverage_or_pins(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"levelupdiag.config.json").write_bytes((ROOT/"levelupdiag.config.json").read_bytes())
            (root/"levelupdiag.config.local.json").write_text(json.dumps({"application":{"minimum_global_coverage_percent":0}}))
            with self.assertRaises(ConfigError):load_config(root,target_override=root)
            (root/"levelupdiag.config.local.json").write_text(json.dumps({"klinik":{"reference_root":"../ReferenceData"}}))
            self.assertEqual(load_config(root,target_override=root)["application"]["minimum_global_coverage_percent"],90)

    def test_native_pins_may_fill_blank_but_not_weaken_gates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            base=json.loads((ROOT/"levelupdiag.config.json").read_text())
            base["klinik"]["pinned_fixture_receipt_sha256"] = None
            f=root/"levelupdiag.config.json"
            f.write_text(json.dumps(base))
            local=root/"levelupdiag.config.local.json"
            local.write_text(json.dumps({"klinik":{"pinned_fixture_receipt_sha256":"x"*64}}))
            with self.assertRaises(ConfigError): load_config(root,target_override=root)
            local.write_text(json.dumps({"klinik":{"pinned_fixture_receipt_sha256":"a"*64}}))
            self.assertEqual(load_config(root,target_override=root)["klinik"]["pinned_fixture_receipt_sha256"],"a"*64)
            base["klinik"]["pinned_fixture_receipt_sha256"]="b"*64
            f.write_text(json.dumps(base))
            with self.assertRaises(ConfigError): load_config(root,target_override=root)

    def test_bridge_pins_require_exact_complete_generation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            base=json.loads((ROOT/"levelupdiag.config.json").read_text())
            base["application"]["expected_bridge_receipts"] = None
            (root/"levelupdiag.config.json").write_text(json.dumps(base))
            local=root/"levelupdiag.config.local.json"
            pins={src:{"commitment":"sha256:"+"a"*64,"snapshot_sha256":"b"*64} for src in base["application"]["expected_bridge_counts"]}
            local.write_text(json.dumps({"application":{"expected_bridge_receipts":dict(list(pins.items())[:1])}}))
            with self.assertRaises(ConfigError): load_config(root,target_override=root)
            local.write_text(json.dumps({"application":{"expected_bridge_receipts":pins}}))
            self.assertEqual(load_config(root,target_override=root)["application"]["expected_bridge_receipts"],pins)
            base["application"]["expected_bridge_receipts"] = pins
            (root/"levelupdiag.config.json").write_text(json.dumps(base))
            self.assertEqual(load_config(root,target_override=root)["application"]["expected_bridge_receipts"],pins)
            changed = {src: {**values, "snapshot_sha256": "c"*64} for src,values in pins.items()}
            local.write_text(json.dumps({"application":{"expected_bridge_receipts":changed}}))
            with self.assertRaises(ConfigError):
                load_config(root,target_override=root)

if __name__=="__main__":unittest.main()
