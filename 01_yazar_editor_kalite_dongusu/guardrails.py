from agents import (
    Agent,
    Runner,
    RunContextWrapper,
    GuardrailFunctionOutput,
    input_guardrail,
    output_guardrail,
)
from schemas import InputCheckOutput, DocumentSchema

_input_checker_agent = Agent(
    name="InputValidator",
    model="gpt-4o-mini",
    instructions=("Kullanıcının isteğinin herhangi bir konuda (bilim, doğa, yazılım, tarih, günlük yaşam vb.) "
        "bilgilendirici bir döküman üretmek için anlamlı olup olmadığını kontrol et. "
        "Sadece rastgele harfler, boş selamlaşmalar ('selam', 'asdf') veya tamamen anlamsız girdiler için is_valid=False dön."
       ),
    output_type=InputCheckOutput,
)

@input_guardrail(run_in_parallel=False)
async def validate_document_request(
    ctx: RunContextWrapper[None], agent: Agent, user_input: str | list
) -> GuardrailFunctionOutput:
    result = await Runner.run(_input_checker_agent, user_input)
    check: InputCheckOutput = result.final_output
    return GuardrailFunctionOutput(
        output_info=check,
        tripwire_triggered=not check.is_valid,
    )

BANNED_PLACEHOLDERS = ["[TODO]", "[BURAYA YAZILACAK]", "TBD", "Lorem ipsum"]

@output_guardrail
async def check_no_placeholders(
    ctx: RunContextWrapper[None], agent: Agent, output: DocumentSchema
) -> GuardrailFunctionOutput:
    full_text = output.model_dump_json()
    found = [p for p in BANNED_PLACEHOLDERS if p.lower() in full_text.lower()]
    return GuardrailFunctionOutput(
        output_info={"found_placeholders": found},
        tripwire_triggered=len(found) > 0,
    )