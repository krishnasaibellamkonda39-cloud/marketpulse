"""Tests for the scraper layer."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from unittest.mock import MagicMock, patch


SAMPLE_HTML = """
<html>
<head><title>Pricing</title></head>
<body>
  <nav>Home Products Pricing About Contact Login Sign Up</nav>
  <h1>Simple, Transparent Pricing</h1>
  <p>Our Starter plan begins at forty nine dollars per seat per month with unlimited workflows.</p>
  <p>The Professional plan is available at ninety nine dollars per seat per month with advanced analytics.</p>
  <p>Enterprise pricing is available on request for teams of one hundred or more users.</p>
  <footer>Copyright 2024 Acme Corp. All rights reserved. Privacy Policy Terms of Service</footer>
</body>
</html>
"""

JUNK_HEAVY_HTML = """
<html><body>
<nav>a b c</nav>
<p>Short</p>
<p>This is a meaningful paragraph with sufficient content to pass the twenty character filter minimum length.</p>
<footer>x y z footer tiny</footer>
</body></html>
"""


class TestBaseScraper:
    def _make_scraper(self):
        from services.scrapers.base_scraper import BaseScraper
        db = MagicMock()
        return BaseScraper(db)

    def test_clean_removes_short_lines(self):
        scraper = self._make_scraper()
        result = scraper.clean(JUNK_HEAVY_HTML)
        # Short lines (<20 chars) should be filtered
        for line in result.split('\n'):
            assert len(line.strip()) == 0 or len(line.strip()) >= 20, \
                f"Short line survived: {line!r}"

    def test_clean_extracts_meaningful_content(self):
        scraper = self._make_scraper()
        result = scraper.clean(SAMPLE_HTML)
        assert 'pricing' in result.lower() or 'plan' in result.lower()
        assert len(result) > 50

    def test_clean_truncates_to_8000(self):
        scraper = self._make_scraper()
        long_html = '<p>' + ('x ' * 400 + 'long meaningful sentence with enough characters. ') * 100 + '</p>'
        result = scraper.clean(long_html)
        assert len(result) <= 8000

    def test_fetch_returns_none_on_bad_url(self):
        scraper = self._make_scraper()
        # Non-routable address — should return None, not raise
        result = scraper.fetch("http://192.0.2.1/nonexistent")  # TEST-NET, always unreachable
        assert result is None

    def test_store_snapshot_detects_no_change(self):
        from services.scrapers.base_scraper import BaseScraper
        import hashlib
        db = MagicMock()
        text = "This is the same content. Pricing starts at forty nine dollars per seat."
        content_hash = hashlib.md5(text.encode()).hexdigest()

        # Mock last snapshot with same hash
        prev = MagicMock()
        prev.content_hash = content_hash
        prev.raw_text = text
        db.query.return_value.filter.return_value.order_by.return_value.first.return_value = prev

        scraper = BaseScraper(db)
        snap = scraper.store_snapshot(target_id=1, text=text)
        assert snap.changed == False
        assert snap.diff_score == 0.0

    def test_store_snapshot_detects_change(self):
        from services.scrapers.base_scraper import BaseScraper
        import hashlib
        db = MagicMock()
        old_text = "Pricing starts at forty nine dollars per seat per month for all plans available."
        new_text = "Pricing starts at thirty nine dollars per seat per month for all plans available."
        old_hash = hashlib.md5(old_text.encode()).hexdigest()

        prev = MagicMock()
        prev.content_hash = old_hash
        prev.raw_text = old_text
        db.query.return_value.filter.return_value.order_by.return_value.first.return_value = prev

        scraper = BaseScraper(db)
        snap = scraper.store_snapshot(target_id=1, text=new_text)
        assert snap.changed == True
        assert snap.diff_score > 0.0


class TestJobsScraper:
    def test_extract_job_titles(self):
        from services.scrapers.jobs_scraper import extract_job_titles
        text = """
        We are hiring:
        Senior Software Engineer - Platform Team
        Head of Product Management - Enterprise
        Director of Sales - North America
        Junior Marketing Coordinator
        VP of Engineering reports to CTO
        """
        titles = extract_job_titles(text)
        assert len(titles) > 0
        joined = ' '.join(titles).lower()
        assert any(k in joined for k in ['senior', 'head', 'director', 'vp', 'engineer'])

    def test_extract_job_titles_empty(self):
        from services.scrapers.jobs_scraper import extract_job_titles
        titles = extract_job_titles("No jobs listed here. Check back soon.")
        assert isinstance(titles, list)
