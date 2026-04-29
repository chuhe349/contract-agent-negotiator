# Multi-Agent 智能合同审查与谈判 Agent

一个可直接上传 GitHub 的 Python + FastAPI 项目，用于演示 **多 Agent 协作的合同审查、风险识别、合规检查与谈判建议生成**。

> 说明：本项目用于学习、原型验证和简历/项目展示，不构成法律意见。真实合同应由专业律师复核。

## 项目亮点

- **多 Agent 协作流程**：条款抽取 Agent、风险审查 Agent、合规检查 Agent、谈判策略 Agent、报告生成 Agent 串联协作。
- **支持中文合同**：内置中文风险关键词、违约责任、自动续约、排他条款、保密、争议解决等常见条款识别逻辑。
- **可接入大模型**：配置 `OPENAI_API_KEY` 后可调用 LLM；没有 Key 时自动使用规则引擎兜底，方便本地演示。
- **前后端一体**：FastAPI 提供接口，`web/` 内置简洁网页，可直接上传合同文本查看结果。
- **可用于 GitHub 展示**：包含 README、Dockerfile、测试、示例合同、CI 配置和清晰项目结构。

## 核心痛点

传统合同审查依赖人工逐条阅读，存在以下问题：

1. 审查效率低，长合同中关键风险点容易遗漏。
2. 业务、法务、财务关注点不同，单一审查视角不够全面。
3. 谈判时难以快速给出可执行的修改建议和替代表述。
4. 初创团队或学生项目缺少可复用的合同智能审查原型。

本项目通过多 Agent 分工协作，将合同审查拆解为“抽取—审查—合规—谈判—报告”五个阶段，模拟真实法务审查链路。

## 系统架构

```text
用户提交合同文本
      │
      ▼
ClauseExtractionAgent     条款抽取与结构化
      │
      ▼
RiskReviewAgent           风险识别与严重程度评级
      │
      ▼
ComplianceCheckAgent      合规与公平性检查
      │
      ▼
NegotiationAgent          谈判策略与替代表述生成
      │
      ▼
ReportAgent               汇总报告、优先级、行动建议
```

## 快速开始

### 1. 克隆或解压项目

```bash
cd contract-agent-negotiator
```

### 2. 创建虚拟环境

```bash
python -m venv .venv
```

Windows：

```bash
.venv\Scripts\activate
```

macOS / Linux：

```bash
source .venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量，可选

没有 API Key 也能运行规则引擎版本。

```bash
cp .env.example .env
```

如需接入大模型，在 `.env` 中填写：

```env
OPENAI_API_KEY=你的_API_Key
OPENAI_MODEL=gpt-4o-mini
```

### 5. 启动服务

```bash
uvicorn app.main:app --reload
```

打开：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## Docker 运行

```bash
docker build -t contract-agent-negotiator .
docker run -p 8000:8000 --env-file .env contract-agent-negotiator
```

或使用 docker-compose：

```bash
docker compose up --build
```

## API 示例

### 审查合同

```bash
curl -X POST http://127.0.0.1:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{
    "contract_text": "甲方有权随时单方面解除合同，乙方不得提出异议。乙方应承担全部违约责任。",
    "party_role": "乙方",
    "contract_type": "服务合同"
  }'
```

### 返回字段

- `clauses`：抽取出的核心条款
- `risks`：风险点、严重程度、证据句、修改建议
- `compliance_items`：合规与公平性检查结果
- `negotiation_strategy`：谈判策略、优先级、替代表述
- `executive_summary`：适合汇报的摘要

## 项目结构

```text
contract-agent-negotiator/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── models.py
│   ├── prompts.py
│   ├── utils.py
│   ├── agents/
│   │   ├── base.py
│   │   ├── clause_extractor.py
│   │   ├── risk_reviewer.py
│   │   ├── compliance_checker.py
│   │   ├── negotiation_agent.py
│   │   └── report_agent.py
│   └── services/
│       ├── llm_client.py
│       └── orchestrator.py
├── web/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── examples/
│   └── sample_contract_zh.txt
├── tests/
│   └── test_orchestrator.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```
