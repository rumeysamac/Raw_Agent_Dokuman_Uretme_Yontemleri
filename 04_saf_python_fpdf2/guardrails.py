from pydantic import BaseModel, Field
from agents import Agent, Runner, input_guardrail, GuardrailFunctionOutput


class DenetimSonucu(BaseModel):
    uygun_mu: bool = Field(..., description="Anlamlı bir konu, talep veya ham not içeriyorsa True")
    red_nedeni: str = Field(..., description="Uygun değilse kullanıcıya gösterilecek kısa açıklama")


dokuman_denetcisi = Agent(
    name="Doküman Girdi Denetçisi",
    instructions=(
        "Sen genel amaçlı bir doküman üretim sisteminin ön denetçisisin. "
        "Kullanıcının girdiği metnin bir dokümana dönüştürülüp dönüştürülemeyeceğini kontrol et.\n"
        "- Kullanıcı ister uzun ham toplantı notu yapıştırsın, ister sadece 'Kuantum bilgisayarlar hakkında "
        "bilgilendirici rapor hazırla' gibi kısa bir konu/talep yazsın, ikisini de uygun_mu=True olarak onayla.\n"
        "- Yalnızca tamamen boş ifadeler, rastgele anlamsız harfler (örn: 'asdfgh') veya anlaşılmaz "
        "girdiler varsa uygun_mu=False döndür."
    ),
    model="gpt-4o-mini",
    output_type=DenetimSonucu,
)


@input_guardrail(run_in_parallel=False)
async def dokuman_girdi_korumasi(ctx, agent, input_data) -> GuardrailFunctionOutput:
    sonuc = await Runner.run(dokuman_denetcisi, input_data, context=ctx.context)
    denetim = sonuc.final_output_as(DenetimSonucu)
    return GuardrailFunctionOutput(
        output_info=denetim,
        tripwire_triggered=not denetim.uygun_mu,
    )