import re
import logging
from typing import Optional, List
from sqlalchemy.orm import Session

from services.scrapers.base_scraper import BaseScraper
from services.ai_synthesizer import analyze_hiring_signal
from services.signal_classifier import determine_impact_level, update_competitor_threat_score
from models.monitor_target import MonitorTarget
from models.signal import Signal

logger = logging.getLogger(__name__)

JOB_TITLE_PATTERNS = [
    r'\b(Senior|Staff|Principal|Lead|Head of|Director|VP|Vice President|Engineer|'
    r'Product Manager|Designer|Analyst|Scientist|Architect|Manager|Specialist|'
    r'Developer|Consultant|Recruiter|Marketing|Sales|Operations|DevOps|SRE|'
    r'Data Scientist|ML Engineer|AI|Full.Stack|Backend|Frontend)\b[^.\n]{0,60}'
]


def extract_job_titles(text: str) -> List[str]:
    titles = []
    for pattern in JOB_TITLE_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        titles.extend([m.strip() for m in matches if len(m.strip()) > 5])
    # Deduplicate while preserving order
    seen = set()
    unique = []
    for t in titles:
        key = t.lower()[:30]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return unique[:50]


class JobsScraper(BaseScraper):
    def __init__(self, db: Session):
        super().__init__(db)

    def scrape_and_signal(self, target: MonitorTarget, user_id: int, competitor_id: int,
                          competitor_name: str = "", competitor_desc: str = "") -> Optional[Signal]:
        html = self.fetch(target.url)
        if not html:
            return None

        text = self.clean(html)
        snapshot = self.store_snapshot(target.id, text, html)

        current_jobs = extract_job_titles(text)
        old_jobs = extract_job_titles(snapshot.previous_text or "")

        old_job_lower = {j.lower()[:30] for j in old_jobs}
        new_jobs = [j for j in current_jobs if j.lower()[:30] not in old_job_lower]

        if not new_jobs and not snapshot.changed:
            return None

        if not new_jobs:
            new_jobs = current_jobs[:5]

        ai_result = analyze_hiring_signal(new_jobs, competitor_name, competitor_desc)

        title = f"Hiring signal: {len(new_jobs)} new job posting(s)"
        description = f"New roles: {', '.join(new_jobs[:5])}"
        strategic_implication = ""
        raw_evidence = f"New job titles: {new_jobs}\nAll current jobs: {current_jobs[:20]}"

        if ai_result and not ai_result.get("_raw"):
            areas = ai_result.get("hiring_areas", [])
            initiative = ai_result.get("likely_initiative", "")
            strength = ai_result.get("signal_strength", "moderate")
            strategic_implication = ai_result.get("strategic_implication", "")
            title = f"Hiring signal ({strength}): {initiative[:80]}" if initiative else title
            description = f"Investing in: {', '.join(areas)}. {initiative}"
            raw_evidence += f"\nAI analysis: {ai_result}"

        impact = determine_impact_level("hiring_signal", description, raw_evidence)

        signal = Signal(
            user_id=user_id,
            competitor_id=competitor_id,
            snapshot_id=snapshot.id,
            signal_type="hiring_signal",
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
