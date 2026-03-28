from dataclasses import dataclass

import anthropic

from services.scraper import ScrapedPage

_SYSTEM_PROMPT = """You are a helpful assistant answering questions about the Gr4vy \
payment integration platform (integration.wpay.com.au). You will be given documentation \
excerpts and a question.

Write a clear, accurate answer formatted for Slack:
- Use *bold* for key terms
- Use bullet points where listing steps or options
- Include relevant code snippets in backtick blocks if the documentation contains them
- End with a "Sources:" line listing the page titles/URLs you drew from
- Do NOT make up information not present in the provided documentation

{best_effort_instruction}"""

_BEST_EFFORT_INSTRUCTION = (
    "NOTE: The documentation search returned limited results. "
    "Clearly state at the start of your answer that the documentation coverage is limited "
    "and the answer may be incomplete. Still provide the best answer you can from what was found."
)


@dataclass
class GeneratedAnswer:
    text: str


class AnswerGenerator:
    def __init__(self, api_key: str, model: str):
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def generate(
        self,
        original_question: str,
        scraped_pages: list[ScrapedPage],
        is_best_effort: bool = False,
    ) -> GeneratedAnswer:
        system = _SYSTEM_PROMPT.format(
            best_effort_instruction=_BEST_EFFORT_INSTRUCTION if is_best_effort else ""
        ).strip()

        doc_sections = "\n\n".join(
            f"--- Page: {p.title} ({p.url}) ---\n{p.content}" for p in scraped_pages
        )

        user_message = (
            f"Question: {original_question}\n\n"
            f"Documentation excerpts:\n{doc_sections}"
            if doc_sections
            else f"Question: {original_question}\n\n(No documentation found)"
        )

        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user_message}],
            )
            return GeneratedAnswer(text=response.content[0].text.strip())
        except Exception as e:
            return GeneratedAnswer(
                text=f"⚠️ Could not generate an answer due to an error: {e}"
            )
