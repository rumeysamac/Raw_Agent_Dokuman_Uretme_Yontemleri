import asyncio
import base64
import os
import streamlit as st
from dotenv import load_dotenv
from agents import Runner, InputGuardrailTripwireTriggered
from agents_config import document_agent
from renderer import render_document_pdf

load_dotenv()

st.set_page_config(page_title="Evrensel Doküman Üretici (FPDF2)", layout="wide")


@st.cache_resource
def get_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop


def run_async(coro):
    return get_event_loop().run_until_complete(coro)


def ornek_yukle(metin: str):
    st.session_state["metin_alani"] = metin


ORNEK_TOPLANTI = (
    "10 Aralık 2026 Ürün Geliştirme Toplantısı. Katılımcılar: Selin, Mert, Can.\n"
    "Gündem: Mobil uygulama giriş ekranındaki yavaşlık ve yeni bildirim altyapısı.\n"
    "Kararlar: OAuth token önbellekleme süresi 24 saate çıkarılacak (Sorumlu: Mert, Termin: 15 Aralık). "
    "Push bildirim servisi Firebase'den kendi kuyruk sistemimize taşınacak (Sorumlu: Can, Termin: 22 Aralık). "
    "Performans hedefi giriş süresini 2.4 saniyeden 0.6 saniyeye indirmek."
)

ORNEK_RAPOR = (
    "PDF Üretim Motorları Performans Analizi.\n"
    "WeasyPrint HTML/CSS tabanlıdır, GTK3 bağımlılığı vardır ve ortalama 55 ms'de PDF üretir. "
    "FPDF2 saf Python tabanlıdır, dış bağımlılığı yoktur ve ortalama 6 ms'de vektörel PDF çizer. "
    "Playwright arka planda Chromium çalıştırır, JavaScript grafiklerini destekler ancak 550 MB disk ve yüksek RAM kullanır. "
    "Sonuç: Yüksek hacimli mikroservislerde FPDF2, karmaşık grafikli raporlarda Playwright tercih edilmelidir."
)

ORNEK_PLAN = (
    "Kapadokya Kültür ve Doğa Gezisi (18-20 Mayıs).\n"
    "1. Gün: Göreme Açık Hava Müzesi, Paşabağ Vadisi ve gün batımında Kızılçukur yürüyüşü.\n"
    "2. Gün: Sabah 05:30 sıcak hava balonu turu, öğleden sonra Derinkuyu Yeraltı Şehri ve Ihlara Vadisi.\n"
    "3. Gün: Ürgüp merkez, Asmalı Konak ziyareti ve yerel çömlek atölyesi deneyimi.\n"
    "Not: Sabah balon uçuşu için rüzgar durumu bir gece önceden kontrol edilmeli ve kalın kıyafet alınmalıdır."
)

st.title("Evrensel Doküman Üretim Ajanı (Yöntem 4: FPDF2)")
st.caption("Konu bağımsız yapısal çıkarım • Dinamik tablo ve bölüm motoru")

col1, col2 = st.columns([1, 1.15], gap="large")

with col1:
    ham_metin = st.text_area(
        "Doküman üretmek istediğiniz konuyu veya ham notlarınızı buraya yazın:",
        key="metin_alani",
        placeholder="Örn: Yapay zeka ajanlarının kurumsal kullanımı hakkında kapsamlı bir teknik rapor hazırla...",
        height=260,
    )

    st.caption("İsterseniz hazır örneklerden birini kutuya doldurun:")
    b1, b2, b3 = st.columns(3)
    b1.button("Toplantı Tutanağı", on_click=ornek_yukle, args=(ORNEK_TOPLANTI,), use_container_width=True)
    b2.button("Teknik Rapor", on_click=ornek_yukle, args=(ORNEK_RAPOR,), use_container_width=True)
    b3.button("Gezi Planı", on_click=ornek_yukle, args=(ORNEK_PLAN,), use_container_width=True)

    st.write("")
    if st.button("Dokümanı PDF Olarak Üret", type="primary", use_container_width=True):
        if not ham_metin.strip():
            st.warning("Lütfen yukarıdaki metin kutusuna bir konu veya not yazın.")
        else:
            with st.spinner("İçerik analiz ediliyor ve PDF oluşturuluyor..."):
                try:
                    result = run_async(Runner.run(document_agent, ham_metin))
                    st.session_state["doc_cikti"] = render_document_pdf(result.final_output)
                    st.session_state["doc_hata"] = None
                except InputGuardrailTripwireTriggered as e:
                    detay = e.guardrail_result.output.output_info
                    st.session_state["doc_cikti"] = None
                    st.session_state["doc_hata"] = f"Girdi Yetersiz: {detay.red_nedeni}"
                except Exception as ex:
                    st.session_state["doc_cikti"] = None
                    st.session_state["doc_hata"] = f"Hata: {ex}"

with col2:
    if st.session_state.get("doc_hata"):
        st.error(st.session_state["doc_hata"])
    elif st.session_state.get("doc_cikti"):
        cikti = st.session_state["doc_cikti"]
        m1, m2, m3 = st.columns(3)
        m1.metric("Algılanan Tür", cikti["dokuman_turu"])
        m2.metric("Bölüm Sayısı", cikti["bolum_sayisi"])
        m3.metric("Render Süresi", f"{cikti['render_sure_ms']} ms")

        st.download_button(
            label="PDF Dokümanı İndir",
            data=cikti["pdf_bytes"],
            file_name=os.path.basename(cikti["pdf_path"]),
            mime="application/pdf",
            use_container_width=True,
        )

        b64_pdf = base64.b64encode(cikti["pdf_bytes"]).decode("utf-8")
        st.markdown(
            f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="520" type="application/pdf" style="border:1px solid #cbd5e1; border-radius:8px;"></iframe>',
            unsafe_allow_html=True,
        )
    else:
        st.info("Soldaki kutuya istediğiniz konuyu yazıp 'Dokümanı PDF Olarak Üret' butonuna basın.")