import asyncio
import base64
import os
import time
from datetime import datetime
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from agents import (
    Runner,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)

from agents_config import visual_document_agent
from renderer import render_document_playwright
from schemas import GorselDokumanVerisi

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Görsel Doküman Üretici | Playwright + Chromium",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Kurumsal ve ferah arayüz stilleri
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
        }
        .app-hero {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 58%, #2563eb 100%);
            color: #ffffff;
            padding: 1.35rem 1.6rem;
            border-radius: 14px;
            margin-bottom: 1.2rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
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
            color: #dbeafe;
        }
        .step-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.55rem;
            margin-top: 0.85rem;
        }
        .step-pill {
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.24);
            color: #f8fafc;
            padding: 0.24rem 0.72rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        .empty-state-box {
            background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
            border: 1px dashed #cbd5e1;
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
            color: #1e3a8a;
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
        "etiket": "⚡ Motor Kıyaslama",
        "aciklama": "PDF motorlarının hız ve kaynak tüketimini sütun grafikle karşılaştırır.",
        "metin": (
            "PDF Üretim Motorları Performans Analizi.\n"
            "FPDF2 saf Python tabanlıdır, dış bağımlılığı yoktur ve ortalama 6 ms'de vektörel PDF çizer. "
            "docxtpl + Word şablon tabanlıdır, Microsoft Word gerektirir ve ortalama 1850 ms sürer. "
            "WeasyPrint HTML/CSS tabanlıdır, GTK3 bağımlılığı vardır ve ortalama 55 ms'de PDF üretir. "
            "Playwright arka planda Chromium çalıştırır, JavaScript grafiklerini destekler ancak ortalama 1150 ms sürer ve 550 MB disk kullanır. "
            "Sonuç: Yüksek hacimli mikroservislerde FPDF2, dinamik grafikli yönetim raporlarında Playwright tercih edilmelidir."
        ),
    },
    "butce": {
        "etiket": "🍩 Bütçe Dağılımı",
        "aciklama": "Proje bütçe kalemlerini halka (donut) grafik ve KPI kartlarıyla raporlar.",
        "metin": (
            "2027 Q1 Yapay Zeka Dönüşüm Projesi Bütçe Dağılım Notu (Hazırlayan: Veri ve AI Ekibi).\n"
            "Toplam Bütçe: 800.000 TL. Hedef Canlıya Geçiş: 12 Hafta. Beklenen Verimlilik Artışı: %38.\n"
            "Kalemler: Bulut GPU ve Model API Altyapısı 320.000 TL, Backend ve Ajan Geliştirme 260.000 TL, "
            "Veri Güvenliği ve KVKK Denetimi 120.000 TL, Kullanıcı Eğitimi ve Dokümantasyon 100.000 TL.\n"
            "Not: API maliyetleri aylık kota uyarılarıyla sınırlandırılacak."
        ),
    },
    "ders_notu": {
        "etiket": "🎓 Ders Notu",
        "aciklama": "Konu başlığından karşılaştırma tablolu ve grafikli akademik ders notu üretir.",
        "metin": (
            "Bilgisayar Mühendisliği — İşletim Sistemleri Ders Notu: CPU Zamanlama (Scheduling) Algoritmaları.\n"
            "FCFS (First-Come First-Served), SJF (Shortest Job First), Round Robin (Quantum=4ms) ve Priority Scheduling "
            "algoritmalarını çalışma mantığı, avantaj/dezavantaj (starvation, convoy effect) yönünden açıkla ve "
            "örnek bir süreç tablosu üzerinden ortalama bekleme sürelerini (FCFS: 14.5 ms, SJF: 7.2 ms, Round Robin: 9.8 ms, Priority: 8.4 ms) karşılaştır."
        ),
    },
}

GRAFIK_SECENEKLERI = {
    "Otomatik Seç (Önerilen)": "auto",
    "📊 Dikey Sütun Grafiği (Bar)": "bar",
    "📉 Yatay Çubuk Grafiği": "horizontal_bar",
    "🍩 Halka / Pay Grafiği (Donut)": "donut",
    "🚫 Grafik Ekleme": "none",
}

