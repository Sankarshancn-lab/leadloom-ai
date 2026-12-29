"""Strict final-package boundary and link verification tests (synthetic fixtures only)."""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"week-12/src"))

from leadloom_final.handoff import (
    CRM, MANIFEST, check_private, safe_name, validate_links, verify_archive,
    verify_criteria_paths, write_verified_zip, cover_html,
)


class FinalHandoffTests(unittest.TestCase):
    def test_package_member_path_rejects_traversal(self):
        for name in ("../escape", "/absolute", "a/../../b", "a\\b", "C:/file", "a//b", "."):
            with self.subTest(name=name), self.assertRaises(ValueError):
                safe_name(name)

    def test_private_boundary(self):
        ids={b"UNIQUE-LEAD-FIXTURE"}
        check_private("week-12/reports/summary.json",b'{"count": 5000}',ids)
        with self.assertRaises(ValueError):
            check_private(CRM,b"",ids)
        with self.assertRaises(ValueError):
            check_private("data/raw/anything.csv",b"",ids)
        with self.assertRaises(ValueError):
            check_private("week-12/reports/summary.html",b"<p>UNIQUE-LEAD-FIXTURE</p>",ids)
        check_private(CRM,b"UNIQUE-LEAD-FIXTURE",ids,include_crm=True)

    def test_nested_presentation_privacy_screen(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("ppt/slides/slide1.xml","<t>UNIQUE-LEAD-FIXTURE</t>")
        with self.assertRaises(ValueError):
            check_private("week-12/presentations/demo.pptx",buf.getvalue(),{b"UNIQUE-LEAD-FIXTURE"})

    def test_offline_links_and_anchor(self):
        files={"week-12/START_HERE.html":b'<a href="../proof.html#result">Read</a>',
               "proof.html":b'<p id="result">Verified</p>'}
        self.assertEqual(validate_links(files),1)
        files["proof.html"]=b'<p id="wrong">Missing anchor</p>'
        with self.assertRaises(ValueError):
            validate_links(files)

    def test_missing_or_external_link_rejected(self):
        for link in ("missing.pdf","https://example.com","../../outside.txt"):
            with self.subTest(link=link),self.assertRaises(ValueError):
                validate_links({"week-12/START_HERE.html":f'<a href="{link}">Link</a>'.encode()})

    def test_criteria_requires_exact_evidence_and_explicit_crm_scope(self):
        rows=[{"status":"MET","evidence":"proof.json"} for _ in range(4)]
        rows.append({"status":"MET","evidence":f"proof.json; {CRM} (local-only, not in ZIP)"})
        self.assertEqual(verify_criteria_paths(rows,{"proof.json"}),6)
        with self.assertRaises(ValueError):
            verify_criteria_paths(rows,set())
        with self.assertRaises(ValueError):
            verify_criteria_paths(rows,{"proof.json",CRM})

    def test_verified_zip_and_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            files={"week-12/reports/summary.json":b'{"count":5000}'}
            first,second=d/"one.zip",d/"two.zip"
            a=write_verified_zip(first,files)
            b=write_verified_zip(second,files)
            self.assertEqual(a["sha256"],b["sha256"])
            self.assertTrue(verify_archive(first)["verified"])
            with zipfile.ZipFile(first) as z:
                manifest=json.loads(z.read(MANIFEST))
                self.assertFalse(manifest["row_level_crm_included"])
                self.assertEqual(manifest["files"][0]["path"],next(iter(files)))

    def test_manifest_tampering_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"tampered.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("proof.txt","altered")
                z.writestr(MANIFEST,json.dumps({"row_level_crm_included":False,
                    "files":[{"path":"proof.txt","bytes":7,"sha256":"0"*64}]}))
            with self.assertRaises(ValueError):
                verify_archive(p)

    def test_cover_crm_link_requires_explicit_mode(self):
        self.assertNotIn('href="../artifacts/crm_lead_scores.csv"',cover_html(False))
        self.assertIn('href="../artifacts/crm_lead_scores.csv"',cover_html(True))


if __name__=="__main__":
    unittest.main()
