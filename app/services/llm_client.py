from __future__ import annotations

import json
from typing import Any

from app.config import settings


class LLMClient:
    """Small wrapper around an optional LLM provider.

    The project can run without an API key. When disabled, agents use deterministic
    rule-based logic. This keeps demos and tests stable.
    """

    def __init__(self, enabled: bool | None = None):
        self.enabled = settings.use_llm if enabled is None else enabled
        self.model = settings.openai_model
        self.api_key = settings.openai_api_key
        self._client = None

        if self.enabled and self.api_key:
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=self.api_key)
            except Exception:
                self._client = None
                self.enabled = False
        else:
            self.enabled = False

    async def json_complete(self, system_prompt: str, user_prompt: str, fallback: Any) -> Any:
        if not self.enabled or self._client is None:
            return fallback

        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                for key in ("items", "clauses", "risks", "compliance_items", "negotiation_strategy", "data"):
                    if key in parsed and isinstance(parsed[key], list):
                        return parsed[key]
            return parsed
        except Exception:
            return fallback
