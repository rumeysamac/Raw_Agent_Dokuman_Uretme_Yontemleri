import os
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Literal, Optional

from openai import AsyncOpenAI
from pypdf import PdfReader
from agents import Runner

from agents_config import get_autonomous_agent
from schemas import KodCalistirmaKaydi, OtonomDokumanOzeti, SandboxCalismaBaglami


def _safe_filename(text: str) -> str:
    """Türkçe karakterleri koruyarak güvenli dosya adı üretir."""
    cleaned = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip()
    return re.sub(r"[-\s]+", "_", cleaned)[:60] or "Otonom_Dokuman"


def _extract_cloud_code_steps(raw_responses) -> tuple[List[KodCalistirmaKaydi], Optional[str], List[tuple[str, str, str]]]:
    """
    OpenAI Responses API çıktılarından CodeInterpreterTool kod adımlarını,
    konteyner kimliğini (container_id) ve varsa dosya atıflarını ayıklar.
    """
    adimlar: List[KodCalistirmaKaydi] = []
    container_id: Optional[str] = None
    atif_dosyalar: List[tuple[str, str, str]] = []  # (container_id, file_id, filename)

    tur_sayaci = 0
    for resp in raw_responses:
        for item in getattr(resp, "output", []) or []:
            item_type = getattr(item, "type", None)

            if item_type == "code_interpreter_call":
                tur_sayaci += 1
                cid = getattr(item, "container_id", None)
                if cid:
                    container_id = cid

                kod = getattr(item, "code", "") or ""
                status = getattr(item, "status", "completed")
                log_parcalari = []
                for cikti in getattr(item, "outputs", []) or []:
                    if getattr(cikti, "type", None) == "logs":
                        log_parcalari.append(getattr(cikti, "logs", "") or "")

                birlesik_log = "\n".join(log_parcalari).strip()
                hata_var = (
                    status != "completed"
                    or "Traceback (most recent call last)" in birlesik_log
                    or "Error:" in birlesik_log
                )
                adimlar.append(
                    KodCalistirmaKaydi(
                        tur_no=tur_sayaci,
                        aciklama=f"CodeInterpreter Konteyner Çalıştırması (Durum: {status})",
                        kod=kod,
                        basarili_mi=not hata_var,
                        stdout="" if hata_var else birlesik_log,
                        stderr=birlesik_log if hata_var else "",
                        sure_ms=0.0,
                    )
                )

            elif item_type == "message":
                for icerik in getattr(item, "content", []) or []:
                    for ann in getattr(icerik, "annotations", []) or []:
                        if getattr(ann, "type", None) == "container_file_citation":
                            c_id = getattr(ann, "container_id", None)
                            f_id = getattr(ann, "file_id", None)
                            f_name = getattr(ann, "filename", "") or ""
                            if c_id and f_id:
                                container_id = container_id or c_id
                                atif_dosyalar.append((c_id, f_id, f_name))

    return adimlar, container_id, atif_dosyalar


async def _download_pdf_from_cloud_container(
    container_id: Optional[str],
    atif_dosyalar: List[tuple[str, str, str]],
    beklenen_dosya_adi: str,
) -> bytes:
    """OpenAI Code Interpreter konteynerinde üretilen PDF dosyasını indirir."""
    client = AsyncOpenAI()

    # 1. Önce doğrudan dosya atfı (annotation) varsa ve .pdf ise indir
    for c_id, f_id, f_name in reversed(atif_dosyalar):
        if f_name.lower().endswith(".pdf"):
            icerik = await client.containers.files.content.retrieve(f_id, container_id=c_id)
            return icerik.read()

    if not container_id:
        raise RuntimeError("CodeInterpreterTool çalıştı ancak konteyner kimliği (container_id) bulunamadı.")

    # 2. Konteyner içindeki dosyaları listele (/mnt/data/*.pdf)
    dosya_sayfasi = await client.containers.files.list(container_id)
    aday_pdfler = []
    async for dosya in dosya_sayfasi:
        dosya_yolu = getattr(dosya, "path", "") or ""
        if dosya_yolu.lower().endswith(".pdf"):
            aday_pdfler.append(dosya)

    if not aday_pdfler:
        raise RuntimeError(
            f"Bulut konteynerinde ({container_id}) üretilmiş herhangi bir .pdf dosyası bulunamadı."
        )

    # Beklenen dosya adına eşleşeni veya en son oluşturulan PDF'i seç
    hedef_ad = Path(beklenen_dosya_adi).name.lower()
    secilen = next(
        (d for d in aday_pdfler if Path(d.path).name.lower() == hedef_ad),
        max(aday_pdfler, key=lambda d: getattr(d, "created_at", 0)),
    )
    icerik = await client.containers.files.content.retrieve(secilen.id, container_id=container_id)
    return icerik.read()


