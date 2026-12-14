import asyncio
import sys
from dotenv import load_dotenv
from agents import (
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)

from renderer import generate_autonomous_document

load_dotenv()

ORNEK_NOT = """
PDF Üretim Motorları Mimari ve Maliyet Karşılaştırması (Hazırlayan: Ar-Ge Yazılım Ekibi).
1) FPDF2: Saf Python, şablon bağımlılığı yok, ortalama 6 ms render süresi, ~350 toplam token.
2) WeasyPrint: HTML/CSS şablonlu, GTK3 bağımlı, ortalama 55 ms render süresi, ~420 toplam token.
3) Playwright + Chromium: Gerçek tarayıcı ve V8 JS motoru, ortalama 1150 ms render süresi, ~200 MB RAM, ~550 toplam token.
4) CodeInterpreterTool (Otonom Kod Üreten Ajan): Sabit şablon yok, ajan kendi Python kodunu yazıp sandbox içinde çalıştırır, ortalama 12000 ms toplam süre, ~2500+ toplam token.
Sonuç: Standart yüksek hacimli belgelerde FPDF2, görsel şablonlu raporlarda Playwright, şablonsuz esnek/özel tasarımlarda CodeInterpreterTool tercih edilmelidir.
"""


async def main():
    yerel_mi = "--local" in sys.argv
    mod = "local_isolated_sandbox" if yerel_mi else "cloud_code_interpreter"
    mod_adi = "Yerel İzole Python Sandbox (@function_tool)" if yerel_mi else "OpenAI CodeInterpreterTool (Bulut Konteyner)"

    print(f"Girdi denetleniyor ve [{mod_adi}] üzerinde otonom Python kodu yazılarak PDF üretiliyor...")
    try:
        cikti = await generate_autonomous_document(ORNEK_NOT, sandbox_modu=mod)

        print(f"\n✅ PDF Doküman Üretildi : {cikti['pdf_path']}")
        if cikti.get("py_path"):
            print(f"🐍 Üretilen Python Kodu : {cikti['py_path']}")
        print(f"📑 Algılanan Tür & Sayfa: {cikti['dokuman_turu']} | {cikti['sayfa_sayisi']} Sayfa")
        print(f"🧰 Seçilen Kütüphaneler : {', '.join(cikti['kullanilan_kutuphaneler']) or '-'}")
        print(
            f"🔄 Kod Çalıştırma Turu  : {cikti['kod_turu_sayisi']} tur "
            f"(Otonom düzeltilen hata: {cikti['hatali_tur_sayisi']})"
        )
        print(f"📏 Yazılan Python Kodu  : {cikti['son_kod_satiri']} satır (Toplam: {cikti['toplam_kod_satiri']} satır)")
        print(
            f"🪙 Token Tüketimi       : {cikti['total_tokens']} token "
            f"(Girdi: {cikti['input_tokens']} | Çıktı: {cikti['output_tokens']} | İstek: {cikti['llm_istek_sayisi']})"
        )
        print(f"⏱️ Toplam Uçtan Uca Süre: {cikti['toplam_sure_ms']} ms")

    except InputGuardrailTripwireTriggered as e:
        detay = e.guardrail_result.output.output_info
        print(f"\n⚠️ Girdi reddedildi: {detay.red_nedeni}")
    except OutputGuardrailTripwireTriggered as e:
        detay = e.guardrail_result.output.output_info
        print(f"\n⚠️ Çıktı kalite kontrolüne takıldı: {detay}")
    except Exception as exc:
        print(f"\n❌ Beklenmeyen bir hata oluştu: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
