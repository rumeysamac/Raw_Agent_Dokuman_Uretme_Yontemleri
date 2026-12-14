import os
import re
import sys
from pathlib import Path
from docxtpl import DocxTemplate
from schemas import IsTeklifiVerisi

BASE_DIR = Path(__file__).resolve().parent


def _safe_filename(text: str) -> str:
    # \w Unicode harfleri (ç, ğ, ı, ö, ş, ü...) korur; sadece dosya adında sorun çıkaran karakterleri temizler
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:60] or "Dokuman"


def render_offer_docx(
    data: IsTeklifiVerisi,
    template_path: str = "templates/is_teklifi_sablonu.docx",
    output_dir: str = "outputs",
) -> str:
    abs_template = Path(template_path) if os.path.isabs(template_path) else (BASE_DIR / template_path)
    abs_output_dir = Path(output_dir) if os.path.isabs(output_dir) else (BASE_DIR / output_dir)
    abs_output_dir.mkdir(parents=True, exist_ok=True)

    doc = DocxTemplate(str(abs_template))

    context = data.model_dump()
    formatted_salary = f"{data.brut_maas:,}".replace(",", ".")
    context["brut_maas_metin"] = f"{formatted_salary} {data.para_birimi}"

    doc.render(context)

    filename = f"Is_Teklifi_{_safe_filename(data.aday_adi)}.docx"
    output_path = abs_output_dir / filename
    doc.save(str(output_path))
    return str(output_path)


def convert_docx_to_pdf(docx_path: str) -> str:
    from docx2pdf import convert

    abs_docx = Path(docx_path).resolve()
    abs_pdf = abs_docx.with_suffix(".pdf")

    com_baslatildi = False
    if sys.platform == "win32":
        import pythoncom
        pythoncom.CoInitialize()
        com_baslatildi = True

    try:
        convert(str(abs_docx), str(abs_pdf))
    finally:
        if com_baslatildi:
            import pythoncom
            pythoncom.CoUninitialize()

    if not abs_pdf.exists():
        raise RuntimeError(
            "PDF dosyası oluşturulamadı. Bilgisayarda Microsoft Word kurulu ve aktif olmalı."
        )

    return str(abs_pdf)
