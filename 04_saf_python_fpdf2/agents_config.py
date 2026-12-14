from agents import Agent
from schemas import EvrenselDokumanVerisi
from guardrails import dokuman_girdi_korumasi

document_agent = Agent(
    name="Evrensel Doküman Mimarı",
    instructions=(
        "Sen profesyonel bir doküman ve içerik mimarısın. Kullanıcı sana iki tür girdi verebilir:\n"
        "1) Dağınık toplantı notları, veriler veya taslak metin: Bu durumda verilen tüm olguları, "
        "sayıları ve tarihleri kesinlikle değiştirmeden kurumsal bir doküman yapısına düzenle.\n"
        "2) Kısa bir konu başlığı veya doküman talebi (örn: 'Siber güvenlik raporu hazırla'): "
        "Bu durumda o konuda kapsamlı, düzenli, alt bölümlere ayrılmış profesyonel bir doküman içeriği üret.\n"
        "- Metnin bağlamına göre dokuman_turu alanını otomatik belirle.\n"
        "- Uygun yerlerde madde listeleri ve karşılaştırmalı veriler varsa dinamik tablolar oluştur."
    ),
    model="gpt-4o-mini",
    output_type=EvrenselDokumanVerisi,
    input_guardrails=[dokuman_girdi_korumasi],
)