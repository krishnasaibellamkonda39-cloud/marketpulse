import logging
from typing import Optional
from sqlalchemy.orm import Session

from services.scrapers.base_scraper import BaseScraper
from services.ai_synthesizer import analyze_news_content
from services.signal_classifier import determine_impact_level, update_competitor_threat_score
from models.monitor_target import MonitorTarget
from models.signal import Signal

logger = logging.getLogger(__name__)

EVENT_TYPE_TO_SIGNAL_TYPE = {
    "product launch": "product_launch",
    "product_launch": "product_launch",
    "partnership": "new_feature",
    "pricing": "pricing_change",
    "pricing announcement": "pricing_change",
    "leadership change": "leadership_change",
    "leadership_change": "leadership_change",
    "funding": "funding",
    "market expansion": "product_launch",
    "acquisition": "funding",
}


class NewsScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db)

    def scrape_and_signal(self, target: MonitorTarget, user_id: int, competitor_id: int) -> Optional[Signal]:
        html = self.fetch(target.url)
        if not html:
            return None

        text = self.clean(html)
        snapshot = self.store_snapshot(target.id, text, html)

        if not snapshot.changed:
            return None

        ai_result = analyze_news_content(text)

        if not ai_result:
            return None

        is_significant = ai_result.get("is_significant", False)
        if not is_significant and not ai_result.get("_raw"):
            return None

        event_type_raw = ai_result.get("event_type", "other").lower()
        signal_type = EVENT_TYPE_TO_SIGNAL_TYPE.get(event_type_raw, "other")
        summary = ai_result.get("summary", "News or blog content changed.")
        strategic = ai_result.get("strategic_implication", "")

        title = f"{event_type_raw.title()} detected" if event_type_raw else "News update"
        description = summary

        impact = determine_impact_level(signal_type, description)

        signal = Signal(
            user_id=user_id,
            competitor_id=competitor_id,
            snapshot_id=snapshot.id,
            signal_type=signal_type,
            title=title,
            description=description,
            raw_evidence=text[:1500],
            impact_level=impact,
            strategic_implication=strategic,
        )
        self.db.add(signal)
        self.db.commit()
        self.db.refresh(signal)
        update_competitor_threat_score(self.db, competitor_id)
        return signal
