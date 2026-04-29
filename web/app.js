const sampleText = `第一条 服务内容：乙方应按照甲方要求完成软件系统开发、部署和维护服务，具体需求以甲方后续通知为准。
第二条 付款安排：甲方在项目验收且甲方满意后支付服务费用，具体付款时间由甲方根据项目情况另行确定。
第三条 验收：系统达到甲方要求即为合格，验收标准另行确定。
第四条 知识产权：乙方在项目中形成的全部知识产权永久无偿归甲方所有，乙方不得在其他项目中复用相关成果。
第五条 解除：甲方有权随时单方面解除本合同，乙方不得提出异议。合同解除后，乙方应配合完成交接。
第六条 违约责任：乙方违反本合同任何约定的，应赔偿甲方因此遭受的全部损失，包括但不限于间接损失、可得利益损失和律师费。
第七条 排他限制：合同期限内，乙方不得与甲方竞争对手开展任何类似合作。
第八条 争议解决：双方发生争议的，提交甲方所在地人民法院管辖。`;

const contractText = document.querySelector('#contractText');
const partyRole = document.querySelector('#partyRole');
const contractType = document.querySelector('#contractType');
const jurisdiction = document.querySelector('#jurisdiction');
const useLLM = document.querySelector('#useLLM');
const reviewBtn = document.querySelector('#reviewBtn');
const loadSample = document.querySelector('#loadSample');
const statusEl = document.querySelector('#status');
const summaryEl = document.querySelector('#summary');
const risksEl = document.querySelector('#risks');
const reportEl = document.querySelector('#report');
const copyReport = document.querySelector('#copyReport');

contractText.value = sampleText;

loadSample.addEventListener('click', () => {
  contractText.value = sampleText;
});

copyReport.addEventListener('click', async () => {
  await navigator.clipboard.writeText(reportEl.textContent || '');
  statusEl.textContent = '报告已复制到剪贴板。';
});

reviewBtn.addEventListener('click', async () => {
  const text = contractText.value.trim();
  if (!text) {
    statusEl.textContent = '请先输入合同文本。';
    return;
  }

  reviewBtn.disabled = true;
  reviewBtn.textContent = '审查中...';
  statusEl.textContent = '多 Agent 正在协作审查合同。';
  summaryEl.textContent = '';
  risksEl.innerHTML = '';
  reportEl.textContent = '';

  try {
    const response = await fetch('/api/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        contract_text: text,
        party_role: partyRole.value || '乙方',
        contract_type: contractType.value || '通用合同',
        jurisdiction: jurisdiction.value || '中国大陆',
        use_llm: useLLM.checked,
      }),
    });

    if (!response.ok) {
      throw new Error(`请求失败：${response.status}`);
    }

    const data = await response.json();
    statusEl.textContent = `完成：抽取 ${data.clauses.length} 个条款，识别 ${data.risks.length} 个风险。`;
    summaryEl.textContent = data.executive_summary;
    risksEl.innerHTML = data.risks.map((risk) => `
      <div class="risk-item">
        <strong class="sev-${risk.severity}">[${risk.severity}] ${escapeHtml(risk.title)}</strong>
        <div>证据：${escapeHtml(risk.evidence)}</div>
        <div>建议：${escapeHtml(risk.suggestion)}</div>
      </div>
    `).join('');
    reportEl.textContent = data.final_report;
  } catch (error) {
    statusEl.textContent = error.message || '审查失败，请查看后端日志。';
  } finally {
    reviewBtn.disabled = false;
    reviewBtn.textContent = '开始审查';
  }
});

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}
