import re
from pathlib import Path
from docx import Document as WordDocument
from fpdf import FPDF
from schemas import DocumentSchema

def sanitize_filename(title: str) -> str:
    clean = re.sub(r"[^\w\s-]", "", title.lower())
    clean = re.sub(r"[-\s]+", "_", clean).strip("_")
    return clean or "dokuman"

def save_as_markdown(doc: DocumentSchema, output_dir: Path) -> Path:
    lines = [
        f"# {doc.title}\n",
        f"## Özet\n{doc.summary}\n",
        "---\n",
    ]
    for sec in doc.sections:
        lines.append(f"## {sec.heading}\n")
        lines.append(f"{sec.content}\n")
        for point in sec.key_points:
            lines.append(f"- {point}")
        lines.append("")
    lines.append(f"## Sonuç\n{doc.conclusion}\n")

    path = output_dir / f"{sanitize_filename(doc.title)}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path

def save_as_docx(doc: DocumentSchema, output_dir: Path) -> Path:
    word = WordDocument()
    word.add_heading(doc.title, level=0)

    word.add_heading("Özet", level=1)
    word.add_paragraph(doc.summary)

    for sec in doc.sections:
        word.add_heading(sec.heading, level=1)
        word.add_paragraph(sec.content)
        for point in sec.key_points:
            word.add_paragraph(point, style="List Bullet")

    word.add_heading("Sonuç", level=1)
    word.add_paragraph(doc.conclusion)

    path = output_dir / f"{sanitize_filename(doc.title)}.docx"
    word.save(str(path))
    return path

def save_as_pdf(doc: DocumentSchema, output_dir: Path) -> Path:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Türkçe karakter desteği için Windows sistem fontu (Arial)
    pdf.add_font("ArialTR", "", r"C:\Windows\Fonts\arial.ttf")
    pdf.add_font("ArialTR", "B", r"C:\Windows\Fonts\arialbd.ttf")

    # Ana Başlık
    pdf.set_font("ArialTR", "B", 16)
    pdf.multi_cell(pdf.epw, 10, doc.title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Özet
    pdf.set_font("ArialTR", "B", 13)
    pdf.multi_cell(pdf.epw, 8, "Özet", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("ArialTR", "", 11)
    pdf.multi_cell(pdf.epw, 7, doc.summary, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Bölümler
    for sec in doc.sections:
        pdf.set_font("ArialTR", "B", 13)
        pdf.multi_cell(pdf.epw, 8, sec.heading, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("ArialTR", "", 11)
        pdf.multi_cell(pdf.epw, 7, sec.content, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        for point in sec.key_points:
            pdf.multi_cell(pdf.epw, 7, f"• {point}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    # Sonuç
    pdf.set_font("ArialTR", "B", 13)
    pdf.multi_cell(pdf.epw, 8, "Sonuç", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("ArialTR", "", 11)
    pdf.multi_cell(pdf.epw, 7, doc.conclusion, new_x="LMARGIN", new_y="NEXT")

    path = output_dir / f"{sanitize_filename(doc.title)}.pdf"
    pdf.output(str(path))
    return path

def render_document(doc: DocumentSchema, output_dir: str = "outputs") -> dict[str, Path]:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    return {
        "markdown": save_as_markdown(doc, out_path),
        "docx": save_as_docx(doc, out_path),
        "pdf": save_as_pdf(doc, out_path),
    }