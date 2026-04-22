"""Export service — generate PDF/DOCX files from optimized resume content.

Stubs for Step 3; real implementations in later steps.
"""

from pathlib import Path

TMP_EXPORT = Path("/tmp/resume_exports")
TMP_EXPORT.mkdir(parents=True, exist_ok=True)


async def export_pdf(content: str, filename: str) -> Path:
    """
    Generate a PDF file from optimized resume content.
    TODO: Use reportlab or similar for proper PDF generation.
    Currently returns a simple text file with .pdf extension.
    """
    path = TMP_EXPORT / f"{filename}.pdf"
    path.write_text(content)
    return path


async def export_docx(content: str, filename: str) -> Path:
    """
    Generate a DOCX file from optimized resume content.
    TODO: Use python-docx for proper DOCX generation.
    Currently returns a simple text file with .docx extension.
    """
    path = TMP_EXPORT / f"{filename}.docx"
    path.write_text(content)
    return path
