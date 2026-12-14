from agents import (
    Runner,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)
from agents_config import drafter_agent, reviewer_agent
from schemas import DocumentSchema, ReviewResult
from renderer import render_document


async def generate_document(topic: str, max_retries: int = 2) -> dict | None:
    current_prompt = f"Konu: {topic}"
    last_valid_doc: DocumentSchema | None = None

    for attempt in range(1, max_retries + 2):
        print(f"[Tur {attempt}] Taslak üretiliyor...")

        try:
            draft_res = await Runner.run(drafter_agent, current_prompt)
            candidate = draft_res.final_output
            if not isinstance(candidate, DocumentSchema):
                continue
            last_valid_doc = candidate
        except InputGuardrailTripwireTriggered as e:
            print(f"Girdi reddedildi: {e.guardrail_result.output.output_info}")
            return None
        except OutputGuardrailTripwireTriggered as e:
            print(f"Çıktı güvenlik filtresine takıldı: {e.guardrail_result.output.output_info}")
            current_prompt = (
                f"Konu: {topic}\n"
                "Önceki çıktıda yer tutucu ([TODO] vb.) tespit edildi. "
                "Tüm alanları eksiksiz doldurarak yeniden yaz."
            )
            continue

        print(f"[Tur {attempt}] Reviewer denetliyor...")
        review_prompt = (
            f"Orijinal İstek: {topic}\n\n"
            f"Denetlenecek Döküman (JSON):\n{last_valid_doc.model_dump_json(indent=2)}"
        )
        review_res = await Runner.run(reviewer_agent, review_prompt)
        review: ReviewResult = review_res.final_output

        print(f"[Tur {attempt}] Puan: {review.score}/10 | Onay: {review.approved}")

        if review.approved:
            break

        if attempt <= max_retries:
            feedback_text = "\n".join(f"- {fb}" for fb in review.feedback)
            current_prompt = (
                f"Konu: {topic}\n\n"
                f"Önceki Taslak:\n{last_valid_doc.model_dump_json()}\n\n"
                f"Reviewer Geri Bildirimleri (Bunları mutlaka düzelt):\n{feedback_text}"
            )
        else:
            print("Maksimum revizyon sınırına ulaşıldı, mevcut en güncel taslak kaydediliyor.")

    if last_valid_doc is None:
        return None

    files = render_document(last_valid_doc)
    print(f"Dosyalar oluşturuldu: {files}")
    return files
