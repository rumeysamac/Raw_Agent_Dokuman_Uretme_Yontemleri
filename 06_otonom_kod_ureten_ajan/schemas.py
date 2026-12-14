from dataclasses import dataclass, field
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class OtonomDokumanOzeti(BaseModel):
    """
    Diğer yöntemlerin aksine bu şema dokümanın paragraf/tablo içeriğini kısıtlamaz;
    ajan kendi Python kodunu yazıp PDF'i ürettikten sonra yalnızca üretim raporunu döndürür.
    """

    dokuman_turu: str = Field(
        ...,
        description="Üretilen belgenin türü (Örn: Performans Analiz Raporu, Ders Notu, Bütçe Raporu, Yönetici Özeti)",
    )
    ana_baslik: str = Field(..., description="Üretilen PDF dokümanının ana başlığı")
    uretilen_pdf_adi: str = Field(
        ...,
        description="Sandbox ortamında diske kaydedilen PDF dosyasının adı (Örn: 'rapor.pdf')",
    )
    kullanilan_kutuphaneler: List[str] = Field(
        default_factory=list,
        description="PDF ve varsa grafik çizimi için kodda kullanılan Python kütüphaneleri (Örn: ['fpdf2', 'matplotlib'])",
    )
    grafik_eklendi_mi: bool = Field(
        default=False,
        description="Dokümanın içine Python koduyla grafik çizilip gömüldüyse True, aksi halde False",
    )
    tasarim_ve_icerik_ozeti: str = Field(
        ...,
        description="Ajanın kendi yazdığı kodda nasıl bir sayfa düzeni, renk paleti, tablo/grafik ve içerik kurguladığının kısa özeti",
    )


@dataclass
class KodCalistirmaKaydi:
    """Her bir Python kod çalıştırma (veya hata düzeltme) turunun telemetri kaydı."""

    tur_no: int
    aciklama: str
    kod: str
    basarili_mi: bool
    stdout: str = ""
    stderr: str = ""
    sure_ms: float = 0.0
    uretilen_dosyalar: List[str] = field(default_factory=list)


@dataclass
class SandboxCalismaBaglami:
    """Yerel izole sandbox aracının çalıştığı geçici dizini ve kod geçmişini tutar."""

    calisma_klasoru: str
    hedef_pdf_adi: str = "uretilen_dokuman.pdf"
    adimlar: List[KodCalistirmaKaydi] = field(default_factory=list)
    sandbox_modu: Literal["cloud_code_interpreter", "local_isolated_sandbox"] = "cloud_code_interpreter"
    container_id: Optional[str] = None
