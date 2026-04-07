from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from routers.auth import get_current_user
from models.user import User
from models.brief import Brief
from schemas.signal import BriefOut

router = APIRouter(prefix="/api/briefs", tags=["briefs"])


@router.get("/", response_model=List[BriefOut])
def list_briefs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Brief).filter(Brief.user_id == current_user.id).order_by(Brief.generated_at.desc()).all()


@router.get("/latest", response_model=BriefOut)
def get_latest_brief(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    brief = db.query(Brief).filter(Brief.user_id == current_user.id).order_by(Brief.generated_at.desc()).first()
    if not brief:
        raise HTTPException(status_code=404, detail="No briefs found")
    return brief


@router.get("/{brief_id}", response_model=BriefOut)
def get_brief(brief_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    brief = db.query(Brief).filter(Brief.id == brief_id, Brief.user_id == current_user.id).first()
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")
    return brief


@router.post("/generate", response_model=BriefOut)
def generate_brief(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from services.ai_synthesizer import generate_weekly_brief
    from services.pdf_renderer import render_brief_pdf
    brief = generate_weekly_brief(db, current_user.id)
    if not brief:
        raise HTTPException(status_code=500, detail="Brief generation failed")
    pdf_path = render_brief_pdf(brief, current_user)
    if pdf_path:
        brief.pdf_path = pdf_path
        db.commit()
    return brief


@router.get("/{brief_id}/export")
def export_brief_pdf(brief_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    brief = db.query(Brief).filter(Brief.id == brief_id, Brief.user_id == current_user.id).first()
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")

    if brief.pdf_path:
        import os
        if os.path.exists(brief.pdf_path):
            return FileResponse(brief.pdf_path, media_type="application/pdf", filename="MarketPulse_Brief.pdf")

    # Generate PDF on demand
    from services.pdf_renderer import render_brief_pdf
    pdf_path = render_brief_pdf(brief, current_user)
    if not pdf_path:
        raise HTTPException(status_code=500, detail="PDF generation failed")
    brief.pdf_path = pdf_path
    db.commit()
    return FileResponse(pdf_path, media_type="application/pdf", filename="MarketPulse_Brief.pdf")
