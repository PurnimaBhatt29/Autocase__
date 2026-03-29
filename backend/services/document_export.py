from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os

def export_to_docx(content: str, title: str) -> str:
    doc = Document()
    doc.add_heading(title, 0)
    
    for paragraph in content.split('\n\n'):
        if paragraph.strip():
            doc.add_paragraph(paragraph.strip())
    
    filename = f"exports/{title.replace(' ', '_')}.docx"
    os.makedirs('exports', exist_ok=True)
    doc.save(filename)
    return filename

def export_to_pdf(content: str, title: str) -> str:
    filename = f"exports/{title.replace(' ', '_')}.pdf"
    os.makedirs('exports', exist_ok=True)
    
    c = canvas.Canvas(filename, pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, title)
    
    c.setFont("Helvetica", 10)
    y_position = 720
    
    for line in content.split('\n'):
        if y_position < 50:
            c.showPage()
            y_position = 750
        c.drawString(50, y_position, line[:80])
        y_position -= 15
    
    c.save()
    return filename
