import asyncio
import base64
import os
from datetime import datetime
from pathlib import Path
from typing import Literal
import streamlit as st
from dotenv import load_dotenv
from agents import (
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)

from renderer import generate_autonomous_document
from schemas import KodCalistirmaKaydi, OtonomDokumanOzeti

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Otonom Kod Üreten Doküman Ajanı | CodeInterpreterTool",
    page_icon="🐍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
        }
        .app-hero {
            background: linear-gradient(135deg, #0f172a 0%, #312e81 55%, #4f46e5 100%);
            color: #ffffff;
            padding: 1.35rem 1.6rem;
            border-radius: 14px;
            margin-bottom: 1.2rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
        }
        .app-hero h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.55rem;
            font-weight: 700;
            color: #ffffff !important;
        }
        .app-hero p {
            margin: 0;
            font-size: 0.95rem;
            color: #e0e7ff;
        }
        .step-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.55rem;
            margin-top: 0.85rem;
        }
        .step-pill {
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.25);
            color: #f8fafc;
            padding: 0.24rem 0.72rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        .empty-state-box {
            background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%);
            border: 1px dashed #c7d2fe;
            border-radius: 12px;
            padding: 2rem 1.5rem;
            text-align: center;
            color: #334155;
        }
        .empty-state-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 1.25rem;
            text-align: left;
        }
        .feature-mini-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 0.8rem 0.95rem;
        }
        .feature-mini-card strong {
            display: block;
            color: #312e81;
            font-size: 0.88rem;
            margin-bottom: 0.2rem;
        }
        .feature-mini-card span {
            color: #64748b;
            font-size: 0.8rem;
        }
        .counter-bar {
            display: flex;
            justify-content: space-between;
            font-size: 0.78rem;
            color: #64748b;
            margin-top: -0.35rem;
            margin-bottom: 0.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_event_loop():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop


def run_async(coro):
    return get_event_loop().run_until_complete(coro)


ORNEK_SENARYOLAR = {
    "benchmark": {
        "etiket": "⚡ 6 Yöntem Kıyaslama",
        "aciklama": "FPDF2'den CodeInterpreterTool'a kadar tüm PDF yöntemlerini grafik ve tabloyla karşılaştırır.",
        "metin": (
            "Yapay Zeka Destekli PDF Üretim Mimarileri Karşılaştırma Raporu (Hazırlayan: Ar-Ge Ekibi).\n"
            "1) FPDF2: Saf Python, şablonsuz koordinat çizimi, ortalama 8 ms render süresi, ortalama 380 token.\n"
            "2) docxtpl + Word: Kurumsal Word şablonlu, MS Word bağımlı, ortalama 1850 ms süre, ortalama 410 token.\n"
            "3) WeasyPrint: HTML/CSS şablonlu, GTK3 bağımlı, ortalama 55 ms süre, ortalama 430 token.\n"
            "4) Playwright + Chromium: Tam tarayıcı ve V8 JS grafik motoru, ortalama 1200 ms süre, ortalama 560 token.\n"
            "5) Otonom Kod Üreten Ajan (CodeInterpreterTool): Sabit şablon yok, ajan kendi Python kodunu yazıp sandbox'ta çalıştırır, "
            "ortalama 11500 ms toplam süre ve ortalama 2600 token tüketir.\n"
            "Sonuç: Yüksek hacimli standart çıktılarda FPDF2, görsel raporlarda Playwright, şablonsuz serbest tasarımlarda CodeInterpreter seçilmelidir."
        ),
    },
    "butce": {
        "etiket": "🍩 Bütçe & Grafik",
        "aciklama": "Bütçe kalemlerini Matplotlib pasta/halka grafiği ve özet tabloyla PDF'e döker.",
        "metin": (
            "2027 Q1 Yapay Zeka Dönüşüm Projesi Bütçe Dağılım Raporu (Hazırlayan: Veri ve AI Ekibi).\n"
            "Toplam Bütçe: 800.000 TL. Hedef Süre: 12 Hafta. Beklenen Verimlilik Artışı: %38.\n"
            "Bütçe Kalemleri: Bulut GPU ve API Altyapısı 320.000 TL, Otonom Ajan Geliştirme 260.000 TL, "
            "Veri Güvenliği ve KVKK Denetimi 120.000 TL, Eğitim ve Dokümantasyon 100.000 TL.\n"
            "Aksiyon: Aylık API token harcamaları otomatik bütçe uyarılarıyla izlenecektir."
        ),
    },
    "ders_notu": {
        "etiket": "🎓 Ders Notu",
        "aciklama": "Kısa bir akademik konu başlığından tablolu ve grafikli kapsamlı ders notu üretir.",
        "metin": (
            "Bilgisayar Mühendisliği — İşletim Sistemleri Ders Notu: CPU Zamanlama (Scheduling) Algoritmaları.\n"
            "FCFS, SJF, Round Robin (Quantum=4ms) ve Priority Scheduling algoritmalarını çalışma mantığı, "
            "avantaj/dezavantaj (convoy effect, starvation) yönünden açıkla ve örnek ortalama bekleme sürelerini "
            "(FCFS: 14.5 ms, SJF: 7.2 ms, Round Robin: 9.8 ms, Priority: 8.4 ms) hem grafikle hem tabloyla karşılaştır."
        ),
    },
}

SANDBOX_MODLARI: dict[str, Literal["cloud_code_interpreter", "local_isolated_sandbox"]] = {
    "☁️ OpenAI CodeInterpreterTool (Bulut Konteyner)": "cloud_code_interpreter",
    "🛡️ Yerel İzole Python Sandbox (@function_tool)": "local_isolated_sandbox",
}

KUTUPHANE_TERCIHLERI = {
    "Otomatik (Ajan Kendisi Seçsin)": "",
    "ReportLab + Matplotlib (Akıcı Sayfa Düzeni)": "PDF üretimi için `reportlab` (Platypus SimpleDocTemplate/Table) ve grafik için `matplotlib` kullan.",
    "FPDF2 + Matplotlib (Hafif Vektörel Çizim)": "PDF üretimi için `fpdf2` ve grafik varsa `matplotlib` kullan.",
}

TASARIM_STILLERI = {
    "Kurumsal Lacivert & Mavi (Önerilen)": "Koyu lacivert (#0f172a) başlık bandı, mavi (#2563eb) vurgular ve zebra satırlı modern kurumsal tasarım uygula.",
    "Akademik & Ferah Ders Notu": "Açık renkli ferah başlıklar, tanım/uyarı kutuları ve okunaklı akademik ders notu düzeni uygula.",
    "Yönetici Özeti (Kompakt)": "Tek bakışta okunabilen büyük metrik kutuları, net grafik ve aksiyon odaklı kompakt yönetici raporu düzeni uygula.",
}


def metin_ayarla(yeni_metin: str):
    st.session_state["otonom_metin"] = yeni_metin


def arsiv_sec(pdf_yolu: str):
    st.session_state["otonom_arsiv_pdf"] = pdf_yolu
    st.session_state["otonom_hata"] = None


def istek_birlestir(ham_metin: str, kutuphane_secimi: str, tasarim_secimi: str, hazirlayan: str, grafik_istegi: str) -> str:
    temiz = ham_metin.strip()
    if len(temiz) < 12 or len(temiz.split()) < 2:
        return temiz

    ek_notlar = []
    if KUTUPHANE_TERCIHLERI[kutuphane_secimi]:
        ek_notlar.append(f"- Kütüphane Tercihi: {KUTUPHANE_TERCIHLERI[kutuphane_secimi]}")
    if hazirlayan.strip():
        ek_notlar.append(f"- Hazırlayan / Kurum / Ders bilgisi üst bölümde yer alsın: '{hazirlayan.strip()}'")
    if grafik_istegi == "Mutlaka Grafik Çiz ve Göm":
        ek_notlar.append("- Metindeki verilerden mutlaka `matplotlib` ile açıklayıcı bir grafik çizip PDF'e göm.")
    elif grafik_istegi == "Grafik Kullanma (Sadece Metin & Tablo)":
        ek_notlar.append("- Grafik çizme; bilgileri yalnızca şık tablolar ve metin kutularıyla sun.")
    if tasarim_secimi != "Kurumsal Lacivert & Mavi (Önerilen)":
        ek_notlar.append(f"- Görsel Tasarım Stili: {TASARIM_STILLERI[tasarim_secimi]}")

    if not ek_notlar:
        return temiz
    return f"{temiz}\n\n[Kullanıcı Tasarım ve Kod Tercihleri]\n" + "\n".join(ek_notlar)


def pdf_iframe_goster(pdf_bytes: bytes, yukseklik: int = 600):
    b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    st.markdown(
        f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="{yukseklik}" '
        'type="application/pdf" style="border:1px solid #cbd5e1; border-radius:10px; background:#f8fafc;"></iframe>',
        unsafe_allow_html=True,
    )


# ---------------- SIDEBAR: SANDBOX MODU, API & ARŞİV ----------------
with st.sidebar:
    st.markdown("### 🧭 Sandbox & Arşiv Paneli")

    mevcut_key = os.getenv("OPENAI_API_KEY", "").strip()
    if mevcut_key:
        st.success("✅ OpenAI API Anahtarı Hazır")
    else:
        st.warning("⚠️ `.env` içinde API anahtarı bulunamadı.")
        girilen_key = st.text_input("OpenAI API Anahtarı", type="password", placeholder="sk-...")
        if girilen_key.strip():
            os.environ["OPENAI_API_KEY"] = girilen_key.strip()
            st.success("✅ API Anahtarı tanımlandı.")

    secilen_mod_etiket = st.radio(
        "Çalıştırma Ortamı (Sandbox Modu)",
        options=list(SANDBOX_MODLARI.keys()),
        index=0,
        help=(
            "Bulut Modu: OpenAI'ın resmi CodeInterpreterTool Linux konteynerinde çalışır.\n"
            "Yerel Mod: Bilgisayarınızdaki izole alt süreçte (API anahtarlarından arındırılmış geçici dizinde) çalışır."
        ),
    )
    secilen_sandbox_modu = SANDBOX_MODLARI[secilen_mod_etiket]

    if secilen_sandbox_modu == "cloud_code_interpreter":
        st.caption("☁️ **Aktif:** Resmi `CodeInterpreterTool` (OpenAI Linux Konteyneri `/mnt/data`).")
    else:
        st.caption("🛡️ **Aktif:** Yerel İzole Alt Süreç (`@function_tool` + `subprocess -I`). Ek konteyner ücreti yoktur.")

    st.divider()
    st.markdown("#### 📂 Üretilen PDF Geçmişi")
    arsiv_pdfleri = sorted(
        OUTPUTS_DIR.glob("*.pdf"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not arsiv_pdfleri:
        st.caption("Henüz `outputs/` klasöründe üretilmiş PDF yok.")
    else:
        st.caption(f"Son üretilen {min(len(arsiv_pdfleri), 8)} doküman:")
        for pdf_p in arsiv_pdfleri[:8]:
            boyut_kb = round(pdf_p.stat().st_size / 1024, 1)
            tarih_str = datetime.fromtimestamp(pdf_p.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
            kisa_ad = pdf_p.stem.replace("_", " ")
            if len(kisa_ad) > 38:
                kisa_ad = kisa_ad[:37] + "…"
            eslesen_py = pdf_p.with_suffix(".py").exists()

            with st.container(border=True):
                st.markdown(f"**📄 {kisa_ad}**")
                st.caption(f"{tarih_str} • {boyut_kb} KB" + (" • 🐍 Kod Kayıtlı" if eslesen_py else ""))
                st.button(
                    "👁️ Önizlemede Aç",
                    key=f"arsiv_{pdf_p.name}",
                    on_click=arsiv_sec,
                    args=(str(pdf_p),),
                    width="stretch",
                )

    st.divider()
    with st.expander("⚖️ Bu Yöntemin Farkı Nedir?"):
        st.markdown(
            "- **Sabit Şablon Yok:** HTML veya Word şablonu bulunmaz; ajan Python kodunu sıfırdan yazar.\n"
            "- **Otonom Hata Düzeltme:** Yazdığı kod hata verirse Traceback'i okuyup kendi kodunu onarır.\n"
            "- **Maliyet Profili:** Kod yazımı ve olası düzeltme turları nedeniyle **en yüksek token tüketimine** ve en serbest tasarım yapısına sahiptir."
        )


# ---------------- ÜST BAŞLIK KARTI ----------------
st.markdown(
    """
    <div class="app-hero">
        <h1>🐍 Otonom Kod Üreten Doküman Ajanı (Yöntem 6: CodeInterpreterTool)</h1>
        <p>Sabit şablon veya önceden yazılmış çizim kodu olmadan; yapay zekânın kendi Python PDF/grafik kodunu yazıp izole sandbox'ta çalıştırdığı en esnek üretim mimarisi.</p>
        <div class="step-pills">
            <span class="step-pill">1️⃣ Konu veya ham veriyi girin</span>
            <span class="step-pill">2️⃣ Ajan sıfırdan Python kodu yazıp çalıştırsın</span>
            <span class="step-pill">3️⃣ Üretilen PDF'i, Python kodunu ve token maliyetini inceleyin</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------- ANA ÇALIŞMA ALANI ----------------
sol_sutun, sag_sutun = st.columns([1.0, 1.18], gap="large")

with sol_sutun:
    with st.container(border=True):
        st.subheader("✍️ 1. Doküman Talebi ve Tasarım Tercihleri")
        st.caption("Hazır kıyaslama örneklerinden birini yükleyin veya serbest bir belge talebi yazın:")

        b1, b2, b3, b4 = st.columns([1.2, 1.05, 1.0, 0.75])
        b1.button(
            ORNEK_SENARYOLAR["benchmark"]["etiket"],
            help=ORNEK_SENARYOLAR["benchmark"]["aciklama"],
            on_click=metin_ayarla,
            args=(ORNEK_SENARYOLAR["benchmark"]["metin"],),
            width="stretch",
        )
        b2.button(
            ORNEK_SENARYOLAR["butce"]["etiket"],
            help=ORNEK_SENARYOLAR["butce"]["aciklama"],
            on_click=metin_ayarla,
            args=(ORNEK_SENARYOLAR["butce"]["metin"],),
            width="stretch",
        )
        b3.button(
            ORNEK_SENARYOLAR["ders_notu"]["etiket"],
            help=ORNEK_SENARYOLAR["ders_notu"]["aciklama"],
            on_click=metin_ayarla,
            args=(ORNEK_SENARYOLAR["ders_notu"]["metin"],),
            width="stretch",
        )
        b4.button(
            "🗑️ Temizle",
            help="Metin alanını temizler",
            on_click=metin_ayarla,
            args=("",),
            width="stretch",
        )

        with st.expander("📎 Dosyadan Not Yükle (.txt, .md, .csv)"):
            yuklenen = st.file_uploader(
                "Metin tabanlı bir dosya seçin",
                type=["txt", "md", "csv"],
                label_visibility="collapsed",
            )
            if yuklenen is not None:
                ham_bayt = yuklenen.getvalue()
                try:
                    okunan_metin = ham_bayt.decode("utf-8")
                except UnicodeDecodeError:
                    okunan_metin = ham_bayt.decode("cp1254", errors="replace")
                st.caption(f"📄 `{yuklenen.name}` hazır ({len(okunan_metin)} karakter).")
                st.button(
                    "📥 Dosya İçeriğini Metin Alanına Aktar",
                    on_click=metin_ayarla,
                    args=(okunan_metin,),
                    width="stretch",
                )

        ham_metin = st.text_area(
            "Oluşturulmasını istediğiniz dokümanın konusu, notları veya özel sayfa düzeni isteğiniz:",
            key="otonom_metin",
            placeholder=(
                "Örn: '2026 Yılı Siber Güvenlik Olay Müdahale Raporu hazırla; üstte özet kutusu, "
                "ortada saldırı türleri dağılım grafiği ve altta aksiyon tablosu olsun...'"
            ),
            height=235,
        )

        karakter_sayisi = len(ham_metin.strip())
        kelime_sayisi = len(ham_metin.split()) if ham_metin.strip() else 0
        st.markdown(
            f'<div class="counter-bar">'
            f"<span>Uzunluk: <strong>{kelime_sayisi} kelime</strong> ({karakter_sayisi} karakter)</span>"
            f"<span>{'✅ Otonom üretime hazır' if karakter_sayisi >= 10 else '💡 En az birkaç kelimelik konu girin'}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        with st.expander("⚙️ Kod Kütüphanesi ve Tasarım Yönlendirmeleri (İsteğe Bağlı)", expanded=False):
            c_ayar1, c_ayar2 = st.columns(2)
            with c_ayar1:
                secilen_kutuphane = st.selectbox(
                    "Tercih Edilen Python Kütüphanesi",
                    options=list(KUTUPHANE_TERCIHLERI.keys()),
                    help="Ajanın PDF kodunu yazarken hangi kütüphaneyi kullanacağını yönlendirir.",
                )
                hazirlayan_bilgisi = st.text_input(
                    "Hazırlayan / Kurum / Ders Adı",
                    placeholder="Örn: Ar-Ge Ekibi, BLM302...",
                )
            with c_ayar2:
                secilen_tasarim = st.selectbox(
                    "Görsel Tasarım Üslubu",
                    options=list(TASARIM_STILLERI.keys()),
                )
                secilen_grafik_istegi = st.selectbox(
                    "Grafik Çizimi",
                    options=[
                        "Otomatik (Sayısal Veri Varsa Çiz)",
                        "Mutlaka Grafik Çiz ve Göm",
                        "Grafik Kullanma (Sadece Metin & Tablo)",
                    ],
                )

        calistir_btn = st.button(
            "🚀 Otonom Python Kodu Yazdır ve PDF Üret",
            type="primary",
            width="stretch",
            disabled=not bool(os.getenv("OPENAI_API_KEY", "").strip()),
        )

        if calistir_btn:
            if not ham_metin.strip():
                st.warning("Lütfen önce bir konu yazın veya hazır örneklerden birini seçin.")
            else:
                st.session_state["otonom_arsiv_pdf"] = None
                tam_istek = istek_birlestir(
                    ham_metin=ham_metin,
                    kutuphane_secimi=secilen_kutuphane,
                    tasarim_secimi=secilen_tasarim,
                    hazirlayan=hazirlayan_bilgisi,
                    grafik_istegi=secilen_grafik_istegi,
                )

                with st.status("Otonom ajan Python kodunu yazıyor ve sandbox içinde çalıştırıyor...", expanded=True) as durum:
                    try:
                        st.write(f"🛠️ **Çalışma Ortamı:** {secilen_mod_etiket}")
                        st.write("🐍 Ajan belge tasarımını kurguluyor, Python betiğini yazıyor ve PDF çıktısını doğruluyor...")

                        cikti = run_async(
                            generate_autonomous_document(
                                kullanici_istegi=tam_istek,
                                sandbox_modu=secilen_sandbox_modu,
                            )
                        )
                        st.session_state["otonom_cikti"] = cikti
                        st.session_state["otonom_hata"] = None
                        durum.update(
                            label=(
                                f"✅ Tamamlandı! ({cikti['kod_turu_sayisi']} kod turu • "
                                f"{cikti['total_tokens']} token • {round(cikti['toplam_sure_ms'] / 1000, 1)} sn)"
                            ),
                            state="complete",
                            expanded=False,
                        )
                        st.toast("Ajan Python kodunu çalıştırdı ve PDF'i üretti!", icon="🐍")
                    except InputGuardrailTripwireTriggered as e:
                        detay = e.guardrail_result.output.output_info
                        st.session_state["otonom_cikti"] = None
                        st.session_state["otonom_hata"] = {
                            "baslik": "Girdi Doğrulamadan Geçemedi",
                            "mesaj": detay.red_nedeni,
                            "ipucu": "Anlamlı bir konu başlığı, ders konusu veya toplantı/bütçe verisi girin.",
                        }
                        durum.update(label="⚠️ Girdi reddedildi", state="error", expanded=False)
                    except OutputGuardrailTripwireTriggered as e:
                        detay = e.guardrail_result.output.output_info
                        st.session_state["otonom_cikti"] = None
                        st.session_state["otonom_hata"] = {
                            "baslik": "Çıktı Kalite Denetimine Takıldı",
                            "mesaj": str(detay),
                            "ipucu": "Lütfen tekrar deneyin veya isteğinizi biraz daha detaylandırın.",
                        }
                        durum.update(label="⚠️ Çıktı kalite kontrolüne takıldı", state="error", expanded=False)
                    except Exception as ex:
                        st.session_state["otonom_cikti"] = None
                        st.session_state["otonom_hata"] = {
                            "baslik": "Çalıştırma Sırasında Hata Oluştu",
                            "mesaj": str(ex),
                            "ipucu": (
                                "Bulut konteyner modunda hesap yetkisi/kota sorunu yaşarsanız sol menüden "
                                "'🛡️ Yerel İzole Python Sandbox' moduna geçerek ek konteyner maliyeti olmadan çalıştırabilirsiniz."
                            ),
                        }
                        durum.update(label="❌ Hata oluştu", state="error", expanded=False)


with sag_sutun:
    with st.container(border=True):
        st.subheader("📄 2. Önizleme, Üretilen Kod ve Maliyet Merkezi")

        hata = st.session_state.get("otonom_hata")
        secili_arsiv = st.session_state.get("otonom_arsiv_pdf")
        aktif = st.session_state.get("otonom_cikti")

        if hata:
            st.error(f"**⚠️ {hata['baslik']}**\n\n{hata['mesaj']}")
            st.info(f"💡 **Öneri:** {hata['ipucu']}")

        elif secili_arsiv and os.path.exists(secili_arsiv):
            arsiv_path = Path(secili_arsiv)
            pdf_bytes = arsiv_path.read_bytes()
            py_path = arsiv_path.with_suffix(".py")
            boyut_kb = round(len(pdf_bytes) / 1024, 1)
            tarih_str = datetime.fromtimestamp(arsiv_path.stat().st_mtime).strftime("%d.%m.%Y %H:%M")

            c_ust1, c_ust2 = st.columns([2.2, 1])
            with c_ust1:
                st.markdown(f"**📂 Arşiv Dokümanı:** `{arsiv_path.name}`")
                st.caption(f"Tarih: {tarih_str} • Boyut: {boyut_kb} KB")
            with c_ust2:
                if aktif:
                    if st.button("↩️ Son Üretilene Dön", width="stretch"):
                        st.session_state["otonom_arsiv_pdf"] = None
                        st.rerun()

            dl_a1, dl_a2 = st.columns([1.4, 1])
            with dl_a1:
                st.download_button(
                    label=f"📥 PDF Dokümanını İndir ({boyut_kb} KB)",
                    data=pdf_bytes,
                    file_name=arsiv_path.name,
                    mime="application/pdf",
                    type="primary",
                    width="stretch",
                )
            with dl_a2:
                if py_path.exists():
                    st.download_button(
                        label="🐍 Python Kodunu İndir (.py)",
                        data=py_path.read_bytes(),
                        file_name=py_path.name,
                        mime="text/x-python",
                        width="stretch",
                    )

            if py_path.exists():
                t_apdf, t_akod = st.tabs(["📄 A4 PDF Önizleme", "🐍 Bu PDF'i Üreten Python Kodu"])
                with t_apdf:
                    pdf_iframe_goster(pdf_bytes, yukseklik=590)
                with t_akod:
                    st.code(py_path.read_text(encoding="utf-8"), language="python")
            else:
                pdf_iframe_goster(pdf_bytes, yukseklik=590)

        elif aktif:
            ozet_obj: OtonomDokumanOzeti = aktif["ozet"]
            adimlar: list[KodCalistirmaKaydi] = aktif["adimlar"]
            pdf_kb = round(len(aktif["pdf_bytes"]) / 1024, 1)
            sure_sn = round(aktif["toplam_sure_ms"] / 1000, 2)
            pdf_dosya_adi = os.path.basename(aktif["pdf_path"])
            py_dosya_adi = Path(pdf_dosya_adi).with_suffix(".py").name

            st.markdown(f"#### {ozet_obj.ana_baslik}")
            st.caption(f"**Tür:** {ozet_obj.dokuman_turu} • **Tasarım Özeti:** {ozet_obj.tasarim_ve_icerik_ozeti}")

            m1, m2, m3, m4 = st.columns(4)
            hata_etiketi = (
                f"{aktif['hatali_tur_sayisi']} Hata Onarıldı"
                if aktif["hatali_tur_sayisi"] > 0
                else "İlk Turda Hatasız"
            )
            m1.metric("Kod Çalıştırma", f"{aktif['kod_turu_sayisi']} Tur", hata_etiketi, delta_color="off")
            m2.metric(
                "Yazılan Python Kodu",
                f"{aktif['son_kod_satiri']} Satır",
                ", ".join(aktif["kullanilan_kutuphaneler"][:2]) or "Python",
                delta_color="off",
            )
            m3.metric(
                "Toplam Token",
                f"{aktif['total_tokens']:,}",
                f"G:{aktif['input_tokens']} | Ç:{aktif['output_tokens']}",
                delta_color="off",
            )
            m4.metric(
                "Uçtan Uca Süre",
                f"{sure_sn} sn",
                f"{aktif['sayfa_sayisi']} Sayfa • {pdf_kb} KB",
                delta_color="off",
            )

            d1, d2 = st.columns([1.4, 1])
            with d1:
                st.download_button(
                    label=f"📥 Üretilen A4 PDF İndir ({pdf_kb} KB)",
                    data=aktif["pdf_bytes"],
                    file_name=pdf_dosya_adi,
                    mime="application/pdf",
                    type="primary",
                    width="stretch",
                )
            with d2:
                if aktif.get("son_kod"):
                    st.download_button(
                        label="🐍 Ajanın Yazdığı Kodu İndir (.py)",
                        data=aktif["son_kod"].encode("utf-8"),
                        file_name=py_dosya_adi,
                        mime="text/x-python",
                        width="stretch",
                    )

            tab_pdf, tab_kod, tab_gunluk = st.tabs(
                ["📄 A4 PDF Önizleme", "🐍 Ajanın Yazdığı Python Kodu", "🔍 Sandbox Günlüğü & Token Analizi"]
            )
            with tab_pdf:
                pdf_iframe_goster(aktif["pdf_bytes"], yukseklik=590)

            with tab_kod:
                if aktif.get("son_kod"):
                    st.caption(
                        "Aşağıdaki Python kodu hiçbir hazır şablon olmadan yapay zeka tarafından sıfırdan yazılıp çalıştırılmıştır:"
                    )
                    st.code(aktif["son_kod"], language="python")
                else:
                    st.info("Bu çalıştırmada kod metni yakalanamadı.")

            with tab_gunluk:
                st.markdown("##### 🪙 Token ve Öngörülebilirlik Maliyet Tablosu")
                st.dataframe(
                    [
                        {
                            "Sandbox Ortamı": (
                                "OpenAI CodeInterpreterTool (Bulut)"
                                if aktif["sandbox_modu"] == "cloud_code_interpreter"
                                else "Yerel İzole Python Sandbox"
                            ),
                            "LLM İstek Sayısı": aktif["llm_istek_sayisi"],
                            "Girdi (Input) Token": aktif["input_tokens"],
                            "Çıktı (Output) Token": aktif["output_tokens"],
                            "Toplam Token": aktif["total_tokens"],
                            "Kod Turu / Hata Onarımı": f"{aktif['kod_turu_sayisi']} / {aktif['hatali_tur_sayisi']}",
                            "Toplam Süre (ms)": aktif["toplam_sure_ms"],
                        }
                    ],
                    width="stretch",
                    hide_index=True,
                )

                st.markdown("##### 🔄 Tur Bazlı Sandbox Çalıştırma Geçmişi")
                if not adimlar:
                    st.info("Detaylı adım kaydı bulunmuyor.")
                for adim in adimlar:
                    durum_ikon = "✅" if adim.basarili_mi else "🛠️ (Hata Alındı -> Sonraki Turda Onarıldı)"
                    baslik = f"Tur {adim.tur_no}: {adim.aciklama} — {durum_ikon}"
                    with st.expander(baslik, expanded=not adim.basarili_mi):
                        if adim.stderr:
                            st.error(f"**Hata / Traceback:**\n```\n{adim.stderr}\n```")
                        if adim.stdout:
                            st.text(f"Konsol Çıktısı:\n{adim.stdout}")
                        if adim.kod:
                            st.code(adim.kod, language="python")

        else:
            st.markdown(
                """
                <div class="empty-state-box">
                    <div style="font-size:2.4rem; margin-bottom:0.4rem;">🐍</div>
                    <h4 style="margin:0 0 0.4rem 0; color:#0f172a;">Otonom Kod Üretim Merkezi Hazır</h4>
                    <p style="margin:0; font-size:0.9rem; color:#475569;">
                        Soldan bir örnek senaryo seçip <strong>Otonom Python Kodu Yazdır ve PDF Üret</strong> butonuna bastığınızda,
                        ajan PDF'i oluşturacak Python betiğini sıfırdan yazıp sandbox içinde çalıştıracaktır.
                    </p>
                    <div class="empty-state-grid">
                        <div class="feature-mini-card">
                            <strong>🧩 Şablonsuz Tam Esneklik</strong>
                            <span>Sabit HTML/Word kalıbı yoktur; her belgeye özel sayfa düzeni ve Matplotlib grafik kodu yazılır.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>🔄 Otonom Hata Onarımı (Self-Healing)</strong>
                            <span>Kodda sözdizimi veya font/boyut hatası çıkarsa ajan Traceback'i okuyup kendi kodunu düzeltir.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>☁️ / 🛡️ Çift Sandbox Desteği</strong>
                            <span>İster OpenAI Bulut <code>CodeInterpreterTool</code>, ister yerel izole alt süreçte çalıştırın.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>🪙 Şeffaf Token & Kod İnceleme</strong>
                            <span>Üretilen PDF ile birlikte ajanın yazdığı <code>.py</code> kodunu ve token faturasını canlı görün.</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
