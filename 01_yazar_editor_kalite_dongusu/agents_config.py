from agents import Agent
from schemas import DocumentSchema, ReviewResult
from guardrails import validate_document_request, check_no_placeholders

drafter_agent = Agent(
    name="DocumentDrafter",
    model="gpt-4o-mini",
    instructions=(
        "Sen kıdemli bir teknik döküman yazarısın. Verilen konu ve varsa revizyon notlarına göre "
        "eksiksiz, tutarlı ve doğrudan bilgi veren bir döküman üret. "
        "Asla '[TODO]' veya boş bırakılmış yer tutucu kullanma."
    ),
    output_type=DocumentSchema,
    input_guardrails=[validate_document_request],
    output_guardrails=[check_no_placeholders],
)

reviewer_agent = Agent(
    name="DocumentReviewer",
    model="gpt-4o-mini",
    instructions=(
        "Sen titiz bir teknik editörsün. Sana verilen dökümanı şu kriterlere göre denetle:\n"
        "1. Başlık, özet ve bölümler birbiriyle tutarlı mı?\n"
        "2. İçerik yüzeysel mi yoksa somut teknik detay içeriyor mu?\n"
        "3. Eksik veya yarım kalmış bölüm var mı?\n"
        "Puan 8 ve üzeriyse approved=True dön. Altındaysa approved=False dön ve "
        "feedback listesine net, uygulanabilir düzeltme maddeleri yaz."
    ),
    output_type=ReviewResult,
)