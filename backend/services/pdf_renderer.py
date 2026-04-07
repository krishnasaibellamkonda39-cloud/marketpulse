import os
import json
import logging
from datetime import datetime
from typing import Optional
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
OUTPUT_DIR = "./generated_pdfs"


def _render_html(template_name: str, context: dict) -> str:
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template(template_name)
    return template.render(**context)


def render_brief_pdf(brief, user) -> Optional[str]:
    """Render brief to PDF using WeasyPrint. Returns file path."""
    try:
        from weasyprint import HTML
    except ImportError:
        logger.warning("WeasyPrint not installed — skipping PDF generation")
        return None

    context = {
        "brief": brief,
        "user": user,
        "key_threats": json.loads(brief.key_threats or "[]"),
        "opportunities": json.loads(brief.opportunities or "[]"),
        "recommended_actions": json.loads(brief.recommended_actions or "[]"),
        "competitor_snapshots": json.loads(brief.competitor_snapshots or "[]"),
        "generated_at": brief.generated_at.strftime("%B %d, %Y"),
        "period": f"{brief.period_start.strftime('%b %d')} – {brief.period_end.strftime('%b %d, %Y')}",
    }

    html_content = _render_html("brief_pdf.html", context)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = f"brief_{brief.id}_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
    filepath = os.path.join(OUTPUT_DIR, filename)

    try:
        HTML(string=html_content).write_pdf(filepath)
        return filepath
    except Exception as e:
        logger.error(f"PDF render failed: {e}")
        return None


def render_battlecard_pdf(battlecard, competitor, user) -> Optional[str]:
    """Render battlecard to PDF. Returns file path."""
    try:
        from weasyprint import HTML
    except ImportError:
        logger.warning("WeasyPrint not installed — skipping PDF generation")
        return None

    context = {
        "battlecard": battlecard,
        "competitor": competitor,
        "user": user,
        "their_strengths": json.loads(battlecard.their_strengths or "[]"),
        "their_weaknesses": json.loads(battlecard.their_weaknesses or "[]"),
        "our_advantages": json.loads(battlecard.our_advantages or "[]"),
        "common_objections": json.loads(battlecard.common_objections or "[]"),
        "landmines": json.loads(battlecard.landmines or "[]"),
        "win_themes": json.loads(battlecard.win_themes or "[]"),
        "proof_points": json.loads(battlecard.proof_points or "[]"),
        "generated_at": battlecard.last_updated.strftime("%B %d, %Y"),
    }

    html_content = _render_html("battlecard_pdf.html", context)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = f"battlecard_{battlecard.id}_v{battlecard.version}.pdf"
    filepath = os.path.join(OUTPUT_DIR, filename)

    try:
        HTML(string=html_content).write_pdf(filepath)
        return filepath
    except Exception as e:
        logger.error(f"Battlecard PDF render failed: {e}")
        return None
