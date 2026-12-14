from typing import List
from pydantic import BaseModel, Field
from agents import Agent, Runner, input_guardrail, GuardrailFunctionOutput, RunContextWrapper

class EksikBilgiKontrolu(BaseModel):
    eksik_var_mi: bool = Field(
        description="Aday adı, pozisyon veya maaş bilgilerinden herhangi biri eksikse True, hepsi varsa False."
    )
    eksik_alanlar: List[str] = Field(
        default_factory=list,
        description="Eksik olan zorunlu bilgilerin listesi (örn: ['Aday Adı', 'Maaş'])."
    )
    uyari_mesaji: str = Field(
        description="Eksik bilgi varsa kullanıcıya neyi eklemesi gerektiğini söyleyen kısa, net mesaj."
    )

eksik_bilgi_denetcisi = Agent(
    name="Eksik_Bilgi_Denetcisi",
    model="gpt-4o-mini",
    instructions=(
        "Sen bir İK veri denetçisisin. Sana verilen iş teklifi notunda şu 3 zorunlu bilginin "
        "bulunup bulunmadığını kontrol et:\n"
        "1. Adayın adı (veya ad-soyadı)\n"
        "2. Teklif edilen pozisyon/ünvan\n"
        "3. Maaş tutarı\n\n"
        "Eğer bu 3 bilgiden en az biri yoksa eksik_var_mi=True döndür ve eksikleri listele. "
        "Tarih, yan haklar veya departman eksik olsa bile reddetme; sadece bu 3 temel bilgiye bak."
    ),
    output_type=EksikBilgiKontrolu,
)

@input_guardrail(run_in_parallel=False)
async def eksik_bilgi_guardrail(
    ctx: RunContextWrapper[None], agent: Agent, input_data: str | list
) -> GuardrailFunctionOutput:
    result = await Runner.run(eksik_bilgi_denetcisi, input_data, context=ctx.context)
    kontrol: EksikBilgiKontrolu = result.final_output

    return GuardrailFunctionOutput(
        output_info=kontrol,
        tripwire_triggered=kontrol.eksik_var_mi,
    )