import pytest

from app.models import ReviewRequest
from app.services.orchestrator import ContractReviewOrchestrator


@pytest.mark.asyncio
async def test_review_detects_common_risks():
    text = """
    甲方有权随时单方面解除合同，乙方不得提出异议。
    乙方应赔偿甲方全部损失，包括间接损失和可得利益损失。
    合同期满后自动续约一年。
    """
    request = ReviewRequest(contract_text=text, party_role="乙方", contract_type="服务合同", use_llm=False)
    orchestrator = ContractReviewOrchestrator(use_llm=False)
    response = await orchestrator.review(request)

    assert len(response.risks) >= 2
    assert "单方" in response.final_report or "解除" in response.final_report
    assert response.executive_summary
