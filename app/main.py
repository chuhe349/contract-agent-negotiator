from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import ReviewRequest, ReviewResponse
from app.services.orchestrator import ContractReviewOrchestrator

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

app = FastAPI(
    title=settings.app_name,
    description="多 Agent 协作的智能合同审查与谈判 Agent",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/")
async def home() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health")
async def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "llm_enabled_by_default": settings.use_llm and bool(settings.openai_api_key),
    }


@app.post("/api/review", response_model=ReviewResponse)
async def review_contract(request: ReviewRequest) -> ReviewResponse:
    if not request.contract_text.strip():
        raise HTTPException(status_code=400, detail="合同文本不能为空")

    use_llm = settings.use_llm if request.use_llm is None else request.use_llm
    orchestrator = ContractReviewOrchestrator(use_llm=use_llm)
    return await orchestrator.review(request)
