from __future__ import annotations

from app.agents.base import AgentResult, BaseAgent
from app.models import Clause, RiskItem
from app.prompts import RISK_REVIEW_PROMPT, SYSTEM_PROMPT
from app.utils import contains_any, truncate


RISK_RULES = [
    {
        "title": "单方解除权过强",
        "keywords": ["随时单方面解除", "单方解除", "无需理由解除", "有权随时解除"],
        "severity": "高",
        "reason": "合同赋予一方过宽的解除权，可能导致交易稳定性不足。",
        "suggestion": "建议限定解除条件、提前通知期限，并约定已完成工作或已发生费用的结算方式。",
    },
    {
        "title": "责任承担范围过宽",
        "keywords": ["全部损失", "全部责任", "无限责任", "连带责任", "一切损失"],
        "severity": "严重",
        "reason": "责任边界不清或无限扩大，可能使一方承担超出合同对价的风险。",
        "suggestion": "建议设置责任上限，并排除间接损失、可得利益损失等不可控损失。",
    },
    {
        "title": "自动续约风险",
        "keywords": ["自动续约", "自动顺延", "期满自动", "未提出异议则续约"],
        "severity": "中",
        "reason": "自动续约可能导致合同义务被动延续，增加退出成本。",
        "suggestion": "建议加入续约前书面确认机制，或设置明确的提前通知期限。",
    },
    {
        "title": "排他或独家限制",
        "keywords": ["排他", "独家", "不得与第三方", "不得合作", "竞业限制"],
        "severity": "高",
        "reason": "排他条款可能限制业务自由和后续商业机会。",
        "suggestion": "建议限定排他范围、地域、期限和例外情形，并设置合理对价。",
    },
    {
        "title": "付款条件不明确",
        "keywords": ["视情况付款", "甲方确认后付款", "满意后付款", "另行确定", "待定"],
        "severity": "中",
        "reason": "付款触发条件不清晰，可能导致收款周期拉长或争议。",
        "suggestion": "建议明确付款节点、金额、发票要求、验收期限和逾期付款责任。",
    },
    {
        "title": "验收标准不清",
        "keywords": ["验收标准另行确定", "以甲方满意为准", "达到要求", "符合需求"],
        "severity": "中",
        "reason": "验收标准主观化，会导致交付成果是否合格难以判断。",
        "suggestion": "建议写明客观验收指标、测试方法、验收周期和默认通过机制。",
    },
    {
        "title": "知识产权归属不清或过度转让",
        "keywords": ["全部知识产权归甲方", "永久无偿", "所有成果归属", "源代码归属"],
        "severity": "高",
        "reason": "成果归属和背景知识产权边界不清，可能影响后续复用和商业化。",
        "suggestion": "建议区分背景知识产权、项目成果、第三方组件，并明确授权范围。",
    },
    {
        "title": "争议解决成本偏高",
        "keywords": ["提交甲方所在地", "甲方所在地法院", "异地仲裁", "由甲方选择"],
        "severity": "中",
        "reason": "管辖地或争议解决方式可能增加维权成本。",
        "suggestion": "建议选择双方均可接受的法院或仲裁机构，并明确适用法律。",
    },
]


class RiskReviewAgent(BaseAgent):
    name = "RiskReviewAgent"

    async def run(self, clauses: list[Clause], party_role: str, contract_type: str) -> AgentResult:
        fallback = self._rule_based_review(clauses)
        clause_text = "\n".join(f"[{c.category}] {c.text}" for c in clauses[:20])
        llm_items = await self.llm.json_complete(
            SYSTEM_PROMPT,
            f"{RISK_REVIEW_PROMPT}\n用户角色：{party_role}\n合同类型：{contract_type}\n条款：\n{truncate(clause_text, 12000)}",
            fallback=[item.model_dump() for item in fallback],
        )
        risks = self._coerce_risks(llm_items, fallback)
        risks = self._deduplicate(risks)
        return AgentResult(
            data=risks,
            trace=self.trace(f"识别出 {len(risks)} 个风险点。", {"risk_count": len(risks)}),
        )

    def _rule_based_review(self, clauses: list[Clause]) -> list[RiskItem]:
        risks: list[RiskItem] = []
        for clause in clauses:
            for rule in RISK_RULES:
                if contains_any(clause.text, rule["keywords"]):
                    risks.append(
                        RiskItem(
                            title=rule["title"],
                            severity=rule["severity"],
                            evidence=truncate(clause.text, 260),
                            reason=rule["reason"],
                            suggestion=rule["suggestion"],
                            related_clause=clause.title,
                        )
                    )
        return risks

    @staticmethod
    def _coerce_risks(items: object, fallback: list[RiskItem]) -> list[RiskItem]:
        if not isinstance(items, list):
            return fallback
        risks: list[RiskItem] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                risks.append(RiskItem(**item))
            except Exception:
                continue
        return risks or fallback

    @staticmethod
    def _deduplicate(risks: list[RiskItem]) -> list[RiskItem]:
        seen = set()
        result: list[RiskItem] = []
        for risk in risks:
            key = (risk.title, risk.evidence[:40])
            if key not in seen:
                result.append(risk)
                seen.add(key)
        return result[:20]
