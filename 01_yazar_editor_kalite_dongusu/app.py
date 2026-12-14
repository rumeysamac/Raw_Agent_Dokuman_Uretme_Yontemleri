import asyncio
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
from pipeline import generate_document

load_dotenv()

@st.cache_resource
def get_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop

st.set_page_config(page_title="Döküman Üretim Ajanı", page_icon="📄", layout="centered")
st.title("📄 Döküman Üretim Ajanı")
st.caption("Konuyu yaz, Yazar ve Editör ajanları dökümanı hazırlayıp PDF olarak sunsun.")

topic = st.text_area(
    "Döküman Konusu",
    placeholder="Örn: RAG tabanlı kurumsal arama sistemlerinde güvenlik ve erişim kontrolü",
    height=100,
)

max_retries = st.slider("Maksimum Revizyon Turu", min_value=0, max_value=3, value=2)

if st.button("Dökümanı Oluştur", type="primary", use_container_width=True):
    if not topic.strip():
        st.warning("Lütfen önce bir konu gir.")
    else:
        with st.spinner("Ajanlar taslağı yazıyor ve denetliyor..."):
            files = get_event_loop().run_until_complete(
                generate_document(topic.strip(), max_retries=max_retries)
            )

        if not files:
            st.error("İstek güvenlik kontrolünden geçemedi veya döküman üretilemedi. Daha açıklayıcı bir konu dene.")
        else:
            st.success("Döküman başarıyla oluşturuldu!")

            pdf_path: Path = files["pdf"]
            docx_path: Path = files["docx"]
            md_path: Path = files["markdown"]

            # İndirme Butonları
            col1, col2, col3 = st.columns(3)
            with col1:
                st.download_button(
                    label="📕 PDF İndir",
                    data=pdf_path.read_bytes(),
                    file_name=pdf_path.name,
                    mime="application/pdf",
                    use_container_width=True,
                )
            with col2:
                st.download_button(
                    label="📘 Word İndir",
                    data=docx_path.read_bytes(),
                    file_name=docx_path.name,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )
            with col3:
                st.download_button(
                    label="📝 Markdown İndir",
                    data=md_path.read_bytes(),
                    file_name=md_path.name,
                    mime="text/markdown",
                    use_container_width=True,
                )

            # Ekranda Önizleme
            st.divider()
            st.subheader("Önizleme")
            st.markdown(md_path.read_text(encoding="utf-8"))