DOKUMAN_TURLERI = [
    "Otomatik Algıla (Önerilen)",
    "Performans Analiz Raporu",
    "Yönetici Özeti",
    "Ders Notu",
    "Bütçe ve Finans Raporu",
    "Proje Planı",
    "Toplantı Özeti",
]

DETAY_SEVIYELERI = {
    "Dengeli ve Kurumsal (Önerilen)": "Kurumsal, akıcı ve dengeli detay seviyesinde yaz.",
    "Özet ve Yönetici Odaklı": "Kısa, net, karar vericiler için özet ve aksiyon odaklı yaz.",
    "Kapsamlı ve Eğitsel": "Konuyu öğretici alt başlıklar, örnekler ve detaylı açıklamalarla kapsamlı şekilde ele al.",
}


def metin_ayarla(yeni_metin: str):
    st.session_state["metin_alani"] = yeni_metin


def arsiv_sec(dosya_yolu: str):
    st.session_state["secili_arsiv_pdf"] = dosya_yolu
    st.session_state["pw_hata"] = None


def zengin_girdi_olustur(
    ham_metin: str,
    dokuman_turu_secimi: str,
    grafik_kod: str,
    hazirlayan: str,
    detay_secimi: str,
) -> str:
    """Çok kısa veya anlamsız girdilerde guardrail doğruluğunu bozmamak için yalnızca anlamlı metinlerde tercih ekler."""
    temiz = ham_metin.strip()
    if len(temiz) < 12 or len(temiz.split()) < 2:
        return temiz

    tercihler = []
    if dokuman_turu_secimi != DOKUMAN_TURLERI[0]:
        tercihler.append(f"- Doküman Türü: '{dokuman_turu_secimi}' olarak kurgula.")
    if hazirlayan.strip():
        tercihler.append(f"- İlgili Kişi / Kurum / Ders: '{hazirlayan.strip()}' olarak belirt.")
    if grafik_kod == "none":
        tercihler.append("- Grafik alanını boş (None) bırak, grafik üretme.")
    elif grafik_kod in ("bar", "horizontal_bar", "donut"):
        tercihler.append(f"- Sayısal veri varsa grafik türünü '{grafik_kod}' olarak seç.")
    if detay_secimi != "Dengeli ve Kurumsal (Önerilen)":
        tercihler.append(f"- Anlatım Üslubu: {DETAY_SEVIYELERI[detay_secimi]}")

    if not tercihler:
        return temiz

    return f"{temiz}\n\n[Kullanıcı Biçim Tercihleri]\n" + "\n".join(tercihler)


def tercihleri_veriye_uygula(
    veri: GorselDokumanVerisi,
    dokuman_turu_secimi: str,
    grafik_kod: str,
    hazirlayan: str,
) -> GorselDokumanVerisi:
    """Kullanıcının açıkça seçtiği üst veri ve grafik tercihlerini çıktıya kesin olarak yansıtır."""
    if dokuman_turu_secimi != DOKUMAN_TURLERI[0]:
        veri.dokuman_turu = dokuman_turu_secimi
    if hazirlayan.strip():
        veri.ilgili_kisi_veya_kurum = hazirlayan.strip()
    if grafik_kod == "none":
        veri.grafik = None
    elif grafik_kod in ("bar", "horizontal_bar", "donut") and veri.grafik is not None:
        veri.grafik.grafik_turu = grafik_kod  # type: ignore[assignment]
    return veri


def pdf_iframe_goster(pdf_bytes: bytes, yukseklik: int = 620):
    b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    st.markdown(
        f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="{yukseklik}" '
        'type="application/pdf" style="border:1px solid #cbd5e1; border-radius:10px; background:#f8fafc;"></iframe>',
        unsafe_allow_html=True,
    )


