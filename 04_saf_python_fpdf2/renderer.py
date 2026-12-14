import os
import re
import time
from datetime import datetime
from typing import Dict, Tuple

from fpdf import FPDF
from fpdf.enums import TableCellFillMode
from fpdf.fonts import FontFace

from schemas import EvrenselDokumanVerisi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _safe_filename(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:50] or "Dokuman"


def _find_unicode_fonts() -> Tuple[str, str]:
    adaylar = [
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        (r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\calibrib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]
    for reg_path, bold_path in adaylar:
        if os.path.exists(reg_path):
            return reg_path, (bold_path if os.path.exists(bold_path) else reg_path)
    raise FileNotFoundError("Sistemde Türkçe destekli TrueType (.ttf) font bulunamadı.")


class EvrenselDokumanPDF(FPDF):
    def __init__(self, dokuman_turu: str, tarih: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.dokuman_turu = dokuman_turu
        self.tarih = tarih
        reg_font, bold_font = _find_unicode_fonts()
        self.add_font("Kurumsal", style="", fname=reg_font)
        self.add_font("Kurumsal", style="B", fname=bold_font)
        self.set_margins(20, 20, 20)
        self.set_auto_page_break(auto=True, margin=20)
        self.alias_nb_pages()

    def header(self):
        if self.page_no() > 1:
            self.set_font("Kurumsal", "", 8)
            self.set_text_color(100, 116, 139)
            self.cell(0, 6, f"{self.dokuman_turu} | {self.tarih}", align="R", new_x="LMARGIN", new_y="NEXT")
            self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_draw_color(203, 213, 225)
        self.line(20, self.get_y(), 190, self.get_y())
        self.set_font("Kurumsal", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(85, 8, f"{self.dokuman_turu}", align="L")
        self.cell(85, 8, f"Sayfa {self.page_no()} / {{nb}}", align="R")


def render_document_pdf(veri: EvrenselDokumanVerisi, output_dir: str = "outputs") -> Dict[str, object]:
    """Herhangi bir konudaki yapısal veriyi FPDF2 ile vektörel PDF belgesine dönüştürür."""
    baslangic = time.perf_counter()
    bugun = datetime.now().strftime("%d.%m.%Y")

    pdf = EvrenselDokumanPDF(dokuman_turu=veri.dokuman_turu, tarih=bugun)
    pdf.add_page()

    meta_parcalari = []
    if veri.alt_baslik:
        meta_parcalari.append(veri.alt_baslik)
    if veri.ilgili_kisi_veya_kurum:
        meta_parcalari.append(f"İlgili: {veri.ilgili_kisi_veya_kurum}")
    meta_parcalari.append(f"Tarih: {bugun}")
    ust_alt_bilgi = "   |   ".join(meta_parcalari)

    # Üst Başlık Alanı: hem ana başlık hem alt bilginin satır sayısına göre kutu yüksekliği hesapla
    pdf.set_font("Kurumsal", "B", 14)
    baslik_satirlari = pdf.multi_cell(158, 8, veri.ana_baslik, dry_run=True, output="LINES")
    pdf.set_font("Kurumsal", "", 9)
    meta_satirlari = pdf.multi_cell(158, 5.5, ust_alt_bilgi, dry_run=True, output="LINES")
    kutu_yuksekligi = 15 + 8 * len(baslik_satirlari) + 5.5 * len(meta_satirlari)

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(20, 18, 170, kutu_yuksekligi, style="F")

    pdf.set_xy(26, 21)
    pdf.set_font("Kurumsal", "B", 8.5)
    pdf.set_text_color(147, 197, 253)
    pdf.multi_cell(158, 5, veri.dokuman_turu.upper(), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(26)
    pdf.set_font("Kurumsal", "B", 14)
    pdf.set_text_color(255, 255, 255)
    pdf.multi_cell(158, 8, veri.ana_baslik, new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(26)
    pdf.set_font("Kurumsal", "", 9)
    pdf.set_text_color(203, 213, 225)
    pdf.multi_cell(158, 5.5, ust_alt_bilgi, new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(18 + kutu_yuksekligi + 6)

    # Giriş / Yönetici Özeti Kutusu
    pdf.set_fill_color(241, 245, 249)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Kurumsal", "", 9.5)
    pdf.multi_cell(170, 5.5, veri.giris_ozeti, fill=True, padding=3, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    baslik_stili = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(30, 58, 138))

    # Dinamik İçerik Bölümleri
    for idx, bolum in enumerate(veri.bolumler, start=1):
        pdf.set_x(20)
        pdf.set_font("Kurumsal", "B", 11)
        pdf.set_text_color(30, 58, 138)
        pdf.multi_cell(170, 7, f"{idx}. {bolum.bolum_basligi}", new_x="LMARGIN", new_y="NEXT")

        # Paragraflar
        pdf.set_font("Kurumsal", "", 9.8)
        pdf.set_text_color(51, 65, 85)
        for paragraf in bolum.paragraflar:
            pdf.set_x(20)
            pdf.multi_cell(170, 5.5, paragraf, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

        # Madde İşaretleri
        if bolum.maddeler:
            for madde in bolum.maddeler:
                pdf.set_x(24)
                pdf.multi_cell(166, 5.5, f"•  {madde}", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

        # Dinamik Sütunlu Tablo
        if bolum.tablo and bolum.tablo.sutunlar:
            if bolum.tablo.tablo_basligi:
                pdf.set_x(20)
                pdf.set_font("Kurumsal", "B", 9.5)
                pdf.set_text_color(30, 41, 59)
                pdf.multi_cell(170, 6, bolum.tablo.tablo_basligi, new_x="LMARGIN", new_y="NEXT")

            sutun_sayisi = len(bolum.tablo.sutunlar)
            sutun_genisligi = tuple([round(170 / sutun_sayisi, 2)] * sutun_sayisi)

            pdf.set_font("Kurumsal", "", 9)
            pdf.set_text_color(30, 41, 59)
            with pdf.table(
                borders_layout="HORIZONTAL_LINES",
                cell_fill_color=(248, 250, 252),
                cell_fill_mode=TableCellFillMode.ROWS,
                col_widths=sutun_genisligi,
                headings_style=baslik_stili,
                line_height=5.2,
                padding=2.5,
                width=170,
            ) as tablo:
                baslik_satiri = tablo.row()
                for sutun in bolum.tablo.sutunlar:
                    baslik_satiri.cell(str(sutun))

                for veri_satiri in bolum.tablo.satirlar:
                    row = tablo.row()
                    duzgun_hucreler = (list(veri_satiri) + [""] * sutun_sayisi)[:sutun_sayisi]
                    for hucre in duzgun_hucreler:
                        row.cell(str(hucre))
            pdf.ln(3)

        # Bölüm İçi Vurgu Notu
        if bolum.onemli_not:
            pdf.set_x(20)
            pdf.set_fill_color(254, 249, 195)
            pdf.set_text_color(113, 63, 18)
            pdf.set_font("Kurumsal", "", 9)
            pdf.multi_cell(170, 5, f"Not: {bolum.onemli_not}", fill=True, padding=2.5, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

        pdf.ln(3)

    # Sonuç ve Aksiyon Maddeleri
    if veri.sonuc_ve_aksiyonlar:
        pdf.set_x(20)
        pdf.set_font("Kurumsal", "B", 11)
        pdf.set_text_color(30, 58, 138)
        pdf.cell(170, 7, "SONUÇ VE AKSİYON ADIMLARI", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Kurumsal", "", 9.8)
        pdf.set_text_color(30, 41, 59)
        for aksiyon in veri.sonuc_ve_aksiyonlar:
            pdf.set_x(24)
            pdf.multi_cell(166, 5.5, f"»  {aksiyon}", new_x="LMARGIN", new_y="NEXT")

    abs_output_dir = output_dir if os.path.isabs(output_dir) else os.path.join(BASE_DIR, output_dir)
    os.makedirs(abs_output_dir, exist_ok=True)
    dosya_adi = f"{_safe_filename(veri.dokuman_turu)}_{_safe_filename(veri.ana_baslik)}.pdf"
    pdf_yolu = os.path.abspath(os.path.join(abs_output_dir, dosya_adi))

    pdf_bytes = bytes(pdf.output())
    with open(pdf_yolu, "wb") as f:
        f.write(pdf_bytes)

    render_sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)

    return {
        "pdf_path": pdf_yolu,
        "pdf_bytes": pdf_bytes,
        "dokuman_turu": veri.dokuman_turu,
        "bolum_sayisi": len(veri.bolumler),
        "render_sure_ms": render_sure_ms,
    }
