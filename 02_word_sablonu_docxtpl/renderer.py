import os
import re
import sys
from docxtpl import DocxTemplate
from schemas import IsTeklifiVerisi


def _safe_filename(text: str) -> str:
    # \w Unicode harfleri (ç, ğ, ı, ö, ş, ü...) korur; sadece dosya adında sorun çıkaran karakterleri temizler
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:60] or "Dokuman"


def render_offer_docx(
    data: IsTeklifiVerisi,
    template_path: str = "templates/is_teklifi_sablonu.docx",
    output_dir: str = "outputs",
) -> str:
    os.makedirs(output_dir, exist_ok=True)
    doc = DocxTemplate(template_path)

    context = data.model_dump()
    formatted_salary = f"{data.brut_maas:,}".replace(",", ".")
    context["brut_maas_metin"] = f"{formatted_salary} {data.para_birimi}"

    doc.render(context)

    filename = f"Is_Teklifi_{_safe_filename(data.aday_adi)}.docx"
    output_path = os.path.abspath(os.path.join(output_dir, filename))
    doc.save(output_path)
    return output_path


def convert_docx_to_pdf(docx_path: str) -> str:
    from docx2pdf import convert

    abs_docx = os.path.abspath(docx_path)
    abs_pdf = abs_docx.replace(".docx", ".pdf")

    if sys.platform == "win32":
        import pythoncom
        pythoncom.CoInitialize()

    convert(abs_docx, abs_pdf)

    if not os.path.exists(abs_pdf):
        raise RuntimeError(
            "PDF dosyası oluşturulamadı. Bilgisayarda Microsoft Word kurulu ve aktif olmalı."
        )

    return abs_pdf