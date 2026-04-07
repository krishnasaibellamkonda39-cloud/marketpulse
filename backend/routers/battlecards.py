from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from routers.auth import get_current_user
from models.user import User
from models.battlecard import Battlecard
from models.competitor import Competitor
from schemas.signal import BattlecardOut

router = APIRouter(prefix="/api/battlecards", tags=["battlecards"])


@router.get("/", response_model=List[BattlecardOut])
def list_battlecards(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cards = db.query(Battlecard).filter(Battlecard.user_id == current_user.id).all()
    result = []
    for card in cards:
        comp = db.query(Competitor).filter(Competitor.id == card.competitor_id).first()
        d = BattlecardOut.model_validate(card)
        d.competitor_name = comp.name if comp else None
        result.append(d)
    return result


@router.get("/{battlecard_id}", response_model=BattlecardOut)
def get_battlecard(battlecard_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    card = db.query(Battlecard).filter(Battlecard.id == battlecard_id, Battlecard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Battlecard not found")
    comp = db.query(Competitor).filter(Competitor.id == card.competitor_id).first()
    d = BattlecardOut.model_validate(card)
    d.competitor_name = comp.name if comp else None
    return d


@router.post("/generate/{competitor_id}", response_model=BattlecardOut)
def generate_battlecard(
    competitor_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comp = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found")

    from services.ai_synthesizer import generate_battlecard as gen_bc
    card = gen_bc(db, current_user.id, competitor_id)
    if not card:
        raise HTTPException(status_code=500, detail="Battlecard generation failed")

    d = BattlecardOut.model_validate(card)
    d.competitor_name = comp.name
    return d


@router.get("/{battlecard_id}/export")
def export_battlecard_pdf(battlecard_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    card = db.query(Battlecard).filter(Battlecard.id == battlecard_id, Battlecard.user_id == current_user.id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Battlecard not found")

    comp = db.query(Competitor).filter(Competitor.id == card.competitor_id).first()
    from services.pdf_renderer import render_battlecard_pdf
    pdf_path = render_battlecard_pdf(card, comp, current_user)
    if not pdf_path:
        raise HTTPException(status_code=500, detail="PDF generation failed or WeasyPrint not installed")

    return FileResponse(pdf_path, media_type="application/pdf", filename=f"battlecard_{comp.name}.pdf")
