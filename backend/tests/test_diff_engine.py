"""Tests for the diff engine."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import pytest
from difflib import SequenceMatcher


def diff_score(old: str, new: str) -> float:
    if not old and not new:
        return 0.0
    if not old:
        return 1.0
    ratio = SequenceMatcher(None, old, new).ratio()
    return round(1.0 - ratio, 4)


class TestDiffEngine:
    def test_identical_text(self):
        text = "This is a sample competitor pricing page with enterprise plans and many details."
        assert diff_score(text, text) == 0.0

    def test_completely_different_text(self):
        old = "enterprise automation costs five hundred per month standard plan at one hundred"
        new = "abcdef ghijkl mnopqr stuvwx yzabcd efghij klmnop qrstuv wxyzab cdefghij"
        score = diff_score(old, new)
        assert score > 0.6, f"Expected > 0.6, got {score}"

    def test_one_sentence_changed_in_long_doc(self):
        base = "We offer enterprise automation solutions for growing companies. " * 15
        old = base + "Standard plan: ninety nine dollars per month."
        new = base + "Standard plan: seventy nine dollars per month."
        score = diff_score(old, new)
        assert 0 < score < 0.3, f"Expected 0 < score < 0.3, got {score}"

    def test_empty_old_returns_one(self):
        score = diff_score("", "Some new content here that is being added to the page entirely.")
        assert score == 1.0

    def test_minor_change_is_nonzero(self):
        old = "Our pricing starts at forty nine per seat per month for the Basic plan."
        new = "Our pricing starts at thirty nine per seat per month for the Basic plan."
        score = diff_score(old, new)
        assert score > 0.0
        assert score < 0.5
