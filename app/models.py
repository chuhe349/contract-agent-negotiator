from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


Severity = Literal["低", "中", "高", "严重"]


class ReviewRequest(BaseModel):
    contract_text: str = Field(..., min_length=10, description="合同全文或需要审查的合同片段")
    party_role: str = Field("乙方", description="用户在合同中的身份，例如甲方、乙方、买方、卖方、服务方、采购方")
    contract_type: str = Field("通用合同", description="合同类型，例如服务合同、采购合同、劳动合同、NDA")
    jurisdiction: str = Field("中国大陆", description="主要适用法域，仅用于生成审查关注点，不构成法律意见")
    use_llm: bool | None = Field(None, description="是否启用 LLM；为空则读取环境变量 USE_LLM")


class Clause(BaseModel):
    title: str
    text: str
    category: str = "其他"
    confidence: float = Field(0.75, ge=0, le=1)


class RiskItem(BaseModel):
    title: str
    severity: Severity
    evidence: str
    reason: str
    suggestion: str
    related_clause: str | None = None


class ComplianceItem(BaseModel):
    topic: str
    status: Literal["通过", "需关注", "不通过"]
    finding: str
    recommendation: str


class NegotiationPoint(BaseModel):
    priority: Literal["P0", "P1", "P2"]
    issue: str
    position: str
    fallback: str
    proposed_wording: str


class AgentTrace(BaseModel):
    agent: str
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)


class ReviewResponse(BaseModel):
    executive_summary: str
    clauses: list[Clause]
    risks: list[RiskItem]
    compliance_items: list[ComplianceItem]
    negotiation_strategy: list[NegotiationPoint]
    final_report: str
    traces: list[AgentTrace]
    disclaimer: str = "本结果由智能系统生成，仅供初步审查和谈判准备参考，不构成正式法律意见。"
