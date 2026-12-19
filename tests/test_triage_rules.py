from config import settings
from core.triage_rules import rule_based_action

INSIDE = {"lat": 31.4, "lon": 74.0}


def test_outside_study_area():
    h = {"lat": 30.9, "lon": 75.85, "days_seen": 3, "upwind": True, "max_frp": 50}
    assert rule_based_action(h) == settings.ACTION_REGIONAL


def test_two_or_more_days():
    assert rule_based_action({**INSIDE, "days_seen": 2, "upwind": False, "max_frp": 1}) == settings.ACTION_INSPECT


def test_one_day_upwind_strong():
    h = {**INSIDE, "days_seen": 1, "upwind": True, "max_frp": settings.URGENT_FRP_THRESHOLD}
    assert rule_based_action(h) == settings.ACTION_URGENT


def test_anything_else_monitor():
    assert rule_based_action({**INSIDE, "days_seen": 1, "upwind": True, "max_frp": 5}) == settings.ACTION_MONITOR
    assert rule_based_action({**INSIDE, "days_seen": 1, "upwind": False, "max_frp": 90}) == settings.ACTION_MONITOR