async def generate_autonomous_document(
    kullanici_istegi: str,
    sandbox_modu: Literal["cloud_code_interpreter", "local_isolated_sandbox"] = "cloud_code_interpreter",
    output_dir: str = "outputs",
    max_turns: int = 10,
) -> Dict[str, object]:
    """
    Diğer yöntemlerdeki sabit renderer.py dosyalarının aksine burada HİÇBİR PDF ÇİZİM KODU YOKTUR.
    Ajan kendi Python kodunu yazar, sandbox içinde çalıştırır, hata alırsa düzeltir ve PDF'i üretir.
    Bu fonksiyon yalnızca orkestrasyonu, üretilen PDF'i teslim almayı ve token/hata maliyet ölçümünü yapar.
    """
    base_dir = Path(__file__).resolve().parent
    abs_output_dir = Path(output_dir) if os.path.isabs(output_dir) else (base_dir / output_dir)
    abs_output_dir.mkdir(parents=True, exist_ok=True)

    gecici_klasor = tempfile.mkdtemp(prefix="raw_agent7_sandbox_")
    baglam = SandboxCalismaBaglami(
        calisma_klasoru=gecici_klasor,
        sandbox_modu=sandbox_modu,
    )

    agent = get_autonomous_agent(sandbox_modu)
    baslangic = time.perf_counter()

    try:
        result = await Runner.run(
            agent,
            kullanici_istegi,
            context=baglam,
            max_turns=max_turns,
        )
        ozet: OtonomDokumanOzeti = result.final_output

        # Token ve LLM istek maliyeti ölçümü
        kullanim = result.context_wrapper.usage
        input_tokens = kullanim.input_tokens
        output_tokens = kullanim.output_tokens
        total_tokens = kullanim.total_tokens
        llm_istek_sayisi = kullanim.requests

        if sandbox_modu == "cloud_code_interpreter":
            adimlar, container_id, atiflar = _extract_cloud_code_steps(result.raw_responses)
            pdf_bytes = await _download_pdf_from_cloud_container(
                container_id=container_id,
                atif_dosyalar=atiflar,
                beklenen_dosya_adi=ozet.uretilen_pdf_adi,
            )
        else:
            adimlar = baglam.adimlar
            sandbox_pdfleri = sorted(
                Path(gecici_klasor).glob("*.pdf"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if not sandbox_pdfleri:
                raise RuntimeError("Ajan çalışmayı tamamladı ancak yerel sandbox dizininde PDF dosyası bulunamadı.")

            hedef_ad = Path(ozet.uretilen_pdf_adi).name.lower()
            secilen_pdf = next(
                (p for p in sandbox_pdfleri if p.name.lower() == hedef_ad),
                sandbox_pdfleri[0],
            )
            pdf_bytes = secilen_pdf.read_bytes()

        toplam_sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)

        # Kalıcı çıktı dosya adını oluştur ve kaydet
        kalici_ad = f"{_safe_filename(ozet.dokuman_turu)}_{_safe_filename(ozet.ana_baslik)}.pdf"
        kalici_pdf_yolu = abs_output_dir / kalici_ad
        kalici_pdf_yolu.write_bytes(pdf_bytes)

        # Ajanın yazdığı son başarılı Python kodunu da inceleme/indirme için kaydet
        son_kod = ""
        for adim in reversed(adimlar):
            if adim.kod.strip():
                son_kod = adim.kod
                break

        kalici_py_yolu = kalici_pdf_yolu.with_suffix(".py")
        if son_kod:
            kalici_py_yolu.write_text(son_kod, encoding="utf-8")

        # Üretilen PDF sayfa sayısını doğrula
        try:
            sayfa_sayisi = len(PdfReader(str(kalici_pdf_yolu)).pages)
        except Exception:
            sayfa_sayisi = 1

        kod_turu_sayisi = len(adimlar)
        hatali_tur_sayisi = sum(1 for a in adimlar if not a.basarili_mi)
        toplam_kod_satiri = sum(len(a.kod.strip().splitlines()) for a in adimlar if a.kod.strip())
        son_kod_satiri = len(son_kod.strip().splitlines()) if son_kod.strip() else 0

        return {
            "pdf_path": str(kalici_pdf_yolu),
            "py_path": str(kalici_py_yolu) if son_kod else None,
            "pdf_bytes": pdf_bytes,
            "son_kod": son_kod,
            "adimlar": adimlar,
            "ozet": ozet,
            "dokuman_turu": ozet.dokuman_turu,
            "ana_baslik": ozet.ana_baslik,
            "grafik_var_mi": ozet.grafik_eklendi_mi,
            "kullanilan_kutuphaneler": ozet.kullanilan_kutuphaneler,
            "sayfa_sayisi": sayfa_sayisi,
            "sandbox_modu": sandbox_modu,
            "kod_turu_sayisi": kod_turu_sayisi,
            "hatali_tur_sayisi": hatali_tur_sayisi,
            "son_kod_satiri": son_kod_satiri,
            "toplam_kod_satiri": toplam_kod_satiri,
            "llm_istek_sayisi": llm_istek_sayisi,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "toplam_sure_ms": toplam_sure_ms,
        }
    finally:
        shutil.rmtree(gecici_klasor, ignore_errors=True)
