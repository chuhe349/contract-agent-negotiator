from __future__ import annotations

from collections import Counter

from app.agents.base import AgentResult, BaseAgent
from app.models import Clause, ComplianceItem, NegotiationPoint, RiskItem
from app.utils import severity_rank


class ReportAgent(BaseAgent):
    name = "ReportAgent"

    async def run(
        self,
        clauses: list[Clause],
        risks: list[RiskItem],
        compliance_items: list[ComplianceItem],
        strategy: list[NegotiationPoint],
        party_role: str,
        contract_type: str,
    ) -> AgentResult:
        summary = self._summary(risks, compliance_items, party_role, contract_type)
        report = self._markdown_report(clauses, risks, compliance_items, strategy, summary)
        return AgentResult(
            data={"executive_summary": summary, "final_report": report},
            trace=self.trace("完成最终报告汇总。", {"report_chars": len(report)}),
        )

    @staticmethod
    def _summary(
        risks: list[RiskItem], compliance_items: list[ComplianceItem], party_role: str, contract_type: str
    ) -> str:
        if not risks:
            return f"本次针对{party_role}视角审查{contract_type}，未发现明显高风险条款，但建议继续补充付款、验收、违约责任和争议解决等基础安排。"

        counter = Counter(r.severity for r in risks)
        top_risks = sorted(risks, key=lambda r: severity_rank(r.severity), reverse=True)[:3]
        top_names = "、".join(r.title for r in top_risks)
        blocked = sum(1 for item in compliance_items if item.status == "不通过")
        return (
            f"本次针对{party_role}视角审查{contract_type}，共识别 {len(risks)} 个风险点，"
            f"其中严重 {counter.get('严重', 0)} 个、高风险 {counter.get('高', 0)} 个、中风险 {counter.get('中', 0)} 个。"
            f"优先关注：{top_names}。合规/公平性检查中有 {blocked} 项不通过，建议在签署前完成修改或取得内部审批。"
        )

    @staticmethod
    def _markdown_report(
        clauses: list[Clause],
        risks: list[RiskItem],
        compliance_items: list[ComplianceItem],
        strategy: list[NegotiationPoint],
        summary: str,
    ) -> str:
        lines: list[str] = []
        lines.append("# 智能合同审查与谈判报告")
        lines.append("")
        lines.append("## 一、执行摘要")
        lines.append(summary)
        lines.append("")

        lines.append("## 二、关键条款抽取")
        for idx, clause in enumerate(clauses[:12], 1):
            lines.append(f"{idx}. **{clause.title}**（{clause.category}）：{clause.text}")
        lines.append("")

        lines.append("## 三、风险清单")
        if risks:
            for idx, risk in enumerate(risks, 1):
                lines.append(f"{idx}. **[{risk.severity}] {risk.title}**")
                lines.append(f"   - 证据：{risk.evidence}")
                lines.append(f"   - 原因：{risk.reason}")
                lines.append(f"   - 建议：{risk.suggestion}")
        else:
            lines.append("未识别到明显风险点。")
        lines.append("")

        lines.append("## 四、合规与公平性检查")
        for idx, item in enumerate(compliance_items, 1):
            lines.append(f"{idx}. **{item.topic}**：{item.status}")
            lines.append(f"   - 发现：{item.finding}")
            lines.append(f"   - 建议：{item.recommendation}")
        lines.append("")

        lines.append("## 五、谈判策略")
        for idx, point in enumerate(strategy, 1):
            lines.append(f"{idx}. **{point.priority}｜{point.issue}**")
            lines.append(f"   - 立场：{point.position}")
            lines.append(f"   - 退让底线：{point.fallback}")
            lines.append(f"   - 建议改写：{point.proposed_wording}")
        lines.append("")
        lines.append("---")
        lines.append("本报告由多 Agent 智能系统自动生成，仅供初步审查和谈判准备参考，不构成正式法律意见。")
        return "\n".join(lines)
