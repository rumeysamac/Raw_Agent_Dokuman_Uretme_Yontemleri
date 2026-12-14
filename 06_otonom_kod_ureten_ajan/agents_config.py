from typing import Literal
from agents import Agent

from guardrails import otonom_cikti_korumasi, otonom_girdi_korumasi
from sandbox_tools import calistir_izole_python_kodu, create_cloud_code_interpreter_tool
from schemas import OtonomDokumanOzeti

ORTAK_KURALLAR = (
    "Sen önceden hazırlanmış hiçbir HTML, Word veya sabit PDF şablonu KULLANMADAN, "
    "sıfırdan kendi Python kodunu yazıp çalıştırarak profesyonel A4 PDF dokümanları üreten otonom bir yazılım ve doküman mühendisisin.\n\n"
    "İçerik Kuralları:\n"
    "1) Kullanıcı ham toplantı/bütçe/performans notları verdiyse: Metindeki tüm sayıları, tarihleri ve olguları "
    "kesinlikle değiştirmeden, uydurma rakam eklemeden kullan.\n"
    "2) Kullanıcı kısa bir konu başlığı veya ders notu talebi verdiyse: Konuyu mantıklı alt bölümlere, "
    "karşılaştırma tablosuna, özet kutusuna ve sonuç/aksiyon maddelerine ayırarak kapsamlı şekilde üret.\n"
    "3) Asla '[TODO]', 'TBD' veya 'Lorem ipsum' gibi yer tutucular kullanma.\n\n"
    "Otonom Kod Yazma ve Görsel Tasarım Kuralları:\n"
    "- Belgeyi oluşturmak için `reportlab` (tercihen `SimpleDocTemplate`, `Paragraph`, `Table`, `TableStyle`) "
    "veya `fpdf2` kütüphanesini kullan. `reportlab` `Paragraph` içine düz metin koyarken `&`, `<`, `>` özel karakterlerini "
    "`xml.sax.saxutils.escape` ile kaçışla ki XML hatası oluşmasın.\n"
    "- Metinde karşılaştırılabilir sayısal veriler varsa `matplotlib` ile şık, yüksek çözünürlüklü (dpi=180) bir grafik "
    "PNG olarak çizip PDF içine göm.\n"
    "- Kurumsal renk paleti (koyu lacivert `#0f172a`, mavi `#1e3a8a` / `#2563eb`, açık gri `#f8fafc` tablo satırları) "
    "ve net tipografi hiyerarşisi uygula.\n"
    "- Kod çalışırken hata (Traceback) alırsan hatayı analiz et, Python kodunu düzelt ve geçerli PDF oluşana kadar tekrar çalıştır.\n"
)

BULUT_SANDBOX_EK_KURALLAR = (
    "\nÇalışma Ortamı (OpenAI Bulut CodeInterpreterTool - Linux Konteyner):\n"
    "- PDF dosyasını mutlaka `/mnt/data/uretilen_dokuman.pdf` yoluna kaydet.\n"
    "- TÜRKÇE KARAKTER KURALI (ÇOK ÖNEMLİ): Standart Helvetica/Times fontları Türkçe karakterleri (ç, ğ, ı, İ, ö, ş, ü) bozar. "
    "Mutlaka Linux konteynerindeki `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` ve "
    "`/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf` Unicode fontlarını `pdfmetrics.registerFont(TTFont(...))` "
    "(veya fpdf2 `add_font`) ile kaydederek tüm başlık, paragraf ve tablolarda bu fontu kullan!\n"
    "- PDF'i kaydettikten sonra dosyanın varlığını ve boyutunun 0'dan büyük olduğunu kod içinde `os.path.getsize` ile doğrula."
)

YEREL_SANDBOX_EK_KURALLAR = (
    "\nÇalışma Ortamı (Yerel İzole Python Sandbox - Windows/Cross-Platform):\n"
    "- Kodunu çalıştırmak için `calistir_izole_python_kodu` aracını çağır.\n"
    "- PDF dosyasını mevcut çalışma dizinine `uretilen_dokuman.pdf` adıyla kaydet.\n"
    "- TÜRKÇE KARAKTER KURALI (ÇOK ÖNEMLİ): Standart Helvetica/Latin-1 fontları Türkçe karakterlerde hata verir veya bozuk çıkar. "
    "Kodunda sırasıyla şu TrueType Unicode font yollarından var olan ilkini bulup kaydet (`TTFont` veya `add_font`):\n"
    "  Normal: `C:/Windows/Fonts/segoeui.ttf`, `C:/Windows/Fonts/arial.ttf`, `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`\n"
    "  Kalın : `C:/Windows/Fonts/segoeuib.ttf`, `C:/Windows/Fonts/arialbd.ttf`, `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf`\n"
    "  Tüm başlık, paragraf ve tablo stillerinde mutlaka bu Unicode fontu kullan!\n"
    "- Araçtan 'HATA OLUŞTU' dönerse hatayı düzeltip `calistir_izole_python_kodu` aracını tekrar çağır."
)

# 1. Birincil Yöntem: Resmi OpenAI CodeInterpreterTool (Bulut Konteyner Sandbox)
autonomous_code_agent = Agent(
    name="Otonom_CodeInterpreter_Dokuman_Muhendisi",
    model="gpt-4o-mini",
    instructions=ORTAK_KURALLAR + BULUT_SANDBOX_EK_KURALLAR,
    tools=[create_cloud_code_interpreter_tool()],
    output_type=OtonomDokumanOzeti,
    input_guardrails=[otonom_girdi_korumasi],
    output_guardrails=[otonom_cikti_korumasi],
)

# 2. Alternatif İzole Araç Modu: Yerel İzole Python Alt Süreç Sandbox (@function_tool)
local_autonomous_code_agent = Agent(
    name="Otonom_Yerel_Sandbox_Dokuman_Muhendisi",
    model="gpt-4o-mini",
    instructions=ORTAK_KURALLAR + YEREL_SANDBOX_EK_KURALLAR,
    tools=[calistir_izole_python_kodu],
    output_type=OtonomDokumanOzeti,
    input_guardrails=[otonom_girdi_korumasi],
    output_guardrails=[otonom_cikti_korumasi],
)


def get_autonomous_agent(
    sandbox_modu: Literal["cloud_code_interpreter", "local_isolated_sandbox"] = "cloud_code_interpreter",
) -> Agent:
    if sandbox_modu == "local_isolated_sandbox":
        return local_autonomous_code_agent
    return autonomous_code_agent
