import unittest
from levels._kl_common import pytest_success_summary,test_outcome

class Pytest9Evidence(unittest.TestCase):
    def setUp(self):
        self.summary="205 passed, 1 warning, 39 subtests passed in 190.57s (0:03:10)"
        self.counts={"tests":244,"failures":0,"errors":0,"skipped":0}

    def test_observed_windows_result(self):
        self.assertEqual(pytest_success_summary(self.summary),{"passed":205,"subtests_passed":39,"warnings":1})
        self.assertEqual(test_outcome(self.counts,205,self.summary),"PASS")

    def test_mismatched_main_test_count_cannot_pass(self):
        self.assertEqual(test_outcome(self.counts,205,self.summary.replace("205 passed","204 passed")),"FAIL")
        self.assertEqual(test_outcome({**self.counts,"tests":205},205,self.summary.replace("205 passed","166 passed")),"FAIL")

    def test_unexplained_extra_xml_entries_cannot_pass(self):
        self.assertEqual(test_outcome({**self.counts,"tests":245},205,self.summary),"FAIL")
        self.assertEqual(test_outcome(self.counts,205,""),"FAIL")
        self.assertEqual(test_outcome(self.counts,205,"205 passed, 39 failed in 190.57s"),"FAIL")

    def test_xml_failure_skip_error_preempt_success_summary(self):
        for key,verdict in (("failures","FAIL"),("errors","FAIL"),("skipped","BLOCKED")):
            self.assertEqual(test_outcome({**self.counts,key:1},205,self.summary),verdict)

    def test_normal_earlier_pytest_result_and_colour(self):
        self.assertEqual(test_outcome({**self.counts,"tests":205},205,"=== 205 passed in 2.50s ==="),"PASS")
        self.assertEqual(test_outcome(self.counts,205,"\x1b[32m"+self.summary+"\x1b[0m"),"PASS")

    def test_coverage_uses_the_same_reconciled_summary(self):
        self.assertEqual(test_outcome(self.counts,205,"generated coverage.json\n"+self.summary+"\n"),"PASS")
