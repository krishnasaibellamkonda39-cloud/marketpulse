"""Tests for signal classifier / threat score algorithm."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from unittest.mock import MagicMock
from datetime import datetime, timedelta


def make_signal(signal_type, impact_level, days_ago=1, description="", raw_evidence=""):
    s = MagicMock()
    s.signal_type = signal_type
    s.impact_level = impact_level
    s.is_dismissed = False
    s.description = description
    s.raw_evidence = raw_evidence
    s.detected_at = datetime.utcnow() - timedelta(days=days_ago)
    return s


def mock_db_with_signals(signals):
    """Create a mock db that returns given signals from compute_threat_score's query."""
    db = MagicMock()
    # compute_threat_score uses: db.query(Signal).filter(...).all()
    db.query.return_value.filter.return_value.all.return_value = signals
    return db


class TestSignalClassifier:
    def test_base_score_no_signals(self):
        """With no signals, threat score == base 30."""
        from services.signal_classifier import compute_threat_score
        db = mock_db_with_signals([])
        assert compute_threat_score(db, 1) == 30

    def test_critical_signal_adds_to_score(self):
        """A critical signal adds +20."""
        from services.signal_classifier import compute_threat_score
        db = mock_db_with_signals([make_signal("hiring_signal", "critical")])
        assert compute_threat_score(db, 1) == 30 + 20

    def test_high_signal_adds_12(self):
        from services.signal_classifier import compute_threat_score
        db = mock_db_with_signals([make_signal("funding", "high")])
        assert compute_threat_score(db, 1) == 30 + 12

    def test_pricing_change_adds_bonus(self):
        """pricing_change adds base level score PLUS +15 bonus."""
        from services.signal_classifier import compute_threat_score
        db = mock_db_with_signals([make_signal("pricing_change", "high")])
        assert compute_threat_score(db, 1) == 30 + 12 + 15

    def test_score_clamped_at_100(self):
        from services.signal_classifier import compute_threat_score
        signals = [make_signal("pricing_change", "critical") for _ in range(10)]
        db = mock_db_with_signals(signals)
        assert compute_threat_score(db, 1) == 100

    def test_score_not_below_zero(self):
        from services.signal_classifier import compute_threat_score
        signals = [make_signal("review_trend", "medium", raw_evidence="declining") for _ in range(20)]
        db = mock_db_with_signals(signals)
        assert compute_threat_score(db, 1) >= 0

    def test_multiple_mixed_signals(self):
        from services.signal_classifier import compute_threat_score
        signals = [
            make_signal("hiring_signal", "medium"),   # +6
            make_signal("hiring_signal", "low"),       # +2
        ]
        db = mock_db_with_signals(signals)
        assert compute_threat_score(db, 1) == 30 + 6 + 2

    def test_determine_impact_pricing(self):
        from services.signal_classifier import determine_impact_level
        # Any pricing_change is at least "high"
        assert determine_impact_level("pricing_change", "minor update") == "high"

    def test_determine_impact_pricing_major_cut(self):
        from services.signal_classifier import determine_impact_level
        lvl = determine_impact_level("pricing_change", "price dropped 30% major cut")
        assert lvl == "critical"

    def test_determine_impact_funding(self):
        from services.signal_classifier import determine_impact_level
        assert determine_impact_level("funding", "Series A announced") == "high"

    def test_determine_impact_hiring_vp(self):
        from services.signal_classifier import determine_impact_level
        assert determine_impact_level("hiring_signal", "VP of Engineering hired") == "high"

    def test_determine_impact_hiring_junior(self):
        from services.signal_classifier import determine_impact_level
        assert determine_impact_level("hiring_signal", "junior frontend developer role") == "low"
