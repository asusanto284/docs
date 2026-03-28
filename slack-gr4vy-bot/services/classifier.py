import json
import re
from dataclasses import dataclass

import anthropic


@dataclass
class ClassificationResult:
    is_gr4vy_question: bool
    confidence: float
    search_query: str | None
    reason: str


_SYSTEM_PROMPT = """You are a classifier for Slack messages. Determine whether a message \
contains a question related to Gr4vy payment integration, the Wpay platform, or \
payment gateway/API configuration topics.

Gr4vy topics include: API keys, SDK integration, payment methods, vaults, flows, \
webhooks, 3DS, tokenisation, checkout embeds, sandbox environments, buyer management, \
merchant configuration, and anything on integration.wpay.com.au.

Respond ONLY with valid JSON matching this exact schema — no extra text:
{
  "is_gr4vy_question": true or false,
  "confidence": 0.0 to 1.0,
  "search_query": "concise search terms for documentation lookup, or null",
  "reason": "one sentence explanation"
}"""

_MENTION_RE = re.compile(r"<@[A-Z0-9]+>")


class Classifier:
    def __init__(self, api_key: str, model: str):
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def classify(self, text: str) -> ClassificationResult:
        # Strip mention tags so the LLM focuses on content
        clean_text = _MENTION_RE.sub("", text).strip()

        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=256,
                system=_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": clean_text}],
            )
            raw = response.content[0].text.strip()
            data = json.loads(raw)
            return ClassificationResult(
                is_gr4vy_question=bool(data.get("is_gr4vy_question", False)),
                confidence=float(data.get("confidence", 0.0)),
                search_query=data.get("search_query"),
                reason=data.get("reason", ""),
            )
        except Exception:
            return ClassificationResult(
                is_gr4vy_question=False,
                confidence=0.0,
                search_query=None,
                reason="classifier error",
            )
