import asyncio
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered
from agents_config import document_agent
from renderer import render_document_pdf

load_dotenv()

ORNEK_NOT = """
10 Aralık 2026 Ürün Geliştirme Toplantısı. Katılımcılar: Selin, Mert, Can.
Gündem: Mobil uygulama giriş ekranındaki yavaşlık ve yeni bildirim altyapısı.
Kararlar: OAuth token önbellekleme süresi 24 saate çıkarılacak (Sorumlu: Mert, Termin: 15 Aralık).
Push bildirim servisi Firebase'den kendi kuyruk sistemimize taşınacak (Sorumlu: Can, Termin: 22 Aralık).
Performans hedefi giriş süresini 2.4 saniyeden 0.6 saniyeye indirmek.
"""


async def main():
    print("Girdi denetleniyor ve FPDF2 ile doküman PDF'i hazırlanıyor...")
    try:
        result = await Runner.run(document_agent, ORNEK_NOT)
        cikti = render_document_pdf(result.final_output)
        print(f"PDF doküman üretildi: {cikti['pdf_path']}")
        print(f"Algılanan Tür: {cikti['dokuman_turu']} | Bölüm Sayısı: {cikti['bolum_sayisi']}")
        print(f"Saf Python (FPDF2) Render Süresi: {cikti['render_sure_ms']} ms")
    except InputGuardrailTripwireTriggered as e:
        detay = e.guardrail_result.output.output_info
        print(f"Girdi reddedildi! Neden: {detay.red_nedeni}")
    except Exception as exc:
        print(f"\nBeklenmeyen bir hata oluştu: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
