from __future__ import annotations

from app.agents import (
    ClauseExtractionAgent,
    ComplianceCheckAgent,
    NegotiationAgent,
    ReportAgent,
    RiskReviewAgent,
)
from app.config import settings
from app.models import ReviewRequest, ReviewResponse
from app.services.llm_client import LLMClient
from app.utils import normalize_text


class ContractReviewOrchestrator:
    """Coordinates all specialized agents in a deterministic workflow."""

    def __init__(self, use_llm: bool | None = None):
        self.llm = LLMClient(enabled=use_llm)
        self.clause_agent = ClauseExtractionAgent(self.llm)
        self.risk_agent = RiskReviewAgent(self.llm)
        self.compliance_agent = ComplianceCheckAgent(self.llm)
        self.negotiation_agent = NegotiationAgent(self.llm)
        self.report_agent = ReportAgent(self.llm)

    async def review(self, request: ReviewRequest) -> ReviewResponse:
        text = normalize_text(request.contract_text)
        if len(text) > settings.max_contract_chars:
            text = text[: settings.max_contract_chars]

        traces = []

        clause_result = await self.clause_agent.run(text)
        clauses = clause_result.data
        traces.append(clause_result.trace)

        risk_result = await self.risk_agent.run(clauses, request.party_role, request.contract_type)
        risks = risk_result.data
        traces.append(risk_result.trace)

        compliance_result = await self.compliance_agent.run(
            clauses, risks, request.party_role, request.jurisdiction
        )
        compliance_items = compliance_result.data
        traces.append(compliance_result.trace)

        negotiation_result = await self.negotiation_agent.run(risks, compliance_items, request.party_role)
        strategy = negotiation_result.data
        traces.append(negotiation_result.trace)

        report_result = await self.report_agent.run(
            clauses, risks, compliance_items, strategy, request.party_role, request.contract_type
        )
        traces.append(report_result.trace)

        return ReviewResponse(
            executive_summary=report_result.data["executive_summary"],
            clauses=clauses,
            risks=risks,
            compliance_items=compliance_items,
            negotiation_strategy=strategy,
            final_report=report_result.data["final_report"],
            traces=traces,
        )
