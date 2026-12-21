"""Validate saved reference report parity, findings detection, and all 6 report export formats."""
import io
import json
import unittest
import zipfile

from openpyxl import load_workbook

from metrictrap.config import Workload, reference_report_path
from metrictrap.reporting.docx_export import render_docx
from metrictrap.reporting.excel_export import render_xlsx
from metrictrap.reporting.findings import build_findings
from metrictrap.reporting.generator import render_csv, render_html, render_json
from metrictrap.reporting.pdf_export import render_pdf
from metrictrap.reporting.validation import validate


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(reference_report_path().read_text(encoding="utf-8"))

    def test_reference_report_passes_validation(self):
        validate(self.report, Workload(**self.report["settings"]))

    def test_findings_detects_infeasibility_and_discrepancies(self):
        summary = build_findings(self.report)
        self.assertIsNone(summary["selected_late_bonus"])
        self.assertIsNotNone(summary["infeasibility_note"])
        self.assertGreater(len(summary["findings"]), 0)
        self.assertGreater(summary["forecast_summary"]["worse_than_persistence"], 0)

    def test_text_and_html_exports_render_cleanly(self):
        csv_text = render_csv(self.report)
        self.assertIn("scenario,policy,closed,timely,resolved", csv_text)
        json_text = render_json(self.report)
        self.assertEqual(json.loads(json_text)["settings"]["seed"], 42)
        exec_html = render_html(self.report, mode="executive", run_label="Reference run")
        self.assertIn("Executive Summary", exec_html)
        tech_html = render_html(self.report, mode="technical", run_label="Reference run")
        self.assertIn("Technical Research Report", tech_html)

    def test_pdf_exports_are_valid_documents(self):
        for mode in ("executive", "technical"):
            pdf_bytes = render_pdf(self.report, mode=mode, run_label="Reference run")
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
            self.assertGreater(len(pdf_bytes), 20_000)

    def test_docx_exports_contain_embedded_charts_and_data(self):
        for mode in ("executive", "technical"):
            docx_bytes = render_docx(self.report, mode=mode, run_label="Reference run")
            with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
                names = zf.namelist()
                self.assertIn("word/document.xml", names)
                self.assertTrue(any(n.startswith("word/media/image") for n in names))
                xml_text = zf.read("word/document.xml").decode("utf-8")
                self.assertIn("87.9%", xml_text)

    def test_xlsx_export_numerical_fidelity(self):
        xlsx_bytes = render_xlsx(self.report, run_label="Reference run")
        wb = load_workbook(io.BytesIO(xlsx_bytes))
        self.assertEqual(
            wb.sheetnames,
            ["Summary", "Policy_Scenarios", "Validation_Search", "Challenger_Rounds", "Findings_Risks"],
        )
        ws = wb["Policy_Scenarios"]
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        # Verify exact deadline-bonus burst resolved % matches reference report.json
        deadline_burst = next(r for r in rows if r[0] == "deadline" and r[4] == "burst")
        expected = next(p for p in self.report["policies"] if p["key"] == "deadline")["scenarios"]["burst"]
        self.assertEqual(deadline_burst[7], expected["resolved"])
        self.assertEqual(deadline_burst[9], expected["routine"])
