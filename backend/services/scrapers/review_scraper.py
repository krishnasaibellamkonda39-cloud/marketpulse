import logging
from typing import Optional
from sqlalchemy.orm import Session

from services.scrapers.base_scraper import BaseScraper
from services.ai_synthesizer import analyze_reviews
from services.signal_classifier import determine_impact_level, update_competitor_threat_score
from models.monitor_target import MonitorTarget
from models.signal import Signal

logger = logging.getLogger(__name__)


class ReviewScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db)

    def scrape_and_signal(self, target: MonitorTarget, user_id: int, competitor_id: int,
                          competitor_name: str = "") -> Optional[Signal]:
        html = self.fetch(target.url)
        if not html:
            return None

        text = self.clean(html)
        snapshot = self.store_snapshot(target.id, text, html)

        if not snapshot.changed or snapshot.diff_score < 0.03:
            return None

        ai_result = analyze_reviews(text, competitor_name)

        title = f"Review trend detected for {competitor_name}"
        description = "Customer review content updated on review platform."
        raw_evidence = text[:1000]
        strategic_implication = ""

        if ai_result and not ai_result.get("_raw"):
            trend = ai_result.get("trend", "stable")
            loved = ai_result.get("loved", [])
            complained = ai_result.get("complained", [])
            profile = ai_result.get("customer_profile", "")
            title = f"Review trend: {competitor_name} reviews {trend}"
            description = (
                f"Customers love: {', '.join(loved[:2])}. "
                f"Complaints: {', '.join(complained[:2])}. "
                f"Trend: {trend}. Customer profile: {profile}"
            )
            raw_evidence = f"Trend: {trend}\nLoved: {loved}\nComplaints: {complained}\nProfile: {profile}"
            strategic_implication = (
                f"Their reviews are {trend}. "
                + ("Position against their weaknesses in: " + ", ".join(complained[:2]) if complained else "")
            )

        impact = determine_impact_level("review_trend", description, raw_evidence)

        signal = Signal(
            user_id=user_id,
            competitor_id=competitor_id,
            snapshot_id=snapshot.id,
            signal_type="review_trend",
            title=title,
            description=description,
            raw_evidence=raw_evidence,
            impact_level=impact,
            strategic_implication=strategic_implication,
        )
        self.db.add(signal)
        self.db.commit()
        self.db.refresh(signal)
        update_competitor_threat_score(self.db, competitor_id)
        return signal
