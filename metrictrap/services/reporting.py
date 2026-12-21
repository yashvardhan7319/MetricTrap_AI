"""Report formatting and evidence-based findings export helpers across all 6 formats."""
from ..reporting.docx_export import render_docx
from ..reporting.excel_export import render_xlsx
from ..reporting.findings import build_findings
from ..reporting.generator import render_csv, render_html, render_json
from ..reporting.pdf_export import render_pdf


def export_report(report: dict, fmt: str, run_label: str | None = None) -> tuple[bytes | str, str, str]:
    """Return (content, media_type, file_extension)."""
    if fmt == "csv":
        return render_csv(report), "text/csv; charset=utf-8", "csv"
    if fmt == "json":
        return render_json(report), "application/json; charset=utf-8", "json"
    if fmt == "html-executive":
        return render_html(report, mode="executive", run_label=run_label), "text/html; charset=utf-8", "html"
    if fmt == "html-technical":
        return render_html(report, mode="technical", run_label=run_label), "text/html; charset=utf-8", "html"
    if fmt == "pdf-executive":
        return render_pdf(report, mode="executive", run_label=run_label), "application/pdf", "pdf"
    if fmt == "pdf-technical":
        return render_pdf(report, mode="technical", run_label=run_label), "application/pdf", "pdf"
    if fmt == "docx-executive":
        return (
            render_docx(report, mode="executive", run_label=run_label),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        )
    if fmt == "docx-technical":
        return (
            render_docx(report, mode="technical", run_label=run_label),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        )
    if fmt == "xlsx":
        return (
            render_xlsx(report, run_label=run_label),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xlsx",
        )
    raise ValueError(
        f"Unsupported export format '{fmt}'. Available: csv, json, html-executive, html-technical, "
        "pdf-executive, pdf-technical, docx-executive, docx-technical, xlsx."
    )


def compute_findings(report: dict) -> dict:
    return build_findings(report)
