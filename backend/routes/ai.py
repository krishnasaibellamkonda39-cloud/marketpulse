"""
AI endpoints.
All AI logic is delegated to app.services.ai_service — never import Groq here.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.ai_service import generate_text_async

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class SummarizeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to summarise")
    max_words: int = Field(150, ge=10, le=500)


class ReportRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    context: str = Field("", description="Optional background context")


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    system_prompt: str = Field("", description="Optional system instruction")
    max_tokens: int = Field(1024, ge=50, le=4096)
    temperature: float = Field(0.7, ge=0.0, le=1.0)


class AIResponse(BaseModel):
    result: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/summarize", response_model=AIResponse)
async def summarize(req: SummarizeRequest):
    """Summarise the provided text."""
    prompt = (
        f"Summarise the following text in no more than {req.max_words} words. "
        f"Be concise and preserve key facts.\n\n{req.text}"
    )
    try:
        result = await generate_text_async(prompt, max_tokens=512)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return AIResponse(result=result)


@router.post("/report", response_model=AIResponse)
async def generate_report(req: ReportRequest):
    """Generate a structured report on a topic."""
    context_block = f"\n\nContext:\n{req.context}" if req.context else ""
    prompt = (
        f"Write a concise professional report on the following topic."
        f"{context_block}\n\nTopic: {req.topic}"
    )
    system = (
        "You are a professional business analyst. "
        "Structure reports with: Executive Summary, Key Findings, and Recommendations."
    )
    try:
        result = await generate_text_async(prompt, system_prompt=system, max_tokens=1024)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return AIResponse(result=result)


@router.post("/generate", response_model=AIResponse)
async def generate(req: GenerateRequest):
    """Freeform AI generation — accepts any prompt."""
    try:
        result = await generate_text_async(
            req.prompt,
            system_prompt=req.system_prompt or None,
            max_tokens=req.max_tokens,
            temperature=req.temperature,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return AIResponse(result=result)
