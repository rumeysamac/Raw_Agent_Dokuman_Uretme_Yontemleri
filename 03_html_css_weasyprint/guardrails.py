from typing import List
from pydantic import BaseModel, Field
from agents import Agent, Runner, input_guardrail, GuardrailFunctionOutput, RunContextWrapper


class TeklifKontrolu(BaseModel):
    eksik_var_mi: bool = Field(
        description="Müşteri bilgisi, proje kapsamı veya fiyat bilgilerinden biri eksikse True."
    )
    eksik_alanlar: List[str] = Field(
        default_factory=list,
        description="Eksik olan zorunlu alanların listesi."
    )
    uyari_mesaji: str = Field(
        description="Eksik bilgi varsa kullanıcıyı yönlendiren kısa ve net açıklama."
    )


teklif_denetcisi = Agent(
    name="Teklif_Eksik_Bilgi_Denetcisi",
    model="gpt-4o-mini",
    instructions=(
        "Sen bir teklif denetçisisin. Verilen proje notunda şu 3 temel bilginin "
        "bulunup bulunmadığını kontrol et:\n"
        "1. Müşteri firma veya kişi adı\n"
        "2. Yapılacak iş veya proje kapsamı\n"
        "3. En az bir kalem için fiyat veya bütçe tutarı\n\n"
        "Bu 3 bilgiden biri yoksa eksik_var_mi=True döndür ve eksikleri belirt. "
        "Teklif numarası, KDV oranı veya teslimat takvimi eksikse reddetme."
    ),
    output_type=TeklifKontrolu,
)


@input_guardrail(run_in_parallel=False)
async def teklif_eksik_bilgi_guardrail(
    ctx: RunContextWrapper[None], agent: Agent, input_data: str | list
) -> GuardrailFunctionOutput:
    result = await Runner.run(teklif_denetcisi, input_data, context=ctx.context)
    kontrol: TeklifKontrolu = result.final_output

    return GuardrailFunctionOutput(
        output_info=kontrol,
        tripwire_triggered=kontrol.eksik_var_mi,
    )