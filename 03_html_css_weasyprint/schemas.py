from typing import List, Optional
from pydantic import BaseModel, Field


class HizmetKalemi(BaseModel):
    kalem_adi: str = Field(description="Hizmet veya ürün adı")
    aciklama: str = Field(description="Hizmetin kısa kapsam açıklaması")
    miktar: int = Field(gt=0, description="Adet, gün veya adam/gün sayısı")
    birim_fiyat: float = Field(gt=0, description="KDV hariç birim fiyat (TL)")


class ProjeAsamasi(BaseModel):
    asama_adi: str = Field(description="Aşama başlığı (örn: Analiz ve Tasarım)")
    sure: str = Field(description="Tahmini süre (örn: 2 Hafta)")
    teslimat: str = Field(description="Bu aşama sonunda teslim edilecek çıktı")


class ProjeTeklifiVerisi(BaseModel):
    teklif_no: str = Field(description="Örn: TKL-2026-042")
    teklif_tarihi: str = Field(description="GG.AA.YYYY formatında tarih")
    gecerlilik_suresi: str = Field(description="Örn: 15 Gün")
    musteri_firma: str = Field(description="Müşteri şirket adı")
    musteri_yetkili: str = Field(description="Müşteri tarafındaki ilgili kişi")
    proje_basligi: str = Field(description="Projenin kurumsal başlığı")
    yonetici_ozeti: str = Field(description="Projenin amacını anlatan 2-3 cümlelik özet")
    asamalar: List[ProjeAsamasi] = Field(min_length=1, description="Projenin çalışma takvimi aşamaları")
    kalemler: List[HizmetKalemi] = Field(min_length=1, description="Fiyatlandırılan hizmet kalemleri")
    kdv_orani: int = Field(default=20, ge=0, le=100, description="KDV yüzdesi")
    notlar: Optional[str] = Field(default=None, description="Varsa ödeme koşulları veya özel notlar")
