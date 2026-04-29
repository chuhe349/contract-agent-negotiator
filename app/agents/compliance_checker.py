from __future__ import annotations

from app.agents.base import AgentResult, BaseAgent
from app.models import Clause, ComplianceItem, RiskItem
from app.prompts import COMPLIANCE_PROMPT, SYSTEM_PROMPT
from app.utils import truncate


class ComplianceCheckAgent(BaseAgent):
    name = "ComplianceCheckAgent"

    async def run(
        self,
        clauses: list[Clause],
        risks: list[RiskItem],
        party_role: str,
        jurisdiction: str,
    ) -> AgentResult:
        fallback = self._rule_based_check(clauses, risks, party_role)
        joined = "\n".join(f"{c.category}: {c.text}" for c in clauses[:18])
        risk_text = "\n".join(f"{r.severity}: {r.title} - {r.reason}" for r in risks[:15])
        llm_items = await self.llm.json_complete(
            SYSTEM_PROMPT,
            f"{COMPLIANCE_PROMPT}\n角色：{party_role}\n法域：{jurisdiction}\n条款：\n{truncate(joined, 9000)}\n风险：\n{truncate(risk_text, 5000)}",
            fallback=[item.model_dump() for item in fallback],
        )
        items = self._coerce_items(llm_items, fallback)
        return AgentResult(
            data=items,
            trace=self.trace(f"完成 {len(items)} 项合规/公平性检查。", {"compliance_count": len(items)}),
        )

    @staticmethod
    def _rule_based_check(clauses: list[Clause], risks: list[RiskItem], party_role: str) -> list[ComplianceItem]:
        categories = {c.category for c in clauses}
        high_risks = [r for r in risks if r.severity in {"高", "严重"}]
        items: list[ComplianceItem] = []

        items.append(
            ComplianceItem(
                topic="合同公平性",
                status="不通过" if high_risks else "需关注",
                finding=(
                    f"发现 {len(high_risks)} 个高等级风险，可能对{party_role}明显不利。"
                    if high_risks
                    else "未发现明显一边倒条款，但仍需结合交易背景复核。"
                ),
                recommendation="优先处理严重和高风险条款，要求补充责任边界、通知期限和救济机制。",
            )
        )

        required = {
            "付款与费用": "建议补充明确付款节点、逾期付款责任和发票规则。",
            "交付与验收": "建议补充客观验收标准、验收期限和默认验收机制。",
            "违约责任": "建议明确违约责任触发条件、赔偿范围和责任上限。",
            "争议解决": "建议明确管辖法院或仲裁机构、适用法律和语言。",
            "保密": "建议明确保密信息范围、保密期限、例外情形和违约责任。",
        }
        for category, recommendation in required.items():
            if category not in categories:
                items.append(
                    ComplianceItem(
                        topic=f"缺少{category}条款",
                        status="需关注",
                        finding=f"当前文本中未明显识别到“{category}”相关安排。",
                        recommendation=recommendation,
                    )
                )
        return items[:8]

    @staticmethod
    def _coerce_items(items: object, fallback: list[ComplianceItem]) -> list[ComplianceItem]:
        if not isinstance(items, list):
            return fallback
        parsed: list[ComplianceItem] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                parsed.append(ComplianceItem(**item))
            except Exception:
                continue
        return parsed or fallback
