from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class KpiKarti(BaseModel):
    etiket: str = Field(..., description="Metrik adı (Örn: Hedef Yanıt Süresi, Toplam Bütçe, Başarı Oranı)")
    deger: str = Field(..., description="Öne çıkarılacak kısa sayısal/özet değer (Örn: '0.6 sn', '%42', '480.000 TL')")
    alt_bilgi: Optional[str] = Field(default=None, description="Varsa değişim veya bağlam notu (Örn: '2.4 sn seviyesinden düşüş')")


class DinamikGrafik(BaseModel):
    grafik_basligi: str = Field(..., description="Grafiğin neyi gösterdiğini anlatan başlık")
    grafik_turu: Literal["bar", "horizontal_bar", "donut"] = Field(
        default="bar",
        description="Karşılaştırma için 'bar' veya 'horizontal_bar', oransal/yüzdesel dağılım için 'donut'",
    )
    birim: str = Field(default="", description="Sayıların birimi (Örn: 'ms', 'TL', '%', 'Saat', 'Puan')")
    etiketler: List[str] = Field(..., min_length=2, description="Grafikteki kategori veya kalem adları (en az 2 öğe)")
    degerler: List[float] = Field(..., min_length=2, description="Her etikete karşılık gelen sayısal değerler (etiketler ile aynı uzunlukta)")


class DinamikTablo(BaseModel):
    tablo_basligi: Optional[str] = Field(default=None, description="Varsa tablonun kısa başlığı")
    sutunlar: List[str] = Field(..., description="Tablo sütun başlıkları")
    satirlar: List[List[str]] = Field(..., description="Her satırın hücre değerleri")


class DokumanBolumu(BaseModel):
    bolum_basligi: str = Field(..., description="Bölümün başlığı")
    paragraflar: List[str] = Field(..., min_length=1, description="Bölümün açıklayıcı metin paragrafları")
    maddeler: Optional[List[str]] = Field(default=None, description="Varsa madde işaretli liste öğeleri")
    tablo: Optional[DinamikTablo] = Field(default=None, description="Varsa bu bölüme ait yapısal tablo verisi")
    onemli_not: Optional[str] = Field(default=None, description="Varsa öne çıkarılacak uyarı, özet veya dipnot")


class GorselDokumanVerisi(BaseModel):
    dokuman_turu: str = Field(
        ...,
        description="Belgenin türü (Örn: Performans Analiz Raporu, Ders Notu, Yönetici Özeti, Proje Planı)",
    )
    ana_baslik: str = Field(..., description="Dokümanın ana başlığı")
    alt_baslik: Optional[str] = Field(default=None, description="Varsa dokümanın alt başlığı")
    ilgili_kisi_veya_kurum: Optional[str] = Field(
        default=None,
        description="Varsa hazırlayan, muhatap kişi, ders adı, ekip veya kurum",
    )
    giris_ozeti: str = Field(..., description="Dokümanın amacını ve ana fikrini özetleyen giriş paragrafı")
    kpi_kartlari: Optional[List[KpiKarti]] = Field(
        default=None,
        description="Varsa dokümandaki en kritik 2-4 sayısal gösterge veya anahtar kavram kartı",
    )
    grafik: Optional[DinamikGrafik] = Field(
        default=None,
        description="Sayısal karşılaştırma, dağılım veya performans verisi varsa JavaScript ile çizilecek grafik verisi; sayısal veri yoksa None",
    )
    bolumler: List[DokumanBolumu] = Field(..., min_length=1, description="Dokümanın ana içerik bölümleri")
    sonuc_ve_aksiyonlar: Optional[List[str]] = Field(
        default=None,
        description="Varsa sonraki adımlar, özet çıkarımlar veya aksiyon maddeleri",
    )
