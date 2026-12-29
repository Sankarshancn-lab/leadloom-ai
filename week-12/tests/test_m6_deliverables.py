"""Acceptance tests for the M6 evidence validation helpers."""
import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_week12_m6.py"
spec = importlib.util.spec_from_file_location("m6_validation", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def fixture():
    return {"historical":{"baseline":{"leads":12000,"converted":4773,"conversion_rate":.39775},
                          "cohort_counts":{"training":7960,"validation":2022,"test":2018},
                          "test":{"records":2018,"converted":798,"score_threshold":60,
                                  "tn":1112,"fp":108,"fn":450,"tp":348,"roc_auc":.7972051029212375,
                                  "fpr":108/1220,"precision":348/456,"recall":348/798,"fnr":450/798}},
            "scoring":{"overall":{"All":{"leads":5000,"priority_counts":copy.deepcopy(m.COUNTS),
                                         "mean_score":40.81292644633901}}},
            "importance":[{"feature":k,"mean_auc_drop":v} for k,v in m.IMPORTANCE.items()],
            "criteria":[{"status":"MET"} for _ in range(5)],
            "quality":{"real_kernel_code_cells":7,"m3_regression_tests":77}}


class M6Tests(unittest.TestCase):
    def test_consistent_evidence(self):
        m.verify_payload(fixture())

    def test_threshold_or_fpr_changed(self):
        for key,value in [("score_threshold",59),("fpr",.25)]:
            d=fixture()
            d["historical"]["test"][key]=value
            with self.assertRaises(ValueError):
                m.verify_payload(d)

    def test_incorrect_denominator_rejected(self):
        d=fixture()
        d["historical"]["test"]["fpr"]=108/456
        with self.assertRaises(ValueError):
            m.verify_payload(d)

    def test_queue_changed(self):
        d=fixture()
        d["scoring"]["overall"]["All"]["priority_counts"]["High"]=1110
        with self.assertRaises(ValueError):
            m.verify_payload(d)

    def test_incomplete_criteria(self):
        d=fixture()
        d["criteria"][0]["status"]="PARTLY MET"
        with self.assertRaises(ValueError):
            m.verify_payload(d)

    def test_invalid_pdf_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fake.pdf"
            p.write_bytes(b"%PDF-1.4\n/Type /Page\n")
            with self.assertRaises(ValueError):
                m.inspect_brief(p)


if __name__=="__main__":
    unittest.main()
