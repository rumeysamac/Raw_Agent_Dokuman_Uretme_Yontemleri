import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_offer_template():
    os.makedirs("templates", exist_ok=True)
    doc = Document()

    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_h = header.add_run("{{ sirket_adi }}\nİnsan Kaynakları Direktörlüğü\nTarih: {{ teklif_tarihi }}")
    run_h.font.size = Pt(9)
    run_h.font.color.rgb = RGBColor(100, 100, 100)

    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_t = title.add_run("İŞ TEKLİF MEKTUBU")
    run_t.bold = True
    run_t.font.size = Pt(16)
    run_t.font.color.rgb = RGBColor(20, 55, 100)

    
    doc.add_paragraph("Sayın {{ aday_adi }},")
    doc.add_paragraph("{{ giris_mesaji }}")

    
    table = doc.add_table(rows=5, cols=2)
    table.style = "Light Grid Accent 1"
    rows_data = [
        ("Pozisyon", "{{ pozisyon }}"),
        ("Departman", "{{ departman }}"),
        ("Çalışma Modeli", "{{ calisma_modeli }}"),
        ("İşe Başlangıç Tarihi", "{{ baslangic_tarihi }}"),
        ("Aylık Brüt Maaş", "{{ brut_maas_metin }}"),
    ]
    for i, (label, tag) in enumerate(rows_data):
        table.cell(i, 0).text = label
        table.cell(i, 1).text = tag

    
    p_yh = doc.add_paragraph()
    p_yh.add_run("\nYan Haklar ve Olanaklar").bold = True

    doc.add_paragraph("{%p for hak in yan_haklar %}")
    doc.add_paragraph("• {{ hak.baslik }}: {{ hak.aciklama }}")
    doc.add_paragraph("{%p endfor %}")

    
    doc.add_paragraph("{%p if prim_detayi %}")
    p_prim = doc.add_paragraph()
    p_prim.add_run("Performans Primi / İkramiye: ").bold = True
    p_prim.add_run("{{ prim_detayi }}")
    doc.add_paragraph("{%p endif %}")

    
    doc.add_paragraph("\nBu teklif {{ gecerlilik_tarihi }} tarihine kadar geçerlidir. Aramıza katılmanızdan mutluluk duyacağız.")
    doc.add_paragraph("\nSaygılarımızla,\n{{ ik_yetkilisi }}\nİnsan Kaynakları")

    output_path = "templates/is_teklifi_sablonu.docx"
    doc.save(output_path)
    print(f"Şablon oluşturuldu: {output_path}")

if __name__ == "__main__":
    create_offer_template()