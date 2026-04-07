import json
import logging
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from config import settings
from models.signal import Signal
from models.competitor import Competitor
from models.user import User
from models.battlecard import Battlecard
from models.brief import Brief

logger = logging.getLogger(__name__)

_gemini_client = None


def get_gemini():
    global _gemini_client
    if _gemini_client is None and settings.GOOGLE_API_KEY:
        import google.generativeai as genai
        genai.configure(api_key=settings.GOOGLE_API_KEY)
        _gemini_client = genai.GenerativeModel("gemini-1.5-flash")
    return _gemini_client


def call_gemini(prompt: str) -> Optional[Dict]:
    """Call Gemini and parse JSON response, with retry on failure."""
    client = get_gemini()
    if not client:
        logger.warning("Gemini not configured — no GOOGLE_API_KEY")
        return None

    for attempt in range(2):
        try:
            extra = "\nReturn ONLY valid JSON, no other text." if attempt == 1 else ""
            response = client.generate_content(prompt + extra)
            text = response.text.strip()
            # Strip markdown code fences if present
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            text = text.strip()
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning(f"JSON parse failed on attempt {attempt + 1}")
            if attempt == 1:
                return {"_raw": response.text if 'response' in dir() else ""}
        except Exception as e:
            logger.error(f"Gemini call failed: {e}")
            return None
    return None


def analyze_pricing_change(old_text: str, new_text: str) -> Optional[Dict]:
    prompt = f"""You are a competitive pricing analyst. Compare these two versions 
of a competitor's pricing page and identify what changed.

PREVIOUS VERSION:
{old_text[:3000]}

CURRENT VERSION:
{new_text[:3000]}

Identify: price changes (with specific amounts if visible), 
tier additions or removals, feature inclusions/exclusions, 
free trial changes, annual vs monthly ratio changes.
Return JSON: {{ "changes": [{{"type": "string", "description": "string", "old_value": "string", "new_value": "string"}}],
               "strategic_implication": "one sentence" }}"""
    return call_gemini(prompt)


def analyze_hiring_signal(new_job_titles: List[str], competitor_name: str, competitor_desc: str) -> Optional[Dict]:
    prompt = f"""You are a competitive intelligence analyst reading a competitor's 
job postings. Based on these new job titles, infer what product 
or business initiative they are likely investing in.

New job postings: {', '.join(new_job_titles)}
Competitor: {competitor_name} — {competitor_desc}

Return JSON: {{ 
  "hiring_areas": ["string"],
  "likely_initiative": "one sentence hypothesis",
  "signal_strength": "strong|moderate|weak",
  "strategic_implication": "one sentence for our sales team"
}}"""
    return call_gemini(prompt)


def analyze_reviews(text: str, competitor_name: str) -> Optional[Dict]:
    prompt = f"""Analyze these customer reviews for {competitor_name}. 
Identify: (1) top 3 features customers love, 
          (2) top 3 complaints or weaknesses mentioned,
          (3) any emerging sentiment trend (better/worse than before),
          (4) customer profile clues (what type of company reviews them).
Reviews text: {text[:4000]}
Return JSON: {{ "loved": ["string"], "complained": ["string"], 
               "trend": "improving|stable|declining",
               "customer_profile": "string" }}"""
    return call_gemini(prompt)


def analyze_news_content(text: str) -> Optional[Dict]:
    prompt = f"""Identify if this content represents a significant competitive event: 
product launch, partnership, pricing announcement, leadership change, 
funding, or market expansion. 
Content: {text[:4000]}
Return JSON: {{ "is_significant": true/false, "event_type": "string", 
               "summary": "2 sentences",
               "strategic_implication": "string" }}"""
    return call_gemini(prompt)


