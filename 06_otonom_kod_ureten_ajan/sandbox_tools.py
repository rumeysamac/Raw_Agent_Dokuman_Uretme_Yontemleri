import os
import subprocess
import sys
import time
from pathlib import Path

from pypdf import PdfReader
from agents import CodeInterpreterTool, RunContextWrapper, function_tool

from schemas import KodCalistirmaKaydi, SandboxCalismaBaglami


def create_cloud_code_interpreter_tool() -> CodeInterpreterTool:
    """
    OpenAI Responses API üzerindeki resmi bulut tabanlı CodeInterpreterTool aracı.
    Kodlar OpenAI'ın izole Linux konteynerinde (/mnt/data) çalışır.
    """
    return CodeInterpreterTool(
        tool_config={
            "type": "code_interpreter",
            "container": {"type": "auto"},
        }
    )


def _temiz_ortam_degiskenleri() -> dict[str, str]:
    """
    LLM tarafından yazılan kodun API anahtarlarına erişememesi için gizli değişkenleri temizler
    ve Matplotlib'i başsız (Agg) moda sabitler.
    """
    gizli_anahtarlar = {"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "AWS_SECRET_ACCESS_KEY"}
    temiz_env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() not in gizli_anahtarlar and "KEY" not in k.upper() and "TOKEN" not in k.upper()
    }
    temiz_env["MPLBACKEND"] = "Agg"
    temiz_env["PYTHONIOENCODING"] = "utf-8"
    temiz_env["PYTHONUTF8"] = "1"
    return temiz_env


@function_tool
def calistir_izole_python_kodu(
    ctx: RunContextWrapper[SandboxCalismaBaglami],
    python_kodu: str,
    adim_aciklamasi: str = "PDF üretim betiğini çalıştır",
) -> str:
    """
    Ajanın kendi yazdığı Python kodunu izole bir çalışma klasöründe alt süreç (subprocess) olarak çalıştırır.
    Hata (Traceback) oluşursa hata metnini ajana geri döndürür; böylece ajan kodunu otonom olarak düzeltip tekrar çalıştırabilir.

    Args:
        python_kodu: PDF (ve gerekiyorsa grafik) üretecek tam ve kendi kendine yeten Python kodu.
        adim_aciklamasi: Bu çalıştırma turunda ne yapıldığının kısa özeti (Örn: 'İlk PDF taslağı', 'Font hatası düzeltmesi').
    """
    baglam = ctx.context
    sandbox_dir = Path(baglam.calisma_klasoru)
    sandbox_dir.mkdir(parents=True, exist_ok=True)

    tur_no = len(baglam.adimlar) + 1
    betik_yolu = sandbox_dir / f"otonom_kod_tur_{tur_no}.py"
    betik_yolu.write_text(python_kodu, encoding="utf-8")

    baslangic = time.perf_counter()
    try:
        tamamlanan = subprocess.run(
            [sys.executable, "-I", str(betik_yolu)],
            cwd=str(sandbox_dir),
            env=_temiz_ortam_degiskenleri(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
        )
        sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)
        stdout = (tamamlanan.stdout or "").strip()
        stderr = (tamamlanan.stderr or "").strip()
        basarili = tamamlanan.returncode == 0
    except subprocess.TimeoutExpired:
        sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)
        stdout = ""
        stderr = "TimeoutError: Python kodu 45 saniye sınırını aştığı için sonlandırıldı."
        basarili = False

    # Sandbox içinde oluşan PDF dosyalarını kontrol et ve doğrula
    pdf_dosyalari = sorted(
        sandbox_dir.glob("*.pdf"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    dogrulanan_pdfler = []
    pdf_raporu = []

    for pdf_p in pdf_dosyalari:
        boyut = pdf_p.stat().st_size
        if boyut == 0:
            pdf_raporu.append(f"- {pdf_p.name}: 0 bayt (BOŞ DOSYA - düzeltilmeli!)")
            basarili = False
            continue
        try:
            okuyucu = PdfReader(str(pdf_p))
            sayfa_sayisi = len(okuyucu.pages)
            dogrulanan_pdfler.append(pdf_p.name)
            pdf_raporu.append(f"- {pdf_p.name}: {boyut} bayt, {sayfa_sayisi} sayfa (GEÇERLİ PDF)")
        except Exception as pdf_hata:
            pdf_raporu.append(f"- {pdf_p.name}: Bozuk PDF ({pdf_hata})")
            basarili = False

    if basarili and not dogrulanan_pdfler:
        basarili = False
        stderr = (
            stderr + "\nUyarı: Kod hatasız bitti ancak çalışma dizininde geçerli bir .pdf dosyası oluşmadı! "
            "Lütfen PDF dosyasını mevcut çalışma dizinine (örn: 'uretilen_dokuman.pdf') kaydettiğinden emin ol."
        ).strip()

    baglam.adimlar.append(
        KodCalistirmaKaydi(
            tur_no=tur_no,
            aciklama=adim_aciklamasi,
            kod=python_kodu,
            basarili_mi=basarili,
            stdout=stdout,
            stderr=stderr,
            sure_ms=sure_ms,
            uretilen_dosyalar=dogrulanan_pdfler,
        )
    )

    if basarili:
        return (
            f"BAŞARILI (Tur {tur_no} - {sure_ms} ms)\n"
            f"Üretilen PDF Dosyaları:\n" + "\n".join(pdf_raporu) +
            (f"\nKonsol Çıktısı:\n{stdout[:1000]}" if stdout else "")
        )

    return (
        f"HATA OLUŞTU (Tur {tur_no} - {sure_ms} ms)\n"
        f"Lütfen aşağıdaki hatayı inceleyip Python kodunu düzelterek aracı tekrar çağır:\n"
        f"--- STDERR / TRACEBACK ---\n{stderr[-2500:]}\n"
        + (f"--- STDOUT ---\n{stdout[-800:]}\n" if stdout else "")
        + ("\nPDF Durumu:\n" + "\n".join(pdf_raporu) if pdf_raporu else "")
    )
