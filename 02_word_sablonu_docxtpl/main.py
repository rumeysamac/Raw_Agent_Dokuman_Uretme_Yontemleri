import os
import asyncio
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered

from agents_config import hr_offer_agent
from renderer import render_offer_docx, convert_docx_to_pdf
from pathlib import Path
from create_template import create_offer_template

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

async def main():
    template_path = str(BASE_DIR / "templates" / "is_teklifi_sablonu.docx")
    if not os.path.exists(template_path):
        create_offer_template(template_path)

    ham_ik_notu = """
    Aday: Mehmet Kaya
    Pozisyon: Senior Backend Developer (Yazılım Geliştirme ekibi)
    Çalışma: Hibrit (haftada 2 gün ofis)
    Başlangıç: 15.01.2027
    Maaş: 135000 TL brüt
    Yan haklar: özel sağlık sigortası (aile dahil), aylık 7500 TL yemek kartı, yıllık 1000 dolar eğitim bütçesi.
    Prim: Yılda 1 maaş performans ikramiyesi var.
    Teklif tarihi 09.12.2026, geçerlilik 16.12.2026 olsun.
    """

    print("Notlar kontrol ediliyor ve teklif verisi hazırlanıyor...")
    try:
        result = await Runner.run(hr_offer_agent, ham_ik_notu)
        offer_data = result.final_output

        docx_file = render_offer_docx(offer_data, template_path=template_path)
        print(f"Word dosyası üretildi: {docx_file}")

        pdf_file = convert_docx_to_pdf(docx_file)
        print(f"PDF dosyası üretildi: {pdf_file}")

    except InputGuardrailTripwireTriggered as e:
        kontrol = e.guardrail_result.output.output_info
        print("\n⚠️ Eksik Bilgi Tespit Edildi — Belge Üretilmedi!")
        print(f"Uyarı: {kontrol.uyari_mesaji}")
        if kontrol.eksik_alanlar:
            print("Eksik alanlar:", ", ".join(kontrol.eksik_alanlar))
    except Exception as exc:
        print(f"\nBeklenmeyen bir hata oluştu: {exc}")

if __name__ == "__main__":
    asyncio.run(main())