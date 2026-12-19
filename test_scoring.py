import random

from core.eta import smoke_eta_hours
from core.scoring import score_hotspot


def _random_hotspot():
    return {
        "max_frp": random.uniform(0, 200),
        "upwind": random.choice([True, False]),
        "angle_diff": random.uniform(0, 180),
        "distance_km": random.uniform(0, 300),
        "detections": random.randint(1, 30),
        "days_seen": random.randint(1, 5),
    }


def test_score_in_range_and_breakdown_adds_up():
    random.seed(1)
    for _ in range(500):
        cond = {"pm2_5": random.uniform(0, 400), "radius_km": random.choice([100, 200, 300])}
        score, breakdown = score_hotspot(_random_hotspot(), cond)
        assert 0 <= score <= 100
        assert sum(breakdown.values()) == score


def test_max_score_is_100():
    h = {"max_frp": 100, "upwind": True, "angle_diff": 0, "distance_km": 0, "detections": 20, "days_seen": 5}
    score, _ = score_hotspot(h, {"pm2_5": 300, "radius_km": 200})
    assert score == 100


def test_not_upwind_gets_no_alignment_points():
    h = {"max_frp": 10, "upwind": False, "angle_diff": 5, "distance_km": 50, "detections": 1, "days_seen": 1}
    _, breakdown = score_hotspot(h, {"pm2_5": 50, "radius_km": 200})
    assert breakdown["Upwind alignment"] == 0


def test_eta():
    assert smoke_eta_hours(100, 10) == 10
    assert smoke_eta_hours(100, 2) is None
