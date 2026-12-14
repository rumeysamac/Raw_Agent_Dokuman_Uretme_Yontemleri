import asyncio
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered

from agents_config import proposal_agent
from renderer import render_proposal_pdf

load_dotenv()


async def main():
    ham_musteri_notu = """
    Müşteri: Kuzey Lojistik A.Ş. - İlgili kişi: Selin Demir
    Proje: Yapay Zeka Destekli Sevkiyat ve Depo Takip Paneli
    Tarih: 09.12.2026, geçerlilik 15 gün, teklif no TKL-2026-108.
    Aşamalar:
    - Analiz ve Mimari (2 Hafta): Sistem gereksinim raporu ve ekran tasarımları
    - Geliştirme (5 Hafta): Web paneli, ERP entegrasyonu ve AI rota öneri motoru
    - Test ve Canlıya Geçiş (1 Hafta): Kullanıcı eğitimleri ve canlı sunucu kurulumu
    Fiyatlar:
    - Sistem Analizi ve UI/UX Tasarım: 1 adet, 65000 TL
    - Yazılım Geliştirme ve AI Entegrasyonu: 1 adet, 240000 TL
    - Yıllık Bakım ve Destek Paketi: 12 ay, aylık 8500 TL
    KDV %20. Ödeme: %40 başlangıçta, %60 proje tesliminde.
    """

    print("Müşteri notu denetleniyor ve teklif PDF'i hazırlanıyor...")
    try:
        result = await Runner.run(proposal_agent, ham_musteri_notu)
        proposal_data = result.final_output

        pdf_path, _, totals = render_proposal_pdf(proposal_data)
        print(f"PDF teklif üretildi: {pdf_path}")
        print(f"Genel Toplam (KDV Dahil): {totals['genel_toplam_metin']}")

    except InputGuardrailTripwireTriggered as e:
        kontrol = e.guardrail_result.output.output_info
        print("\n⚠️ Eksik Bilgi Tespit Edildi — Teklif Üretilmedi!")
        print(f"Uyarı: {kontrol.uyari_mesaji}")
        if kontrol.eksik_alanlar:
            print("Eksik alanlar:", ", ".join(kontrol.eksik_alanlar))
    except Exception as exc:
        print(f"\nBeklenmeyen bir hata oluştu: {exc}")


if __name__ == "__main__":
    asyncio.run(main())