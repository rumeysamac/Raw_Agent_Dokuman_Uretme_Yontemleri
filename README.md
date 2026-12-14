# Raw Agent Döküman Üretme Yöntemleri

Yapay zekâ ajanları (**OpenAI Agents SDK** + **Pydantic** + **Guardrails** + **Streamlit**) kullanılarak kurumsal ve eğitsel doküman üretiminin **6 farklı mimari yaklaşımla** uygulanması ve karşılaştırılması.

Tüm yöntemlerin sade ve detaylı karşılaştırma özeti için kök dizindeki **[Raw_Agent_Döküman_Üretme_Yöntemleri.pdf](./Raw_Agent_Döküman_Üretme_Yöntemleri.pdf)** dosyasını inceleyebilirsiniz.

---

## Klasörler ve Mimari Yaklaşımlar

| Klasör | Mimari Yaklaşım | Kullanılan Çıktı / Render Teknolojisi | Çıktı Formatları | Öne Çıkan Özellik |
| :--- | :--- | :--- | :--- | :--- |
| **`01_yazar_editor_kalite_dongusu`** | Yazar – Editör İkilisi (Kalite Kontrol Odaklı) | `python-docx` + `fpdf2` | `.md`, `.docx`, `.pdf` | 10 üzerinden puanlama ve otomatik revizyon döngüsü |
| **`02_word_sablonu_docxtpl`** | Hazır Word Şablonu Doldurucu | `docxtpl` + `docx2pdf` | `.docx`, `.pdf` | Gerçek Word şablonu ve eksik bilgi denetimi |
| **`03_html_css_weasyprint`** | Durağan HTML ve CSS Şablonu | `Jinja2` + `WeasyPrint` | `.pdf` (+ HTML önizleme) | Kod tabanlı hatasız fiyat/KDV hesabı ve CSS baskı düzeni |
| **`04_saf_python_fpdf2`** | Şablonsuz Hızlı Saf Python Çizici | `fpdf2` (Dinamik Tablo & Kutu) | `.pdf` | Dış bağımlılıksız, ~8 ms ile en hızlı evrensel doküman üretimi |
| **`05_tarayici_motoru_playwright`** | Gerçek Tarayıcı Motoru | `Playwright` + `Headless Chromium` + `Jinja2` | `.pdf`, `.html` | Modern CSS3 Grid + tarayıcı içi dinamik SVG grafik + RAM/süre ölçümü |
| **`06_otonom_kod_ureten_ajan`** | Kendi Kodunu Yazan Otonom Ajan | `CodeInterpreterTool` / İzole Sandbox (`reportlab`, `fpdf2`, `matplotlib`) | `.pdf`, `.py` | Şablonsuz sıfırdan Python kodu yazma, kendi hatasını onarma ve token analizi |

---

## Kurulum ve Çalıştırma

1. Kök dizindeki `.env.example` dosyasını çalıştırmak istediğiniz proje klasörüne `.env` adıyla kopyalayıp kendi OpenAI API anahtarınızı girin:
   ```env
   OPENAI_API_KEY=sk-proj-...
   ```

2. İlgili klasöre girip sanal ortam oluşturun ve bağımlılıkları yükleyin (örneğin `05_tarayici_motoru_playwright` veya `06_otonom_kod_ureten_ajan`):
   ```bash
   cd 05_tarayici_motoru_playwright
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(Not: `05_tarayici_motoru_playwright` için ilk kurulumda bir kez `playwright install chromium` çalıştırılmalıdır.)*

3. Web arayüzünü başlatmak için:
   ```bash
   streamlit run app.py
   ```
   veya terminal üzerinden örnek senaryoyla test etmek için:
   ```bash
   python main.py
   ```
