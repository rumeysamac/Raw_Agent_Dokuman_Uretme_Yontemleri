from pydantic import BaseModel, Field
from agents import Agent, Runner, input_guardrail, output_guardrail, GuardrailFunctionOutput
from schemas import OtonomDokumanOzeti


class GirdiDenetimSonucu(BaseModel):
    uygun_mu: bool = Field(
        ...,
        description="Anlamlı bir konu, ders notu, sayısal veri veya rapor/belge talebi içeriyorsa True",
    )
    red_nedeni: str = Field(
        ...,
        description="Uygun değilse kullanıcıya ne tür bir girdi yazması gerektiğini anlatan kısa açıklama",
    )


girdi_denetcisi = Agent(
    name="Otonom_Kod_Girdi_Denetcisi",
    model="gpt-4o-mini",
    instructions=(
        "Sen otonom Python kodu yazarak PDF üreten ajan sisteminin ön denetçisisin.\n"
        "Kod üretimi yüksek token tükettiği için anlamsız istekleri erken aşamada filtrele:\n"
        "- Kullanıcı ister uzun toplantı/bütçe/ders notları versin, ister 'Ağaç veri yapıları ders notu hazırla' "
        "gibi kısa ama anlamlı bir konu başlığı yazsın -> uygun_mu=True döndür.\n"
        "- Sadece rastgele harf dizileri ('asdf', '1234'), boş ifadeler veya tek kelimelik selamlaşmalar ('selam', 'merhaba') "
        "için uygun_mu=False döndür ve yönlendirici bir red_nedeni yaz."
    ),
    output_type=GirdiDenetimSonucu,
)


@input_guardrail(run_in_parallel=False)
async def otonom_girdi_korumasi(ctx, agent, input_data) -> GuardrailFunctionOutput:
    sonuc = await Runner.run(girdi_denetcisi, input_data)
    denetim = sonuc.final_output_as(GirdiDenetimSonucu)
    return GuardrailFunctionOutput(
        output_info=denetim,
        tripwire_triggered=not denetim.uygun_mu,
    )


YASAKLI_IFADELER = ["[TODO]", "[BURAYA", "TBD", "Lorem ipsum"]


@output_guardrail
async def otonom_cikti_korumasi(ctx, agent, output: OtonomDokumanOzeti) -> GuardrailFunctionOutput:
    """Ajanın yer tutucu bırakmadığını ve geçerli bir .pdf dosya adı bildirdiğini doğrular."""
    hatalar = []
    json_metin = output.model_dump_json()

    for yasak in YASAKLI_IFADELER:
        if yasak.lower() in json_metin.lower():
            hatalar.append(f"Yasaklı yer tutucu ifade tespit edildi: {yasak}")

    if not output.uretilen_pdf_adi.lower().strip().endswith(".pdf"):
        hatalar.append(f"Bildirilen dosya adı .pdf uzantılı değil: {output.uretilen_pdf_adi}")

    return GuardrailFunctionOutput(
        output_info={"hatalar": hatalar},
        tripwire_triggered=len(hatalar) > 0,
    )
