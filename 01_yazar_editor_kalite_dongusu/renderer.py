import os
import re
from pathlib import Path
from docx import Document as WordDocument
from fpdf import FPDF
from schemas import DocumentSchema

BASE_DIR = Path(__file__).resolve().parent


def sanitize_filename(title: str) -> str:
    clean = re.sub(r"[^\w\s-]", "", title.lower(), flags=re.UNICODE).strip()
    clean = re.sub(r"[-\s]+", "_", clean).strip("_")[:60]
    return clean or "dokuman"


def _find_unicode_fonts() -> tuple[str, str]:
    candidates = [
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        (r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\calibrib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    for reg_path, bold_path in candidates:
        if os.path.exists(reg_path):
            return reg_path, (bold_path if os.path.exists(bold_path) else reg_path)
    raise FileNotFoundError("Sistemde Türkçe destekli TrueType (.ttf) font bulunamadı.")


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

    reg_font, bold_font = _find_unicode_fonts()
    pdf.add_font("TRFont", "", reg_font)
    pdf.add_font("TRFont", "B", bold_font)

    pdf.set_font("TRFont", "B", 16)
    pdf.multi_cell(pdf.epw, 10, doc.title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("TRFont", "B", 13)
    pdf.multi_cell(pdf.epw, 8, "Özet", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("TRFont", "", 11)
    pdf.multi_cell(pdf.epw, 7, doc.summary, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for sec in doc.sections:
        pdf.set_font("TRFont", "B", 13)
        pdf.multi_cell(pdf.epw, 8, sec.heading, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("TRFont", "", 11)
        pdf.multi_cell(pdf.epw, 7, sec.content, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        for point in sec.key_points:
            pdf.multi_cell(pdf.epw, 7, f"• {point}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    pdf.set_font("TRFont", "B", 13)
    pdf.multi_cell(pdf.epw, 8, "Sonuç", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("TRFont", "", 11)
    pdf.multi_cell(pdf.epw, 7, doc.conclusion, new_x="LMARGIN", new_y="NEXT")

    path = output_dir / f"{sanitize_filename(doc.title)}.pdf"
    pdf.output(str(path))
    return path


def render_document(doc: DocumentSchema, output_dir: str = "outputs") -> dict[str, Path]:
    out_path = Path(output_dir) if os.path.isabs(output_dir) else (BASE_DIR / output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    return {
        "markdown": save_as_markdown(doc, out_path),
        "docx": save_as_docx(doc, out_path),
        "pdf": save_as_pdf(doc, out_path),
    }
