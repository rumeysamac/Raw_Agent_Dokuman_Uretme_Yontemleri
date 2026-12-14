import asyncio
from dotenv import load_dotenv
from agents import (
    Runner,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)

from agents_config import visual_document_agent
from renderer import render_document_playwright

load_dotenv()

ORNEK_NOT = """
PDF Üretim Motorları Performans ve Mimari Analizi.
1) FPDF2: Saf Python tabanlıdır, dış bağımlılığı yoktur, ortalama 6 ms sürede PDF çizer, disk maliyeti ~2 MB.
2) WeasyPrint: HTML/CSS tabanlıdır, GTK3 sistem kütüphanesi ister, JavaScript çalıştırmaz, ortalama 55 ms sürer, disk maliyeti ~85 MB.
3) Playwright + Chromium: Gerçek başsız tarayıcı ve V8 JS motoru çalıştırır, dinamik grafik çizer, ortalama 1100 ms sürer, disk maliyeti ~550 MB.
Sonuç: Yüksek hacimli mikroservislerde FPDF2, dinamik JS grafikli yönetim raporlarında Playwright seçilmelidir.
"""


async def main():
    print("Girdi denetleniyor ve Headless Chromium ile görsel PDF hazırlanıyor...")
    try:
        result = await Runner.run(visual_document_agent, ORNEK_NOT)
        cikti = await render_document_playwright(result.final_output)

        print(f"PDF doküman üretildi : {cikti['pdf_path']}")
        print(f"Algılanan Tür        : {cikti['dokuman_turu']} | Bölüm Sayısı: {cikti['bolum_sayisi']}")
        print(f"JS Dinamik Grafik    : {'Evet' if cikti['grafik_var_mi'] else 'Hayır'}")
        print(f"Chromium Render Süre : {cikti['render_sure_ms']} ms")
        print(f"Chromium Tepe RAM    : {cikti['chromium_ram_mb']} MB")

    except InputGuardrailTripwireTriggered as e:
        detay = e.guardrail_result.output.output_info
        print(f"\n⚠️ Girdi reddedildi: {detay.red_nedeni}")
    except OutputGuardrailTripwireTriggered as e:
        detay = e.guardrail_result.output.output_info
        print(f"\n⚠️ Çıktı kalite kontrolüne takıldı: {detay}")
    except Exception as exc:
        print(f"\nBeklenmeyen bir hata oluştu: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
