"""Explicit client handoff allowlist, offline link checks and verified ZIP packaging."""

import hashlib
import html
import io
import json
import posixpath
import re
import tempfile
import zipfile
import zlib
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

LIMIT = 10_000_000
CRM = "artifacts/crm_lead_scores.csv"
COVER = "week-12/START_HERE.html"
MANIFEST = "week-12/reports/final_submission_manifest.json"
REPRO = "week-12/docs/final_reproduction.md"
FILES = (
    COVER,
    "week-12/dashboard/index.html",
    "week-12/docs/LeadLoom_AI_Strategic_Brief.pdf",
    "week-12/presentations/LeadLoom_AI_Client_Presentation.pptx",
    "week-12/docs/project_reflection.md",
    "week-12/docs/rehearsal_plan.md",
    REPRO,
    "week-11/notebooks/week_11_consolidated.ipynb",
    "week-11/reports/final_criteria_to_evidence.csv",
    "week-11/reports/final_criteria_to_evidence.json",
    "week-04/reports/model_metrics.json",
    "week-04/reports/roc_curve.csv",
    "week-05/reports/feature_importance.json",
    "week-05/reports/coefficients.csv",
    "week-05/reports/permutation_importance.csv",
    "week-07/reports/crm_export_evidence.json",
    "week-08/reports/narrative_metrics.json",
    "week-10/reports/frozen_model_validation.json",
    "week-10/reports/week_10_evidence.html",
    "week-11/reports/week11_m3_status.json",
    "week-11/reports/week11_m4_status.json",
    "week-11/docs/operational_readiness.md",
    "week-11/docs/mentor_review_form.md",
    "week-09/docs/peer_review_form.md",
    "week-12/reports/dashboard_data.json",
    "week-12/reports/week12_m5_status.json",
    "week-12/reports/week12_m6_status.json",
    "week-12/reports/m6_artifact_manifest.json",
    "week-12/reports/m7_reproducibility.json",
    "week-12/reports/m7_regression_results.json",
    "week-12/reports/m7_regression_test_results.txt",
    "week-12/reports/m7_javascript_test_results.txt",
    "week-12/reports/m7_browser_checks.json",
    "week-12/reports/m7_dashboard_desktop.png",
    "week-12/reports/m7_dashboard_mobile.png",
    "week-12/scripts/run_week12_m7.py",
    "week-12/scripts/run_week12_m6.py",
    "week-12/scripts/run_week12_m5.py",
    "week-12/src/leadloom_final/__init__.py",
    "week-12/src/leadloom_final/data.py",
    "week-12/src/leadloom_final/render.py",
    "week-12/src/leadloom_final/handoff.py",
    "week-12/src/leadloom_final/final_checks.py",
    "week-12/templates/dashboard.html",
    "week-12/assets/dashboard.css",
    "week-12/assets/dashboard_core.js",
    "week-12/assets/dashboard_ui.js",
    "week-12/scripts/browser_check.cjs",
    "week-12/tests/test_final_handoff.py",
    "week-12/tests/test_final_dashboard.py",
    "week-12/tests/test_dashboard_core.cjs",
    "week-12/tests/test_m6_deliverables.py",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_name(name):
    require(isinstance(name, str) and name and name != "." and "\\" not in name and ":" not in name,
            "Invalid package path")
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix() == name and ".." not in p.parts,
            "Unsafe or noncanonical package path")
    return name


def check_id_tokens(data, identifiers, name):
    if identifiers.intersection(re.findall(rb"[A-Za-z0-9_-]+", data)):
        raise ValueError(f"Potential row-level lead identifier in {name}")