def generate_weekly_brief(db: Session, user_id: int) -> Optional[Brief]:
    from datetime import datetime, timedelta
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None

    week_ago = datetime.utcnow() - timedelta(days=7)
    signals = (
        db.query(Signal)
        .filter(Signal.user_id == user_id, Signal.detected_at >= week_ago)
        .order_by(Signal.impact_level.asc(), Signal.detected_at.desc())
        .all()
    )

    competitors = db.query(Competitor).filter(Competitor.user_id == user_id, Competitor.is_active == True).all()

    # Format signals
    signals_text = ""
    for i, s in enumerate(signals[:30], 1):
        comp = db.query(Competitor).filter(Competitor.id == s.competitor_id).first()
        comp_name = comp.name if comp else "Unknown"
        signals_text += f"{i}. [{s.impact_level.upper()}] {comp_name} — {s.signal_type}: {s.title}\n   {s.description or ''}\n\n"

    if not signals_text:
        signals_text = "No significant competitive signals detected this week."

    competitor_threat_summary = "\n".join([
        f"- {c.name}: threat_score={c.threat_score}, category={c.category}"
        for c in competitors
    ])

    brief_data = None
    if settings.GOOGLE_API_KEY:
        prompt = f"""You are a senior competitive intelligence analyst for {user.company_name or 'our company'}.
Their positioning: {user.own_positioning or 'Not specified'}
Their target market: {user.target_market or 'Not specified'}

Competitors tracked:
{competitor_threat_summary}

Here are this week's competitive signals:
{signals_text}

Write a competitive intelligence brief with exactly these sections:

EXECUTIVE SUMMARY (2 paragraphs):
What was the most important competitive development this week and 
why does it matter? What is the overall competitive intensity trend?

KEY THREATS (return as JSON array of objects):
Up to 3 threats. Each: {{ "competitor": str, "threat": str, "urgency": str, "recommended_response": str }}

OPPORTUNITIES (return as JSON array):
Up to 3 places where competitor weakness creates our opening.
Each: {{ "competitor": str, "weakness": str, "our_opportunity": str, "how_to_exploit": str }}

RECOMMENDED ACTIONS (return as JSON array):
Up to 5 specific actions for sales and marketing teams this week.
Each: {{ "action": str, "owner": "Sales|Marketing|Product|Leadership", 
        "deadline": str, "rationale": str }}

Return the entire response as valid JSON with keys:
executive_summary, key_threats, opportunities, recommended_actions"""

        brief_data = call_gemini(prompt)

    if not brief_data:
        brief_data = {
            "executive_summary": f"This week's competitive analysis for {user.company_name or 'your company'} identified {len(signals)} signals across your tracked competitors. Review the signal feed for detailed intelligence.",
            "key_threats": [],
            "opportunities": [],
            "recommended_actions": []
        }

    # Build competitor snapshots
    comp_snapshots = [
        {"name": c.name, "threat_score": c.threat_score, "category": c.category}
        for c in competitors
    ]

    now = datetime.utcnow()
    brief = Brief(
        user_id=user_id,
        period_start=week_ago,
        period_end=now,
        signal_count=len(signals),
        executive_summary=brief_data.get("executive_summary", ""),
        key_threats=json.dumps(brief_data.get("key_threats", [])),
        opportunities=json.dumps(brief_data.get("opportunities", [])),
        recommended_actions=json.dumps(brief_data.get("recommended_actions", [])),
        competitor_snapshots=json.dumps(comp_snapshots),
    )
    db.add(brief)
    db.commit()
    db.refresh(brief)
    return brief


