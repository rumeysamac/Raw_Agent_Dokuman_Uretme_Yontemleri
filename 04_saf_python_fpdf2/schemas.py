from typing import List, Optional
from pydantic import BaseModel, Field


class DinamikTablo(BaseModel):
    tablo_basligi: Optional[str] = Field(default=None, description="Varsa tablonun kısa başlığı")
    sutunlar: List[str] = Field(..., description="Tablo sütun başlıkları")
    satirlar: List[List[str]] = Field(..., description="Her satırın hücre değerleri")


class DokumanBolumu(BaseModel):
    bolum_basligi: str = Field(..., description="Bölümün başlığı")
    paragraflar: List[str] = Field(..., min_length=1, description="Bölümün açıklayıcı metin paragrafları (en az 1 paragraf)")
    maddeler: Optional[List[str]] = Field(default=None, description="Varsa madde işaretli liste öğeleri")
    tablo: Optional[DinamikTablo] = Field(default=None, description="Varsa bu bölüme ait yapısal tablo verisi")
    onemli_not: Optional[str] = Field(default=None, description="Varsa öne çıkarılacak uyarı, özet veya dipnot")


class EvrenselDokumanVerisi(BaseModel):
    dokuman_turu: str = Field(..., description="Belgenin türü (Örn: Toplantı Tutanağı, Teknik Rapor, Bilgilendirme Notu, Plan)")
    ana_baslik: str = Field(..., description="Dokümanın ana başlığı")
    alt_baslik: Optional[str] = Field(default=None, description="Varsa dokümanın alt başlığı")
    ilgili_kisi_veya_kurum: Optional[str] = Field(default=None, description="Varsa hazırlayan, muhatap kişi, ekip veya kurum")
    giris_ozeti: str = Field(..., description="Dokümanın amacını ve ana fikrini özetleyen giriş paragrafı")
    bolumler: List[DokumanBolumu] = Field(..., min_length=1, description="Dokümanın ana içerik bölümleri")
    sonuc_ve_aksiyonlar: Optional[List[str]] = Field(default=None, description="Varsa sonraki adımlar, kararlar veya sonuç maddeleri")