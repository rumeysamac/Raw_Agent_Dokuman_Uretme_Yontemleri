import os
import asyncio
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered

from agents_config import proposal_agent
from renderer import render_proposal_pdf

load_dotenv()


@st.cache_resource
def get_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop


st.set_page_config(page_title="Kurumsal Proje Teklifi Üretici", page_icon="📑", layout="centered")
st.title("📑 Kurumsal Proje Teklifi (Yöntem 3: WeasyPrint)")
st.caption("Dağınık toplantı notlarını HTML/CSS şablonuyla baskı kalitesinde PDF teklife dönüştürür.")

ornek_not = (
    "Müşteri: Kuzey Lojistik A.Ş. - İlgili kişi: Selin Demir\n"
    "Proje: Yapay Zeka Destekli Sevkiyat ve Depo Takip Paneli\n"
    "Aşamalar:\n"
    "- Analiz ve Mimari (2 Hafta): Gereksinim raporu ve ekran tasarımları\n"
    "- Geliştirme (5 Hafta): Web paneli, ERP entegrasyonu ve AI rota öneri motoru\n"
    "- Test ve Canlıya Geçiş (1 Hafta): Eğitim ve canlı kurulum\n"
    "Fiyatlar:\n"
    "- Sistem Analizi ve UI/UX Tasarım: 1 adet, 65000 TL\n"
    "- Yazılım Geliştirme ve AI Entegrasyonu: 1 adet, 240000 TL\n"
    "- Bakım ve Destek Paketi: 12 ay, aylık 8500 TL\n"
    "KDV %20. Ödeme: %40 peşin, %60 teslimatta."
)

ham_not = st.text_area("Müşteri Görüşme Notlarını Girin:", value=ornek_not, height=230)

if st.button("Proje Teklifi PDF Oluştur", type="primary"):
    if not ham_not.strip():
        st.warning("Lütfen önce görüşme notlarını girin.")
    else:
        loop = get_event_loop()
        with st.spinner("Notlar kontrol ediliyor, hesaplamalar yapılıyor ve PDF basılıyor..."):
            try:
                result = loop.run_until_complete(Runner.run(proposal_agent, ham_not))
                proposal_data = result.final_output

                pdf_path, html_content, totals = render_proposal_pdf(proposal_data)

                with open(pdf_path, "rb") as f:
                    pdf_bytes = f.read()

                st.session_state["proposal_result"] = {
                    "data": proposal_data,
                    "pdf_bytes": pdf_bytes,
                    "pdf_name": os.path.basename(pdf_path),
                    "html_content": html_content,
                    "totals": totals,
                }

            except InputGuardrailTripwireTriggered as e:
                st.session_state.pop("proposal_result", None)
                kontrol = e.guardrail_result.output.output_info
                st.error("⚠️ Eksik Bilgi Tespit Edildi — Teklif Üretilmedi")
                st.write(kontrol.uyari_mesaji)
                if kontrol.eksik_alanlar:
                    st.info("Eksik zorunlu alanlar: " + ", ".join(kontrol.eksik_alanlar))
            except Exception as exc:
                st.session_state.pop("proposal_result", None)
                st.error(f"Beklenmeyen bir hata oluştu: {exc}")

if "proposal_result" in st.session_state:
    res = st.session_state["proposal_result"]
    data = res["data"]
    totals = res["totals"]

    st.success("Kurumsal proje teklifi hazır!")

    col1, col2, col3 = st.columns(3)
    col1.metric("Müşteri", data.musteri_firma)
    col2.metric("Ara Toplam", totals["ara_toplam_metin"])
    col3.metric("Genel Toplam", totals["genel_toplam_metin"])

    st.download_button(
        label="📄 PDF Teklifi İndir (.pdf)",
        data=res["pdf_bytes"],
        file_name=res["pdf_name"],
        mime="application/pdf",
    )

    with st.expander("🔍 Belge Önizlemesi", expanded=True):
        components.html(res["html_content"], height=750, scrolling=True)