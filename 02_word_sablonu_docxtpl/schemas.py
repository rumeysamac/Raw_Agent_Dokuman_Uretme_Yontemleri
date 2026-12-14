from typing import List, Optional
from pydantic import BaseModel, Field

class YanHak(BaseModel):
    baslik: str = Field(description="Yan hakkın kısa başlığı (örn: Özel Sağlık Sigortası, Yemek Kartı)")
    aciklama: str = Field(description="Yan hakkın kurumsal ve net açıklaması")

class IsTeklifiVerisi(BaseModel):
    sirket_adi: str = Field(default="TechNova Yazılım A.Ş.", description="Teklifi yapan şirket adı")
    teklif_tarihi: str = Field(description="Teklifin düzenlendiği tarih (GG.AA.YYYY)")
    aday_adi: str = Field(description="Adayın ad ve soyadı")
    giris_mesaji: str = Field(
        description="Adayı tebrik eden, pozisyonu vurgulayan 2-3 cümlelik sıcak ve profesyonel giriş paragrafı"
    )
    pozisyon: str = Field(description="Teklif edilen ünvan")
    departman: str = Field(description="Bağlı olunacak departman")
    calisma_modeli: str = Field(description="Uzaktan, Hibrit veya Ofis çalışma düzeni")
    baslangic_tarihi: str = Field(description="İşe başlangıç tarihi (GG.AA.YYYY)")
    brut_maas: int = Field(gt=0, description="Aylık brüt maaş tutarı (sadece tam sayı)")
    para_birimi: str = Field(default="TL", description="Para birimi (TL, USD, EUR)")
    yan_haklar: List[YanHak] = Field(min_length=1, description="Adaya sunulan yan haklar listesi")
    prim_detayi: Optional[str] = Field(
        default=None,
        description="Varsa yıllık ikramiye veya performans primi açıklaması; yoksa None"
    )
    gecerlilik_tarihi: str = Field(description="Teklifin son geçerlilik tarihi (GG.AA.YYYY)")
    ik_yetkilisi: str = Field(default="Elif Demir", description="Teklifi imzalayan İK yetkilisinin adı")