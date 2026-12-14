import os
import asyncio
import streamlit as st
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered

from agents_config import hr_offer_agent
from renderer import render_offer_docx, convert_docx_to_pdf
from pathlib import Path
from create_template import create_offer_template

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

@st.cache_resource
def get_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop

st.set_page_config(page_title="İK İş Teklif Mektubu Üretici", page_icon="📄", layout="centered")
st.title("📄 İK İş Teklif Mektubu (Yöntem 2: docxtpl)")
st.caption("Dağınık İK notlarını kurumsal Word ve PDF belgesine dönüştürür.")

template_path = str(BASE_DIR / "templates" / "is_teklifi_sablonu.docx")
if not os.path.exists(template_path):
    create_offer_template(template_path)

ornek_not = (
    "Aday: Mehmet Kaya\n"
    "Pozisyon: Senior Backend Developer (Yazılım Geliştirme)\n"
    "Çalışma: Hibrit (haftada 2 gün ofis)\n"
    "Başlangıç: 15.01.2027\n"
    "Maaş: 135000 TL brüt\n"
    "Yan haklar: özel sağlık sigortası, aylık 7500 TL yemek kartı, yıllık 1000 dolar eğitim bütçesi.\n"
    "Prim: Yılda 1 maaş performans ikramiyesi var."
)

ham_not = st.text_area("İK Notlarını Girin:", value=ornek_not, height=200)

if st.button("Teklif Mektubu Oluştur", type="primary"):
    if not ham_not.strip():
        st.warning("Lütfen önce İK notlarını girin.")
    else:
        loop = get_event_loop()
        with st.spinner("Notlar kontrol ediliyor, Word ve PDF hazırlanıyor..."):
            try:
                result = loop.run_until_complete(Runner.run(hr_offer_agent, ham_not))
                offer_data = result.final_output

                docx_path = render_offer_docx(offer_data, template_path=template_path)

                pdf_bytes = None
                pdf_name = None
                pdf_error = None
                try:
                    pdf_path = convert_docx_to_pdf(docx_path)
                    with open(pdf_path, "rb") as f:
                        pdf_bytes = f.read()
                    pdf_name = os.path.basename(pdf_path)
                except Exception as e:
                    pdf_error = str(e)

                with open(docx_path, "rb") as f:
                    docx_bytes = f.read()

                
                st.session_state["offer_result"] = {
                    "data": offer_data,
                    "docx_bytes": docx_bytes,
                    "docx_name": os.path.basename(docx_path),
                    "pdf_bytes": pdf_bytes,
                    "pdf_name": pdf_name,
                    "pdf_error": pdf_error,
                }

            except InputGuardrailTripwireTriggered as e:
                st.session_state.pop("offer_result", None)
                kontrol = e.guardrail_result.output.output_info
                st.error("⚠️ Eksik Bilgi Tespit Edildi — Belge Üretilmedi")
                st.write(kontrol.uyari_mesaji)
                if kontrol.eksik_alanlar:
                    st.info("Eksik zorunlu alanlar: " + ", ".join(kontrol.eksik_alanlar))
            except Exception as exc:
                st.session_state.pop("offer_result", None)
                st.error(f"Beklenmeyen bir hata oluştu: {exc}")

# Üretilen dosyaları göster (sayfa yenilense bile butonlar kalır)
if "offer_result" in st.session_state:
    res = st.session_state["offer_result"]
    offer_data = res["data"]

    st.success("Teklif mektubu hazır!")

    col1, col2, col3 = st.columns(3)
    col1.metric("Aday", offer_data.aday_adi)
    col2.metric("Pozisyon", offer_data.pozisyon)
    col3.metric("Brüt Maaş", f"{offer_data.brut_maas:,}".replace(",", ".") + f" {offer_data.para_birimi}")

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        st.download_button(
            label="📥 Word İndir (.docx)",
            data=res["docx_bytes"],
            file_name=res["docx_name"],
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    with col_btn2:
        if res["pdf_bytes"]:
            st.download_button(
                label="📄 PDF İndir (.pdf)",
                data=res["pdf_bytes"],
                file_name=res["pdf_name"],
                mime="application/pdf",
            )
        else:
            st.warning(f"PDF üretilemedi: {res['pdf_error']}")