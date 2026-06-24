from datetime import datetime, timedelta

from richards import scheduling


def test_topics_due_respects_intervals():
    now = datetime(2026, 6, 19, 12, 0, 0)
    km = {
        "fresh": {"last_studied": (now - timedelta(hours=2)).isoformat(), "times_studied": 1},
        "due": {"last_studied": (now - timedelta(days=2)).isoformat(), "times_studied": 1},
    }
    topics = [d["topic"] for d in scheduling.topics_due(km, now)]
    assert "due" in topics
    assert "fresh" not in topics


def test_topics_due_orders_most_overdue_first():
    now = datetime(2026, 6, 19)
    km = {
        "a": {"last_studied": (now - timedelta(days=5)).isoformat(), "times_studied": 1},
        "b": {"last_studied": (now - timedelta(days=20)).isoformat(), "times_studied": 1},
    }
    assert [d["topic"] for d in scheduling.topics_due(km, now)] == ["b", "a"]


def test_topics_due_skips_corrupt_date():
    now = datetime(2026, 6, 19)
    km = {"bad": {"last_studied": "not-a-date", "times_studied": 1}}
    assert scheduling.topics_due(km, now) == []


def test_topics_due_caps_interval_index():
    now = datetime(2026, 6, 19)
    km = {"x": {"last_studied": (now - timedelta(days=31)).isoformat(), "times_studied": 99}}
    due = scheduling.topics_due(km, now)
    assert due and due[0]["topic"] == "x"


def test_current_streak_crosses_month_boundary():
    today = datetime(2026, 6, 2)
    dates = {"2026-06-02", "2026-06-01", "2026-05-31", "2026-05-30"}
    assert scheduling.current_streak(dates, today) == 4


def test_current_streak_zero_without_today():
    today = datetime(2026, 6, 19)
    dates = {"2026-06-17", "2026-06-18"}
    assert scheduling.current_streak(dates, today) == 0


def test_study_minutes_does_not_compound():
    assert scheduling.study_minutes(100.0, 1000.0, 1060.0) == 101.0
    assert scheduling.study_minutes(100.0, 1000.0, 1060.0) == 101.0


def test_review_interval_shrinks_with_low_retention():
    hi = scheduling.review_interval_days(2, 1.0)
    lo = scheduling.review_interval_days(2, 0.3)
    assert hi > lo >= 1


def test_review_interval_defaults_to_base_when_unknown():
    assert scheduling.review_interval_days(1, 1.0) == 1
    assert scheduling.review_interval_days(3, 1.0) == 7


def test_low_retention_topic_comes_due_sooner():
    now = datetime(2026, 6, 19)
    km = {
        "mastered": {"last_studied": (now - timedelta(days=5)).isoformat(),
                     "times_studied": 3, "retention_score": 1.0},
        "shaky":    {"last_studied": (now - timedelta(days=5)).isoformat(),
                     "times_studied": 3, "retention_score": 0.3},
    }
    due = [d["topic"] for d in scheduling.topics_due(km, now)]
    assert "shaky" in due
    assert "mastered" not in due
