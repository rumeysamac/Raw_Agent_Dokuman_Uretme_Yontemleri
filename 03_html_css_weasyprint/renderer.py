import os
import re
from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML
from schemas import ProjeTeklifiVerisi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _safe_filename(text: str) -> str:
    # \w Unicode harfleri (ç, ğ, ı, ö, ş, ü...) korur; sadece dosya adında sorun çıkaran karakterleri temizler
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:60] or "Dokuman"


def _format_tl(amount: float) -> str:
    formatted = f"{amount:,.2f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def render_proposal_pdf(
    data: ProjeTeklifiVerisi,
    template_dir: str = "templates",
    template_name: str = "teklif_sablonu.html",
    output_dir: str = "outputs",
) -> tuple[str, str, dict]:
    abs_template_dir = template_dir if os.path.isabs(template_dir) else os.path.join(BASE_DIR, template_dir)
    abs_output_dir = output_dir if os.path.isabs(output_dir) else os.path.join(BASE_DIR, output_dir)
    os.makedirs(abs_output_dir, exist_ok=True)

    context = data.model_dump()
    hesaplanmis_kalemler = []
    ara_toplam = 0.0

    for item in data.kalemler:
        satir_toplami = item.miktar * item.birim_fiyat
        ara_toplam += satir_toplami
        hesaplanmis_kalemler.append({
            "kalem_adi": item.kalem_adi,
            "aciklama": item.aciklama,
            "miktar": item.miktar,
            "birim_fiyat_metin": _format_tl(item.birim_fiyat),
            "satir_toplam_metin": _format_tl(satir_toplami),
        })

    kdv_tutari = ara_toplam * (data.kdv_orani / 100)
    genel_toplam = ara_toplam + kdv_tutari

    totals = {
        "ara_toplam": ara_toplam,
        "kdv_tutari": kdv_tutari,
        "genel_toplam": genel_toplam,
        "ara_toplam_metin": _format_tl(ara_toplam),
        "kdv_tutar_metin": _format_tl(kdv_tutari),
        "genel_toplam_metin": _format_tl(genel_toplam),
    }

    context["kalemler"] = hesaplanmis_kalemler
    context.update(totals)

    env = Environment(
        loader=FileSystemLoader(abs_template_dir),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_name)
    html_content = template.render(**context)

    filename = f"Proje_Teklifi_{_safe_filename(data.musteri_firma)}.pdf"
    output_path = os.path.abspath(os.path.join(abs_output_dir, filename))

    HTML(string=html_content, base_url=abs_template_dir).write_pdf(output_path)

    return output_path, html_content, totals
