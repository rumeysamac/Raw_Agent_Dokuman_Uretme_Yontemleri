from pydantic import BaseModel, Field

class Section(BaseModel):
    heading: str = Field(description="Bölüm başlığı")
    content: str = Field(description="Bölümün detaylı, teknik ve net metni")
    key_points: list[str] = Field(
        default_factory=list,
        description="Bölümden çıkarılacak 2-4 kritik madde"
    )

class DocumentSchema(BaseModel):
    title: str = Field(description="Dökümanın ana başlığı")
    summary: str = Field(description="2-3 cümlelik yönetici özeti")
    sections: list[Section] = Field(min_length=2, description="Dökümanın ana bölümleri")
    conclusion: str = Field(description="Genel değerlendirme ve kapanış")

class ReviewResult(BaseModel):
    approved: bool = Field(description="Döküman yayınlanmaya hazır mı?")
    score: int = Field(ge=1, le=10, description="1-10 arası kalite puanı")
    feedback: list[str] = Field(
        default_factory=list,
        description="Onaylanmadıysa düzeltilmesi gereken somut eksikler"
    )

class InputCheckOutput(BaseModel):
    is_valid: bool = Field(description="İstek anlamlı bir döküman üretmek için yeterli mi?")
    reason: str = Field(description="Geçersizse kısa gerekçe")