def check_private(name, data, identifiers, include_crm=False):
    """Text-token screening and controlled binary content; not universal DLP."""
    safe_name(name)
    if name == CRM and include_crm:
        return
    require(not name.startswith(("data/", "artifacts/", "submissions/"))
            and not name.endswith((".joblib", ".sqlite", ".db", ".zip", ".env")),
            f"Forbidden source/model/archive: {name}")
    check_id_tokens(data, identifiers, name)
    if name.endswith(".pptx"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            require(archive.testzip() is None, "Corrupt presentation")
            for n in archive.namelist():
                if n.endswith((".xml", ".rels", ".txt")):
                    check_id_tokens(archive.read(n), identifiers, name)
                elif n.endswith(".xlsx"):
                    with zipfile.ZipFile(io.BytesIO(archive.read(n))) as workbook:
                        for item in workbook.namelist():
                            if item.endswith(".xml"):
                                check_id_tokens(workbook.read(item), identifiers, name)
    if name.endswith(".pdf"):
        require(data.startswith(b"%PDF-"), "PDF header invalid")
        # Scan decoded Flate streams as another check. Source PDF hash was verified in M6.
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", data, flags=re.S):
            stream = match.group(1)
            check_id_tokens(stream, identifiers, name)
            try:
                decoded = zlib.decompress(stream)
            except zlib.error:
                continue
            check_id_tokens(decoded, identifiers, name)
    if name.endswith(".png"):
        require(data.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid screenshot: {name}")


class LinkReader(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids, self.links = set(), []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value:
                self.ids.add(value)
            elif key in ("href", "src") and value:
                self.links.append(value)


def validate_links(files):
    """Verify links in all included rendered HTML (not unrendered templates)."""
    pages = {n: LinkReader(v.decode("utf-8-sig")) for n, v in files.items()
             if n.endswith(".html") and "/templates/" not in n}
    count = 0
    for name, reader in pages.items():
        for target in reader.links:
            parts = urlsplit(target)
            require(not parts.scheme and not parts.netloc and not parts.path.startswith("/")
                    and not parts.path.startswith("\\"), f"Nonlocal link in {name}: {target}")
            path = unquote(parts.path)
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
            require(resolved in files, f"Missing linked file in {name}: {target}")
            if parts.fragment and resolved in pages:
                require(unquote(parts.fragment) in pages[resolved].ids,
                        f"Missing linked section in {name}: {target}")
            count += 1
    return count


def verify_criteria_paths(rows, names, include_crm=False):
    require(len(rows) == 5 and all(r.get("status") == "MET" for r in rows), "Criteria table incomplete")
    checked = 0
    for row in rows:
        for path in row["evidence"].split(";"):
            path = path.strip()
            if path.startswith(CRM):
                require(include_crm == (CRM in names), "CRM boundary mismatch")
                checked += 1
                continue
            require(path in names, f"Criteria evidence not in package: {path}")
            checked += 1
    return checked


def cover_html(include_crm=False):
    groups = (
        ("Executive delivery", (
            ("Open the final interactive dashboard", "week-12/dashboard/index.html"),
            ("Read the two-page strategic brief", "week-12/docs/LeadLoom_AI_Strategic_Brief.pdf"),
            ("Open the nine-slide presentation", "week-12/presentations/LeadLoom_AI_Client_Presentation.pptx"),
        )),
        ("Technical acceptance evidence", (
            ("Criteria-to-evidence table", "week-11/reports/final_criteria_to_evidence.csv"),
            ("Consolidated executed Jupyter notebook", "week-11/notebooks/week_11_consolidated.ipynb"),
            ("Test AUC and FPR audit", "week-10/reports/week_10_evidence.html"),
            ("Feature importance evidence", "week-05/reports/permutation_importance.csv"),
            ("5,000-lead CRM export verification", "week-07/reports/crm_export_evidence.json"),
        )),
        ("Reproduction and review", (
            ("Reproduction instructions", REPRO),
            ("Fresh regression results", "week-12/reports/m7_regression_results.json"),
            ("Fresh browser checks", "week-12/reports/m7_browser_checks.json"),
            ("Desktop browser screenshot", "week-12/reports/m7_dashboard_desktop.png"),
            ("Mobile browser screenshot", "week-12/reports/m7_dashboard_mobile.png"),
            ("Notebook and dashboard reproduction", "week-12/reports/m7_reproducibility.json"),
            ("Project reflection (draft)", "week-12/docs/project_reflection.md"),
            ("Presentation rehearsal plan", "week-12/docs/rehearsal_plan.md"),
            ("Mentor review form", "week-11/docs/mentor_review_form.md"),
        )),
    )
    sections = []
    for title, links in groups:
        rows = "".join(f'<li><a href="{html.escape(posixpath.relpath(path, "week-12"))}">{html.escape(label)}</a></li>'
                       for label, path in links)
        sections.append(f"<section><h2>{html.escape(title)}</h2><ul>{rows}</ul></section>")
    if include_crm:
        crm = ('<p><strong>Authorized recipient only.</strong> This separate local archive contains '
               'the <a href="../artifacts/crm_lead_scores.csv">5,000-row synthetic CRM export</a>. '
               'Do not publish it or copy it to a public repository.</p>')
    else:
        crm = ('<p><strong>Row-level CSV excluded.</strong> The verified full CRM file stays locally at '
               '<code>artifacts/crm_lead_scores.csv</code>. Provide it only via a specifically authorized '
               'private submission channel. The aggregate proof is linked above.</p>')
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LeadLoom AI | Final client handoff</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#edf5f5;color:#183849;font:16px/1.55 system-ui,sans-serif}
main{max-width:1080px;margin:30px auto;padding:0 20px}header{background:#102d40;color:white;padding:32px;border-radius:16px}
h1{font-size:clamp(26px,4vw,40px);margin:8px 0}header p{color:#cbe5e7;margin:0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:12px;margin:18px 0}
.kpi,section{background:white;border:1px solid #d9e5e9;border-radius:14px;padding:22px}
.kpi strong{display:block;font-size:29px;color:#087e83}.kpi span{color:#4f6a79}
section{margin:14px 0}h2{margin:0 0 10px;font-size:22px}li{padding:4px 0}
a{color:#087e83;font-weight:600;text-underline-offset:3px}a:focus-visible{outline:3px solid #c78a31}
.notice{border-left:5px solid #c78a31;background:#fff2de;padding:18px;margin:18px 0}
footer{padding:18px 0;color:#4f6a79}
</style></head><body><main><header><div>INDIAMART B2B · LEADLOOM AI</div>
<h1>Final project handoff</h1><p>Extract the archive, then open this page. All deliverables use the supplied synthetic project data.</p></header>
<div class="kpis"><div class="kpi"><strong>5/5</strong><span>Technical criteria met</span></div>
<div class="kpi"><strong>0.7972</strong><span>Held-out ROC-AUC</span></div>
<div class="kpi"><strong>8.85%</strong><span>FPR at inclusive score 60</span></div>
<div class="kpi"><strong>5,000</strong><span>New leads scored, unlabelled</span></div></div>""" + "".join(sections) + """
<div class="notice">""" + crm + """<p>Peer/mentor feedback, presentation rehearsal, live feature timing/outcome validation,
public dashboard hosting and portal submission remain pending. No approval, business uplift or live deployment is asserted.
Personalize the reflection before submitting.</p></div>
<footer>LeadLoom AI · Final technical evidence · No client acceptance or commercial impact claimed.</footer>
</main></body></html>"""


def archive_manifest(files, include_crm):
    return {"scope": "AUTHORIZED RECIPIENT ONLY" if include_crm else "AGGREGATE-ONLY REVIEW",
            "row_level_crm_included": include_crm,
            "files": [{"path": name, "bytes": len(data), "sha256": sha(data)}
                      for name, data in sorted(files.items())]}


def verify_archive(path, expected=None):
    size = path.stat().st_size
    require(0 < size < LIMIT, f"Archive must be strictly below {LIMIT} bytes")
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate ZIP members")
        for name in names:
            safe_name(name)
        require(archive.testzip() is None and MANIFEST in names, "Invalid ZIP/manifest")
        manifest = json.loads(archive.read(MANIFEST))
        listed = manifest["files"]
        paths = [r["path"] for r in listed]
        require(len(paths) == len(set(paths)) and set(paths) | {MANIFEST} == set(names),
                "Manifest does not enumerate ZIP exactly")
        for row in listed:
            data = archive.read(row["path"])
            require(len(data) == row["bytes"] and sha(data) == row["sha256"],
                    f"Manifest integrity mismatch: {row['path']}")
        require(manifest["row_level_crm_included"] == (CRM in names), "CRM scope mismatch")
        if expected is not None:
            require(set(expected) == set(names)
                    and all(archive.read(n) == b for n, b in expected.items()), "ZIP differs from inputs")
    return {"bytes": size, "entries": len(names), "sha256": sha(path.read_bytes()),
            "verified": True, "row_level_crm_included": manifest["row_level_crm_included"],
            "strict_limit_bytes": LIMIT}


def write_verified_zip(destination, files, include_crm=False):
    """Build deterministically, verify CRC and manifest, then replace destination."""
    require(MANIFEST not in files and (CRM in files) == include_crm, "Invalid package scope")
    for name in files:
        safe_name(name)
    manifest = archive_manifest(files, include_crm)
    full = {**files, MANIFEST: (json.dumps(manifest, indent=2) + "\n").encode("utf-8")}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="leadloom-package-", suffix=".zip",
                                     dir=destination.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with zipfile.ZipFile(temporary, "w") as archive:
            for name, data in sorted(full.items()):
                item = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(item, data)
        info = verify_archive(temporary, full)
        temporary.replace(destination)
        return {**info, "manifest": manifest}
    finally:
        temporary.unlink(missing_ok=True)


def package(root, identifiers, destination, include_crm=False):
    require(len(FILES) == len(set(FILES)), "Duplicate file allowlist")
    names = (*FILES, CRM) if include_crm else FILES
    files = {n: (root/n).read_bytes() for n in names if n != COVER}
    files[COVER] = cover_html(include_crm).encode("utf-8")
    for n, data in files.items():
        check_private(n, data, identifiers, include_crm)
    # The local CRM filepath is intentionally a non-link in the aggregate-only handoff.
    criteria = json.loads(files["week-11/reports/final_criteria_to_evidence.json"])
    criteria_links = verify_criteria_paths(criteria, set(files), include_crm)
    html_links = validate_links(files)
    result = write_verified_zip(destination, files, include_crm)
    return {**result, "html_links_checked": html_links, "criterion_evidence_refs_checked": criteria_links,
            "file_allowlist_checked": True}