# ---------------- SIDEBAR: DURUM, AYARLAR & ARŞİV ----------------
with st.sidebar:
    st.markdown("### 🧭 Kontrol & Arşiv Paneli")

    mevcut_key = os.getenv("OPENAI_API_KEY", "").strip()
    if mevcut_key:
        st.success("✅ OpenAI API Anahtarı Hazır")
    else:
        st.warning("⚠️ `.env` içinde API anahtarı bulunamadı.")
        girilen_key = st.text_input(
            "OpenAI API Anahtarı",
            type="password",
            placeholder="sk-...",
            help="Bu oturum için geçici olarak kullanılır.",
        )
        if girilen_key.strip():
            os.environ["OPENAI_API_KEY"] = girilen_key.strip()
            mevcut_key = girilen_key.strip()
            st.success("✅ API Anahtarı tanımlandı.")

    st.caption("Motor: **Playwright + Headless Chromium** • Model: **gpt-4o-mini**")
    st.divider()

    st.markdown("#### 📂 Üretilen PDF Geçmişi")
    arsiv_dosyalari = sorted(
        OUTPUTS_DIR.glob("*.pdf"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not arsiv_dosyalari:
        st.caption("Henüz `outputs/` klasöründe kayıtlı bir PDF bulunmuyor.")
    else:
        st.caption(f"Son üretilen {min(len(arsiv_dosyalari), 8)} doküman:")
        for pdf_dosya in arsiv_dosyalari[:8]:
            boyut_kb = round(pdf_dosya.stat().st_size / 1024, 1)
            tarih_str = datetime.fromtimestamp(pdf_dosya.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
            kisa_ad = pdf_dosya.stem.replace("_", " ")
            if len(kisa_ad) > 38:
                kisa_ad = kisa_ad[:37] + "…"

            with st.container(border=True):
                st.markdown(f"**📄 {kisa_ad}**")
                st.caption(f"{tarih_str} • {boyut_kb} KB")
                st.button(
                    "👁️ Önizlemede Aç",
                    key=f"arsiv_{pdf_dosya.name}",
                    on_click=arsiv_sec,
                    args=(str(pdf_dosya),),
                    width="stretch",
                )

    st.divider()
    with st.expander("💡 Kullanım İpuçları"):
        st.markdown(
            "- **Ham Notlar:** Dağınık toplantı notları yapıştırırsanız sayılar değiştirilmeden tablolaştırılır.\n"
            "- **Kısa Konu Başlığı:** Sadece *'Derin Öğrenme Mimarileri ders notu'* yazsanız bile kapsamlı bölümler üretilir.\n"
            "- **Otomatik Grafik:** Metinde karşılaştırılabilir sayılar varsa V8 JS motoru otomatik SVG grafik çizer."
        )


# ---------------- ÜST KARŞILAMA KARTI ----------------
st.markdown(
    """
    <div class="app-hero">
        <h1>📄 Akıllı Görsel Doküman Üretici</h1>
        <p>Ham notlarınızı veya konu başlıklarınızı yapay zeka ile yapılandırın; Headless Chromium ve dinamik SVG grafiklerle baskıya hazır A4 PDF'e dönüştürün.</p>
        <div class="step-pills">
            <span class="step-pill">1️⃣ Konu yazın veya örnek seçin</span>
            <span class="step-pill">2️⃣ İsteğe bağlı görünüm ayarlarını belirleyin</span>
            <span class="step-pill">3️⃣ Tek tıkla PDF önizleyin ve indirin</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------- ANA ÇALIŞMA ALANI (2 SÜTUN) ----------------
sol_sutun, sag_sutun = st.columns([1.0, 1.18], gap="large")

with sol_sutun:
    with st.container(border=True):
        st.subheader("✍️ 1. Doküman İçeriği")
        st.caption("Hazır bir şablonla hemen deneyin veya kendi notlarınızı aşağıya girin:")

        # Hızlı örnek yükleme butonları + Temizle
        b1, b2, b3, b4 = st.columns([1.15, 1.15, 1.0, 0.75])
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
            help="Metin alanını sıfırlar",
            on_click=metin_ayarla,
            args=("",),
            width="stretch",
        )

        # Dosyadan metin aktarma (isteğe bağlı)
        with st.expander("📎 Bilgisayardan Not Dosyası Yükle (.txt, .md, .csv)"):
            yuklenen_dosya = st.file_uploader(
                "Metin tabanlı bir dosya seçin",
                type=["txt", "md", "csv"],
                label_visibility="collapsed",
            )
            if yuklenen_dosya is not None:
                try:
                    ham_bayt = yuklenen_dosya.getvalue()
                    try:
                        dosya_metni = ham_bayt.decode("utf-8")
                    except UnicodeDecodeError:
                        dosya_metni = ham_bayt.decode("cp1254", errors="replace")

                    st.caption(f"📄 `{yuklenen_dosya.name}` okundu ({len(dosya_metni)} karakter).")
                    st.button(
                        "📥 Dosya İçeriğini Metin Alanına Aktar",
                        on_click=metin_ayarla,
                        args=(dosya_metni,),
                        width="stretch",
                    )
                except Exception as dosya_hata:
                    st.error(f"Dosya okunamadı: {dosya_hata}")

        ham_metin = st.text_area(
            "Konu başlığı, toplantı notu, ders içeriği veya sayısal verileriniz:",
            key="metin_alani",
            placeholder=(
                "Örnek 1: '2026 Q4 E-Ticaret Satış ve Kanal Performans Analizi...'\n"
                "Örnek 2: 'Veri Yapıları ve Algoritmalar: Ağaç (Tree) Yapıları Ders Notu hazırla'"
            ),
            height=240,
        )

        karakter_sayisi = len(ham_metin.strip())
        kelime_sayisi = len(ham_metin.split()) if ham_metin.strip() else 0
        st.markdown(
            f'<div class="counter-bar">'
            f"<span>İçerik uzunluğu: <strong>{kelime_sayisi} kelime</strong> ({karakter_sayisi} karakter)</span>"
            f"<span>{'✅ Üretime hazır' if karakter_sayisi >= 10 else '💡 En az birkaç kelimelik konu girin'}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        # İsteğe bağlı özelleştirme ayarları
        with st.expander("⚙️ Görünüm ve İçerik Tercihleri (İsteğe Bağlı)", expanded=False):
            ayar_c1, ayar_c2 = st.columns(2)
            with ayar_c1:
                secilen_tur = st.selectbox(
                    "Doküman Türü",
                    options=DOKUMAN_TURLERI,
                    help="Otomatik bırakırsanız yapay zeka metne en uygun türü seçer.",
                )
                hazirlayan_bilgisi = st.text_input(
                    "Hazırlayan / Kurum / Ders Adı",
                    placeholder="Örn: Veri ve AI Ekibi, BLM301...",
                    help="PDF üst başlık kartındaki meta bilgi alanına yazılır.",
                )
            with ayar_c2:
                secilen_grafik_etiket = st.selectbox(
                    "Grafik Görünümü",
                    options=list(GRAFIK_SECENEKLERI.keys()),
                    help="Metinde sayısal karşılaştırma verisi bulunduğunda uygulanır.",
                )
                secilen_detay = st.selectbox(
                    "Anlatım Üslubu ve Detay",
                    options=list(DETAY_SEVIYELERI.keys()),
                )

        uret_butonu = st.button(
            "🚀 Görsel PDF Dokümanı Üret",
            type="primary",
            width="stretch",
            disabled=not bool(os.getenv("OPENAI_API_KEY", "").strip()),
        )

        if not os.getenv("OPENAI_API_KEY", "").strip():
            st.caption("⚠️ PDF üretmek için sol menüden OpenAI API anahtarınızı girin.")

        if uret_butonu:
            if not ham_metin.strip():
                st.warning("Lütfen önce bir konu başlığı yazın veya yukarıdaki hazır örneklerden birini seçin.")
            else:
                st.session_state["secili_arsiv_pdf"] = None
                grafik_kodu = GRAFIK_SECENEKLERI[secilen_grafik_etiket]
                islenmis_girdi = zengin_girdi_olustur(
                    ham_metin=ham_metin,
                    dokuman_turu_secimi=secilen_tur,
                    grafik_kod=grafik_kodu,
                    hazirlayan=hazirlayan_bilgisi,
                    detay_secimi=secilen_detay,
                )

                with st.status("Dokümanınız hazırlanıyor...", expanded=True) as durum_kutusu:
                    try:
                        st.write("🧠 **Adım 1/2:** Girdi denetleniyor ve içerik mimarisi modelleniyor...")
                        ai_baslangic = time.perf_counter()

                        async def _ai_calistir():
                            return await Runner.run(visual_document_agent, islenmis_girdi)

                        ai_sonuc = run_async(_ai_calistir())
                        ai_sure_sn = round(time.perf_counter() - ai_baslangic, 2)

                        yapilandirilmis_veri = tercihleri_veriye_uygula(
                            veri=ai_sonuc.final_output,
                            dokuman_turu_secimi=secilen_tur,
                            grafik_kod=grafik_kodu,
                            hazirlayan=hazirlayan_bilgisi,
                        )

                        st.write(
                            f"🌐 **Adım 2/2:** Headless Chromium başlatılıyor, V8 SVG grafik ve A4 PDF basılıyor... "
                            f"*(AI modelleme: {ai_sure_sn} sn)*"
                        )

                        async def _pdf_bas():
                            return await render_document_playwright(yapilandirilmis_veri)

                        render_cikti = run_async(_pdf_bas())
                        render_cikti["veri"] = yapilandirilmis_veri
                        render_cikti["ai_sure_sn"] = ai_sure_sn

                        st.session_state["pw_cikti"] = render_cikti
                        st.session_state["pw_hata"] = None
                        durum_kutusu.update(
                            label=f"✅ Doküman hazır! ({yapilandirilmis_veri.ana_baslik})",
                            state="complete",
                            expanded=False,
                        )
                        st.toast("PDF dokümanınız başarıyla oluşturuldu!", icon="✅")
                    except InputGuardrailTripwireTriggered as e:
                        detay = e.guardrail_result.output.output_info
                        st.session_state["pw_cikti"] = None
                        st.session_state["pw_hata"] = {
                            "baslik": "Girdi Yeterli Görülmedi",
                            "mesaj": detay.red_nedeni,
                            "ipucu": "Örneğin 'Bulut bilişim maliyet analizi raporu hazırla' gibi kısa bir konu başlığı veya ham toplantı notlarınızı yazabilirsiniz.",
                        }
                        durum_kutusu.update(label="⚠️ Girdi doğrulamadan geçemedi", state="error", expanded=False)
                    except OutputGuardrailTripwireTriggered as e:
                        detay = e.guardrail_result.output.output_info
                        st.session_state["pw_cikti"] = None
                        st.session_state["pw_hata"] = {
                            "baslik": "Çıktı Kalite Denetimine Takıldı",
                            "mesaj": str(detay),
                            "ipucu": "Lütfen tekrar deneyin veya sayısal verilerinizi daha net ifadelerle belirtin.",
                        }
                        durum_kutusu.update(label="⚠️ Çıktı kalite kontrolüne takıldı", state="error", expanded=False)
                    except Exception as ex:
                        st.session_state["pw_cikti"] = None
                        st.session_state["pw_hata"] = {
                            "baslik": "Beklenmeyen Bir Hata Oluştu",
                            "mesaj": str(ex),
                            "ipucu": "İnternet bağlantınızı, OpenAI API anahtarınızı ve Playwright Chromium kurulumunu kontrol edin.",
                        }
                        durum_kutusu.update(label="❌ İşlem sırasında hata oluştu", state="error", expanded=False)


with sag_sutun:
    with st.container(border=True):
        st.subheader("📄 2. Önizleme ve İndirme Merkezi")

        hata_bilgisi = st.session_state.get("pw_hata")
        secili_arsiv = st.session_state.get("secili_arsiv_pdf")
        aktif_cikti = st.session_state.get("pw_cikti")

        # Durum 1: Hata gösterimi
        if hata_bilgisi:
            if isinstance(hata_bilgisi, dict):
                st.error(f"**⚠️ {hata_bilgisi['baslik']}**\n\n{hata_bilgisi['mesaj']}")
                st.info(f"💡 **Öneri:** {hata_bilgisi['ipucu']}")
            else:
                st.error(str(hata_bilgisi))

        # Durum 2: Sol menüdeki geçmişten arşiv PDF seçilmişse
        elif secili_arsiv and os.path.exists(secili_arsiv):
            arsiv_path = Path(secili_arsiv)
            arsiv_bytes = arsiv_path.read_bytes()
            boyut_kb = round(len(arsiv_bytes) / 1024, 1)
            tarih_str = datetime.fromtimestamp(arsiv_path.stat().st_mtime).strftime("%d.%m.%Y %H:%M")

            ust_c1, ust_c2 = st.columns([2.2, 1])
            with ust_c1:
                st.markdown(f"**📂 Arşiv Dokümanı:** `{arsiv_path.name}`")
                st.caption(f"Kayıt Tarihi: {tarih_str} • Dosya Boyutu: {boyut_kb} KB")
            with ust_c2:
                if aktif_cikti:
                    if st.button("↩️ Son Üretilene Dön", width="stretch"):
                        st.session_state["secili_arsiv_pdf"] = None
                        st.rerun()

            st.download_button(
                label=f"📥 Bu PDF Dokümanını İndir ({boyut_kb} KB)",
                data=arsiv_bytes,
                file_name=arsiv_path.name,
                mime="application/pdf",
                type="primary",
                width="stretch",
            )
            pdf_iframe_goster(arsiv_bytes, yukseklik=600)

        # Durum 3: Yeni üretilmiş aktif doküman gösterimi
        elif aktif_cikti:
            veri_obj: GorselDokumanVerisi | None = aktif_cikti.get("veri")
            pdf_boyut_kb = round(len(aktif_cikti["pdf_bytes"]) / 1024, 1)
            dosya_adi = os.path.basename(aktif_cikti["pdf_path"])
            html_dosya_adi = Path(dosya_adi).with_suffix(".html").name

            if veri_obj:
                st.markdown(f"#### {veri_obj.ana_baslik}")
                if veri_obj.alt_baslik:
                    st.caption(veri_obj.alt_baslik)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Doküman Türü", aktif_cikti["dokuman_turu"], f"{aktif_cikti['bolum_sayisi']} Bölüm")
            m2.metric("Dinamik Grafik", "SVG Aktif" if aktif_cikti["grafik_var_mi"] else "Yok")
            m3.metric(
                "Chromium Süresi",
                f"{aktif_cikti['render_sure_ms']} ms",
                f"AI: {aktif_cikti.get('ai_sure_sn', '-')} sn",
                delta_color="off",
            )
            m4.metric("Chromium RAM", f"{aktif_cikti['chromium_ram_mb']} MB", f"{pdf_boyut_kb} KB PDF", delta_color="off")

            dl1, dl2 = st.columns([1.4, 1])
            with dl1:
                st.download_button(
                    label=f"📥 A4 PDF Dokümanı İndir ({pdf_boyut_kb} KB)",
                    data=aktif_cikti["pdf_bytes"],
                    file_name=dosya_adi,
                    mime="application/pdf",
                    type="primary",
                    width="stretch",
                )
            with dl2:
                st.download_button(
                    label="🌐 HTML Kaynağını İndir (.html)",
                    data=aktif_cikti["html_content"].encode("utf-8"),
                    file_name=html_dosya_adi,
                    mime="text/html",
                    width="stretch",
                )

            tab_pdf, tab_html, tab_ozet = st.tabs(
                ["📄 A4 PDF Önizleme", "🌐 Canlı Web & SVG Görünümü", "🧩 İçerik Özeti"]
            )
            with tab_pdf:
                pdf_iframe_goster(aktif_cikti["pdf_bytes"], yukseklik=600)

            with tab_html:
                components.html(aktif_cikti["html_content"], height=600, scrolling=True)

            with tab_ozet:
                if veri_obj is None:
                    st.info("Yapısal özet verisi bulunamadı.")
                else:
                    st.markdown(f"**Giriş Özeti:** {veri_obj.giris_ozeti}")

                    if veri_obj.kpi_kartlari:
                        st.markdown("##### 📌 Öne Çıkan Göstergeler (KPI)")
                        kpi_cols = st.columns(min(len(veri_obj.kpi_kartlari), 4))
                        for idx, kpi in enumerate(veri_obj.kpi_kartlari):
                            with kpi_cols[idx % len(kpi_cols)]:
                                st.metric(kpi.etiket, kpi.deger, kpi.alt_bilgi)

                    if veri_obj.grafik:
                        st.markdown(
                            f"##### 📊 Grafik Verisi: {veri_obj.grafik.grafik_basligi} (`{veri_obj.grafik.grafik_turu}`)"
                        )
                        grafik_satirlari = [
                            {"Kalem / Etiket": e, f"Değer ({veri_obj.grafik.birim or 'Birim'})": d}
                            for e, d in zip(veri_obj.grafik.etiketler, veri_obj.grafik.degerler)
                        ]
                        st.dataframe(grafik_satirlari, width="stretch", hide_index=True)

                    st.markdown("##### 📑 Oluşturulan Bölümler")
                    for idx, bolum in enumerate(veri_obj.bolumler, start=1):
                        with st.expander(f"{idx}. {bolum.bolum_basligi}", expanded=(idx == 1)):
                            for p in bolum.paragraflar:
                                st.write(p)
                            if bolum.maddeler:
                                for madde in bolum.maddeler:
                                    st.markdown(f"- {madde}")
                            if bolum.onemli_not:
                                st.warning(f"**Önemli Not:** {bolum.onemli_not}")

                    if veri_obj.sonuc_ve_aksiyonlar:
                        st.markdown("##### 🎯 Sonuç ve Aksiyon Adımları")
                        for aks in veri_obj.sonuc_ve_aksiyonlar:
                            st.markdown(f"- ➜ {aks}")

        # Durum 4: Henüz üretim yapılmamış karşılama durumu
        else:
            st.markdown(
                """
                <div class="empty-state-box">
                    <div style="font-size:2.4rem; margin-bottom:0.4rem;">📑</div>
                    <h4 style="margin:0 0 0.4rem 0; color:#0f172a;">Henüz Bir Doküman Seçilmedi veya Üretilmedi</h4>
                    <p style="margin:0; font-size:0.9rem; color:#475569;">
                        Soldaki alandan hazır bir örnek yükleyip <strong>Görsel PDF Dokümanı Üret</strong> butonuna basabilir
                        veya sol menüdeki <strong>Üretilen PDF Geçmişi</strong>nden önceki dosyaları açabilirsiniz.
                    </p>
                    <div class="empty-state-grid">
                        <div class="feature-mini-card">
                            <strong>📊 Dinamik V8 SVG Grafikler</strong>
                            <span>Sayısal verilerden otomatik sütun, yatay çubuk veya halka grafik üretir.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>📌 KPI Kartları & Tablolar</strong>
                            <span>Önemli metrikleri üst kartlara ve düzenli karşılaştırma tablolarına ayırır.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>🛡️ Çift Yönlü Kalite Kontrolü</strong>
                            <span>Anlamsız girdileri ve eksik yer tutucu metinleri otomatik denetler.</span>
                        </div>
                        <div class="feature-mini-card">
                            <strong>🖨️ Vektörel A4 PDF & HTML</strong>
                            <span>Sayfa numaralı, üst/alt bilgili PDF ve saf HTML çıktısını aynı anda sunar.</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
