from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.models import AgentTrace
from app.services.llm_client import LLMClient


@dataclass
class AgentResult:
    data: Any
    trace: AgentTrace


class BaseAgent:
    name = "BaseAgent"

    def __init__(self, llm: LLMClient):
        self.llm = llm

    def trace(self, summary: str, data: dict[str, Any] | None = None) -> AgentTrace:
        return AgentTrace(agent=self.name, summary=summary, data=data or {})
