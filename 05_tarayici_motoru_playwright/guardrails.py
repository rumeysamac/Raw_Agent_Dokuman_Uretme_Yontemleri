from pydantic import BaseModel, Field
from agents import Agent, Runner, input_guardrail, output_guardrail, GuardrailFunctionOutput
from schemas import GorselDokumanVerisi


class GirdiDenetimSonucu(BaseModel):
    uygun_mu: bool = Field(..., description="Anlamlı bir konu, ders notu, veri veya rapor talebi içeriyorsa True")
    red_nedeni: str = Field(..., description="Uygun değilse kullanıcıya gösterilecek kısa ve yönlendirici açıklama")


girdi_denetcisi = Agent(
    name="Playwright_Girdi_Denetcisi",
    model="gpt-4o-mini",
    instructions=(
        "Sen görsel doküman ve rapor üretim sisteminin ön denetçisisin. "
        "Kullanıcının girdiği metnin anlamlı bir dokümana dönüştürülüp dönüştürülemeyeceğini kontrol et.\n"
        "- Kullanıcı ister uzun ham toplantı/ders notları yapıştırsın, ister ' Makine öğrenmesi algoritmaları ders notu hazırla' "
        "gibi kısa bir konu yazsın, uygun_mu=True döndür.\n"
        "- Yalnızca tamamen boş ifadeler, rastgele harf dizileri ('asdf', '1234') veya tek kelimelik selamlaşmalar ('selam') "
        "için uygun_mu=False döndür ve ne yazması gerektiğini kısaca açıkla."
    ),
    output_type=GirdiDenetimSonucu,
)


@input_guardrail(run_in_parallel=False)
async def gorsel_dokuman_girdi_korumasi(ctx, agent, input_data) -> GuardrailFunctionOutput:
    sonuc = await Runner.run(girdi_denetcisi, input_data, context=ctx.context)
    denetim = sonuc.final_output_as(GirdiDenetimSonucu)
    return GuardrailFunctionOutput(
        output_info=denetim,
        tripwire_triggered=not denetim.uygun_mu,
    )


YASAKLI_YER_TUTUCULAR = ["[TODO]", "[BURAYA", "TBD", "Lorem ipsum"]


@output_guardrail
async def grafik_ve_icerik_korumasi(ctx, agent, output: GorselDokumanVerisi) -> GuardrailFunctionOutput:
    """Yer tutucu metinleri ve grafik etiket-değer sayısı uyuşmazlığını yakalar."""
    hatalar = []
    tam_metin = output.model_dump_json()

    for yasak in YASAKLI_YER_TUTUCULAR:
        if yasak.lower() in tam_metin.lower():
            hatalar.append(f"Yasaklı yer tutucu tespit edildi: {yasak}")

    if output.grafik is not None:
        if len(output.grafik.etiketler) != len(output.grafik.degerler):
            hatalar.append(
                f"Grafik etiket sayısı ({len(output.grafik.etiketler)}) ile "
                f"değer sayısı ({len(output.grafik.degerler)}) eşleşmiyor."
            )

    return GuardrailFunctionOutput(
        output_info={"hatalar": hatalar},
        tripwire_triggered=len(hatalar) > 0,
    )
