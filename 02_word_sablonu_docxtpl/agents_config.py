from agents import Agent
from schemas import IsTeklifiVerisi
from guardrails import eksik_bilgi_guardrail

hr_offer_agent = Agent(
    name="IK_Teklif_Uzmani",
    model="gpt-4o-mini",
    instructions=(
        "Sen deneyimli bir İnsan Kaynakları uzmanısın. "
        "Sana verilen ham notlardan yola çıkarak profesyonel, sıcak ve net bir İş Teklif Mektubu verisi hazırla. "
        "Eksik bırakılmış standart alanlar (örneğin teklif tarihi veya geçerlilik tarihi) için mantıklı ve tutarlı tarihler üret. "
        "Yan hakları madde madde ve kurumsal bir dille detaylandır. "
        "Eğer notlarda prim/ikramiye belirtilmediyse prim_detayi alanını null (None) bırak."
    ),
    output_type=IsTeklifiVerisi,
    input_guardrails=[eksik_bilgi_guardrail],
)