import logging
from typing import Optional
from sqlalchemy.orm import Session

from services.scrapers.base_scraper import BaseScraper
from services.ai_synthesizer import analyze_pricing_change
from services.signal_classifier import determine_impact_level, update_competitor_threat_score
from models.monitor_target import MonitorTarget
from models.signal import Signal
from models.snapshot import Snapshot

logger = logging.getLogger(__name__)


class PricingScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db)

    def scrape_and_signal(self, target: MonitorTarget, user_id: int, competitor_id: int) -> Optional[Signal]:
        html = self.fetch(target.url)
        if not html:
            logger.warning(f"Failed to fetch pricing page: {target.url}")
            return None

        text = self.clean(html)
        snapshot = self.store_snapshot(target.id, text, html)

        if not snapshot.changed or snapshot.diff_score < 0.05:
            logger.info(f"Pricing page unchanged for target {target.id}")
            return None

        # Analyze the change with AI
        old_text = snapshot.previous_text or ""
        ai_result = analyze_pricing_change(old_text, text)

        title = "Pricing page updated"
        description = "Changes detected on competitor pricing page."
        raw_evidence = f"Diff score: {snapshot.diff_score:.1%}\n"
        strategic_implication = ""

        if ai_result and not ai_result.get("_raw"):
            changes = ai_result.get("changes", [])
            if changes:
                title = f"Pricing change: {changes[0].get('description', 'pricing update')}"
                description = "; ".join([c.get("description", "") for c in changes[:3]])
            strategic_implication = ai_result.get("strategic_implication", "")
            raw_evidence += str(changes)
        elif ai_result and ai_result.get("_raw"):
            raw_evidence += ai_result["_raw"][:500]

        impact = determine_impact_level("pricing_change", description, raw_evidence)

        signal = Signal(
            user_id=user_id,
            competitor_id=competitor_id,
            snapshot_id=snapshot.id,
            signal_type="pricing_change",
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