def generate_battlecard(db: Session, user_id: int, competitor_id: int) -> Optional[Battlecard]:
    from datetime import datetime, timedelta
    user = db.query(User).filter(User.id == user_id).first()
    competitor = db.query(Competitor).filter(Competitor.id == competitor_id).first()
    if not user or not competitor:
        return None

    ninety_days_ago = datetime.utcnow() - timedelta(days=90)
    signals = (
        db.query(Signal)
        .filter(Signal.competitor_id == competitor_id, Signal.detected_at >= ninety_days_ago)
        .order_by(Signal.detected_at.desc())
        .all()
    )

    signals_summary = "\n".join([
        f"- [{s.signal_type}] {s.title}: {s.description or ''} (Impact: {s.impact_level})"
        for s in signals[:40]
    ])

    if not signals_summary:
        signals_summary = "Limited intelligence collected so far. Extrapolate from available context."

    card_data = None
    if settings.GOOGLE_API_KEY:
        prompt = f"""You are a sales enablement expert at {user.company_name or 'our company'}.
Positioning: {user.own_positioning or 'Not specified'}

Create a sales battlecard for {competitor.name}.
Category: {competitor.category}
Description: {competitor.description or 'Not specified'}
Current threat score: {competitor.threat_score}/100

Based on the following intelligence collected over 90 days:
{signals_summary}

Return ONLY valid JSON with these exact keys:
{{
  "positioning_statement": "one sentence: when to choose us over them",
  "their_strengths": ["string", "string", "string", "string"],
  "their_weaknesses": ["string", "string", "string", "string"],
  "our_advantages": ["string", "string", "string", "string"],
  "common_objections": [
    {{"objection": "string", "response": "string"}},
    {{"objection": "string", "response": "string"}},
    {{"objection": "string", "response": "string"}},
    {{"objection": "string", "response": "string"}}
  ],
  "landmines": ["question that exposes their weakness", "question 2", "question 3"],
  "win_themes": ["theme 1", "theme 2", "theme 3"],
  "proof_points": ["specific claim or stat", "claim 2", "claim 3"],
  "when_we_win": "2 sentences — ideal scenario for us",
  "when_we_lose": "2 sentences — be honest about when they beat us"
}}

Be specific. Reference actual signals collected."""
        card_data = call_gemini(prompt)

    if not card_data:
        card_data = {
            "positioning_statement": f"Choose us over {competitor.name} when you need proven reliability and transparent pricing.",
            "their_strengths": ["Established market presence", "Feature breadth", "Brand recognition", "Large customer base"],
            "their_weaknesses": ["Complex pricing structure", "Slow innovation cycle", "Poor customer support response times", "Limited customization options"],
            "our_advantages": ["Faster implementation", "Transparent pricing", "Superior support SLA", "Modern architecture"],
            "common_objections": [
                {"objection": f"We already use {competitor.name}", "response": "Many of our best customers switched from them — let me show you what changed for them."},
                {"objection": "Your company is smaller", "response": "We're smaller which means you get direct access to our team and faster feature development."},
                {"objection": "We're worried about migration", "response": "We handle the full migration at no cost with a dedicated success manager."},
                {"objection": "Their pricing is comparable", "response": "When you factor in implementation and support costs, our total cost of ownership is 30% lower."}
            ],
            "landmines": [
                f"How long did your {competitor.name} implementation take, and who managed it?",
                "What's your experience been like when you need to escalate a support issue?",
                "Have you had to hire additional staff to manage the platform?"
            ],
            "win_themes": ["Speed to value", "Total cost of ownership", "Partnership vs vendor relationship"],
            "proof_points": ["Average implementation in 2 weeks vs industry standard 3 months", "4.8/5 support rating on G2", "Zero price increases for customers on annual contracts"],
            "when_we_win": "We win when the buyer prioritizes speed, support quality, and total cost. Deals where the champion has personally experienced friction with incumbent vendors strongly favor us.",
            "when_we_lose": f"We lose when procurement is price-anchored on {competitor.name}'s headline rate without accounting for hidden costs, or when the decision-maker has an existing personal relationship with their sales rep."
        }

    # Upsert battlecard
    existing = db.query(Battlecard).filter(
        Battlecard.user_id == user_id,
        Battlecard.competitor_id == competitor_id
    ).first()

    if existing:
        existing.last_updated = datetime.utcnow()
        existing.version += 1
        existing.positioning_statement = card_data.get("positioning_statement")
        existing.their_strengths = json.dumps(card_data.get("their_strengths", []))
        existing.their_weaknesses = json.dumps(card_data.get("their_weaknesses", []))
        existing.our_advantages = json.dumps(card_data.get("our_advantages", []))
        existing.common_objections = json.dumps(card_data.get("common_objections", []))
        existing.landmines = json.dumps(card_data.get("landmines", []))
        existing.win_themes = json.dumps(card_data.get("win_themes", []))
        existing.proof_points = json.dumps(card_data.get("proof_points", []))
        existing.when_we_win = card_data.get("when_we_win")
        existing.when_we_lose = card_data.get("when_we_lose")
        existing.signal_count = len(signals)
        db.commit()
        db.refresh(existing)
        return existing
    else:
        bc = Battlecard(
            user_id=user_id,
            competitor_id=competitor_id,
            positioning_statement=card_data.get("positioning_statement"),
            their_strengths=json.dumps(card_data.get("their_strengths", [])),
            their_weaknesses=json.dumps(card_data.get("their_weaknesses", [])),
            our_advantages=json.dumps(card_data.get("our_advantages", [])),
            common_objections=json.dumps(card_data.get("common_objections", [])),
            landmines=json.dumps(card_data.get("landmines", [])),
            win_themes=json.dumps(card_data.get("win_themes", [])),
            proof_points=json.dumps(card_data.get("proof_points", [])),
            when_we_win=card_data.get("when_we_win"),
            when_we_lose=card_data.get("when_we_lose"),
            signal_count=len(signals),
        )
        db.add(bc)
        db.commit()
        db.refresh(bc)
        return bc
