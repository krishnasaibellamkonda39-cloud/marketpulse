import logging
import time
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from database import SessionLocal
from models.monitor_target import MonitorTarget
from models.competitor import Competitor
from models.user import User
from services.signal_classifier import update_competitor_threat_score

logger = logging.getLogger(__name__)

_scheduler = None
_DOMAIN_LAST_REQUEST = {}
RATE_LIMIT_SECONDS = 3


def _rate_limit(url: str):
    """Enforce minimum 3s between requests to same domain."""
    from urllib.parse import urlparse
    domain = urlparse(url).netloc
    now = time.time()
    last = _DOMAIN_LAST_REQUEST.get(domain, 0)
    wait = RATE_LIMIT_SECONDS - (now - last)
    if wait > 0:
        time.sleep(wait)
    _DOMAIN_LAST_REQUEST[domain] = time.time()


def _run_scrape_job():
    """Daily scrape job: scrape all due monitor targets."""
    logger.info("Starting daily scrape job")
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        targets = db.query(MonitorTarget).filter(MonitorTarget.is_active == True).all()
        for target in targets:
            # Check if due
            if target.last_checked:
                due_at = target.last_checked + timedelta(hours=target.check_frequency_hours)
                if now < due_at:
                    continue

            try:
                _scrape_target(db, target)
                target.last_checked = now
                db.commit()
            except Exception as e:
                logger.error(f"Scrape failed for target {target.id} ({target.url}): {e}")
                target.error_message = str(e)[:900]
                db.commit()

        logger.info("Daily scrape job complete")
    finally:
        db.close()


def _scrape_target(db, target: MonitorTarget):
    """Dispatch to the right scraper based on target_type."""
    from services.scrapers.pricing_scraper import PricingScraper
    from services.scrapers.jobs_scraper import JobsScraper
    from services.scrapers.review_scraper import ReviewScraper
    from services.scrapers.news_scraper import NewsScraper

    competitor = db.query(Competitor).filter(Competitor.id == target.competitor_id).first()
    if not competitor:
        return

    user_id = competitor.user_id
    _rate_limit(target.url)

    if target.target_type == "pricing":
        scraper = PricingScraper(db)
        signal = scraper.scrape_and_signal(target, user_id, competitor.id)
    elif target.target_type == "jobs":
        scraper = JobsScraper(db)
        signal = scraper.scrape_and_signal(
            target, user_id, competitor.id,
            competitor_name=competitor.name,
            competitor_desc=competitor.description or ""
        )
    elif target.target_type == "reviews":
        scraper = ReviewScraper(db)
        signal = scraper.scrape_and_signal(target, user_id, competitor.id, competitor_name=competitor.name)
    else:
        # homepage, blog, changelog, news
        scraper = NewsScraper(db)
        signal = scraper.scrape_and_signal(target, user_id, competitor.id)

    if signal:
        competitor.last_activity = datetime.utcnow()
        db.commit()
        update_competitor_threat_score(db, competitor.id)


def _run_weekly_brief_job():
    """Monday morning brief generation for all users."""
    logger.info("Starting weekly brief generation job")
    from services.ai_synthesizer import generate_weekly_brief
    from services.pdf_renderer import render_brief_pdf
    from services.email_sender import send_brief_email

    db = SessionLocal()
    try:
        users = db.query(User).all()
        for user in users:
            try:
                brief = generate_weekly_brief(db, user.id)
                if brief:
                    pdf_path = render_brief_pdf(brief, user)
                    if pdf_path:
                        brief.pdf_path = pdf_path
                        db.commit()
                    if user.weekly_brief_email and user.email:
                        sent = send_brief_email(user.email, brief, pdf_path)
                        if sent:
                            brief.sent_via_email = True
                            db.commit()
            except Exception as e:
                logger.error(f"Brief generation failed for user {user.id}: {e}")
    finally:
        db.close()


def start_scheduler():
    global _scheduler
    _scheduler = BackgroundScheduler()

    # Daily scrape at 6 AM UTC
    _scheduler.add_job(
        _run_scrape_job,
        CronTrigger(hour=6, minute=0),
        id="daily_scrape",
        replace_existing=True,
        misfire_grace_time=3600,
    )

    # Weekly brief on Monday at 7 AM UTC
    _scheduler.add_job(
        _run_weekly_brief_job,
        CronTrigger(day_of_week="mon", hour=7, minute=0),
        id="weekly_brief",
        replace_existing=True,
        misfire_grace_time=3600,
    )

    _scheduler.start()
    logger.info("Scheduler started — daily scrape @ 06:00, weekly brief @ Mon 07:00")
    return _scheduler


def stop_scheduler():
    global _scheduler
    if _scheduler:
        _scheduler.shutdown()


def trigger_immediate_scan(competitor_id: int):
    """Trigger an immediate scrape for all targets of a competitor (background thread)."""
    import threading
    def _scan():
        db = SessionLocal()
        try:
            targets = db.query(MonitorTarget).filter(
                MonitorTarget.competitor_id == competitor_id,
                MonitorTarget.is_active == True
            ).all()
            for target in targets:
                try:
                    _scrape_target(db, target)
                    target.last_checked = datetime.utcnow()
                    db.commit()
                except Exception as e:
                    logger.error(f"Immediate scan failed for {target.url}: {e}")
        finally:
            db.close()

    t = threading.Thread(target=_scan, daemon=True)
    t.start()
