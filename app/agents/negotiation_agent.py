from __future__ import annotations

from app.agents.base import AgentResult, BaseAgent
from app.models import ComplianceItem, NegotiationPoint, RiskItem
from app.prompts import NEGOTIATION_PROMPT, SYSTEM_PROMPT
from app.utils import severity_rank, truncate


class NegotiationAgent(BaseAgent):
    name = "NegotiationAgent"

    async def run(
        self,
        risks: list[RiskItem],
        compliance_items: list[ComplianceItem],
        party_role: str,
    ) -> AgentResult:
        fallback = self._rule_based_strategy(risks, compliance_items, party_role)
        risk_text = "\n".join(f"{r.severity}｜{r.title}｜{r.evidence}｜{r.suggestion}" for r in risks)
        compliance_text = "\n".join(f"{c.status}｜{c.topic}｜{c.finding}" for c in compliance_items)
        llm_items = await self.llm.json_complete(
            SYSTEM_PROMPT,
            f"{NEGOTIATION_PROMPT}\n用户角色：{party_role}\n风险点：\n{truncate(risk_text, 8000)}\n检查项：\n{truncate(compliance_text, 5000)}",
            fallback=[item.model_dump() for item in fallback],
        )
        points = self._coerce_points(llm_items, fallback)
        return AgentResult(
            data=points,
            trace=self.trace(f"生成 {len(points)} 条谈判策略。", {"negotiation_count": len(points)}),
        )

    @staticmethod
    def _rule_based_strategy(
        risks: list[RiskItem], compliance_items: list[ComplianceItem], party_role: str
    ) -> list[NegotiationPoint]:
        points: list[NegotiationPoint] = []
        sorted_risks = sorted(risks, key=lambda r: severity_rank(r.severity), reverse=True)
        for risk in sorted_risks[:10]:
            priority = "P0" if risk.severity in {"严重", "高"} else "P1"
            points.append(
                NegotiationPoint(
                    priority=priority,
                    issue=risk.title,
                    position=f"作为{party_role}，应要求删除、限制或改写该条款，避免承担不成比例的义务。",
                    fallback="如对方坚持保留，应至少加入期限、金额上限、通知义务、例外情形或对等权利。",
                    proposed_wording=_proposed_wording_for(risk),
                )
            )

        if not points:
            points.append(
                NegotiationPoint(
                    priority="P2",
                    issue="补充合同完整性条款",
                    position=f"作为{party_role}，可要求补充付款、验收、违约、争议解决等基础条款。",
                    fallback="若当前阶段无法补齐全部条款，应至少在附件中列明验收标准和付款节点。",
                    proposed_wording="双方应以书面形式确认交付内容、验收标准、付款节点及争议解决方式；任何变更均应经双方书面确认后生效。",
                )
            )
        return points

    @staticmethod
    def _coerce_points(items: object, fallback: list[NegotiationPoint]) -> list[NegotiationPoint]:
        if not isinstance(items, list):
            return fallback
        parsed: list[NegotiationPoint] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                parsed.append(NegotiationPoint(**item))
            except Exception:
                continue
        return parsed or fallback


def _proposed_wording_for(risk: RiskItem) -> str:
    title = risk.title
    if "解除" in title:
        return "任何一方拟提前解除合同的，应至少提前三十日书面通知对方；因无故解除造成对方已实际发生且合理的费用，应按双方确认的金额进行结算。"
    if "责任" in title:
        return "除故意或重大过失外，任一方在本合同项下的累计赔偿责任以其已收取或应支付的合同总金额为上限；间接损失、可得利益损失不纳入赔偿范围。"
    if "自动续约" in title:
        return "合同期限届满前，双方应以书面形式确认是否续约；未经双方书面确认，本合同不自动续期。"
    if "排他" in title or "独家" in title:
        return "排他义务仅限于本合同明确约定的产品、区域和期限；超出范围的业务合作不受限制，且排他安排应具有相应商业对价。"
    if "付款" in title:
        return "付款节点、金额和条件以附件列明的里程碑为准；验收通过或视为通过后十个工作日内付款，逾期付款应承担相应违约责任。"
    if "验收" in title:
        return "验收标准应以附件中的客观指标为准；甲方应在收到交付物后五个工作日内完成验收，逾期未提出书面异议的，视为验收通过。"
    if "知识产权" in title:
        return "双方既有知识产权仍归原权利人所有；项目成果的归属和授权范围以本合同明确约定为准，未经书面同意不得超范围使用。"
    return risk.suggestion
