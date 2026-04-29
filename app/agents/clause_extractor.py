from __future__ import annotations

import re

from app.agents.base import AgentResult, BaseAgent
from app.models import Clause
from app.prompts import CLAUSE_EXTRACTION_PROMPT, SYSTEM_PROMPT
from app.utils import contains_any, normalize_text, split_sentences, truncate


CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "付款与费用": ["付款", "支付", "费用", "价款", "结算", "发票", "预付款", "尾款"],
    "交付与验收": ["交付", "验收", "交付物", "上线", "里程碑", "工期"],
    "违约责任": ["违约", "赔偿", "损失", "罚金", "滞纳金", "违约金"],
    "解除与终止": ["解除", "终止", "提前终止", "单方", "撤销"],
    "保密": ["保密", "商业秘密", "不得披露", "机密"],
    "知识产权": ["知识产权", "著作权", "专利", "商标", "源代码", "成果归属"],
    "排他与限制": ["排他", "独家", "竞业", "不得合作", "限制"],
    "自动续约": ["自动续约", "顺延", "续期", "期满"],
    "争议解决": ["争议", "仲裁", "诉讼", "法院", "管辖", "适用法律"],
    "不可抗力": ["不可抗力", "自然灾害", "疫情", "政府行为"],
    "责任限制": ["责任上限", "间接损失", "全部责任", "无限责任", "连带责任"],
}


class ClauseExtractionAgent(BaseAgent):
    name = "ClauseExtractionAgent"

    async def run(self, contract_text: str) -> AgentResult:
        fallback = self._rule_based_extract(contract_text)
        llm_items = await self.llm.json_complete(
            SYSTEM_PROMPT,
            f"{CLAUSE_EXTRACTION_PROMPT}\n\n合同文本：\n{truncate(contract_text, 12000)}",
            fallback=[item.model_dump() for item in fallback],
        )
        clauses = self._coerce_clauses(llm_items, fallback)
        return AgentResult(
            data=clauses,
            trace=self.trace(f"抽取出 {len(clauses)} 个关键条款。", {"clause_count": len(clauses)}),
        )

    def _rule_based_extract(self, contract_text: str) -> list[Clause]:
        text = normalize_text(contract_text)
        paragraphs = [p.strip() for p in re.split(r"\n+|(?=第[一二三四五六七八九十百0-9]+条)", text) if p.strip()]
        if len(paragraphs) <= 1:
            paragraphs = split_sentences(text)

        clauses: list[Clause] = []
        for paragraph in paragraphs:
            category = "其他"
            for candidate, keywords in CATEGORY_KEYWORDS.items():
                if contains_any(paragraph, keywords):
                    category = candidate
                    break
            if category == "其他" and len(paragraph) < 30:
                continue
            title = self._guess_title(paragraph, category)
            clauses.append(Clause(title=title, text=truncate(paragraph, 800), category=category, confidence=0.72))

        if not clauses:
            clauses.append(Clause(title="合同正文", text=truncate(text, 800), category="其他", confidence=0.6))
        return clauses[:30]

    @staticmethod
    def _guess_title(text: str, category: str) -> str:
        match = re.match(r"(第[一二三四五六七八九十百0-9]+条[：:、. ]?[^。\n]{0,30})", text)
        if match:
            return match.group(1).strip()
        return category if category != "其他" else truncate(text, 24)

    @staticmethod
    def _coerce_clauses(items: object, fallback: list[Clause]) -> list[Clause]:
        if not isinstance(items, list):
            return fallback
        clauses: list[Clause] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                clauses.append(Clause(**item))
            except Exception:
                continue
        return clauses or fallback
