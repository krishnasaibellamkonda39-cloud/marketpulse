import httpx
import html2text
import hashlib
import os
import logging
from datetime import datetime
from typing import Optional, Tuple
from difflib import SequenceMatcher
from sqlalchemy.orm import Session

from config import settings
from models.snapshot import Snapshot
from models.monitor_target import MonitorTarget

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
]

_ua_index = 0


def _next_user_agent():
    global _ua_index
    ua = USER_AGENTS[_ua_index % len(USER_AGENTS)]
    _ua_index += 1
    return ua


class BaseScraper:
    def __init__(self, db: Session):
        self.db = db

    def fetch(self, url: str) -> Optional[str]:
        headers = {"User-Agent": _next_user_agent()}
        try:
            with httpx.Client(timeout=settings.SCRAPER_TIMEOUT_SECONDS, follow_redirects=True) as client:
                resp = client.get(url, headers=headers)
                logger.info(f"Fetched {url} — status {resp.status_code}")
                if resp.status_code == 200:
                    return resp.text
                return None
        except (httpx.TimeoutException, httpx.ConnectError):
            logger.warning(f"Timeout/error on {url}, retrying once...")
            try:
                with httpx.Client(timeout=settings.SCRAPER_TIMEOUT_SECONDS * 2, follow_redirects=True) as client:
                    resp = client.get(url, headers=headers)
                    return resp.text if resp.status_code == 200 else None
            except Exception as e:
                logger.error(f"Second fetch failed for {url}: {e}")
                return None
        except Exception as e:
            logger.error(f"Fetch error for {url}: {e}")
            return None

    def clean(self, html: str) -> str:
        h = html2text.HTML2Text()
        h.ignore_links = True
        h.ignore_images = True
        h.ignore_emphasis = True
        h.body_width = 0
        text = h.handle(html)
        lines = text.split("\n")
        filtered = [line for line in lines if len(line.strip()) >= 20]
        text = "\n".join(filtered)
        # Normalize whitespace
        import re
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        return text.strip()[:8000]

    def store_snapshot(self, target_id: int, text: str, raw_html: Optional[str] = None) -> Snapshot:
        content_hash = hashlib.md5(text.encode()).hexdigest()

        # Get last snapshot for this target
        last_snapshot = (
            self.db.query(Snapshot)
            .filter(Snapshot.monitor_target_id == target_id)
            .order_by(Snapshot.captured_at.desc())
            .first()
        )

        changed = False
        diff_score = 0.0
        previous_text = None

        if last_snapshot:
            previous_text = last_snapshot.raw_text
            if last_snapshot.content_hash != content_hash:
                changed = True
                if last_snapshot.raw_text and text:
                    ratio = SequenceMatcher(None, last_snapshot.raw_text, text).ratio()
                    diff_score = round(1.0 - ratio, 4)
            # else: same hash, no change
        else:
            # First snapshot ever — store but not "changed"
            changed = False

        # Save HTML file to disk
        snapshot_file_path = None
        if raw_html:
            target_dir = os.path.join(settings.SNAPSHOT_DIR, str(target_id))
            os.makedirs(target_dir, exist_ok=True)
            ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            file_path = os.path.join(target_dir, f"{ts}.html")
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(raw_html)
                snapshot_file_path = file_path
            except Exception as e:
                logger.error(f"Failed to write snapshot file: {e}")

        snapshot = Snapshot(
            monitor_target_id=target_id,
            raw_text=text,
            content_hash=content_hash,
            diff_score=diff_score,
            changed=changed,
            snapshot_file_path=snapshot_file_path,
            previous_text=previous_text,
        )
        self.db.add(snapshot)
        self.db.commit()
        self.db.refresh(snapshot)
        return snapshot

    def scrape(self, target: MonitorTarget) -> Optional[Snapshot]:
        """Full scrape cycle: fetch → clean → store. Override in subclasses."""
        html = self.fetch(target.url)
        if not html:
            return None
        text = self.clean(html)
        snapshot = self.store_snapshot(target.id, text, html)
        return snapshot
