"""
Generates sample.docx and sample.pdf for testing parsers.py.
Not part of the pipeline itself - just test-fixture generation, since
those two formats are binary and can't be hand-written like the others.
"""

from pathlib import Path

from docx import Document
from fpdf import FPDF

HERE = Path(__file__).parent


def make_docx():
    doc = Document()
    doc.add_heading("Employee Handbook", level=1)
    doc.add_paragraph("Welcome to the handbook.")
    doc.add_heading("Vacation Policy", level=2)
    doc.add_paragraph("Employees get 15 days of paid leave per year.")
    doc.add_heading("Remote Work", level=2)
    doc.add_paragraph("Remote work is allowed up to 3 days per week.")
    doc.save(HERE / "sample.docx")


def make_pdf():
    pdf = FPDF()
    pdf.set_font("Helvetica", size=12)

    pdf.add_page()
    pdf.multi_cell(0, 10, "Page 1: Introduction\n\nThis PDF exists to test the pypdf-based parser.")

    pdf.add_page()
    pdf.multi_cell(0, 10, "Page 2: Details\n\nEach page should become its own text block with a page-number locator.")

    pdf.output(str(HERE / "sample.pdf"))


if __name__ == "__main__":
    make_docx()
    make_pdf()
    print("Created sample.docx and sample.pdf")
