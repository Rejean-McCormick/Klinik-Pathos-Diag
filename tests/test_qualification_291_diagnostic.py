from pathlib import Path
import tempfile
import unittest
import zipfile
from levels.mk50_packaging import attest_source_snapshots
from levels._mk_common import sha256
from levels.mk70_claims import coverage_details


class HistoricalEvidence(unittest.TestCase):
    def test_missing_partial_descriptor_fails_but_exact_original_resolves(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); folder=root/"source"; folder.mkdir()
            f=folder/"old.zip"
            with zipfile.ZipFile(f,"w") as z:
                z.writestr("fixture.txt","fixture")
            row={"filename":f.name,"sha256":sha256(f),"size_bytes":f.stat().st_size}
            self.assertEqual(attest_source_snapshots([row],[root/"missing"])[0],"FAIL")
            verdict,evidence=attest_source_snapshots([row],[root])
            self.assertEqual(verdict,"PASS")
            self.assertEqual(evidence["verified"][0]["entries"],1)
            self.assertEqual(attest_source_snapshots([{**row,"entries":2}],[root])[0],"FAIL")

    def test_complete_unavailable_descriptor_warns_wrong_zip_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); row={"filename":"x.zip","sha256":"a"*64,"size_bytes":4,"entries":1}
            self.assertEqual(attest_source_snapshots([row],[root])[0],"WARN")
            (root/"x.zip").write_bytes(b"fake")
            self.assertEqual(attest_source_snapshots([row],[root])[0],"FAIL")
            self.assertEqual(attest_source_snapshots([{**row,"filename":"../x.zip"}],[root])[0],"FAIL")

    def test_coverage_observations_use_relative_module_names_and_real_missing_lines(self):
        data={"files":{"C:\\tmp\\medikristal\\api.py":{"summary":{"num_statements":10,"missing_lines":2,"percent_covered":80},"missing_lines":[4,6]}}}
        row=coverage_details(data)[0]
        self.assertEqual(row["module"],"medikristal/api.py")
        self.assertEqual(row["missing_lines"],[4,6])
